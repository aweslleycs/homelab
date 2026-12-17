"""Atlas API: o lado servidor do assistente do homelab.

Roda num contêiner ao lado do Hub (rede homelab-cockpit_default), atrás do nginx com a senha do Hub.
- /noticias      radar de notícias (feeds reais, PT primeiro), cache de 6 h
- /falhas        incidentes de treino: liga, consulta e desfaz (só a lista FALHAS; todas têm prazo e se desfazem sozinhas)
                 ERP pela API de caos; Docker só pelo docker-proxy (ligar/parar); Kubernetes pela conta "atlas" (só balcao/mongo-exporter)
- /cluster/<id>  o que está acontecendo agora no cluster/contêiner do incidente (só leitura), para o Atlas guiar o aluno
- /perfil        XP, conquistas e histórico (o mesmo no PC e no celular)
- /ia/<tipo>     Claude: leitura, sugestão, quiz, debrief e pergunta (esforço baixo/médio, limite diário)
Só biblioteca padrão + o SDK oficial da Anthropic.
"""
import hashlib, json, os, re, ssl, threading, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DADOS = os.environ.get('ATLAS_DADOS', '/data')
os.makedirs(DADOS, exist_ok=True)
TRAVA = threading.Lock()


def le_json(nome, padrao):
    try:
        with open(os.path.join(DADOS, nome), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return padrao


def grava_json(nome, obj):
    p = os.path.join(DADOS, nome)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)


# ---------------------------------------------------------------- falhas de treino
# ---- Docker (só pelo docker-proxy: listar, ligar, parar) e Kubernetes (conta "atlas", só balcao/mongo-exporter)
DOCKER = os.environ.get('DOCKER_API', 'http://docker-proxy:2375')
K8S = os.environ.get('K8S_API', 'https://kubernetes.docker.internal:6443')
DEP = '/apis/apps/v1/namespaces/balcao/deployments/mongo-exporter'
QUEBRA_IMG = '-treino-nao-existe'
QUEBRA_ARG = '--treino.flag-que-nao-existe'


def docker(metodo, cam):
    req = urllib.request.Request(DOCKER + cam, method=metodo, data=b'' if metodo == 'POST' else None)
    with urllib.request.urlopen(req, timeout=20) as r:
        b = r.read()
        return json.loads(b) if b else {}


def k8s(metodo, cam, corpo=None, json_patch=False):
    tok = open('/k8s/token', encoding='utf-8').read().strip()
    h = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/json'}
    if corpo is not None:
        h['Content-Type'] = 'application/json-patch+json' if json_patch else 'application/strategic-merge-patch+json'
    req = urllib.request.Request(K8S + cam, method=metodo, headers=h, data=json.dumps(corpo).encode() if corpo is not None else None)
    with urllib.request.urlopen(req, context=ssl.create_default_context(cafile='/k8s/ca.crt'), timeout=15) as r:
        return json.loads(r.read() or b'{}')


def _cont():
    return k8s('GET', DEP)['spec']['template']['spec']['containers'][0]


def _patch_cont(**campos):
    k8s('PATCH', DEP, {'spec': {'template': {'spec': {'containers': [dict(name=_cont()['name'], **campos)]}}}})


def _docker_parado(nome):
    def liga(secs, s):
        docker('POST', f'/containers/{nome}/stop')
        return {}
    return {
        'liga': liga,
        'desfaz': lambda s: docker('POST', f'/containers/{nome}/start'),
        'ativa': lambda s: not docker('GET', f'/containers/{nome}/json')['State']['Running'],
    }


def _zero_liga(secs, s):
    rep = k8s('GET', DEP)['spec'].get('replicas', 1) or 1
    k8s('PATCH', DEP, {'spec': {'replicas': 0}})
    return {'replicas': rep}


def _img_liga(secs, s):
    img = _cont()['image']
    _patch_cont(image=img + QUEBRA_IMG)
    return {'image': img}


def _arg_liga(secs, s):
    args = _cont().get('args', [])
    _patch_cont(args=args + [QUEBRA_ARG])
    return {'args': args}


TF_DEP = '/apis/apps/v1/namespaces/tf-lab/deployments/tf-web'


