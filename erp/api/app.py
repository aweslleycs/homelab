"""ERP simulado (API). Metricas em /metrics (Prometheus). Falhas controladas em /api/admin/chaos."""
import os, sys, time, random, threading, json, contextvars
from contextlib import contextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, Gauge, make_asgi_app
import psycopg2, psycopg2.pool, redis

pool = psycopg2.pool.ThreadedConnectionPool(2, int(os.getenv("DB_POOL", "12")), os.environ["DATABASE_URL"])
rd = redis.Redis(host=os.getenv("REDIS_HOST", "erp-redis"), decode_responses=True, socket_timeout=2)
REQ = Counter("erp_http_requests_total", "Requisicoes", ["route", "method", "status"])
LAT = Histogram("erp_http_request_duration_seconds", "Latencia", ["route"], buckets=(.01,.025,.05,.1,.25,.5,1,2.5,5,10,30))
DBQ = Histogram("erp_db_query_seconds", "Tempo de consulta", ["query"], buckets=(.005,.01,.05,.1,.25,.5,1,2.5,5,10))
CACHE = Counter("erp_cache_requests_total", "Cache", ["result"])
ORDERS = Counter("erp_orders_created_total", "Pedidos criados")
INFLIGHT = Gauge("erp_http_inflight", "Requisicoes em andamento")
POOL_USED = Gauge("erp_db_pool_in_use", "Conexoes do pool em uso")
CHAOS = Gauge("erp_chaos_mode", "Modo de falha ativo", ["mode"])
STRESS_MEM = Gauge("erp_stress_memory_bytes", "Memoria retida pelo teste de estresse")
state = {"slowdb": False, "errors": False, "lock": False, "stress": False}
_in_use = 0
# log de aplicação (logfmt, uma linha por problema): o Loki lê e o aluno investiga por ele.
# O middleware cria um dicionário por requisição; db() anota nele a consulta, o tempo no banco e o motivo da falha.
_req = contextvars.ContextVar("req", default=None)
LENTO_MS = 1000
def _anota(**kv):
    d = _req.get()
    if d is not None: d.update(kv)
def _logfmt(level, msg, **kv):
    v = lambda x: '"%s"' % str(x).replace('"', "'") if (" " in str(x) or "=" in str(x)) else str(x)
    sys.stdout.write("level=%s msg=%s %s\n" % (level, v(msg), " ".join("%s=%s" % (k, v(x)) for k, x in kv.items() if x is not None)))
    sys.stdout.flush()
_lock = threading.Lock()

app = FastAPI(title="ERP Demo")
app.mount("/metrics", make_asgi_app())

@contextmanager
def db(name):
    global _in_use
    try:
        conn = pool.getconn()
    except psycopg2.pool.PoolError:
        _anota(consulta=name, motivo="pool de conexoes esgotado")
        raise HTTPException(503, "pool de conexoes esgotado")
    with _lock:
        _in_use += 1; POOL_USED.set(_in_use)
    t0 = time.time()
    try:
        cur = conn.cursor()
        if state["slowdb"]:
            cur.execute("SELECT pg_sleep(%s)", (random.uniform(0.4, 2.0),))
        yield cur
        conn.commit()
    except HTTPException:
        conn.rollback(); raise
    except Exception as e:
        _anota(consulta=name, motivo="erro no banco: %s" % type(e).__name__)
        conn.rollback(); raise HTTPException(500, "erro no banco")
    finally:
        dt = time.time() - t0; DBQ.labels(name).observe(dt)
        d = _req.get()
        if d is not None: d["db_ms"] = d.get("db_ms", 0) + int(dt * 1000); d.setdefault("consulta", name)
        pool.putconn(conn)
        with _lock:
            _in_use -= 1; POOL_USED.set(_in_use)

