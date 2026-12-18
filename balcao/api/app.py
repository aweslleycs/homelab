"""Balcão: app de atendimento fictício, o alvo dos treinos no Kubernetes.

Operadoras conversam com clientes, mandam campanhas por segmento e acompanham tarefas.
Tudo é de mentira (dados criados pela semente), mas o comportamento é de app de verdade:
- cada pedido em /api lê ou grava no MongoDB (por isso a lentidão do banco aparece na hora);
- cada pedido em /api vira uma linha de auditoria no log e um documento na coleção AuditLogs;
- /health confere o banco (a sonda de prontidão usa); / não confere (a sonda de vida usa);
- a porta vem de APP_URLS (padrão http://+:5002). Porta inválida: o app avisa e escuta na 5000.

Variáveis: MONGO_URL, MONGO_DB, JWT_SECRET, REG_KEY, APP_URLS.
"""
import asyncio, base64, datetime as dt, hashlib, hmac, json, os, re, sys, time, uuid
import secrets

import bcrypt
from aiohttp import web
from bson import ObjectId
from pymongo import AsyncMongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017/?serverSelectionTimeoutMS=5000')
MONGO_DB = os.environ.get('MONGO_DB', 'BalcaoLab')
# sem JWT_SECRET, gera um segredo aleatório a cada início (tokens antigos caem); nunca um valor padrão conhecido
SEGREDO = (os.environ.get('JWT_SECRET') or secrets.token_urlsafe(48)).encode()
REG_KEY = os.environ.get('REG_KEY', '')
URLS = os.environ.get('APP_URLS', 'http://+:5002')
VERSAO = os.environ.get('APP_VERSAO', 'lab-1')
UTC = dt.timezone.utc


def log(nivel, msg):
    agora = dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    print(f'{agora} {nivel} {msg}', flush=True)


def porta():
    m = re.search(r':([^/:]+)/?$', URLS.strip())
    try:
        p = int(m.group(1)) if m else 5002
        if not 0 < p < 65536: raise ValueError
        return p
    except ValueError:
        log('WRN', f'Endereço inválido em APP_URLS ({URLS}). Usando o padrão: http://+:5000')
        return 5000


