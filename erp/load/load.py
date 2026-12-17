"""Gerador de carga: um ERP pequeno de verdade, no relogio de Brasilia.
Expediente (seg-sex 8h-18h) com pico de manha e a tarde e queda no almoco; noite e fim de semana com movimento minimo
(0,4 req/s, para sempre haver sinal). Durante um incidente de treino a carga sobe para pelo menos 1,5 req/s.
Rajadas raras (campanha, fechamento). Media ~1 req/s no expediente: gera sinal para os paineis sem pesar na maquina."""
import os, time, math, random, threading, requests
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
BASE = os.getenv("BASE", "http://erp-web"); ESCALA = float(os.getenv("ESCALA", "1"))
BRT = timezone(timedelta(hours=-3))
ACTIONS = [("GET", "/api/produtos", 45), ("GET", "/api/clientes/{c}/pedidos", 18), ("POST", "/api/pedidos", 3), ("GET", "/api/relatorios/vendas", 1), ("GET", "/api/health", 10)]
local = threading.local()
def do(_):
    s = getattr(local, "s", None) or requests.Session(); local.s = s
    m, p, _w = random.choices(ACTIONS, weights=[a[2] for a in ACTIONS])[0]
    try: s.request(m, BASE + p.replace("{c}", str(random.randint(1, 5000))), timeout=15)
    except Exception: pass
def taxa(agora):
    h = agora.hour + agora.minute / 60
    if agora.weekday() >= 5: base = 0.6 if 9 <= h < 20 else 0.4
    elif 8 <= h < 18: base = 0.7 + 0.6 * math.sin(math.pi * (h - 8) / 10) ** 2 - (0.35 if 12 <= h < 13.5 else 0)
    elif 18 <= h < 23: base = 0.5
    else: base = 0.4
    return base * ESCALA
ex = ThreadPoolExecutor(max_workers=8); rajada = 0.0; treino = False; visto = 0.0
while True:
    if time.time() - visto > 10:
        visto = time.time()
        try: treino = any(requests.get(BASE + "/api/admin/chaos", timeout=3).json().values())
        except Exception: treino = False
    agora = datetime.now(BRT); r = max(taxa(agora), 1.5 if treino else 0)
    if time.time() > rajada and random.random() < 0.0015: rajada = time.time() + random.uniform(20, 60)
    if time.time() < rajada: r *= 3
    n = int(r) + (1 if random.random() < r - int(r) else 0)   # Poisson simples: taxa fracionaria vira probabilidade
    for _ in range(n): ex.submit(do, 0)
    time.sleep(1)
