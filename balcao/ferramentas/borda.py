"""Borda do Balcão: proxy reverso na frente da API.

O que faz, para o treino de observabilidade:
- repassa tudo para a API (HTTP e WebSocket);
- mede cada requisição: balcao_http_requests_total{rota,metodo,status} e balcao_http_request_duration_seconds{rota};
- escreve uma linha logfmt por erro (5xx) e por requisição lenta (> 1 s), com rota, status, ms e o motivo;
- CACHE_V2=on é a "versão nova com defeito" do incidente de erros: parte das requisições da /api cai com 500.
"""
import asyncio, os, random, re, time
from aiohttp import web, ClientSession, ClientTimeout, WSMsgType, ClientError
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

UP = os.environ.get('UPSTREAM', 'http://balcao-api:5002')
VERSAO = os.environ.get('VERSAO', '1.0')
CACHE_V2 = os.environ.get('CACHE_V2', 'off') == 'on'
FRACAO_FALHA = float(os.environ.get('CACHE_V2_FRACAO', '0.35'))

REQ = Counter('balcao_http_requests_total', 'Requisições que passaram pela borda', ['rota', 'metodo', 'status'])
DUR = Histogram('balcao_http_request_duration_seconds', 'Tempo total da requisição na borda', ['rota'],
                buckets=(.01, .025, .05, .1, .25, .5, 1, 2, 5, 10, 30))
INFO = Gauge('balcao_borda_info', 'Versão e opções da borda', ['versao', 'cache_v2'])
INFO.labels(VERSAO, 'on' if CACHE_V2 else 'off').set(1)
WS = Gauge('balcao_ws_conexoes', 'Conexões WebSocket abertas (chat)')

ID = re.compile(r'^([0-9a-f]{24}|[0-9a-f-]{32,36}|\d+)$', re.I)
SALTO = {'host', 'connection', 'keep-alive', 'transfer-encoding', 'upgrade', 'proxy-connection', 'te', 'trailer', 'content-length'}


def rota(caminho):
    """/api/Customers/65ab.../x -> /api/customers/{id}/x (poucas séries no Prometheus)."""
    partes = [p for p in caminho.split('/') if p][:4]
    return '/' + '/'.join('{id}' if ID.match(p) else p.lower()[:40] for p in partes)


def log(**c):
    print(' '.join(f'{k}={v}' if re.match(r'^[\w.:/{}-]+$', str(v)) else f'{k}="{v}"' for k, v in c.items()), flush=True)


async def metricas(req):
    return web.Response(body=generate_latest(), headers={'Content-Type': CONTENT_TYPE_LATEST})


async def saude(req):
    return web.json_response({'borda': 'ok', 'versao': VERSAO})


async def proxy_ws(req, r):
    ws = web.WebSocketResponse(autoping=True)
    await ws.prepare(req)
    WS.inc()
    try:
        cab = {k: v for k, v in req.headers.items() if k.lower() not in SALTO and not k.lower().startswith('sec-websocket')}
        async with req.app['cli'].ws_connect(UP + str(req.rel_url), headers=cab) as up:
            async def ida():
                async for m in ws:
                    if m.type == WSMsgType.TEXT: await up.send_str(m.data)
                    elif m.type == WSMsgType.BINARY: await up.send_bytes(m.data)
                    else: break
            async def volta():
                async for m in up:
                    if m.type == WSMsgType.TEXT: await ws.send_str(m.data)
                    elif m.type == WSMsgType.BINARY: await ws.send_bytes(m.data)
                    else: break
            await asyncio.wait([asyncio.create_task(ida()), asyncio.create_task(volta())], return_when=asyncio.FIRST_COMPLETED)
    except Exception as e:
        log(level='warn', rota=r, evento='websocket', erro=str(e)[:120])
    finally:
        WS.dec()
        await ws.close()
    return ws


async def repassa(req):
    r = rota(req.path)
    if req.headers.get('Upgrade', '').lower() == 'websocket':
        return await proxy_ws(req, r)
    t0 = time.perf_counter()
    status, motivo = 502, ''
    try:
        if CACHE_V2 and req.path.lower().startswith('/api/') and random.random() < FRACAO_FALHA:
            status, motivo = 500, 'cache v2: chave de cache nula (NullReferenceException em CacheV2.Monta)'
            await asyncio.sleep(random.uniform(.005, .02))
            return web.json_response({'success': False, 'message': 'Erro interno no servidor.'}, status=500)
        cab = {k: v for k, v in req.headers.items() if k.lower() not in SALTO}
        xff = req.headers.get('X-Forwarded-For', '').split(',')[-1].strip() or (req.remote or '')
        cab['X-Forwarded-For'] = xff
        cab['X-Forwarded-Proto'] = 'http'
        corpo = await req.read() if req.can_read_body else None
        async with req.app['cli'].request(req.method, UP + str(req.rel_url), headers=cab, data=corpo, allow_redirects=False) as up:
            dados = await up.read()
            status = up.status
            if status >= 500:
                motivo = f'a API respondeu {status}'
            h = {k: v for k, v in up.headers.items() if k.lower() not in SALTO}
            return web.Response(body=dados, status=status, headers=h)
    except asyncio.TimeoutError:
        status, motivo = 504, 'a API não respondeu em 30 s'
        return web.json_response({'success': False, 'message': 'Tempo esgotado.'}, status=504)
    except ClientError as e:
        status, motivo = 503, f'sem conexão com a API ({type(e).__name__})'
        return web.json_response({'success': False, 'message': 'Serviço indisponível.'}, status=503)
    finally:
        dt = time.perf_counter() - t0
        REQ.labels(r, req.method, str(status)).inc()
        DUR.labels(r).observe(dt)
        if status >= 500 or dt > 1:
            log(level='error' if status >= 500 else 'warn', rota=r, metodo=req.method, status=status, ms=round(dt * 1000), versao=VERSAO, motivo=motivo or 'lenta')


async def inicia(app):
    app['cli'] = ClientSession(timeout=ClientTimeout(total=30, connect=3), auto_decompress=False)


async def fecha(app):
    await app['cli'].close()


app = web.Application(client_max_size=64 * 1024 * 1024)
app.on_startup.append(inicia)
app.on_cleanup.append(fecha)
app.router.add_get('/metrics', metricas)
app.router.add_get('/borda/saude', saude)
app.router.add_route('*', '/{tudo:.*}', repassa)

if __name__ == '__main__':
    log(level='info', evento='inicio', versao=VERSAO, cache_v2='on' if CACHE_V2 else 'off', upstream=UP)
    web.run_app(app, host='0.0.0.0', port=8080, access_log=None, print=None)
