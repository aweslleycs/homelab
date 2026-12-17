"""Dados FICTÍCIOS do laboratório do Balcão, criados pela própria API (pode rodar de novo: não duplica).

Senhas vêm do Secret balcao-lab (OP_SENHA, MK_SENHA, CLI_SENHA, REG_KEY). Nada é impresso.
"""
import json, os, random, sys, time, urllib.request, urllib.error

BASE = os.environ.get('API', 'http://balcao-api:5002')
API = BASE + '/api'
OP = ('Operadora Lab', 'operadora@balcao-lab.local', os.environ['OP_SENHA'])
MK = ('Marketing Lab', 'marketing@balcao-lab.local', os.environ['MK_SENHA'])
CLI_SENHA = os.environ['CLI_SENHA']
REG = os.environ['REG_KEY']

SEGMENTOS = [('vip', 'Clientes de alto valor'), ('varejo', 'Clientes do varejo'), ('eventos', 'Interessados em eventos'),
             ('finance', 'Executivos de finanças'), ('esg', 'Lideranças de sustentabilidade'), ('cx', 'Experiência do cliente')]
NOMES = [('Ana Souza', 'vip', 92), ('Bruno Lima', 'varejo', 65), ('Carla Mendes', 'eventos', 78), ('Helena Prado', 'finance', 88),
         ('Rafael Lins', 'esg', 81), ('Marina Reis', 'cx', 74), ('Diego Alves', 'varejo', 58), ('Fernanda Costa', 'vip', 95),
         ('Gustavo Rocha', 'eventos', 70), ('Isabela Nunes', 'cx', 83), ('João Pedro Dias', 'finance', 77), ('Larissa Melo', 'esg', 69),
         ('Marcos Teixeira', 'varejo', 61), ('Natália Freitas', 'vip', 90), ('Otávio Ramos', 'eventos', 72), ('Paula Barros', 'cx', 80)]


def email_de(nome):
    return nome.lower().replace(' ', '.').translate(str.maketrans('áâãéêíóôõúç', 'aaaeeiooouc')) + '@cliente-lab.local'


def ip():
    return f'10.77.{random.randint(0, 254)}.{random.randint(1, 254)}'


def api(metodo, cam, corpo=None, tok=None):
    h = {'Content-Type': 'application/json', 'X-Forwarded-For': ip()}
    if tok: h['Authorization'] = 'Bearer ' + tok
    req = urllib.request.Request(API + cam, method=metodo, headers=h, data=json.dumps(corpo).encode() if corpo is not None else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        b = r.read()
        return json.loads(b) if b else {}


def dados(r):
    d = r.get('data') if isinstance(r, dict) else r
    return d if isinstance(d, list) else (d.get('items') or d.get('data') or []) if isinstance(d, dict) else []


def entra(nome, email, senha):
    try:
        return api('POST', '/Auth/login', {'email': email, 'password': senha})['data']['accessToken']
    except urllib.error.HTTPError:
        api('POST', '/Auth/register', {'name': nome, 'email': email, 'password': senha, 'registrationKey': REG})
        return api('POST', '/Auth/login', {'email': email, 'password': senha})['data']['accessToken']


def main():
    for i in range(60):   # espera a API ficar de pé
        try:
            urllib.request.urlopen(BASE + '/health', timeout=10).read(); break
        except Exception:
            time.sleep(5)
    tok = entra(*OP)
    entra(*MK)
    segs = {s['name'] for s in dados(api('GET', '/Segments', tok=tok))}
    for n, d in SEGMENTOS:
        if n not in segs:
            api('POST', '/Segments', {'name': n, 'description': d + ' (dados fictícios)'}, tok)
    clientes = {c['email']: c for c in dados(api('GET', '/Customers', tok=tok))}
    novos = 0
    for nome, seg, score in NOMES:
        email = email_de(nome)
        if email in clientes:
            continue
        c = api('POST', '/Customers', {'name': nome, 'email': email, 'tags': [seg], 'score': score, 'status': 1, 'segment': seg,
                                       'notes': 'Cliente fictício do laboratório.'}, tok)['data']
        tmp = c.get('tempPassword')
        if tmp:   # a carga entra como cliente com a senha do laboratório
            t2 = api('POST', '/Auth/login', {'email': email, 'password': tmp})['data']['accessToken']
            api('PUT', '/Auth/password', {'currentPassword': tmp, 'newPassword': CLI_SENHA}, t2)
        novos += 1
    clientes = {c['email']: c for c in dados(api('GET', '/Customers', tok=tok))}
    ana = clientes.get('ana.souza@cliente-lab.local')
    if ana and not dados(api('GET', f"/Chat/conversation/{ana['id']}", tok=tok)):
        api('POST', '/Chat/send', {'receiverId': ana['id'], 'content': 'Olá, Ana! Aqui é a Operadora do laboratório. Como posso ajudar?'}, tok)
    bruno = clientes.get('bruno.lima@cliente-lab.local')
    if bruno and not dados(api('GET', f"/Tasks/customer/{bruno['id']}", tok=tok)):
        api('POST', '/Tasks', {'customerId': bruno['id'], 'description': 'Enviar segunda via do boleto'}, tok)
    if not [c for c in dados(api('GET', '/Campaigns', tok=tok)) if c.get('name') == 'Convite Evento Balcão']:
        c = api('POST', '/Campaigns', {'name': 'Convite Evento Balcão', 'segment': 'eventos', 'title': 'Você está convidado!',
                                       'body': 'Participe do nosso evento de lançamento.', 'url': 'https://example.com/evento',
                                       'actions': [{'action': 'btn1', 'title': 'Inscrever-se'}, {'action': 'btn2', 'title': 'Saiba mais'}],
                                       'actionUrls': {'btn1': 'https://example.com/evento/inscricao', 'btn2': 'https://example.com/evento/detalhes'}}, tok)['data']
        api('POST', f"/Campaigns/{c['id']}/send", tok=tok)
    print(f'semente ok: {len(clientes)} clientes ({novos} novos), {len(SEGMENTOS)} segmentos', flush=True)


if __name__ == '__main__':
    try:
        main()
    except urllib.error.HTTPError as e:
        print('semente falhou:', e.code, e.read()[:300], flush=True); sys.exit(1)
