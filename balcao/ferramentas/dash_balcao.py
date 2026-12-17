"""Cria (ou atualiza) o dashboard balcao-lab no Grafana do homelab.
Uso: HL_SENHA=... python dash_balcao_lab.py
Segue o caminho do pedido: cliente -> borda -> API -> proxy -> MongoDB. Cada painel explica o que mostra (ícone i)."""
import base64, json, os, urllib.request

G = 'http://localhost:3000'
P = {'type': 'prometheus', 'uid': 'prometheus'}
L = {'type': 'loki', 'uid': 'loki'}
NS = 'namespace="balcao"'
painéis, y = [], 0


def linha(titulo):
    global y
    painéis.append({'type': 'row', 'title': titulo, 'collapsed': False, 'gridPos': {'x': 0, 'y': y, 'w': 24, 'h': 1}, 'panels': []}); y += 1


def p(tipo, titulo, desc, alvos, x, w, h, **extra):
    d = {'type': tipo, 'title': titulo, 'description': desc, 'gridPos': {'x': x, 'y': y, 'w': w, 'h': h},
         'datasource': alvos[0][2] if alvos else P,
         'targets': [{'refId': chr(65 + i), 'expr': e, 'legendFormat': lg, 'datasource': ds} for i, (e, lg, ds) in enumerate(alvos)]}
    d.update(extra); painéis.append(d)


def stat(titulo, desc, e, un, x, limites, dec=0):
    p('stat', titulo, desc, [(e, '', P)], x, 6, 4,
      fieldConfig={'defaults': {'unit': un, 'decimals': dec, 'color': {'mode': 'thresholds'},
                                'thresholds': {'mode': 'absolute', 'steps': limites}}, 'overrides': []},
      options={'colorMode': 'background', 'graphMode': 'area', 'reduceOptions': {'calcs': ['lastNotNull']}, 'textMode': 'value'})


def serie(titulo, desc, alvos, x, w, un='short', **extra):
    fc = {'defaults': {'unit': un, 'custom': {'lineWidth': 2, 'fillOpacity': 8, 'showPoints': 'never'}}, 'overrides': []}
    p('timeseries', titulo, desc, alvos, x, w, 8, fieldConfig=fc, options={'legend': {'displayMode': 'table', 'placement': 'right', 'calcs': ['lastNotNull', 'max']}}, **extra)


verde, amarelo, vermelho = 'green', 'yellow', 'red'
linha('1 · O que o cliente sente (sinais de ouro)')
stat('Requisições por segundo', 'Tráfego: quantos pedidos chegam na borda por segundo. Cair para perto de zero no horário comercial também é sintoma.',
     'sum(rate(balcao_http_requests_total[2m]))', 'reqps', 0, [{'color': amarelo, 'value': None}, {'color': verde, 'value': 0.2}], 1)
stat('Latência p95', '95% dos pedidos foram mais rápidos que isso. Normal: abaixo de 200 ms. Acima de 800 ms dispara o alerta BalcaoLatenciaAlta.',
     '1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))', 'ms', 6,
     [{'color': verde, 'value': None}, {'color': amarelo, 'value': 400}, {'color': vermelho, 'value': 800}])
stat('Erros 5xx', 'Pedidos que o servidor errou (500, 502, 503, 504), em % do total. 4xx (sem login, sem permissão) não entram: são erro do pedido.',
     '100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)', 'percent', 12,
     [{'color': verde, 'value': None}, {'color': amarelo, 'value': 1}, {'color': vermelho, 'value': 5}], 1)
stat('Réplicas da API prontas', 'Quantos pods da API estão prontos para atender (o normal é 2). Pronto = passou no teste de readiness (/health).',
     f'sum(kube_deployment_status_replicas_available{{{NS},deployment="balcao-api"}}) or vector(0)', 'none', 18,
     [{'color': vermelho, 'value': None}, {'color': amarelo, 'value': 1}, {'color': verde, 'value': 2}])
y += 4
serie('Pedidos por status', 'Cada cor é um código de resposta. 2xx = deu certo; 401/403 = sem login ou sem permissão (normal); 5xx = erro nosso.',
      [('sum by (status)(rate(balcao_http_requests_total[2m]))', '{{status}}', P)], 0, 12, 'reqps')
