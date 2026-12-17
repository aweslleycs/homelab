"""Carga do laboratório: operadoras e clientes fictícios usando o Balcão pela borda.

Ritmo pelo relógio de Brasília: expediente (seg-sex 8-18 h) ~1,3 req/s, almoço e noite ~0,6 req/s.
Quase tudo leitura; de vez em quando um cliente manda mensagem no chat (só dados do laboratório).
"""
import asyncio, datetime, os, random, time
from semente import NOMES, email_de
from aiohttp import ClientSession, ClientTimeout

BORDA = os.environ.get('BORDA', 'http://balcao-borda:8080') + '/api'
OPS = [('operadora@balcao-lab.local', os.environ['OP_SENHA']), ('marketing@balcao-lab.local', os.environ['MK_SENHA'])]
CLI_SENHA = os.environ['CLI_SENHA']
FATOR = float(os.environ.get('CARGA_FATOR', '1'))

GET_OP = ['/Customers', '/Campaigns', '/Segments', '/Tasks', '/attendance/queue', '/attendance/summary', '/Chat/conversations',
          '/Notifications/unread-count', '/Auth/me', '/Rewards/rules', '/Events', '/AuditLogs']
GET_CLI = ['/Auth/me', '/Campaigns/me', '/Benefits/me', '/Rewards/me',
           '/Events', '/Chat/conversations', '/groups']
conta = {'ok': 0, 'erro': 0}


def ritmo():
    agora = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)
    util = agora.weekday() < 5 and 8 <= agora.hour < 18
    if util and agora.hour == 12:
        return 0.8
    return (1.3 if util else 0.6) * FATOR


class Pessoa:
    def __init__(self, s, email, senha, op):
        self.s, self.email, self.senha, self.op = s, email, senha, op
        self.ip = f'10.77.{random.randint(0, 254)}.{random.randint(1, 254)}'
        self.tok, self.id, self.ids = None, None, []

    async def pede(self, metodo, cam, corpo=None):
        h = {'X-Forwarded-For': self.ip}
        if self.tok: h['Authorization'] = 'Bearer ' + self.tok
        async with self.s.request(metodo, BORDA + cam, json=corpo, headers=h) as r:
            if r.status == 401 and cam != '/Auth/login':
                self.tok = None
            conta['ok' if r.status < 500 else 'erro'] += 1
            return r.status, (await r.json(content_type=None) if 'json' in r.headers.get('Content-Type', '') else None)

    async def entra(self):
        st, b = await self.pede('POST', '/Auth/login', {'email': self.email, 'password': self.senha})
        if st == 200 and b:
            self.tok = b['data']['accessToken']
            st, me = await self.pede('GET', '/Auth/me')
            if st == 200 and me: self.id = (me.get('data') or {}).get('id')
            if self.op:
                st, cl = await self.pede('GET', '/Customers')
                if st == 200 and cl: self.ids = [c['id'] for c in (cl.get('data') or []) if isinstance(c, dict) and c.get('id')]
        return bool(self.tok)

    async def passo(self, operadora_id):
        if not self.tok and not await self.entra():
            return
        if self.op:
            cam = random.choice(GET_OP)
            if self.ids and random.random() < .25:
                cam = random.choice([f'/Profile/360/{random.choice(self.ids)}', f'/Customers/{random.choice(self.ids)}',
                                     f'/Chat/conversation/{random.choice(self.ids)}', f'/Tasks/customer/{random.choice(self.ids)}'])
            await self.pede('GET', cam)
        else:
            if operadora_id and random.random() < .015:
                await self.pede('POST', '/Chat/send', {'receiverId': operadora_id, 'content': random.choice(
                    ['Oi! Consegue me ajudar com a inscrição?', 'Recebi a campanha, obrigado!', 'Qual o horário do evento?', 'Pode me mandar a segunda via?'])})
            else:
                await self.pede('GET', random.choice(GET_CLI))


async def main():
    async with ClientSession(timeout=ClientTimeout(total=35)) as s:
        ops = [Pessoa(s, e, p, True) for e, p in OPS]
        while not await ops[0].entra():
            print('carga: esperando a API e a semente', flush=True); await asyncio.sleep(15)
        emails = [email_de(n) for n, _, _ in NOMES]
        povo = ops + [Pessoa(s, e, CLI_SENHA, False) for e in emails]
        print(f'carga: {len(povo)} pessoas simuladas', flush=True)
        t_rel = time.time()
        while True:
            alvo = ritmo()
            await asyncio.sleep(random.expovariate(alvo))
            p = random.choice(povo)
            asyncio.create_task(seguro(p.passo(ops[0].id)))
            if time.time() - t_rel > 60:
                print(f"carga: ritmo {alvo:.1f}/s · ok {conta['ok']} · erro {conta['erro']} (último minuto)", flush=True)
                conta['ok'] = conta['erro'] = 0; t_rel = time.time()


async def seguro(c):
    try:
        await c
    except Exception:
        conta['erro'] += 1


if __name__ == '__main__':
    asyncio.run(main())
