"""Rode da OUTRA maquina:  python verificar-rede.py [IP]   (padrao localhost). So biblioteca padrao."""
import socket, sys, urllib.request, time
H = sys.argv[1] if len(sys.argv) > 1 else 'localhost'
CHECKS = [('Hub',8090,'/healthz'),('Grafana',3000,'/api/health'),('Zabbix',8080,'/'),('Prometheus',9090,'/-/ready'),
          ('Portainer',9000,'/'),('ERP',8088,'/api/health'),('Balcão API',5002,'/health'),('MinIO K8s (console)',30901,'/'),('SSH',22,None)]
ok = 0
for nome, porta, path in CHECKS:
    t0 = time.time()
    try:
        if path is None:
            s = socket.create_connection((H, porta), timeout=4); banner = s.recv(60).decode(errors='ignore').strip(); s.close(); det = banner
        else:
            r = urllib.request.urlopen(f'http://{H}:{porta}{path}', timeout=6); det = f'HTTP {r.status}'
        print(f'  OK     {nome:<22} :{porta:<6} {det}  ({(time.time()-t0)*1000:.0f} ms)'); ok += 1
    except Exception as e:
        print(f'  FALHOU {nome:<22} :{porta:<6} {type(e).__name__}: {str(e)[:60]}')
print(f'\n{ok} de {len(CHECKS)} acessiveis em {H}')
if ok < len(CHECKS): print('Dica: falhas de conexao costumam ser firewall (rode ABRIR-REDE-ADMIN.ps1 no servidor) ou IP diferente.')