@app.middleware("http")
async def metrics(request: Request, call_next):
    if request.url.path.startswith("/metrics"):
        return await call_next(request)
    INFLIGHT.inc(); t0 = time.time(); status = 500; info = {}; _req.set(info)
    try:
        if state["errors"] and request.url.path.startswith("/api/") and "admin" not in request.url.path and random.random() < 0.3:
            status = 500; info["motivo"] = "falha injetada (modo errors)"
            return JSONResponse({"erro": "falha injetada"}, status_code=500)
        resp = await call_next(request); status = resp.status_code
        return resp
    finally:
        r = request.scope.get("route")
        route = r.path if r else "unmatched"  # modelo da rota, nunca o caminho bruto (evita cardinalidade alta)
        ms = int((time.time() - t0) * 1000)
        INFLIGHT.dec(); LAT.labels(route).observe(ms / 1000)
        REQ.labels(route, request.method, str(status)).inc()
        if status >= 500 or ms >= LENTO_MS:
            _logfmt("error" if status >= 500 else "warn", "requisicao falhou" if status >= 500 else "requisicao lenta",
                    rota=route if r else request.url.path, metodo=request.method, status=status, ms=ms, db_ms=info.get("db_ms"),
                    consulta=info.get("consulta"), motivo=info.get("motivo") or (None if status >= 500 else ("banco" if info.get("db_ms", 0) >= ms * 0.7 else "api")))

@app.get("/api/health")
def health():
    with db("health") as cur:
        cur.execute("SELECT 1")
    return {"status": "ok"}

@app.get("/api/produtos")
def produtos():
    page = random.randint(0, 20)
    key = f"produtos:{page}"
    try:
        v = rd.get(key)
        if v:
            CACHE.labels("hit").inc(); return json.loads(v)
    except Exception:
        pass
    CACHE.labels("miss").inc()
    with db("produtos") as cur:
        cur.execute("SELECT id,sku,nome,preco,estoque FROM produtos ORDER BY id LIMIT 20 OFFSET %s", (page * 20,))
        rows = [dict(zip(("id","sku","nome","preco","estoque"), [float(x) if hasattr(x, "quantize") else x for x in r])) for r in cur.fetchall()]
    try: rd.setex(key, 30, json.dumps(rows))
    except Exception: pass
    return rows

@app.get("/api/clientes/{cid}/pedidos")
def pedidos_cliente(cid: int):
    with db("pedidos_cliente") as cur:   # sem indice em pedidos(cliente_id): varredura completa (proposital)
        cur.execute("SELECT id,criado_em,status,total FROM pedidos WHERE cliente_id=%s ORDER BY criado_em DESC LIMIT 20", (cid,))
        return [{"id": r[0], "criado_em": r[1].isoformat(), "status": r[2], "total": float(r[3])} for r in cur.fetchall()]

@app.post("/api/pedidos")
def novo_pedido():
    pid = 1 if random.random() < 0.12 else random.randint(2, 2000)   # produto campeao de vendas
    with db("novo_pedido") as cur:
        cur.execute("SELECT preco FROM produtos WHERE id=%s FOR UPDATE", (pid,))
        preco = cur.fetchone()[0]
        cur.execute("UPDATE produtos SET estoque=estoque-1 WHERE id=%s", (pid,))
        cur.execute("INSERT INTO pedidos(cliente_id,criado_em,status,total) VALUES (%s,now(),'faturado',%s) RETURNING id", (random.randint(1, 5000), preco))
        oid = cur.fetchone()[0]
        cur.execute("INSERT INTO itens(pedido_id,produto_id,qtd,preco) VALUES (%s,%s,1,%s)", (oid, pid, preco))
    ORDERS.inc()
    return {"pedido": oid}

@app.get("/api/relatorios/vendas")
def relatorio():
    # relatorio pesado (junta tudo): fica 10 min no Redis, como num ERP de verdade
    try:
        v = rd.get("rel:vendas")
        if v:
            CACHE.labels("hit").inc(); return json.loads(v)
    except Exception:
        pass
    CACHE.labels("miss").inc()
    rows = _relatorio()
    try: rd.setex("rel:vendas", 600, json.dumps(rows))
    except Exception: pass
    return rows