# ---------- token (JWT HS256, só biblioteca padrão) ----------
def _b64(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def _d64(s): return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def token_de(u):
    cab = _b64(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode())
    corpo = _b64(json.dumps({'sub': str(u['_id']), 'role': u['Role'], 'name': u['Name'], 'exp': int(time.time()) + 8 * 3600}).encode())
    ass = _b64(hmac.new(SEGREDO, f'{cab}.{corpo}'.encode(), hashlib.sha256).digest())
    return f'{cab}.{corpo}.{ass}'


def le_token(t):
    try:
        cab, corpo, ass = t.split('.')
        certo = _b64(hmac.new(SEGREDO, f'{cab}.{corpo}'.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(certo, ass): return None
        d = json.loads(_d64(corpo))
        return d if d.get('exp', 0) > time.time() else None
    except Exception:
        return None


# ---------- respostas ----------
def ok(dados=None, status=200):
    return web.json_response({'success': True, 'data': dados}, status=status, dumps=lambda o: json.dumps(o, default=str))


def erro(status, msg):
    return web.json_response({'success': False, 'message': msg}, status=status)


def oid(s):
    try: return ObjectId(s)
    except Exception: raise web.HTTPNotFound(text=json.dumps({'success': False, 'message': 'Não encontrado.'}), content_type='application/json')


def limpa(d):
    if d is None: return None
    d = dict(d); d['id'] = str(d.pop('_id'))
    d.pop('PasswordHash', None)
    return {k[0].lower() + k[1:]: v for k, v in d.items()}


# ---------- rotas ----------
ROTAS = []


def rota(metodo, padrao, papel=None):
    def f(fn):
        ROTAS.append((metodo, re.compile('^/api' + padrao + '/?$', re.I), papel, fn)); return fn
    return f


@rota('POST', '/auth/register')
async def registrar(req, db, eu, corpo):
    if not REG_KEY or not secrets.compare_digest(str(corpo.get('registrationKey', '')).encode(), REG_KEY.encode()): return erro(403, 'Chave de cadastro inválida.')
    email = str(corpo.get('email', '')).lower()
    if await db.Users.find_one({'Email': email}): return erro(409, 'E-mail já cadastrado.')
    u = {'Name': corpo.get('name', ''), 'Email': email, 'Role': 'operator', 'CreatedAt': dt.datetime.now(UTC),
         'PasswordHash': bcrypt.hashpw(str(corpo.get('password', '')).encode(), bcrypt.gensalt(10)).decode()}
    u['_id'] = (await db.Users.insert_one(u)).inserted_id
    return ok(limpa(u), 201)


@rota('POST', '/auth/login')
async def entrar(req, db, eu, corpo):
    u = await db.Users.find_one({'Email': str(corpo.get('email', '')).lower()})
    senha = str(corpo.get('password', '')).encode()
    # bcrypt é lento de propósito (dificulta adivinhar senha): o login é a rota mais lenta do app
    hash_ = u['PasswordHash'].encode() if u else bcrypt.hashpw(b'x', bcrypt.gensalt(10))
    if not bcrypt.checkpw(senha, hash_) or not u: return erro(401, 'E-mail ou senha inválidos.')
    return ok({'accessToken': token_de(u), 'user': limpa(u)})


@rota('GET', '/auth/me', 'any')
async def eu_mesmo(req, db, eu, corpo):
    return ok(limpa(await db.Users.find_one({'_id': ObjectId(eu['sub'])})))


@rota('PUT', '/auth/password', 'any')
async def troca_senha(req, db, eu, corpo):
    u = await db.Users.find_one({'_id': ObjectId(eu['sub'])})
    if not u or not bcrypt.checkpw(str(corpo.get('currentPassword', '')).encode(), u['PasswordHash'].encode()):
        return erro(400, 'Senha atual incorreta.')
    novo = bcrypt.hashpw(str(corpo.get('newPassword', '')).encode(), bcrypt.gensalt(10)).decode()
    await db.Users.update_one({'_id': u['_id']}, {'$set': {'PasswordHash': novo}})
    return ok({'changed': True})


@rota('GET', '/customers', 'operator')
async def clientes(req, db, eu, corpo):
    return ok([limpa(c) async for c in db.Customers.find().sort('Name', ASCENDING).limit(200)])


@rota('POST', '/customers', 'operator')
async def novo_cliente(req, db, eu, corpo):
    email = str(corpo.get('email', '')).lower()
    if await db.Customers.find_one({'Email': email}): return erro(409, 'Cliente já existe.')
    tmp = uuid.uuid4().hex[:12]
    u = {'Name': corpo.get('name', ''), 'Email': email, 'Role': 'customer', 'CreatedAt': dt.datetime.now(UTC),
         'PasswordHash': bcrypt.hashpw(tmp.encode(), bcrypt.gensalt(10)).decode()}
    uid = (await db.Users.insert_one(u)).inserted_id
    c = {'Name': u['Name'], 'Email': email, 'UserId': uid, 'Tags': corpo.get('tags', []), 'Score': corpo.get('score', 50),
         'Status': corpo.get('status', 1), 'Segment': corpo.get('segment', ''), 'Notes': corpo.get('notes', ''), 'CreatedAt': u['CreatedAt']}
    c['_id'] = (await db.Customers.insert_one(c)).inserted_id
    r = limpa(c); r['tempPassword'] = tmp
    return ok(r, 201)


@rota('GET', r'/customers/(?P<id>[^/]+)', 'operator')
async def cliente(req, db, eu, corpo, id):
    c = await db.Customers.find_one({'_id': oid(id)})
    return ok(limpa(c)) if c else erro(404, 'Cliente não encontrado.')


@rota('GET', r'/profile/360/(?P<id>[^/]+)', 'operator')
async def perfil360(req, db, eu, corpo, id):
    c = await db.Customers.find_one({'_id': oid(id)})
    if not c: return erro(404, 'Cliente não encontrado.')
    uid = c['UserId']
    msgs = await db.Messages.count_documents({'$or': [{'SenderId': uid}, {'ReceiverId': uid}]})
    tarefas = [limpa(t) async for t in db.Tasks.find({'CustomerId': c['_id']}).limit(20)]
    return ok({'customer': limpa(c), 'messages': msgs, 'tasks': tarefas})


@rota('GET', '/segments', 'operator')
async def segmentos(req, db, eu, corpo):
    return ok([limpa(s) async for s in db.Segments.find()])


@rota('POST', '/segments', 'operator')
async def novo_segmento(req, db, eu, corpo):
    s = {'Name': corpo.get('name', ''), 'Description': corpo.get('description', ''), 'CreatedAt': dt.datetime.now(UTC)}
    s['_id'] = (await db.Segments.insert_one(s)).inserted_id
    return ok(limpa(s), 201)


@rota('GET', '/campaigns', 'operator')
async def campanhas(req, db, eu, corpo):
    return ok([limpa(c) async for c in db.Campaigns.find().sort('CreatedAt', DESCENDING).limit(100)])


@rota('POST', '/campaigns', 'operator')
async def nova_campanha(req, db, eu, corpo):
    c = {'Name': corpo.get('name', ''), 'Segment': corpo.get('segment', ''), 'Title': corpo.get('title', ''), 'Body': corpo.get('body', ''),
         'Url': corpo.get('url', ''), 'Actions': corpo.get('actions', []), 'Sent': False, 'CreatedAt': dt.datetime.now(UTC)}
    c['_id'] = (await db.Campaigns.insert_one(c)).inserted_id
    return ok(limpa(c), 201)


@rota('POST', r'/campaigns/(?P<id>[^/]+)/send', 'operator')
async def envia_campanha(req, db, eu, corpo, id):
    c = await db.Campaigns.find_one({'_id': oid(id)})
    if not c: return erro(404, 'Campanha não encontrada.')
    alvos = [x async for x in db.Customers.find({'Segment': c['Segment']}, {'UserId': 1})]
    if alvos:
        await db.Notifications.insert_many([{'UserId': a['UserId'], 'CampaignId': c['_id'], 'Read': False, 'CreatedAt': dt.datetime.now(UTC)} for a in alvos])
    await db.Campaigns.update_one({'_id': c['_id']}, {'$set': {'Sent': True, 'SentAt': dt.datetime.now(UTC)}})
    return ok({'sent': len(alvos)})


@rota('GET', '/campaigns/me', 'any')
async def minhas_campanhas(req, db, eu, corpo):
    c = await db.Customers.find_one({'UserId': ObjectId(eu['sub'])})
    seg = c['Segment'] if c else None
    return ok([limpa(x) async for x in db.Campaigns.find({'Segment': seg, 'Sent': True}).limit(50)])


@rota('GET', '/tasks', 'operator')
async def tarefas(req, db, eu, corpo):
    return ok([limpa(t) async for t in db.Tasks.find().sort('CreatedAt', DESCENDING).limit(100)])


@rota('POST', '/tasks', 'operator')
async def nova_tarefa(req, db, eu, corpo):
    t = {'CustomerId': oid(corpo.get('customerId', '')), 'Description': corpo.get('description', ''), 'Done': False,
         'CreatedBy': ObjectId(eu['sub']), 'CreatedAt': dt.datetime.now(UTC)}
    t['_id'] = (await db.Tasks.insert_one(t)).inserted_id
    return ok(limpa(t), 201)


@rota('GET', r'/tasks/customer/(?P<id>[^/]+)', 'operator')
async def tarefas_cliente(req, db, eu, corpo, id):
    return ok([limpa(t) async for t in db.Tasks.find({'CustomerId': oid(id)})])


@rota('GET', '/attendance/queue', 'operator')
async def fila(req, db, eu, corpo):
    desde = dt.datetime.now(UTC) - dt.timedelta(hours=24)
    pipe = [{'$match': {'CreatedAt': {'$gte': desde}, 'FromCustomer': True}},
            {'$group': {'_id': '$SenderId', 'ultima': {'$max': '$CreatedAt'}, 'n': {'$sum': 1}}}, {'$sort': {'ultima': -1}}, {'$limit': 30}]
    return ok([{'customerUserId': str(x['_id']), 'last': x['ultima'], 'count': x['n']} async for x in await db.Messages.aggregate(pipe)])


@rota('GET', '/attendance/summary', 'operator')
async def resumo(req, db, eu, corpo):
    desde = dt.datetime.now(UTC) - dt.timedelta(hours=24)
    return ok({'messages24h': await db.Messages.count_documents({'CreatedAt': {'$gte': desde}}),
               'openTasks': await db.Tasks.count_documents({'Done': False}),
               'customers': await db.Customers.estimated_document_count()})


@rota('GET', '/chat/conversations', 'any')
async def conversas(req, db, eu, corpo):
    me = ObjectId(eu['sub'])
    pipe = [{'$match': {'$or': [{'SenderId': me}, {'ReceiverId': me}]}}, {'$sort': {'CreatedAt': -1}},
            {'$group': {'_id': {'$cond': [{'$eq': ['$SenderId', me]}, '$ReceiverId', '$SenderId']}, 'ultima': {'$first': '$Content'}, 'quando': {'$first': '$CreatedAt'}}},
            {'$limit': 30}]
    return ok([{'userId': str(x['_id']), 'last': x['ultima'], 'at': x['quando']} async for x in await db.Messages.aggregate(pipe)])


@rota('GET', r'/chat/conversation/(?P<id>[^/]+)', 'any')
async def conversa(req, db, eu, corpo, id):
    me, outro = ObjectId(eu['sub']), oid(id)
    c = await db.Customers.find_one({'_id': outro})   # aceita o id do cliente ou o do usuário
    if c: outro = c['UserId']
    q = {'$or': [{'SenderId': me, 'ReceiverId': outro}, {'SenderId': outro, 'ReceiverId': me}]}
    return ok([limpa(m) async for m in db.Messages.find(q).sort('CreatedAt', DESCENDING).limit(50)])


@rota('POST', '/chat/send', 'any')
async def envia(req, db, eu, corpo):
    para = oid(corpo.get('receiverId', ''))
    c = await db.Customers.find_one({'_id': para})
    if c: para = c['UserId']
    m = {'SenderId': ObjectId(eu['sub']), 'ReceiverId': para, 'Content': str(corpo.get('content', ''))[:2000],
         'FromCustomer': eu.get('role') == 'customer', 'CreatedAt': dt.datetime.now(UTC)}
    m['_id'] = (await db.Messages.insert_one(m)).inserted_id
    return ok(limpa(m), 201)


@rota('GET', '/notifications/unread-count', 'any')
async def nao_lidas(req, db, eu, corpo):
    return ok({'count': await db.Notifications.count_documents({'UserId': ObjectId(eu['sub']), 'Read': False})})


@rota('GET', '/rewards/rules', 'any')
async def regras_pontos(req, db, eu, corpo):
    return ok([limpa(r) async for r in db.RewardRules.find()])


@rota('GET', '/rewards/me', 'any')
async def meus_pontos(req, db, eu, corpo):
    n = await db.Notifications.count_documents({'UserId': ObjectId(eu['sub'])})
    return ok({'points': n * 10})


@rota('GET', '/benefits/me', 'any')
async def beneficios(req, db, eu, corpo):
    return ok([limpa(b) async for b in db.Benefits.find().limit(20)])


@rota('GET', '/events', 'any')
async def eventos(req, db, eu, corpo):
    return ok([limpa(e) async for e in db.Events.find().sort('Date', ASCENDING).limit(20)])


@rota('GET', '/groups', 'any')
async def grupos(req, db, eu, corpo):
    return ok([{'name': s['Name']} async for s in db.Segments.find({}, {'Name': 1})])


@rota('GET', '/auditlogs', 'operator')
async def auditoria(req, db, eu, corpo):
    return ok([limpa(a) async for a in db.AuditLogs.find().sort('Timestamp', DESCENDING).limit(50)])


# ---------- infraestrutura ----------
async def saude(req):
    try:
        await asyncio.wait_for(req.app['db'].command('ping'), 5)
        return web.json_response({'status': 'Healthy', 'mongo': 'ok', 'versao': VERSAO})
    except Exception as e:
        log('WRN', f'Health check falhou: {type(e).__name__}')
        return web.json_response({'status': 'Unhealthy', 'mongo': 'erro'}, status=503)


async def raiz(req):
    return web.json_response({'app': 'Balcão', 'versao': VERSAO, 'docs': '/scalar/'})


async def docs(req):
    linhas = ''.join(f'<tr><td>{m}</td><td><code>{p.pattern[1:-3].replace("(?P<id>[^/]+)", "{id}")}</code></td><td>{pp or "público"}</td></tr>'
                     for m, p, pp, _ in ROTAS)
    return web.Response(content_type='text/html', text=f'''<!doctype html><meta charset="utf-8"><title>Balcão API</title>
<style>body{{font:15px system-ui;margin:2rem;max-width:860px}}td{{padding:.3rem .8rem;border-bottom:1px solid #ddd}}code{{font-size:14px}}</style>
<h1>Balcão API <small>{VERSAO}</small></h1><p>Login: <code>POST /api/Auth/login</code> com <code>{{"email","password"}}</code>; mande o
<code>accessToken</code> em <code>Authorization: Bearer …</code>. Caminhos não diferenciam maiúsculas.</p>
<table><tr><th>Método</th><th>Caminho</th><th>Quem</th></tr>{linhas}</table>''')


async def api(req):
    t0 = time.perf_counter()
    db, cid, eu, status = req.app['db'], uuid.uuid4().hex[:16], None, 500
    caminho = req.path
    try:
        cab = req.headers.get('Authorization', '')
        eu = le_token(cab[7:]) if cab.startswith('Bearer ') else None
        for metodo, padrao, papel, fn in ROTAS:
            m = padrao.match(caminho)
            if not m or metodo != req.method: continue
            if papel and not eu: status = 401; return erro(401, 'Faça login.')
            if papel == 'operator' and eu.get('role') != 'operator': status = 403; return erro(403, 'Só operadoras.')
            corpo = await req.json() if req.can_read_body else {}
            r = await fn(req, db, eu, corpo if isinstance(corpo, dict) else {}, **m.groupdict())
            status = r.status
            return r
        status = 404
        return erro(404, 'Rota não encontrada.')
    except web.HTTPException as e:
        status = e.status; raise
    except (PyMongoError, asyncio.TimeoutError) as e:
        status = 500
        log('ERR', f'Erro no banco | CorrelationId: {cid} | Path: {caminho} | {type(e).__name__}: {str(e)[:160]}')
        return erro(500, 'Erro interno no servidor.')
    except Exception as e:
        status = 500
        log('ERR', f'Erro não tratado | CorrelationId: {cid} | Path: {caminho} | {type(e).__name__}: {str(e)[:160]}')
        return erro(500, 'Erro interno no servidor.')
    finally:
        ms = round((time.perf_counter() - t0) * 1000)
        uid = eu['sub'] if eu else 'anonimo'
        ip = req.headers.get('X-Forwarded-For', req.remote or '').split(',')[0].strip()
        log('INF', f'Audit | CorrelationId: {cid} | UserId: {uid} | Method: {req.method} | Path: {caminho} | Status: {status} | Duration: {ms}ms | Ip: {ip}')
        try:
            await asyncio.wait_for(db.AuditLogs.insert_one({'CorrelationId': cid, 'UserId': ObjectId(uid) if eu else None, 'Method': req.method,
                                                            'Path': caminho, 'StatusCode': status, 'DurationMs': ms, 'IpAddress': ip,
                                                            'Timestamp': dt.datetime.now(UTC)}), 6)
        except Exception:
            pass


async def inicia(app):
    app['cli'] = AsyncMongoClient(MONGO_URL, tz_aware=True)
    app['db'] = app['cli'][MONGO_DB]
    asyncio.create_task(indices(app['db']))


async def indices(db):
    """Índices que o app cria ao subir. Falta de propósito {UserId:1, Timestamp:-1} em AuditLogs (é um exercício)."""
    for tentativa in range(30):
        try:
            await db.Users.create_index([('Email', ASCENDING)], unique=True, name='Email_1')
            await db.Customers.create_index([('Email', ASCENDING)], name='Email_1')
            await db.Messages.create_index([('SenderId', ASCENDING), ('ReceiverId', ASCENDING), ('CreatedAt', DESCENDING)], name='conversa')
            await db.AuditLogs.create_index([('Timestamp', DESCENDING)], name='Timestamp_-1')
            # apaga sozinho o que passa de 7 dias (índice próprio; não pôr TTL no Timestamp_-1)
            await db.AuditLogs.create_index([('Timestamp', ASCENDING)], name='ttl_7dias', expireAfterSeconds=7 * 86400)
            log('INF', 'Índices conferidos')
            return
        except Exception as e:
            log('WRN', f'Índices: banco indisponível ({type(e).__name__}), tentando de novo em 5 s')
            await asyncio.sleep(5)


async def fecha(app):
    await app['cli'].close()


app = web.Application(client_max_size=4 * 1024 * 1024)
app.on_startup.append(inicia)
app.on_cleanup.append(fecha)
app.router.add_get('/health', saude)
app.router.add_get('/', raiz)
app.router.add_get('/scalar/', docs)
app.router.add_route('*', '/api/{tudo:.*}', api)

if __name__ == '__main__':
    p = porta()
    log('INF', f'Balcão {VERSAO} ouvindo em http://0.0.0.0:{p}')
    web.run_app(app, host='0.0.0.0', port=p, access_log=None, print=None)
