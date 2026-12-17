# Terminal do homelab: PowerShell ou cmd de verdade, no servidor, dentro do console do Atlas.
#
# Como funciona:
#   1. O console pede um bilhete em /hl/term/bilhete. O nginx do Hub só deixa passar com o login do Hub
#      e acrescenta o cabeçalho X-Term-Chave, que só o nginx e este serviço conhecem (arquivo .chave).
#   2. Com o bilhete (vale 30 s e uma vez só) o console abre o WebSocket em /term/ws?b=...&shell=powershell|cmd.
#   3. Cada conexão é um shell novo numa pseudo-tela (ConPTY), como uma janela do Windows Terminal.
#      Fechou a aba ou ficou 30 min parado: o shell e tudo o que ele abriu são encerrados.
#
# Não grava o que é digitado (pode ter senha). Escuta na porta 8095; sem a chave, recusa tudo.
# Instalação: ver LEIA-ME.md ao lado.
import asyncio, json, os, secrets, subprocess, sys, time
from http import HTTPStatus
from websockets.asyncio.server import serve
from winpty import PtyProcess

AQUI = os.path.dirname(os.path.abspath(__file__))
def _chave():
    # TERM_CHAVE do .env da raiz (o subir.ps1 cria); o nginx do Hub manda a mesma no cabeçalho X-Term-Chave
    if os.environ.get('TERM_CHAVE'): return os.environ['TERM_CHAVE'].strip()
    for l in open(os.path.join(AQUI, '..', '.env'), encoding='utf-8'):
        if l.startswith('TERM_CHAVE='): return l.split('=', 1)[1].strip()
    raise SystemExit('TERM_CHAVE não encontrada no .env')


CHAVE = _chave()
PORTA = int(os.environ.get('TERM_PORTA', '8097'))
INICIO = os.environ.get('TERM_PASTA', os.path.dirname(AQUI))
MAX_SESSOES, PARADO_MAX, BILHETE_S = 3, 30 * 60, 30
SHELLS = {
    'powershell': 'powershell.exe -NoLogo',
    'cmd': 'cmd.exe /k chcp 65001 >nul',
}
bilhetes = {}   # bilhete -> validade
sessoes = set()


def chave_ok(req):
    return secrets.compare_digest(req.headers.get('X-Term-Chave', ''), CHAVE)


def resposta(conn, status, corpo):
    r = conn.respond(status, json.dumps(corpo) + '\n')
    r.headers['Content-Type'] = 'application/json'
    r.headers['Cache-Control'] = 'no-store'
    return r


def antes(conn, req):
    """Roda antes do aperto de mão do WebSocket: confere a chave do nginx, entrega bilhetes e barra o resto."""
    if not chave_ok(req):
        return resposta(conn, HTTPStatus.FORBIDDEN, {'erro': 'chave'})
    caminho, _, q = req.path.partition('?')
    agora = time.time()
    for b, v in list(bilhetes.items()):
        if v < agora:
            bilhetes.pop(b, None)
    if caminho == '/bilhete':
        b = secrets.token_urlsafe(24)
        bilhetes[b] = agora + BILHETE_S
        return resposta(conn, HTTPStatus.OK, {'bilhete': b, 'shells': list(SHELLS), 'max': MAX_SESSOES})
    if caminho == '/saude':
        return resposta(conn, HTTPStatus.OK, {'ok': True, 'sessoes': len(sessoes)})
    if caminho != '/ws':
        return resposta(conn, HTTPStatus.NOT_FOUND, {'erro': 'caminho'})
    p = dict(x.split('=', 1) for x in q.split('&') if '=' in x)
    if bilhetes.pop(p.get('b', ''), 0) < agora:
        return resposta(conn, HTTPStatus.FORBIDDEN, {'erro': 'bilhete'})
    if len(sessoes) >= MAX_SESSOES:
        return resposta(conn, HTTPStatus.TOO_MANY_REQUESTS, {'erro': 'muitas sessões'})
    return None


def mata(proc):
    try:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(proc.pid)], capture_output=True, timeout=10)
    except Exception:
        pass
    try:
        proc.terminate(force=True)
    except Exception:
        pass


async def sessao(ws):
    q = ws.request.path.partition('?')[2]
    p = dict(x.split('=', 1) for x in q.split('&') if '=' in x)
    shell = p.get('shell', 'powershell') if p.get('shell') in SHELLS else 'powershell'
    try:
        cols, rows = max(20, min(400, int(p.get('c', 120)))), max(5, min(200, int(p.get('l', 30))))
    except ValueError:
        cols, rows = 120, 30
    env = dict(os.environ, TERM='xterm-256color')
    proc = PtyProcess.spawn(SHELLS[shell], cwd=INICIO, env=env, dimensions=(rows, cols))
    sessoes.add(proc)
    ultimo = [time.time()]

    async def le():   # shell -> navegador
        while True:
            try:
                dado = await asyncio.to_thread(proc.read, 8192)
            except EOFError:
                break
            if dado:
                await ws.send(dado)
            elif not proc.isalive():
                break
        await ws.close(1000, 'shell encerrado')

    async def vigia():   # 30 min sem digitar: encerra
        while True:
            await asyncio.sleep(30)
            if time.time() - ultimo[0] > PARADO_MAX:
                await ws.close(4000, 'parado 30 min')
                return

    tarefas = [asyncio.create_task(le()), asyncio.create_task(vigia())]
    try:
        async for msg in ws:   # navegador -> shell: {"t":"in","d":"..."} ou {"t":"tam","c":120,"l":30}
            try:
                m = json.loads(msg)
            except (ValueError, TypeError):
                continue
            if m.get('t') == 'in' and isinstance(m.get('d'), str):
                ultimo[0] = time.time()
                proc.write(m['d'][:65536])
            elif m.get('t') == 'tam':
                try:
                    proc.setwinsize(max(5, min(200, int(m['l']))), max(20, min(400, int(m['c']))))
                except Exception:
                    pass
    except Exception:
        pass
    finally:
        for t in tarefas:
            t.cancel()
        mata(proc)
        sessoes.discard(proc)


async def main():
    async with serve(sessao, '0.0.0.0', PORTA, process_request=antes, max_size=1 << 20, ping_interval=25):
        await asyncio.Future()


if __name__ == '__main__':
    asyncio.run(main())