def _tf_rep():
    """Réplicas do tf-web (criado pelo aluno com Terraform). None se o deployment não existe."""
    try:
        return k8s('GET', TF_DEP)['spec'].get('replicas') or 0
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def _tf_liga(secs, s):
    rep = _tf_rep()
    if rep is None:
        raise RuntimeError('o deployment tf-web não existe: faça antes o exercício do Terraform no Kubernetes')
    k8s('PATCH', TF_DEP, {'spec': {'replicas': 0}})   # "alguém" mexeu na mão: drift
    return {'replicas': rep or 1}


def _desfaz_se(cond, acao):
    """Só desfaz se ainda estiver quebrado: não pisa no que o aluno já consertou."""
    def f(s):
        if cond(s):
            acao(s)
    return f


# ---- Balcão no laboratório (namespace balcao): borda → balcao-api (2 réplicas) → mongo-proxy (Toxiproxy) → mongodb
NS = '/apis/apps/v1/namespaces/balcao/deployments/'
TOXICOS = '/api/v1/namespaces/balcao/services/mongo-proxy:api/proxy/proxies/mongo/toxics'
CAUSA = 'kubernetes.io/change-cause'


def _dep(nome):
    return k8s('GET', NS + nome)


def _envs(nome):
    return {e['name']: e.get('value') for e in _dep(nome)['spec']['template']['spec']['containers'][0].get('env', [])}


def _patch_dep(nome, cont, causa=None, **campos):
    corpo = {'spec': {'template': {'spec': {'containers': [dict(name=cont, **campos)]}}}}
    if causa:
        corpo['metadata'] = {'annotations': {CAUSA: causa}}
    k8s('PATCH', NS + nome, corpo)


def _rep(nome):
    return _dep(nome)['spec'].get('replicas') or 0


def _escala(nome, n):
    k8s('PATCH', NS + nome, {'spec': {'replicas': n}})


def _zero(nome):
    def liga(secs, s):
        rep = _rep(nome) or 1
        _escala(nome, 0)
        return {'replicas': rep}
    return {'liga': liga, 'desfaz': _desfaz_se(lambda s: _rep(nome) == 0, lambda s: _escala(nome, s.get('replicas', 1))),
            # só some quando existe réplica PRONTA: pedir 2 e os pods não subirem não resolve o incidente
            'ativa': lambda s: _rep(nome) == 0 or (_dep(nome).get('status', {}).get('availableReplicas') or 0) == 0}


def _toxicos():
    return k8s('GET', TOXICOS)


def _lento_liga(secs, s):
    tok = open('/k8s/token', encoding='utf-8').read().strip()
    corpo = json.dumps({'name': 'latencia', 'type': 'latency', 'stream': 'downstream', 'toxicity': 1.0, 'attributes': {'latency': 700, 'jitter': 300}}).encode()
    req = urllib.request.Request(K8S + TOXICOS, method='POST', data=corpo, headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, context=ssl.create_default_context(cafile='/k8s/ca.crt'), timeout=15) as r:
        r.read()
    return {}


def _lento_ativo(s):
    return any(t.get('name') == 'latencia' for t in _toxicos())


def _lento_desfaz(s):
    if _lento_ativo(s):
        k8s('DELETE', TOXICOS + '/latencia')


def _api_img_liga(secs, s):
    c = _dep('balcao-api')['spec']['template']['spec']['containers'][0]
    _patch_dep('balcao-api', 'api', 'Balcão lab-2 (nova versão)', image='balcao-api:lab-2')
    return {'image': c['image']}


def _api_crash_liga(secs, s):
    _patch_dep('balcao-api', 'api', 'Balcão lab-1: porta configurável por variável', env=[{'name': 'APP_URLS', 'value': 'http://+:50O2'}])
    return {}


def _api_crash_ativo(s):
    return _envs('balcao-api').get('APP_URLS') == 'http://+:50O2'


def _api_crash_desfaz(s):
    if _api_crash_ativo(s):   # tira a variável (sem ela a API volta para a porta da imagem, 5002)
        d = _dep('balcao-api'); envs = d['spec']['template']['spec']['containers'][0].get('env', [])
        k8s('PATCH', NS + 'balcao-api', [{'op': 'replace', 'path': '/spec/template/spec/containers/0/env', 'value': [e for e in envs if e['name'] != 'APP_URLS']},
                                     {'op': 'replace', 'path': '/metadata/annotations/kubernetes.io~1change-cause', 'value': 'Balcão lab-1 (desfeito pelo Atlas)'}], json_patch=True)