def _relatorio():
    with db("relatorio_vendas") as cur:
        cur.execute("""SELECT date_trunc('month', p.criado_em) mes, pr.categoria, count(*) itens, sum(i.qtd*i.preco) total
                       FROM pedidos p JOIN itens i ON i.pedido_id=p.id JOIN produtos pr ON pr.id=i.produto_id
                       WHERE p.status<>'cancelado' GROUP BY 1,2 ORDER BY 1 DESC,4 DESC LIMIT 60""")
        return [{"mes": r[0].isoformat()[:7], "categoria": r[1], "itens": r[2], "total": float(r[3])} for r in cur.fetchall()]

# ---------- falhas controladas (para aprender a diagnosticar) ----------
_stop = {"lock": threading.Event(), "stress": threading.Event()}

def _hold_lock(secs):
    ev = _stop["lock"]; ev.clear(); c = None
    try:
        c = psycopg2.connect(os.environ["DATABASE_URL"], application_name="erp-batch-estoque")
        cur = c.cursor(); cur.execute("SELECT id FROM produtos WHERE id=1 FOR UPDATE")
        end = time.time() + secs
        while time.time() < end and not ev.wait(2):
            cur.execute("SELECT 1")   # se a sessao for encerrada (pg_terminate_backend), cai no except
    except Exception:
        pass
    finally:
        try:
            if c: c.rollback(); c.close()
        except Exception:
            pass
        state["lock"] = False; CHAOS.labels("lock").set(0)

def _stress(secs):
    end = time.time() + secs; hog = []; ev = _stop["stress"]; ev.clear()
    def burn():
        while time.time() < end and not ev.is_set(): sum(i * i for i in range(20000))
    ts = [threading.Thread(target=burn) for _ in range(2)]
    [t.start() for t in ts]
    while time.time() < end and not ev.is_set():
        hog.append(bytearray(8 * 1024 * 1024)); STRESS_MEM.set(len(hog) * 8 * 1024 * 1024)
        if len(hog) > 40: hog.pop(0)
        ev.wait(1)
    hog.clear(); STRESS_MEM.set(0); state["stress"] = False; CHAOS.labels("stress").set(0)

def _auto_off(mode, secs):
    time.sleep(secs); state[mode] = False; CHAOS.labels(mode).set(0)

@app.get("/api/admin/chaos")
def chaos_state():
    return state

@app.post("/api/admin/chaos/{mode}")
def chaos(mode: str, secs: int = 120):
    if mode not in state: raise HTTPException(404, "modo desconhecido")
    if state[mode]: return state
    secs = max(10, min(secs, 1800))   # treino: no maximo 30 min, sempre se desliga sozinho
    state[mode] = True; CHAOS.labels(mode).set(1)
    if mode == "lock": threading.Thread(target=_hold_lock, args=(secs,), daemon=True).start()
    elif mode == "stress": threading.Thread(target=_stress, args=(secs,), daemon=True).start()
    else: threading.Thread(target=_auto_off, args=(mode, secs), daemon=True).start()
    return state

@app.delete("/api/admin/chaos/{mode}")
def chaos_off(mode: str):
    if mode in ("slowdb", "errors"): state[mode] = False; CHAOS.labels(mode).set(0)
    elif mode in _stop: _stop[mode].set()   # lock e stress: a thread encerra e zera o estado
    return state

for m in state: CHAOS.labels(m).set(0)

# ---------- retencao: guarda 180 dias de pedidos (o banco nao cresce sem fim) ----------
RETENCAO = int(os.getenv("RETENCAO_DIAS", "180"))
PURGED = Counter("erp_retention_deleted_total", "Pedidos apagados pela retencao")
def _retencao():
    time.sleep(60)
    while True:
        try:
            while True:
                with db("retencao") as cur:
                    cur.execute("""WITH old AS (SELECT id FROM pedidos WHERE criado_em < now() - make_interval(days => %s) LIMIT 5000),
                                   d AS (DELETE FROM itens WHERE pedido_id IN (SELECT id FROM old))
                                   DELETE FROM pedidos WHERE id IN (SELECT id FROM old)""", (RETENCAO,))
                    n = cur.rowcount
                PURGED.inc(max(n, 0))
                if n < 5000: break
                time.sleep(2)
        except Exception:
            pass
        time.sleep(3600)
threading.Thread(target=_retencao, daemon=True).start()