serie('p95 por rota (as 5 mais lentas)', 'Se só uma rota sobe, suspeite do código dela. Se todas sobem juntas, procure algo em comum: rede, banco, máquina.',
      [('topk(5, 1000*histogram_quantile(0.95, sum by (le, rota)(rate(balcao_http_request_duration_seconds_bucket[2m]))))', '{{rota}}', P)], 12, 12, 'ms')
y += 8

linha('2 · Kubernetes: os pods do laboratório')
serie('Réplicas prontas por deployment', 'balcao-borda (porta de entrada), balcao-api (a aplicação), mongo-proxy (o cano até o banco), mongo-exporter (o monitor do Mongo), balcao-carga (os usuários simulados).',
      [(f'sum by (deployment)(kube_deployment_status_replicas_available{{{NS}}})', '{{deployment}}', P)], 0, 8)
serie('Reinícios de contêiner (última hora)', 'Subindo sem parar = o contêiner está sendo morto (liveness reprovada) ou morrendo sozinho. Veja kubectl -n balcao describe pod.',
      [(f'sum by (pod)(increase(kube_pod_container_status_restarts_total{{{NS}}}[1h])) > 0', '{{pod}}', P)], 8, 8)
serie('Contêineres esperando (por motivo)', 'ImagePullBackOff = não consegue baixar a imagem. CrashLoopBackOff = cai e volta. ContainerCreating = ainda subindo.',
      [(f'sum by (reason)(kube_pod_container_status_waiting_reason{{{NS}}}) > 0', '{{reason}}', P)], 16, 8)
y += 8

linha('3 · Banco: MongoDB')
serie('Conexões abertas no MongoDB', 'Conexões que a API mantém com o banco. Cair para perto de zero = a API perdeu o caminho até o banco.',
      [('mongodb_ss_connections{job="k8s-balcao-mongodb",conn_type="current"}', 'conexões', P)], 0, 8)
serie('Operações no MongoDB por segundo', 'Leituras e escritas que chegam no banco. Se a API está recebendo pedidos e isso cai, o pedido não está chegando ao banco.',
      [('sum by (legacy_op_type)(rate(mongodb_ss_opcounters{job="k8s-balcao-mongodb"}[2m]))', '{{legacy_op_type}}', P)], 8, 8, 'ops')
serie('Memória dos pods da API (MB)', 'Patamar estável é normal. Rampa que só sobe é cara de vazamento. O limite é 400 MiB: passou, o Kubernetes mata o contêiner (OOMKilled).',
      [(f'sum by (pod)(container_memory_working_set_bytes{{job="k8s-cadvisor",{NS},pod=~"balcao-api.*"}}) / 1e6', '{{pod}}', P)], 16, 8)
y += 8

linha('4 · Logs: o porquê')
p('logs', 'Borda: erros e pedidos lentos', 'A borda escreve uma linha por erro (5xx) ou pedido com mais de 1 s, com rota, status, ms, versão e motivo. Comece por aqui quando o erro aparece.',
  [('{namespace="balcao", app="balcao-borda"}', '', L)], 0, 12, 10, options={'showTime': True, 'wrapLogMessage': True, 'sortOrder': 'Descending'})
p('logs', 'API: erros (ERR)', 'Erros que a própria API registrou. Timeout com o banco aparece como "A timeout occurred after 5000ms selecting a server".',
  [('{namespace="balcao", app="balcao-api"} |= "ERR"', '', L)], 12, 12, 10, options={'showTime': True, 'wrapLogMessage': True, 'sortOrder': 'Descending'})

dash = {'uid': 'balcao-lab', 'title': 'Balcão Lab — do cliente ao banco', 'tags': ['balcao', 'kubernetes', 'treino'], 'timezone': 'browser',
        'refresh': '15s', 'time': {'from': 'now-1h', 'to': 'now'}, 'schemaVersion': 39, 'panels': painéis,
        'description': 'Laboratório do Balcão no Kubernetes. Leia de cima para baixo: o que o cliente sente, os pods, o banco e os logs.'}
corpo = json.dumps({'dashboard': dash, 'overwrite': True, 'message': 'balcao-lab: painel do laboratório'}).encode()
aut = base64.b64encode(f"aluno:{os.environ['HL_SENHA']}".encode()).decode()
req = urllib.request.Request(G + '/api/dashboards/db', data=corpo, method='POST', headers={'Content-Type': 'application/json', 'Authorization': 'Basic ' + aut})
print(urllib.request.urlopen(req, timeout=20).read().decode())