FALHAS = {
    'balcao:erros': {
        'liga': lambda secs, s: (_patch_dep('balcao-borda', 'borda', 'borda 1.5.0: cache v2', env=[{'name': 'CACHE_V2', 'value': 'on'}, {'name': 'VERSAO', 'value': '1.5.0'}]), {})[1],
        'desfaz': _desfaz_se(lambda s: _envs('balcao-borda').get('CACHE_V2') == 'on',
                             lambda s: _patch_dep('balcao-borda', 'borda', 'borda 1.4.0 (desfeito pelo Atlas)', env=[{'name': 'CACHE_V2', 'value': 'off'}, {'name': 'VERSAO', 'value': '1.4.0'}])),
        'ativa': lambda s: _envs('balcao-borda').get('CACHE_V2') == 'on',
    },
    'balcao:fora': _zero('balcao-api'),
    'balcao:banco': _zero('mongo-proxy'),
    'balcao:lento': {'liga': _lento_liga, 'desfaz': _lento_desfaz, 'ativa': _lento_ativo},
    'balcao:imagem': {
        'liga': _api_img_liga,
        'desfaz': _desfaz_se(lambda s: _dep('balcao-api')['spec']['template']['spec']['containers'][0]['image'] == 'balcao-api:lab-2',
                             lambda s: _patch_dep('balcao-api', 'api', 'Balcão lab-1 (desfeito pelo Atlas)', image=s.get('image') or 'balcao-api:lab-1')),
        'ativa': lambda s: _dep('balcao-api')['spec']['template']['spec']['containers'][0]['image'] == 'balcao-api:lab-2',
    },
    'balcao:crash': {'liga': _api_crash_liga, 'desfaz': _api_crash_desfaz, 'ativa': _api_crash_ativo},
    'k8s:zero': {
        'liga': _zero_liga,
        'desfaz': _desfaz_se(lambda s: (k8s('GET', DEP)['spec'].get('replicas') or 0) == 0, lambda s: k8s('PATCH', DEP, {'spec': {'replicas': s.get('replicas', 1)}})),
        'ativa': lambda s: (k8s('GET', DEP)['spec'].get('replicas') or 0) == 0,
    },
    'k8s:imagem': {
        'liga': _img_liga,
        'desfaz': _desfaz_se(lambda s: QUEBRA_IMG in _cont()['image'], lambda s: _patch_cont(image=s.get('image') or _cont()['image'].replace(QUEBRA_IMG, ''))),
        'ativa': lambda s: QUEBRA_IMG in _cont()['image'],
    },
    'k8s:tf-drift': {
        'liga': _tf_liga,
        'desfaz': _desfaz_se(lambda s: _tf_rep() == 0, lambda s: k8s('PATCH', TF_DEP, {'spec': {'replicas': s.get('replicas', 1)}})),
        'ativa': lambda s: _tf_rep() in (0, None),   # apagado também conta como quebrado: o apply recria
    },
    'k8s:crash': {
        'liga': _arg_liga,
        'desfaz': _desfaz_se(lambda s: QUEBRA_ARG in _cont().get('args', []), lambda s: _patch_cont(args=[a for a in _cont().get('args', []) if a != QUEBRA_ARG])),
        'ativa': lambda s: QUEBRA_ARG in _cont().get('args', []),
    },
}
ALVO = {'balcao:erros': 'balcao-borda', 'balcao:fora': 'balcao-api', 'balcao:imagem': 'balcao-api', 'balcao:crash': 'balcao-api', 'balcao:banco': 'mongo-proxy', 'balcao:lento': 'mongo-proxy'}


def _fatos_dep(nome):
    d = _dep(nome)
    c = d['spec']['template']['spec']['containers'][0]
    pods = k8s('GET', '/api/v1/namespaces/balcao/pods?labelSelector=' + urllib.parse.quote('app=' + nome))['items']
    lp = []
    for p in pods:
        cs = (p.get('status', {}).get('containerStatuses') or [{}])[0]
        est = cs.get('state', {})
        motivo = (est.get('waiting') or {}).get('reason') or (est.get('terminated') or {}).get('reason') or ('Running' if 'running' in est else p['status'].get('phase'))
        lp.append({'pod': p['metadata']['name'], 'estado': motivo, 'pronto': bool(cs.get('ready')), 'reinicios': cs.get('restartCount', 0), 'imagem': cs.get('image') or c['image']})
    ev = [e for e in k8s('GET', '/api/v1/namespaces/balcao/events')['items'] if e.get('involvedObject', {}).get('name', '').startswith(nome)]
    ev.sort(key=lambda e: e.get('lastTimestamp') or e.get('eventTime') or '', reverse=True)
    st = d.get('status', {})
    return {
        'deployment': {'nome': 'balcao/' + nome, 'replicas': d['spec'].get('replicas', 0), 'prontas': st.get('readyReplicas', 0), 'atualizadas': st.get('updatedReplicas', 0),
                       'revisao': d['metadata'].get('annotations', {}).get('deployment.kubernetes.io/revision'), 'mudanca': d['metadata'].get('annotations', {}).get(CAUSA),
                       'imagem': c['image'], 'env': {e['name']: e.get('value') for e in c.get('env', []) if 'value' in e}},
        'pods': lp,
        'eventos': [{'motivo': e.get('reason'), 'msg': (e.get('message') or '')[:180], 'quando': e.get('lastTimestamp') or e.get('eventTime')} for e in ev[:4]],
    }


def fatos(fid):
    """Só leitura: o estado real do que o incidente mexeu, para o Atlas mostrar 'o que você deve ver agora'."""
    if fid in ALVO:
        f = _fatos_dep(ALVO[fid])
        if fid == 'balcao:lento':
            try:
                f['toxicos'] = [{'nome': t.get('name'), 'tipo': t.get('type'), 'atributos': t.get('attributes')} for t in _toxicos()]
            except Exception:
                f['toxicos'] = None
        return f
    if fid == 'k8s:tf-drift':
        try:
            d = k8s('GET', TF_DEP)
        except urllib.error.HTTPError:
            return {'deployment': None}
        pods = k8s('GET', '/api/v1/namespaces/tf-lab/pods?labelSelector=' + urllib.parse.quote('app=tf-web'))['items']
        ev = [e for e in k8s('GET', '/api/v1/namespaces/tf-lab/events')['items'] if e.get('involvedObject', {}).get('name', '').startswith('tf-web')]
        ev.sort(key=lambda e: e.get('lastTimestamp') or e.get('eventTime') or '', reverse=True)
        return {
            'deployment': {'nome': 'tf-lab/tf-web', 'replicas': d['spec'].get('replicas', 0), 'prontas': d.get('status', {}).get('readyReplicas', 0),
                           'revisao': d['metadata'].get('annotations', {}).get('deployment.kubernetes.io/revision'), 'imagem': d['spec']['template']['spec']['containers'][0]['image'],
                           'gerenciado_por': 'Terraform (lab\\terraform\\k8s)'},
            'pods': [{'pod': p['metadata']['name'], 'estado': p['status'].get('phase'), 'pronto': all(c.get('ready') for c in p['status'].get('containerStatuses') or [{}])} for p in pods],
            'eventos': [{'motivo': e.get('reason'), 'msg': (e.get('message') or '')[:180], 'quando': e.get('lastTimestamp') or e.get('eventTime')} for e in ev[:4]],
        }
    if fid.startswith('k8s:'):
        d = k8s('GET', DEP)
        c = d['spec']['template']['spec']['containers'][0]
        pods = k8s('GET', '/api/v1/namespaces/balcao/pods?labelSelector=' + urllib.parse.quote('app=mongo-exporter'))['items']
        lp = []
        for p in pods:
            cs = (p.get('status', {}).get('containerStatuses') or [{}])[0]
            est = cs.get('state', {})
            motivo = (est.get('waiting') or {}).get('reason') or (est.get('terminated') or {}).get('reason') or ('Running' if 'running' in est else p['status'].get('phase'))
            lp.append({'pod': p['metadata']['name'], 'estado': motivo, 'pronto': bool(cs.get('ready')), 'reinicios': cs.get('restartCount', 0), 'imagem': cs.get('image') or c['image']})
        ev = k8s('GET', '/api/v1/namespaces/balcao/events')['items']
        ev = [e for e in ev if e.get('involvedObject', {}).get('name', '').startswith('mongo-exporter')]
        ev.sort(key=lambda e: e.get('lastTimestamp') or e.get('eventTime') or '', reverse=True)
        return {
            'deployment': {'replicas': d['spec'].get('replicas', 0), 'prontas': d.get('status', {}).get('readyReplicas', 0),
                           'revisao': d['metadata'].get('annotations', {}).get('deployment.kubernetes.io/revision'), 'imagem': c['image'], 'args': c.get('args', [])},
            'pods': lp,
            'eventos': [{'motivo': e.get('reason'), 'msg': (e.get('message') or '')[:180], 'quando': e.get('lastTimestamp') or e.get('eventTime')} for e in ev[:4]],
        }
    return {}
ligadas = le_json('falhas.json', {})   # id -> {ini, fim, salvo}


def salva_falhas():
    grava_json('falhas.json', ligadas)


def liga_falha(fid, secs):
    secs = max(30, min(int(secs), 1800))
    with TRAVA:
        if fid in ligadas:
            return ligadas[fid]
        salvo = FALHAS[fid]['liga'](secs, {}) or {}
        ligadas[fid] = {'ini': time.time(), 'fim': time.time() + secs, 'salvo': salvo}
        salva_falhas()
        return ligadas[fid]


def desfaz_falha(fid):
    with TRAVA:
        reg = ligadas.pop(fid, None)
        salva_falhas()
    try:
        FALHAS[fid]['desfaz']((reg or {}).get('salvo', {}))
    except Exception as e:
        print('desfaz', fid, e, flush=True)


def estado_falhas():
    out = {}
    for fid, reg in list(ligadas.items()):
        try:
            at = FALHAS[fid]['ativa'](reg['salvo'])
        except Exception:
            at = True
        out[fid] = {'ativa': at, 'ini': reg['ini'], 'fim': reg['fim']}
    return out


def vigia():
    """Desfaz o que passou do prazo e esquece o que o aluno já consertou sozinho."""
    while True:
        time.sleep(10)
        for fid, reg in list(ligadas.items()):
            try:
                if time.time() >= reg['fim']:
                    desfaz_falha(fid)
                elif not FALHAS[fid]['ativa'](reg['salvo']) and time.time() - reg['ini'] > 15:
                    with TRAVA:
                        ligadas.pop(fid, None)
                        salva_falhas()
            except Exception as e:
                print('vigia', fid, e, flush=True)


# ---------------------------------------------------------------- notícias
FEEDS = [
    ('AWS Brasil', 'https://aws.amazon.com/pt/blogs/aws-brasil/feed/', 'pt', True),
    ('4Linux', 'https://blog.4linux.com.br/feed/', 'pt', False),
    ('LINUXtips', 'https://linuxtips.io/feed/', 'pt', False),
    ('iMasters', 'https://imasters.com.br/feed', 'pt', False),
    ('e-tinet', 'https://e-tinet.com/feed/', 'pt', False),
    ('Linux Descomplicado', 'https://www.linuxdescomplicado.com.br/feed', 'pt', False),
    ('Kubernetes', 'https://kubernetes.io/feed.xml', 'en', True),
    ('CNCF', 'https://www.cncf.io/feed/', 'en', True),
    ('Grafana Labs', 'https://grafana.com/blog/index.xml', 'en', True),
    ('OpenTelemetry', 'https://opentelemetry.io/blog/index.xml', 'en', True),
    ('Prometheus', 'https://prometheus.io/blog/feed.xml', 'en', True),
    ('Zabbix', 'https://blog.zabbix.com/feed/', 'en', True),
    ('The New Stack', 'https://thenewstack.io/feed/', 'en', False),
]
CHAVE = re.compile(r'kubernetes|k8s|docker|cont[eê]iner|container|devops|sre|observab|monitor|prometheus|grafana|zabbix|opentelemetry|'
                   r'nuvem|cloud|aws|azure|gcp|google cloud|terraform|ansible|linux|incidente|incident|outage|pipeline|ci/cd|gitops|'
                   r'platform eng|seguran[çc]a|security|alert|log', re.I)
ETIQ = [('Kubernetes', r'kubernetes|k8s|kubectl|helm'), ('Nuvem', r'aws|azure|gcp|google cloud|nuvem|cloud|amazon'),
        ('Observabilidade', r'observab|opentelemetry|otel|tracing|logs?\b'), ('Monitoramento', r'monitor|prometheus|grafana|zabbix|alert'),
        ('SRE', r'sre|incident|outage|on-call|postmortem|confiabil|reliab'), ('CI/CD', r'ci/cd|pipeline|gitops|argo|actions'),
        ('Linux', r'linux|kernel|bash|shell'), ('Docker', r'docker|cont[eê]iner|container')]
LATINO = re.compile(r'[぀-ヿ一-鿿가-힯]')
noticias = le_json('noticias.json', {'gerado': 0, 'itens': []})


def _data(txt):
    if not txt:
        return None
    try:
        return parsedate_to_datetime(txt)
    except Exception:
        try:
            return datetime.fromisoformat(txt.strip().replace('Z', '+00:00'))
        except Exception:
            return None


def busca_feed(nome, url, lingua, todas):
    req = urllib.request.Request(url, headers={'User-Agent': 'homelab-radar/1.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        raiz = ET.fromstring(r.read())
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    itens = []
    for it in raiz.iter('item'):
        itens.append((it.findtext('title'), it.findtext('link'), it.findtext('pubDate') or it.findtext('{http://purl.org/dc/elements/1.1/}date')))
    for e in raiz.findall('a:entry', ns):
        lk = next((l.get('href') for l in e.findall('a:link', ns) if l.get('rel') in (None, 'alternate')), None)
        itens.append((e.findtext('a:title', namespaces=ns), lk, e.findtext('a:published', namespaces=ns) or e.findtext('a:updated', namespaces=ns)))
    saida, limite = [], datetime.now(timezone.utc) - timedelta(days=60)
    for t, l, d in itens:
        t = re.sub(r'\s+', ' ', t or '').strip()
        dt = _data(d)
        if not t or not l or LATINO.search(t) or (not todas and not CHAVE.search(t)):
            continue
        if dt is None or dt.tzinfo is None or dt < limite:
            continue
        tag = next((n for n, rx in ETIQ if re.search(rx, t, re.I)), 'DevOps')
        saida.append({'titulo': t, 'link': l.strip(), 'fonte': nome, 'tag': tag, 'lingua': lingua, 'data': dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')})
        if len(saida) >= 3:
            break
    return saida


def atualiza_noticias():
    todos = []
    for f in FEEDS:
        try:
            todos += busca_feed(*f)
        except Exception as e:
            print('feed', f[0], e, flush=True)
    if not todos:
        return
    pt = sorted([x for x in todos if x['lingua'] == 'pt'], key=lambda x: x['data'], reverse=True)[:8]
    en = sorted([x for x in todos if x['lingua'] == 'en'], key=lambda x: x['data'], reverse=True)[:8]
    traduz(en)
    global noticias
    noticias = {'gerado': time.time(), 'itens': pt + en}
    grava_json('noticias.json', noticias)


def laco_noticias():
    while True:
        if time.time() - noticias.get('gerado', 0) > 6 * 3600:
            atualiza_noticias()
        time.sleep(600)


# ---------------------------------------------------------------- Claude
CHAVE_API = os.environ.get('ANTHROPIC_API_KEY', '').strip()
MODELO = os.environ.get('ATLAS_MODELO', 'claude-opus-5-5')
LIMITE_DIA = int(os.environ.get('ATLAS_LIMITE_DIA', '80'))
cliente = None
if CHAVE_API:
    import anthropic
    cliente = anthropic.Anthropic(api_key=CHAVE_API, max_retries=2, timeout=90)

SISTEMA = (
    'Você é o Atlas, o assistente do homelab de estudo: um notebook Windows (servidor) com Docker Desktop, Kubernetes (docker-desktop), '
    'Prometheus, Grafana, Zabbix, Portainer e um ERP de teste (FastAPI + Postgres). Quem usa estuda DevOps, observabilidade e nuvem. '
    'Fale sempre em português do Brasil, num tom calmo e amigável, como um colega experiente: frases curtas, nada de alarme, nada de jargão sem explicar. '
    'Comandos, consultas PromQL e nomes de serviços de nuvem ficam exatos (nomes de serviço em inglês, como no console). '
    'Use só os números que vierem no pedido; se faltar dado, diga isso com calma.'
)
QUIZ = {
    'type': 'object', 'additionalProperties': False, 'required': ['questoes'],
    'properties': {'questoes': {'type': 'array', 'items': {
        'type': 'object', 'additionalProperties': False, 'required': ['pergunta', 'opcoes', 'certa', 'explicacao'],
        'properties': {'pergunta': {'type': 'string'}, 'opcoes': {'type': 'array', 'items': {'type': 'string'}},
                       'certa': {'type': 'integer'}, 'explicacao': {'type': 'string'}}}}},
}
TITULOS = {
    'type': 'object', 'additionalProperties': False, 'required': ['titulos'],
    'properties': {'titulos': {'type': 'array', 'items': {'type': 'string'}}},
}


def _pedido(tipo, d):
    j = lambda o: json.dumps(o, ensure_ascii=False)
    if tipo == 'leitura':
        return ('low', 1500, None,
                f'Indicadores do homelab agora (JSON): {j(d)}\n\nEm 2 ou 3 frases: diga com calma como o homelab está e sugira uma coisa '
                'para olhar ou treinar hoje a partir desses números. Sem listas, sem títulos.')
    if tipo == 'sugestao':
        return ('low', 1500, None,
                f'Perfil de treino do aluno (JSON): {j(d)}\n\nSugira o foco do treino de hoje em até 3 frases curtas, ligando ao objetivo dele '
                '(trilha ou certificação) e ao que ele errou mais. Termine com uma frase de incentivo leve.')
    if tipo == 'quiz':
        n = max(3, min(int(d.get('n', 5)), 8))
        return ('medium', 8000, QUIZ,
                f'Crie {n} questões de múltipla escolha no estilo da prova {d.get("prova")} ({d.get("cert")}), domínio "{d.get("dominio")}", '
                f'nível {d.get("nivel", "intermediário")}. Cada questão: um cenário curto e realista, 4 opções, só uma certa (índice 0 a 3 em "certa"), '
                'e uma explicação de 2 frases que diga por que a certa é certa e por que a armadilha mais tentadora está errada. '
                f'Evite repetir estes temas já vistos: {j(d.get("vistos", [])[:20])}. Tudo em português do Brasil; nomes de serviços como no console.')
    if tipo == 'debrief':
        return ('low', 2000, None,
                f'O aluno acabou um incidente de treino no homelab (JSON): {j(d)}\n\nDê um retorno em 3 a 5 frases: o que ele fez bem, '
                'o ponto principal para melhorar e um hábito para levar para incidentes reais. Tom tranquilo, sem nota.')
    if tipo == 'pergunta':
        return ('medium', 3000, None,
                f'Contexto do homelab (JSON): {j(d.get("contexto", {}))}\n\nPergunta do aluno: {str(d.get("pergunta", ""))[:800]}\n\n'
                'Responda de forma direta e tranquila, no máximo 6 frases. Se ajudar, inclua um comando ou consulta exata.')
    raise KeyError(tipo)


cache_ia = {}


def uso_hoje():
    u = le_json('uso.json', {})
    return u.get(datetime.now().strftime('%Y-%m-%d'), 0)


def conta_uso():
    u = le_json('uso.json', {})
    k = datetime.now().strftime('%Y-%m-%d')
    u = {k: u.get(k, 0) + 1}
    grava_json('uso.json', u)


def claude(tipo, d, validade=600):
    if not cliente:
        return {'erro': 'sem_chave'}
    chave = hashlib.sha1((tipo + json.dumps(d, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    c = cache_ia.get(chave)
    if c and time.time() - c[0] < validade:
        return c[1]
    if uso_hoje() >= LIMITE_DIA:
        return {'erro': 'limite_do_dia'}
    esforco, maximo, esquema, texto = _pedido(tipo, d)
    cfg = {'effort': esforco}
    if esquema:
        cfg['format'] = {'type': 'json_schema', 'schema': esquema}
    try:
        r = cliente.beta.messages.create(
            model=MODELO, max_tokens=maximo, system=SISTEMA,
            messages=[{'role': 'user', 'content': texto}],
            output_config=cfg,
            betas=['server-side-fallback-2026-07-01'], fallbacks='default',   # recusa de segurança: a própria API tenta outro modelo
        )
    except anthropic.AuthenticationError:
        return {'erro': 'chave_invalida'}
    except anthropic.RateLimitError:
        return {'erro': 'limite_api'}
    except anthropic.APIStatusError as e:
        return {'erro': f'api_{e.status_code}'}
    except anthropic.APIConnectionError:
        return {'erro': 'sem_rede'}
    conta_uso()
    if r.stop_reason == 'refusal':
        return {'erro': 'recusa'}
    txt = next((b.text for b in r.content if b.type == 'text'), '')
    out = json.loads(txt) if esquema else {'texto': txt.strip()}
    cache_ia[chave] = (time.time(), out)
    return out


def traduz(en):
    if not cliente or not en:
        return
    try:
        esforco, texto = 'low', ('Traduza estes títulos de notícias de tecnologia para português do Brasil, curtos e naturais, mantendo nomes '
                                 'de produtos em inglês. Devolva na mesma ordem.\n' + json.dumps([x['titulo'] for x in en], ensure_ascii=False))
        if uso_hoje() >= LIMITE_DIA:
            return
        resp = cliente.beta.messages.create(model=MODELO, max_tokens=3000, system=SISTEMA, messages=[{'role': 'user', 'content': texto}],
                                            output_config={'effort': esforco, 'format': {'type': 'json_schema', 'schema': TITULOS}},
                                            betas=['server-side-fallback-2026-07-01'], fallbacks='default')
        conta_uso()
        if resp.stop_reason == 'refusal':
            return
        tit = json.loads(next(b.text for b in resp.content if b.type == 'text'))['titulos']
        for x, t in zip(en, tit):
            x['titulo_pt'] = t
    except Exception as e:
        print('traduz', e, flush=True)


# ---------------------------------------------------------------- HTTP
class Atlas(BaseHTTPRequestHandler):
    def _resp(self, cod, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(cod)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _corpo(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 400_000:
            raise ValueError('grande demais')
        return json.loads(self.rfile.read(n) or b'{}')

    def log_message(self, *a):
        pass

    def do_GET(self):
        p = self.path.split('?')[0].rstrip('/')
        if p == '/saude':
            return self._resp(200, {'ok': True, 'claude': bool(cliente), 'modelo': MODELO if cliente else None, 'uso_hoje': uso_hoje(), 'limite': LIMITE_DIA})
        if p == '/noticias':
            return self._resp(200, noticias)
        if p == '/falhas':
            return self._resp(200, {'falhas': estado_falhas(), 'catalogo': sorted(FALHAS)})
        if p == '/perfil':
            return self._resp(200, le_json('perfil.json', {}))
        m = re.fullmatch(r'/cluster/([\w:-]+)', p)
        if m and m.group(1) in FALHAS:
            try:
                return self._resp(200, fatos(m.group(1)))
            except Exception as e:
                return self._resp(502, {'erro': str(e)[:200]})
        self._resp(404, {'erro': 'rota'})

    def do_PUT(self):
        if self.path.rstrip('/') == '/perfil':
            grava_json('perfil.json', self._corpo())
            return self._resp(200, {'ok': True})
        self._resp(404, {'erro': 'rota'})

    def do_POST(self):
        p, _, q = self.path.partition('?')
        m = re.fullmatch(r'/falhas/([\w:-]+)', p)
        if m and m.group(1) in FALHAS:
            secs = int((re.search(r'secs=(\d+)', q) or [0, 900])[1])
            try:
                return self._resp(200, liga_falha(m.group(1), secs))
            except Exception as e:
                return self._resp(502, {'erro': str(e)[:200]})
        m = re.fullmatch(r'/ia/(leitura|sugestao|quiz|debrief|pergunta)', p)
        if m:
            try:
                d = self._corpo()
            except Exception:
                return self._resp(400, {'erro': 'json'})
            validade = {'leitura': 600, 'sugestao': 3 * 3600, 'quiz': 6 * 3600}.get(m.group(1), 0)
            return self._resp(200, claude(m.group(1), d, validade))
        self._resp(404, {'erro': 'rota'})

    def do_DELETE(self):
        m = re.fullmatch(r'/falhas/([\w:-]+)', self.path.split('?')[0])
        if m and m.group(1) in FALHAS:
            desfaz_falha(m.group(1))
            return self._resp(200, {'ok': True})
        self._resp(404, {'erro': 'rota'})


if __name__ == '__main__':
    # falhas que ficaram ligadas de uma vida anterior do contêiner: desfaz tudo, por segurança
    for fid in list(ligadas):
        desfaz_falha(fid)
    threading.Thread(target=vigia, daemon=True).start()
    threading.Thread(target=laco_noticias, daemon=True).start()
    print('atlas-api na porta 8000 · claude:', bool(cliente), flush=True)
    ThreadingHTTPServer(('0.0.0.0', 8000), Atlas).serve_forever()
