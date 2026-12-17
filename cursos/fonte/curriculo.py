"""Currículo do Atlas: as 6 trilhas do homelab em 5 níveis, do iniciante ao especialista.
Cada exercício explica o conceito antes, o porquê de cada passo, o que você deve ver, os erros comuns e a resposta.
Rodar: python curriculo.py  → reescreve "trilhas", "exercicios" e os campos de explicação dos "incidentes" em trilhas.json
(mantém os checks e links que já foram testados no homelab, os incidentes, as certificações e o resto)."""
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(AQUI, '..', '..', 'hub', 'html', 'homelab', 'trilhas.json')
LAB = r'C:\homelab-sre'
PROM = {'r': 'Prometheus · Query', 'p': 9090, 'c': '/query'}
GRAF_EXP = {'r': 'Grafana · Explore', 'p': 3000, 'c': '/explore'}


def P(f, p=None, c=None):
    """Um passo: f = o que fazer, p = por quê / como funciona (aparece no "por quê?"), c = comando ou consulta (com botão de copiar)."""
    if not c and f.endswith(':'): f = f[:-1] + '.'
    d = {'f': f}
    if p: d['p'] = p
    if c: d['c'] = c
    return d


EX = []


def E(id, trilha, nivel, min, ferr, titulo, objetivo, conceito, passos, veja=None, erros=None, resposta=None, alem=None, **kw):
    e = dict(id=id, trilha=trilha, nivel=nivel, min=min, ferramenta=ferr, titulo=titulo, objetivo=objetivo, conceito=conceito, passos=passos)
    if veja: e['veja'] = veja
    if erros: e['erros'] = erros
    if resposta: e['resposta'] = resposta
    if alem: e['alem'] = alem
    e.update(kw)
    EX.append(e)


TRILHAS = [
    dict(id='terminal', curto='Terminal', nome='Terminal: PowerShell e cmd', desc='o terminal do servidor: pastas, arquivos, pipe, rede, APIs, logs, scripts e agendamento',
         meta='Fazer tudo pelo terminal com segurança: achar, filtrar, diagnosticar, automatizar com script e desfazer o que mudou.'),
    dict(id='observabilidade', curto='Métricas', nome='Métricas com Prometheus e Grafana', desc='PromQL, painéis, histogramas, SLO',
         meta='Ler qualquer métrica, montar painéis que respondem perguntas e definir SLOs com error budget.'),
    dict(id='logs', curto='Logs', nome='Logs com Loki', desc='LogQL, Alloy e investigação pelo log: o porquê que a métrica não conta',
         meta='Achar a linha certa em segundos, transformar log em número e cortar o ruído na coleta.'),
    dict(id='kubernetes', curto='Kubernetes', nome='Kubernetes', desc='kubectl, pods, probes, recursos, rollout e RBAC',
         meta='Operar e depurar o cluster sozinho: do kubectl get ao rollback, probes, limites e permissões.'),
    dict(id='incidentes', curto='Incidentes', nome='Resposta a incidentes', desc='triagem, diagnóstico, runbook, pós-mortem',
         meta='Conduzir um incidente do alerta ao pós-mortem: triagem em minutos, mitigação primeiro, causa raiz depois.'),
    dict(id='monitoramento', curto='Alertas', nome='Monitoramento e alertas', desc='Zabbix, regras do Prometheus, Grafana e Alertmanager',
         meta='Escrever alertas que acordam só quando precisa: sintomas, limiares, testes e rotas de aviso.'),
    dict(id='terraform', curto='Terraform', nome='Terraform', desc='infraestrutura como código no próprio homelab: Docker e Kubernetes, sem nuvem e sem custo',
         meta='Declarar, mudar e adotar infraestrutura sem medo: plan, state, módulos, import, testes e state remoto.'),
    dict(id='certificacao', curto='Certificação', nome='Certificação', desc='preparação guiada para uma prova de nuvem ou cloud native',
         meta='Estudar pelo peso de cada domínio da prova, com quiz e prática no homelab.'),
]
NIVEIS_EX = ['', 'Fundamentos', 'Operação', 'Diagnóstico', 'Avançado', 'Especialista']

# ───────────────────────── Métricas ─────────────────────────
T = 'observabilidade'
E('o1', T, 1, 10, 'prometheus', 'Quantos alvos o Prometheus coleta?',
  'Entender de onde vêm as métricas: cada alvo é um endereço que o Prometheus visita a cada intervalo.',
  'O Prometheus não recebe métricas: ele vai buscar (scrape). Cada endereço que ele visita é um alvo (target), e cada visita gera a métrica up: 1 se respondeu, 0 se não. Se up é 0, todos os gráficos daquele alvo ficam vazios.',
  [P('Abra o Prometheus em Status → Targets.', 'É a lista de tudo que o Prometheus tenta coletar, agrupada por job (o nome que demos ao grupo no prometheus.yml).'),
   P('Conte os alvos com estado UP e leia a coluna Last Scrape.', 'Last Scrape mostra há quanto tempo foi a última visita. Se passa muito do intervalo, o alvo está lento ou travando.'),
   P('Confirme com PromQL na aba Query:', 'up existe para todo alvo. Filtrar == 1 deixa só os que responderam, e count conta quantas séries sobraram.', 'count(up == 1)'),
   P('Agora veja quem está fora:', 'Se der "Empty query result", ninguém está fora. Ótimo.', 'up == 0')],
  veja='Um número inteiro igual ao total de alvos verdes na tela Targets.',
  erros=['Usar sum(up) e contar errado quando algum alvo some de vez (sem série, não entra na soma).', 'Confundir job (grupo) com instance (endereço de um alvo).'],
  resposta='count(up == 1) conta os alvos que responderam na última visita.',
  alem='Rode count by (job)(up == 1) e diga qual job tem mais alvos.',
  abrir={'r': 'Prometheus · Targets', 'p': 9090, 'c': '/targets'})
E('o7', T, 1, 5, 'prometheus', 'Memória dos pods da API do Balcão',
  'Ler uma métrica simples (gauge), filtrar pelos rótulos certos e converter a unidade.',
  'Um gauge é um valor que sobe e desce, como um termômetro: memória, conexões abertas, temperatura. Você lê direto, sem conta. O Prometheus guarda tudo em unidades base (bytes, segundos), então quase sempre você divide para ler. No Kubernetes, quem mede a memória de cada contêiner é o cAdvisor, que roda dentro do próprio nó.',
  [P('Na aba Query, consulte:', 'container_memory_working_set_bytes é a memória que o contêiner usa de verdade, e é ela que conta para o limite. namespace="balcao" escolhe o laboratório do Balcão; pod=~"balcao-api.*" escolhe só os pods da API (o ~ liga a regex, e .* quer dizer "qualquer coisa depois").', 'container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"}'),
   P('Converta para MB:', 'Dividir por 1e6 transforma bytes em megabytes (1e6 = 1.000.000). Aparece uma linha por pod: a API roda em 2 réplicas.', 'container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"} / 1e6'),
   P('Some as réplicas:', 'sum junta os pods num número só: quanto a API inteira ocupa.', 'sum(container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"}) / 1e6'),
   P('Troque para a aba Graph e olhe a última hora.', 'Um valor parado num patamar é normal. Uma rampa que só sobe é cara de vazamento de memória. Se passar do limite (400 MiB no manifesto), o Kubernetes mata o contêiner: OOMKilled.')],
  veja='Duas linhas, uma por pod, cada uma com algo entre 80 e 250 MB, estáveis.',
  erros=['Esquecer o filtro de pod e somar o namespace inteiro (Mongo, MinIO, borda…).', 'Confundir MB (1e6) com MiB (1024²): o limite do Kubernetes é em MiB.'],
  resposta='container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"} / 1e6',
  abrir=PROM)
E('o5', T, 1, 10, 'prometheus', 'Quanto de disco sobra no C:',
  'Achar uma métrica sem saber o nome exato e fazer conta entre duas métricas.',
  'Métricas do Windows vêm do windows_exporter e começam com windows_. Quando você não sabe o nome, digite o começo na aba Query: o autocompletar mostra as opções. Duas métricas com os mesmos rótulos podem ser divididas uma pela outra.',
  [P('Comece a digitar windows_logical_disk e veja as opções.', 'free_bytes é o espaço livre; size_bytes é o tamanho total do volume.'),
   P('Filtre o disco C: e converta para GB:', 'O rótulo volume separa cada disco. 1e9 transforma bytes em gigabytes.', 'windows_logical_disk_free_bytes{volume="C:"} / 1e9'),
   P('Agora calcule a porcentagem usada:', 'livre / total dá a fração livre; 1 menos isso é a fração usada; vezes 100 vira porcentagem. A divisão funciona porque as duas séries têm os mesmos rótulos.', '100 * (1 - windows_logical_disk_free_bytes{volume="C:"} / windows_logical_disk_size_bytes{volume="C:"})')],
  veja='O espaço livre em GB, parecido com o que o Explorador de Arquivos do servidor mostra.',
  erros=['Dividir por 1024³ e achar que é GB "errado": 1e9 dá GB decimal (o do fabricante), 1024³ dá GiB (o do Windows).'],
  resposta='windows_logical_disk_free_bytes{volume="C:"}/1e9',
  abrir=PROM)
E('o2', T, 1, 10, 'prometheus', 'CPU por núcleo em PromQL',
  'Entender counter e rate: a dupla mais usada do PromQL.',
  'Um counter só sobe (segundos de CPU, pedidos atendidos, bytes enviados) e zera quando o processo reinicia. O valor cru não diz nada; o que importa é quanto ele subiu por segundo. É isso que rate() faz: a velocidade média do counter numa janela, já tratando os zeramentos.',
  [P('Veja o counter cru:', 'São os segundos que cada núcleo passou em cada modo (idle, user, privileged…) desde que a máquina ligou. Número enorme e sempre crescendo.', 'windows_cpu_time_seconds_total{mode="idle"}'),
   P('Aplique rate numa janela de 2 minutos:', 'rate dá "segundos de idle por segundo": 0,8 quer dizer 80% do tempo parado. A janela precisa ter pelo menos 4 coletas; com coleta de 15 s, 2m é seguro.', 'rate(windows_cpu_time_seconds_total{mode="idle"}[2m])'),
   P('Transforme em uso por núcleo:', '1 - idle = ocupado. sum by (core) junta os modos e deixa um valor por núcleo.', '100 * (1 - sum by (core)(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))'),
   P('Compare com o card de CPU do console do homelab.', 'O console usa a média de todos os núcleos (avg sem by). Os valores têm que bater.')],
  veja='Uma linha por núcleo lógico, entre 0 e 100.',
  erros=['Usar rate num gauge (memória, por exemplo): o resultado não significa nada.', 'Janela curta demais ([15s]) e o gráfico fica com buracos.'],
  resposta='count(count by (core)(windows_cpu_time_seconds_total)) conta os núcleos lógicos.',
  abrir=PROM)
E('o8', T, 2, 10, 'prometheus', 'Requisições por segundo: rate x increase',
  'Medir tráfego do Balcão e saber quando usar rate e quando usar increase.',
  'rate() responde "quantos por segundo"; increase() responde "quantos no total nesse período". São a mesma conta com unidades diferentes: increase(x[1h]) ≈ rate(x[1h]) × 3600. Use rate em gráficos e alertas; increase quando a pergunta é "quantas requisições na última hora".',
  [P('Tráfego total do Balcão agora:', 'balcao_http_requests_total conta toda requisição que passou pela borda. sum junta todas as rotas e status.', 'sum(rate(balcao_http_requests_total[2m]))'),
   P('Quantas requisições na última hora:', 'increase extrapola o crescimento na janela inteira, por isso às vezes dá número quebrado. É normal.', 'sum(increase(balcao_http_requests_total[1h]))'),
   P('Compare com o horário:', 'A carga simulada (clientes e operadoras fictícios) segue o relógio de Brasília: expediente ~1,3 req/s, almoço ~0,8, noite e fim de semana ~0,6. Olhe o gráfico das últimas 24 h e ache o almoço.')],
  veja='Um valor perto de 1,3 req/s em horário comercial e perto de 0,6 à noite.',
  erros=['Fazer rate(sum(...)): sempre rate primeiro, sum depois. Somar counters antes do rate esconde os zeramentos.'],
  resposta='sum(rate(balcao_http_requests_total[2m]))',
  abrir=PROM,
  check={'pergunta': 'Quantas requisições por segundo o Balcão atende agora? (±30%)', 'q': 'sum(rate(balcao_http_requests_total[2m]))', 'tol': 0.3, 'rel': True})
E('o9', T, 2, 15, 'prometheus', 'Agregar com by e without',
  'Quebrar uma métrica por dimensão para achar de onde vem o número.',
  'Toda série tem rótulos (rota, status, metodo…). Agregadores como sum, avg e max juntam séries; by escolhe quais rótulos manter, without escolhe quais jogar fora. Quebrar por dimensão é o passo número 1 de qualquer investigação.',
  [P('Tráfego por rota:', 'Uma linha para cada valor de rota. Agora você vê quem puxa o tráfego.', 'sum by (rota)(rate(balcao_http_requests_total[5m]))'),
   P('Tráfego por status:', 'Mesma métrica, outra dimensão. Em dia bom, quase tudo é 200.', 'sum by (status)(rate(balcao_http_requests_total[5m]))'),
   P('As 3 rotas mais usadas:', 'topk devolve as k séries de maior valor. Ótimo para painel de "quem mais".', 'topk(3, sum by (rota)(rate(balcao_http_requests_total[5m])))'),
   P('Quantas rotas diferentes existem:', 'O count de dentro cria uma série por rota; o de fora conta as séries.', 'count(count by (rota)(balcao_http_requests_total))')],
  veja='/api/auth/me e /api/customers no topo; status 200 dominando.',
  erros=['sum sem by: vira um número só e você perde a pista.', 'Agrupar por rótulo que não existe: o resultado vem com o rótulo vazio.'],
  resposta='count(count by (rota)(balcao_http_requests_total))',
  abrir=PROM,
  check={'pergunta': 'Quantas rotas diferentes o Balcão já atendeu?', 'q': 'count(count by (rota)(balcao_http_requests_total))', 'tol': 0})
E('o4', T, 2, 20, 'grafana', 'Painel novo: taxa de erros do Balcão',
  'Criar no Grafana um painel útil para o time, com unidade, limiar e título que respondem uma pergunta.',
  'Um painel bom responde uma pergunta de negócio ("os clientes estão recebendo erro?"), tem unidade certa e mostra o limite que importa. Taxa de erro é sempre razão: erros divididos por total. Número absoluto de erros engana quando o tráfego muda.',
  [P('Grafana → Dashboards → New → Add visualization → fonte Prometheus.'),
   P('Consulta (modo Code):', 'Erros 5xx por segundo divididos por todas as requisições por segundo. clamp_min evita divisão por zero de madrugada.', '100 * sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) / clamp_min(sum(rate(balcao_http_requests_total[2m])), 0.001)'),
   P('Em Standard options, unidade Percent (0-100); em Thresholds, vermelho a partir de 5.', 'O limiar desenha a linha que separa normal de problema. 5% é o mesmo número do alerta BalcaoErros5xx.'),
   P('Título: "Clientes recebendo erro (%)". Salve o dashboard como "Treino · erros Balcão".', 'Título que é pergunta ou afirmação de negócio é lido em 1 segundo num incidente.')],
  veja='Uma linha perto de 0% com a faixa vermelha em 5%.',
  erros=['Usar increase em vez de rate e o valor mudar com o zoom do gráfico.', 'Esquecer a unidade e o painel mostrar 0.002 em vez de 0,2%.'],
  alem='Ligue o incidente "Erro 500" e veja o painel subir. Depois duplique o painel e quebre por rota (sum by (rota)).',
  abrir={'r': 'Grafana', 'p': 3000, 'c': '/dashboard/new'})
E('o3', T, 3, 15, 'prometheus', 'Latência p95 do Balcão na mão',
  'Entender histogramas e percentis: por que p95 e não média.',
  'A média esconde o cliente que esperou 5 s. O p95 diz: 95% das requisições foram mais rápidas que isso. O Prometheus guarda latência em baldes (buckets): quantas requisições levaram até 0,05 s, até 0,1 s, até 0,25 s… O rótulo le ("less or equal") é o limite de cada balde. histogram_quantile estima o percentil a partir dos baldes.',
  [P('Veja os baldes:', 'Cada série é um balde, com le diferente. O balde le="+Inf" conta tudo.', 'balcao_http_request_duration_seconds_bucket{rota="/api/campaigns/me"}'),
   P('Taxa por balde, somando as rotas:', 'rate primeiro (são counters). sum by (le) junta as rotas mas mantém os baldes: o histogram_quantile precisa do le.', 'sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m]))'),
   P('O p95 em ms:', '× 1000 converte segundos em ms.', '1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))'),
   P('Compare com a média:', 'sum/count dá a média. Quase sempre bem menor que o p95: é a cauda que os clientes sentem.', '1000*sum(rate(balcao_http_request_duration_seconds_sum[2m]))/sum(rate(balcao_http_request_duration_seconds_count[2m]))')],
  veja='Um p95 abaixo de 200 ms em dia normal, bem maior que a mediana (p50, perto de 15 ms): poucos pedidos lentos puxam a cauda.',
  erros=['Tirar o le do by: histogram_quantile devolve vazio.', 'Fazer avg de p95 de várias rotas: percentil não se tira média.'],
  resposta='1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))',
  abrir=PROM)
E('o6', T, 3, 15, 'grafana', 'Explore: a rota mais lenta do Balcão',
  'Usar o Explore do Grafana para investigar sem montar painel.',
  'O Explore é o rascunho do Grafana: você testa consultas, compara séries e ajusta o período sem salvar nada. Na investigação, ele é mais rápido que criar painel.',
  [P('Grafana → Explore → fonte Prometheus.'),
   P('p95 por rota:', 'Agora by (le, rota): um percentil para cada rota.', 'histogram_quantile(0.95, sum by (le, rota)(rate(balcao_http_request_duration_seconds_bucket[5m])))'),
   P('Na legenda, clique no cabeçalho para ordenar pelo valor (ou use o modo tabela).', 'A campeã costuma ser o login (/api/auth/login): a senha é conferida com BCrypt, lento de propósito para dificultar quem tenta adivinhar senhas.'),
   P('Use Split (botão no topo) e ponha o tráfego por rota do outro lado.', 'Lenta e rara incomoda pouco; lenta e muito usada é prioridade.')],
  veja='Uma rota bem acima das outras.',
  erros=['Janela de 5m em rota com pouco tráfego dá buracos: aumente para 15m.'],
  abrir=GRAF_EXP)
E('o10', T, 3, 15, 'prometheus', 'Saturação: memória perto do limite e o tempo',
  'Medir saturação e comparar o agora com o passado (offset e funções over_time).',
  'Saturação é quão cheio está um recurso limitado. No Kubernetes, cada contêiner da API tem limite de memória: chegou nele, o processo é morto (OOMKilled). Comparar com ontem (offset) diz se o agora é anormal.',
  [P('Quanto do limite de memória cada pod da API usa:', 'Memória usada dividida pelo limite declarado no manifesto, vezes 100. kube_pod_container_resource_limits vem do kube-state-metrics, que lê os objetos do cluster.', '100 * sum by (pod)(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod=~"balcao-api.*"}) / sum by (pod)(kube_pod_container_resource_limits{namespace="balcao",container="api",resource="memory"})'),
   P('O pico dos últimos 30 minutos:', 'max_over_time pega o maior valor na janela. O [30m:1m] é uma subconsulta: avalia a expressão a cada minuto nos últimos 30.', 'max_over_time((100 * sum by (pod)(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod=~"balcao-api.*"}) / sum by (pod)(kube_pod_container_resource_limits{namespace="balcao",container="api",resource="memory"}))[30m:1m])'),
   P('Tráfego agora contra o mesmo horário de ontem:', 'offset 1d desloca a consulta 24 h para trás. A divisão dá a razão: 1,2 = 20% a mais que ontem. Nas primeiras 24 h do laboratório ainda não existe "ontem": o resultado vem vazio.', 'sum(rate(balcao_http_requests_total[10m])) / sum(rate(balcao_http_requests_total[10m] offset 1d))'),
   P('Pense: a 1,3 requisição por segundo, cada uma fazendo 3 consultas ao Mongo de 5 ms, quantas conexões com o banco ficam ocupadas ao mesmo tempo? E se cada consulta virar 1 s?', 'Lei de Little: ocupação = taxa × tempo. 1,3 × 3 × 0,005 ≈ 0,02 conexão. Com 1 s por consulta, ≈ 4. É por isso que banco lento enche filas: a taxa é a mesma, mas cada pedido fica preso muito mais tempo.')],
  veja='Uso de memória abaixo de 60% do limite e a razão de tráfego perto de 1.',
  erros=['Usar offset no lugar errado: ele vai dentro, colado no seletor, não no fim da expressão.', 'Dividir séries com rótulos diferentes sem o "sum by (pod)": o Prometheus não sabe casar uma com a outra.'],
  resposta='Ocupação = taxa × tempo: 1,3 × 3 × 0,005 ≈ 0,02; com 1 s por consulta, ≈ 4 conexões ocupadas.',
  abrir=PROM)
E('o11', T, 4, 20, 'prometheus', 'Recording rule: o p95 pré-calculado',
  'Criar uma regra de gravação para deixar consultas pesadas baratas e consistentes.',
  'Uma recording rule calcula uma expressão a cada intervalo e grava o resultado como métrica nova. Painéis e alertas passam a ler a série pronta: mais rápido, mais barato e todo mundo usa a mesma conta. Convenção de nome: nível:métrica:operação (ex.: balcao:p95_ms:2m).',
  [P(f'Abra o arquivo de regras: notepad {LAB}\\prometheus\\rules.yml', 'É o mesmo arquivo dos 16 alertas. Regras de gravação e de alerta convivem no mesmo grupo ou em grupos separados.'),
   P('Crie um grupo novo no fim do arquivo:', 'record é o nome da métrica nova; expr é a conta. Indentação de YAML com espaços, nunca TAB.', 'groups:\n  - name: gravacoes\n    interval: 30s\n    rules:\n      - record: balcao:p95_ms:2m\n        expr: 1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))'),
   P('Se o arquivo já começa com groups:, acrescente só o bloco "- name: gravacoes" dentro dele.', 'Dois "groups:" no mesmo arquivo é erro de YAML.'),
   P('Recarregue o Prometheus:', 'O reload relê prometheus.yml e as regras sem reiniciar. Se o YAML estiver errado, o Prometheus recusa e continua com as regras antigas.', 'curl.exe -X POST http://localhost:9090/-/reload'),
   P('Confira em Status → Rule health (ou /rules) e consulte a métrica nova:', 'A série aparece depois da primeira avaliação (30 s).', 'balcao:p95_ms:2m')],
  veja='A regra verde em /rules e a série balcao:p95_ms:2m com o mesmo valor do p95 do console.',
  erros=['TAB no YAML.', 'Esquecer o reload e achar que não funcionou.', 'Nome com hífen: métrica só aceita letras, números, _ e :.'],
  resposta='O bloco do passo 2, dentro de groups:, mais o reload.',
  alem='Troque o p95 do painel do Grafana que você fez para usar balcao:p95_ms:2m e compare a velocidade.',
  abrir={'r': 'Prometheus · Rules', 'p': 9090, 'c': '/rules'},
  check={'pergunta': 'Depois do reload: quantas séries balcao:p95_ms:2m existem? (1 = deu certo)', 'q': 'count(balcao:p95_ms:2m) or vector(0)', 'tol': 0})
E('o12', T, 4, 15, 'prometheus', 'Cardinalidade: o que pesa no Prometheus',
  'Saber quantas séries o Prometheus guarda, quem são as maiores e por que rótulo errado derruba o servidor.',
  'Cada combinação diferente de rótulos é uma série nova na memória. Um rótulo com valor livre (id de usuário, URL com parâmetro) cria milhares de séries: é a cardinalidade explodindo. No homelab o teto é de 2 GB e 30 dias, então isso importa.',
  [P('Total de séries ativas na memória:', 'A "head" é o bloco das últimas ~2 h, ainda em RAM.', 'prometheus_tsdb_head_series'),
   P('As 10 métricas com mais séries:', '__name__ é o rótulo especial com o nome da métrica. A consulta é pesada: rode uma vez, não ponha em painel.', 'topk(10, count by (__name__)({__name__=~".+"}))'),
   P('Abra Status → TSDB Status.', 'A mesma informação, calculada pelo próprio Prometheus, mais os rótulos com mais valores.'),
   P('Escolha a maior métrica e diga qual rótulo a faz crescer.', 'Quase sempre é um rótulo como le (baldes), core, route ou pod. Num serviço real, rótulo com id de usuário é o vilão clássico.')],
  veja='Algumas dezenas de milhares de séries; métricas de kube-state-metrics e de histogramas no topo.',
  erros=['Colocar a consulta {__name__=~".+"} num painel com atualização a cada 5 s.'],
  abrir=PROM,
  check={'pergunta': 'Quantas séries o Prometheus tem na memória agora? (±10%)', 'q': 'prometheus_tsdb_head_series', 'tol': 0.1, 'rel': True})
E('o13', T, 5, 25, 'prometheus', 'SLO: disponibilidade e error budget',
  'Definir um SLO para o Balcão, medir o SLI e calcular quanto erro ainda cabe no mês.',
  'SLI é a medida (porcentagem de requisições boas). SLO é a meta (ex.: 99,5% em 30 dias). Error budget é o erro que a meta permite: com 99,5%, 0,5% das requisições podem falhar. Gastou o budget, para de lançar novidade e cuida da confiabilidade. É como o Google decide entre velocidade e estabilidade.',
  [P('SLI do último dia (requisições boas / total):', 'Boa = não 5xx. increase em 1 dia dá os totais do período.', '100 * (1 - sum(increase(balcao_http_requests_total{status=~"5.."}[1d])) / sum(increase(balcao_http_requests_total[1d])))'),
   P('Quanto do budget de 1 dia foi gasto (SLO 99,5%):', 'Taxa de erro dividida pelo erro permitido (0,005). 0,4 = 40% do budget usado. Acima de 1, estourou.', '(sum(increase(balcao_http_requests_total{status=~"5.."}[1d])) / sum(increase(balcao_http_requests_total[1d]))) / 0.005'),
   P('Burn rate da última hora:', 'Burn rate 1 = gastando no ritmo exato da meta. 14,4 numa janela de 1 h = vai gastar 2% do budget do mês em 1 hora: é o limiar clássico de página urgente.', '(sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005'),
   P('Escreva o SLO do Balcão em 3 linhas: o que é requisição boa, a meta e a janela.', 'SLO bom é do ponto de vista do cliente: latência e erro do que ele usa, não CPU do servidor.')],
  veja='SLI acima de 99% em dia sem incidente; budget gasto perto de 0.',
  erros=['Contar 4xx como erro: 404 de cliente digitando errado não é falha do serviço.', 'SLO de 100%: não sobra budget para nada, nem para atualizar.'],
  resposta='Ex.: "99,5% das requisições da API do Balcão sem 5xx, em 30 dias corridos."',
  alem='Faça uma recording rule para o SLI de 5 min e um painel de budget restante no Grafana.',
  abrir=PROM,
  check={'pergunta': 'Qual o SLI de disponibilidade do Balcão no último dia, em %? (±0,5)', 'q': '100 * (1 - sum(increase(balcao_http_requests_total{status=~"5.."}[1d])) / sum(increase(balcao_http_requests_total[1d])))', 'tol': 0.5})
E('o14', T, 5, 25, 'grafana', 'Painel como código, com variáveis',
  'Fazer um dashboard reutilizável (variáveis) e versionável (JSON no git e provisionado).',
  'Painel feito na mão some quando o Grafana é recriado. Em empresa, dashboard é código: JSON no git, carregado pelo provisioning. Variáveis ($rota, $intervalo) fazem um painel servir para várias coisas sem duplicar.',
  [P('No seu dashboard "Treino · erros Balcão": Settings → Variables → New, tipo Query.', 'A variável vira uma lista no topo do painel.'),
   P('Consulta da variável:', 'label_values lista os valores de um rótulo. Marque Multi-value e Include All.', 'label_values(balcao_http_requests_total, rota)'),
   P('No painel, use a variável no filtro:', '=~ porque com Multi-value o Grafana monta uma regex com as rotas escolhidas.', '100 * sum(rate(balcao_http_requests_total{status=~"5..", rota=~"$rota"}[$__rate_interval])) / clamp_min(sum(rate(balcao_http_requests_total{rota=~"$rota"}[$__rate_interval])), 0.001)'),
   P('Settings → JSON Model: copie o JSON e salve no servidor em lab\\dashboards\\treino-erros.json.', '$__rate_interval é escolhido pelo Grafana conforme o zoom e o intervalo de coleta. Melhor que fixar [2m].'),
   P('Leia como o homelab provisiona dashboards em grafana\\provisioning e diga o que faltaria para o seu carregar sozinho.', 'Provisioning = o Grafana lê arquivos de uma pasta ao subir. É assim que os 15 dashboards do lab voltam depois de reinstalar.')],
  veja='O painel com a lista de rotas no topo, e o JSON salvo no servidor.',
  erros=['Usar = em vez de =~ com variável multi-valor.', 'Salvar o JSON com o uid de datasource da sua máquina: no lab use uid "prometheus".'],
  abrir={'r': 'Grafana', 'p': 3000, 'c': '/dashboards'})

# ───────────────────────── Logs ─────────────────────────
T = 'logs'
LOKI = {'r': 'Grafana · Explore (Loki)', 'p': 3000, 'c': '/explore'}
E('l1', T, 1, 10, 'grafana', 'Primeira busca de log',
  'Achar o log de um pod sem kubectl logs: escolher o fluxo pelo rótulo e ler a linha.',
  'O Loki indexa só os rótulos (job, namespace, app, pod…), não o texto. Toda consulta começa escolhendo fluxos pelo rótulo entre chaves {…}; depois você filtra o texto. Por isso o Loki é barato: ele não guarda um índice gigante de palavras.',
  [P('Grafana → Explore → fonte Loki, editor em Code.'),
   P('Escolha o fluxo da API do Balcão:', 'Entre chaves vai sempre rótulo. Aqui, todas as linhas que os pods da API escreveram (são 2 réplicas, então 2 fluxos).', '{namespace="balcao", app="balcao-api"}'),
   P('Abra uma linha que tenha "Audit" e leia: usuário, método, caminho, status e duração.', 'A API escreve uma linha de auditoria por requisição. Duration é o tempo que a API levou, em milissegundos.'),
   P('Veja os outros rótulos em Label browser: job, namespace, app, pod, container.', 'Rótulo bom tem poucos valores e descreve a origem. Conteúdo da linha nunca vira rótulo no índice.'),
   P('Transforme em número:', 'count_over_time conta as linhas numa janela. Com sum, vira um total só.', 'sum(count_over_time({namespace="balcao", app="balcao-api"}[5m]))')],
  veja='Linhas de auditoria chegando a cada segundo, vindas de 2 pods.',
  erros=['Tentar buscar só por texto, sem chaves: o LogQL exige um seletor de rótulo.'],
  resposta='sum(count_over_time({namespace="balcao", app="balcao-api"}[5m]))',
  alem=f'Ajuda: {LAB}\\lab\\loki\\LEIA-ME.md')
E('l2', T, 1, 15, 'grafana', 'Filtrar como um grep',
  'Usar os filtros de linha do LogQL para achar só o que interessa.',
  'Depois do seletor vêm os filtros de linha: |= contém, != não contém, |~ casa com regex, !~ não casa. Eles rodam em sequência, então ponha primeiro o que corta mais. É o jeito mais barato de buscar no Loki.',
  [P('Só os POST:', '|= é busca de texto simples, sensível a maiúsculas. No Balcão, POST é login e mensagem de chat.', '{namespace="balcao", app="balcao-api"} |= "Method: POST"'),
   P('Tirando o barulho:', 'O Kubernetes visita /health (readiness) e / (liveness) a cada poucos segundos para saber se o pod está bem. Essas linhas não são de cliente: tire-as.', '{namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" != "Path: / |"'),
   P('Só respostas 4xx e 5xx, com regex:', '|~ usa regex RE2. O padrão casa com "Status: " seguido de 4 ou 5 e mais dois dígitos.', '{namespace="balcao", app="balcao-api"} |~ "Status: (4|5)[0-9][0-9]"'),
   P('Conte os POST dos últimos 15 minutos:', 'Filtro de linha também funciona dentro do count_over_time.', 'sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: POST" [15m]))')],
  veja='Só as linhas que passam nos filtros; a contagem bate com o tráfego de escrita (logins e mensagens).',
  erros=['Esquecer de escapar as aspas dentro da string.', 'Regex pesada (.*algo.*) no lugar de |= simples.'],
  resposta='sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: POST" [15m]))')
E('l6', T, 2, 15, 'grafana', 'Logfmt da borda: o motivo de cada erro',
  'Ler log estruturado: transformar chave=valor em campos e filtrar por eles.',
  'Log estruturado (logfmt ou JSON) já vem com campos. O parser | logfmt transforma cada chave=valor em rótulo temporário, e aí você filtra por número (status >= 500) em vez de procurar texto. A borda do Balcão (o proxy na frente da API) escreve uma linha por 5xx e por requisição acima de 1 s, com rota, metodo, status, ms, versao e motivo.',
  [P('As linhas da borda, já quebradas em campos:', 'Abra uma linha: cada chave virou um campo clicável.', '{namespace="balcao", app="balcao-borda"} | logfmt'),
   P('Só erros de servidor:', 'Depois do parser, dá para comparar número. status >= 500 é mais seguro que procurar "500" no texto.', '{namespace="balcao", app="balcao-borda"} | logfmt | status >= 500'),
   P('Contagem por motivo na última hora:', 'O motivo diz o porquê. A métrica conta quantos; o log conta por quê.', 'sum by (motivo) (count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | motivo != "" [1h]))'),
   P('As lentas, por rota:', 'Se todas as rotas ficaram lentas juntas, o gargalo é comum a todas (o banco, por exemplo). Se é uma rota só, o problema é dela.', 'sum by (rota) (count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | ms > 1000 [15m]))')],
  veja='Em dia calmo, poucas ou nenhuma linha. Rode de novo durante um incidente e compare.',
  erros=['Filtrar status > "500" com aspas: vira comparação de texto.'],
  resposta='sum(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt [15m]))',
  alem='Ligue o incidente "Erro 500" e conte as linhas por motivo e por versao enquanto ele está ativo.',
  check={'pergunta': 'Quantas linhas estruturadas a borda escreveu nos últimos 15 minutos? (0 se nada)', 'q': 'sum(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt [15m])) or vector(0)', 'tol': 2, 'fonte': 'loki'})
E('l3', T, 3, 20, 'grafana', 'Do texto ao número: o parser pattern',
  'Quebrar uma linha sem estrutura em campos e calcular latência a partir do log.',
  'Quando o log não é logfmt nem JSON, o | pattern descreve o formato da linha: <nome> captura um campo, <_> ignora. Com o campo extraído, | unwrap transforma texto em número, e as funções _over_time calculam percentis, médias e máximos. É como ter métrica onde não tem.',
  [P('Descreva a linha de auditoria da API:', 'Cada <nome> vira um campo. O texto fixo (" | Status: ", "ms") precisa bater exatamente com a linha.', '{namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>`'),
   P('Filtre por campo:', 'Agora status é um campo; dá para comparar sem regex.', '{namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>` | status != "200"'),
   P('Contagem por status:', 'Capture só o que vai usar: menos campos, consulta mais leve.', 'sum by (status) (count_over_time({namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> | Status: <status> | <_>` [5m]))'),
   P('p95 do tempo de resposta pelo log, sem as sondas:', 'unwrap dur usa o valor do campo como número (aqui já em ms). quantile_over_time calcula o percentil na janela; max junta os 2 pods.', 'max(quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>` | unwrap dur [5m]))'),
   P('Compare com o p95 da métrica no console.', 'Log e métrica contam a mesma história por caminhos diferentes. A métrica é barata e precisa; o log serve quando não há métrica.')],
  veja='Um p95 em ms um pouco menor que o da métrica: a borda mede também o caminho até a API.',
  erros=['Um espaço a mais ou a menos no pattern e nada casa.', 'Deixar as sondas /health no cálculo: elas não são de cliente e puxam o percentil.'],
  resposta='max(quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>` | unwrap dur [5m]))')
E('l4', T, 3, 15, 'kubernetes', 'Log de pod que já morreu',
  'Ler log de pods pelo Loki, que guarda o que o kubectl logs perde quando o pod é recriado.',
  'O kubectl logs lê do nó, e só da vida atual do container (mais a anterior com --previous). Pod apagado ou recriado leva o log junto. O Alloy lê os pods pela API e manda para o Loki, que guarda 7 dias. É assim que se investiga o que aconteceu às 3 da manhã.',
  [P('Todos os pods do namespace balcao:', 'No Kubernetes os rótulos mudam: namespace, pod, container, app.', '{namespace="balcao"}'),
   P('Só avisos do Mongo:', 'O Mongo escreve JSON; "s":"W" é a severidade Warning.', '{namespace="balcao", container="mongodb"} |= "\\"s\\":\\"W\\""'),
   P(f'Compare no terminal:', 'Depois de um restart o kubectl só tem a vida anterior. O Loki tem todas.', 'kubectl -n balcao logs deploy/mongo-exporter --previous'),
   P('Quantos pods diferentes escreveram na última hora:', 'O sum by (pod) cria uma série por pod; o count conta as séries.', 'count(sum by (pod) (count_over_time({namespace="balcao"}[1h])))')],
  veja='Os pods do balcao (mongo, minio, exporter) com log; o --previous pode dar erro se o pod nunca reiniciou.',
  erros=['Procurar o pod pelo nome antigo: depois de recriado, o nome muda. Filtre por app ou container.'],
  resposta='count(sum by (pod) (count_over_time({namespace="balcao"}[1h])))')
E('l7', T, 4, 20, 'grafana', 'Log vira alerta',
  'Criar uma regra de alerta no Grafana a partir de uma consulta LogQL.',
  'Às vezes o sinal só existe no log (uma mensagem de erro específica, um "timeout" de terceiro). O Grafana avalia uma consulta LogQL métrica (count_over_time, rate) como avalia uma do Prometheus e dispara quando passa do limiar.',
  [P('Grafana → Alerting → Alert rules → New alert rule. Fonte: Loki.'),
   P('Consulta (modo Code):', 'Uma métrica a partir do log: erros de servidor por minuto na API do Balcão.', 'sum(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | status >= 500 [1m]))'),
   P('Expressions: Reduce (Last) e Threshold acima de 5.', 'O Grafana reduz a série a um número e compara com o limiar.'),
   P('Pending period: 2m. Pasta "Treino", grupo "logs", avaliação a cada 1m.', 'Pending = quanto tempo a condição precisa durar antes de disparar. Evita alarme por um pico de 10 s.'),
   P('Salve e ligue o incidente "Erro 500" para ver a regra ir para Pending e Firing.', 'Se não houver contact point configurado, o alerta dispara mas não avisa ninguém: o mesmo problema do Prometheus sem Alertmanager.')],
  veja='A regra Normal em dia calmo e Firing durante o incidente.',
  erros=['Usar consulta de log (sem count_over_time) numa regra: alerta precisa de número.'],
  abrir={'r': 'Grafana · Alerting', 'p': 3000, 'c': '/alerting/list'})
E('l5', T, 4, 25, 'grafana', 'Cortar ruído no Alloy',
  'Achar quem mais escreve à toa e descartar o ruído na coleta, antes de chegar ao Loki.',
  'Log também custa: disco, memória e tempo de busca. O lugar mais barato de cortar ruído é na coleta. No Alloy, um stage.match com action "drop" descarta as linhas que casam com um seletor LogQL antes de enviar.',
  [P('Quem mais escreve:', 'topk em cima das contagens por contêiner.', 'topk(5, sum by (container) (count_over_time({job=~".+"}[5m])))'),
   P('Veja o campeão de ruído:', 'É um healthcheck de MongoDB abrindo e fechando conexão a cada 5 s (o contêiner ruido-mongodb imita um). Útil para ninguém.', '{container="ruido-mongodb"} |~ "Connection (accepted|ended)"'),
   P(f'No servidor: notepad {LAB}\\alloy\\config.alloy', 'A pasta do Alloy é montada inteira no contêiner: editou, recarrega.'),
   P('Dentro de loki.process "limpa", crie um stage.match com o seletor acima (aspas escapadas com \\") e action = "drop".', 'stage.match aplica os estágios de dentro só nas linhas que casam. Com action "drop", a linha some ali.'),
   P('Recarregue (tem que responder "config reloaded"):', 'Erro de sintaxe aparece na resposta e o Alloy mantém a config antiga.', 'curl.exe -X POST http://localhost:12345/-/reload'),
   P('Abra http://localhost:12345, componente loki.process.limpa, e espere 2 minutos.')],
  veja='Zero linhas "Connection ended" do ruido-mongodb nos últimos 2 minutos.',
  erros=['Cortar com regex larga demais e perder log útil do Mongo.', 'Editar o arquivo e esquecer o reload.'],
  resposta=f'Gabarito em {LAB}\\lab\\loki\\gabarito\\l5-trecho.alloy')
E('l8', T, 5, 25, 'grafana', 'Métrica e log no mesmo painel',
  'Montar o painel de investigação: o gráfico mostra quando, o log mostra por quê, no mesmo período.',
  'Na investigação você vai e volta entre "quando piorou" (métrica) e "o que estava acontecendo" (log). Num dashboard com os dois, mudar o período muda os dois juntos. Data links levam do ponto do gráfico para o Explore já filtrado.',
  [P('Dashboard novo. Painel 1 (Prometheus): p95 do Balcão por rota.', 'Se fez o o11, use balcao:p95_ms:2m.'),
   P('Painel 2 (Loki), visualização Logs:', 'O painel de logs respeita o período do dashboard.', '{namespace="balcao", app="balcao-borda"} | logfmt | status >= 500 or ms > 1000'),
   P('Se a linha acima der erro, use dois filtros separados.', 'No LogQL, "or" só funciona entre comparações de campo depois do parser, não entre seletores inteiros.'),
   P('No painel 1: Data links → link para o Explore do Loki com ${__from} e ${__to}.', 'Clicar num pico abre os logs daquele intervalo exato.'),
   P('Ligue o incidente "Checkout lento" e investigue só pelo painel.', 'Se você achou a consulta lenta sem abrir outra tela, o painel está bom.')],
  veja='Os picos do gráfico coincidindo com as linhas de erro e de lentidão no painel de logs.',
  erros=['Painéis com períodos diferentes (time shift): a correlação some.'],
  abrir={'r': 'Grafana', 'p': 3000, 'c': '/dashboard/new'})

# ───────────────────────── Kubernetes ─────────────────────────
T = 'kubernetes'
E('k1', T, 1, 10, 'kubernetes', 'Raio-x do cluster',
  'Saber o que roda no cluster: namespaces, pods e em que nó.',
  'Namespace é uma pasta lógica do cluster (balcao, tf-lab, kube-system). Pod é a menor unidade que o Kubernetes roda: um ou mais containers que sobem e morrem juntos. Quase nunca você cria pod direto: um Deployment ou StatefulSet cria e mantém os pods.',
  [P('Abra um PowerShell (ou o terminal do Atlas, ›_).', 'O kubectl do Docker Desktop já vem configurado para o cluster dele (contexto docker-desktop).'),
   P('Os namespaces:', 'kube-system é do próprio Kubernetes; balcao, tf-lab e monitoring são do homelab.', 'kubectl get ns'),
   P('Todos os pods, com o nó e o IP:', '-A = todos os namespaces; -o wide mostra nó e IP. READY 1/1 = containers prontos / total.', 'kubectl get pods -A -o wide'),
   P('Quem cria os pods do balcao:', 'Deployment para apps sem estado, StatefulSet para banco (nome e disco fixos).', 'kubectl -n balcao get deploy,statefulset')],
  veja='Um nó só (docker-desktop) e todos os pods Running com READY completo.',
  erros=['Esquecer o -n e achar que o namespace está vazio (o padrão é default).'],
  resposta='sum(kube_pod_status_ready{condition="true"}) conta os pods prontos.')
E('k4', T, 1, 10, 'kubernetes', 'Quem come memória no cluster',
  'Usar o metrics-server para ver consumo de CPU e memória por pod.',
  'O metrics-server coleta o uso atual de CPU e memória de cada pod a cada ~15 s. É o que o kubectl top e o autoscaler usam. CPU aparece em millicores: 1000m = 1 núcleo.',
  [P('O nó:', 'Uso total e porcentagem do que o nó tem.', 'kubectl top nodes'),
   P('Os pods, do que mais usa memória para o que menos:', '--sort-by=memory ordena. Repare no Mongo e no MinIO.', 'kubectl top pods -A --sort-by=memory'),
   P('Compare com o card Kubernetes do console do homelab.', 'O console lê o mesmo dado pelo Prometheus (kube-state-metrics e metrics-server).')],
  veja='Uma lista com o Mongo do balcao entre os primeiros.',
  erros=['Ler 250m como 250 MB: m em CPU é milicore; memória vem em Mi.'])
E('k7', T, 1, 15, 'kubernetes', 'Anatomia de um pod: describe e YAML',
  'Ler a ficha completa de um pod e achar imagem, estado, eventos e recursos.',
  'kubectl describe é o raio-x legível: imagem, estado de cada container, probes, volumes e, no fim, os eventos (o histórico recente do que aconteceu com o pod). kubectl get -o yaml é a verdade crua que o cluster guarda.',
  [P('Pegue o nome do pod do exportador:', '-l filtra por rótulo (label). Pods de um Deployment herdam os rótulos do template.', 'kubectl -n balcao get pods -l app=mongo-exporter'),
   P('A ficha completa:', 'Leia de cima para baixo: Image, State, Ready, Restart Count, Limits/Requests, Liveness/Readiness e Events.', 'kubectl -n balcao describe pod -l app=mongo-exporter'),
   P('O YAML do Deployment:', 'spec = o que você pediu; status = o que o cluster conseguiu. Toda a lógica do Kubernetes é fazer status alcançar spec.', 'kubectl -n balcao get deploy mongo-exporter -o yaml'),
   P('Só a imagem, com jsonpath:', 'jsonpath extrai um campo. Útil em script.', 'kubectl -n balcao get deploy mongo-exporter -o jsonpath="{.spec.template.spec.containers[0].image}"')],
  veja='Os eventos no fim do describe (pode estar vazio se nada aconteceu na última hora).',
  erros=['Editar o pod direto: o Deployment recria do template e sua mudança some. Mude o Deployment.'],
  check={'pergunta': 'Quantos pods existem no namespace balcao?', 'q': 'count(kube_pod_info{namespace="balcao"})', 'tol': 0})
E('k6', T, 2, 10, 'kubernetes', 'Eventos do cluster',
  'Ler os eventos recentes e separar ruído de problema.',
  'Eventos são o diário do cluster: pod agendado, imagem baixada, probe falhou, container morto por memória. Duram cerca de 1 hora. Type Warning é o que merece olhar.',
  [P('Os 20 mais recentes:', 'Ordenados pelo último acontecimento. Select-Object -Last porque o servidor é PowerShell.', 'kubectl get events -A --sort-by=.lastTimestamp | Select-Object -Last 20'),
   P('Só avisos:', '--field-selector filtra no servidor, mais leve que filtrar depois.', 'kubectl get events -A --field-selector type=Warning'),
   P('Para cada aviso, diga se é ruído ou problema.', 'Unhealthy de probe que passou logo depois é ruído; BackOff, OOMKilled e FailedScheduling quase sempre são problema.')],
  veja='Poucos ou nenhum Warning em dia calmo; durante um incidente de cluster, vários.',
  erros=['Achar que evento é log da aplicação: é o que o Kubernetes fez com o pod, não o que o app escreveu.'])
E('k3', T, 2, 15, 'kubernetes', 'Escalar e voltar um deployment',
  'Mudar o número de réplicas e ver o controlador trabalhar.',
  'O Deployment guarda quantas réplicas você quer. O controlador compara com quantas existem e cria ou apaga pods até bater. É o laço de reconciliação, a ideia central do Kubernetes.',
  [P('Peça 2 réplicas:', 'Você mudou o spec. O controlador vê a diferença e cria um pod.', 'kubectl -n balcao scale deploy/mongo-exporter --replicas=2'),
   P('Assista ao vivo (Ctrl+C para sair):', '-w (watch) mostra cada mudança: Pending → ContainerCreating → Running.', 'kubectl -n balcao get pods -l app=mongo-exporter -w'),
   P('Veja no Prometheus:', 'Réplicas disponíveis subindo para 2.', 'kube_deployment_status_replicas_available{namespace="balcao",deployment="mongo-exporter"}'),
   P('Volte para 1:', 'O controlador apaga o pod mais novo. Sempre volte ao estado original no lab.', 'kubectl -n balcao scale deploy/mongo-exporter --replicas=1')],
  veja='Dois pods Running por um tempo e depois um só.',
  erros=['Apagar o pod na mão achando que diminui as réplicas: o controlador recria na hora.'],
  abrir=PROM)
E('k2', T, 3, 15, 'kubernetes', 'Quem reiniciou mais, e por quê',
  'Achar o container que mais reinicia e ler o motivo da última morte.',
  'Reinício alto é sintoma: o processo morreu (erro, falta de memória) ou a liveness probe mandou reiniciar. O describe mostra o Last State com o Reason (Error, OOMKilled, Completed) e o código de saída: 137 = morto por sinal (memória), 1 = erro do app.',
  [P('Ordene os pods por reinícios:', 'O caminho aponta o contador do primeiro container de cada pod.', "kubectl get pods -A --sort-by='.status.containerStatuses[0].restartCount'"),
   P('No último da lista, leia Last State, Reason e Exit Code:', 'É a causa da morte anterior.', 'kubectl describe pod <pod> -n <ns>'),
   P('Leia o log da vida anterior:', '--previous mostra o que o container escreveu antes de morrer. É onde está a mensagem de erro.', 'kubectl logs <pod> -n <ns> --previous'),
   P('Conte os reinícios somados pelo Prometheus:', 'Esse contador não zera quando o pod reinicia; só quando o pod é recriado.', 'sum(kube_pod_container_status_restarts_total)')],
  veja='Um pod do sistema ou do balcao com alguns reinícios antigos, quase sempre de quando a máquina reiniciou.',
  erros=['Olhar só o log atual: a causa está na vida anterior (--previous).'])
E('k8', T, 3, 20, 'kubernetes', 'Probes: liveness x readiness',
  'Entender como o Kubernetes decide se um container está vivo e se pode receber tráfego.',
  'Readiness pergunta "pode receber tráfego?": se falha, o pod sai do Service mas continua vivo. Liveness pergunta "está travado?": se falha, o container é reiniciado. Startup protege apps que demoram a subir. Probe mal configurada reinicia app saudável ou manda tráfego para app que não está pronto.',
  [P('Veja as probes do Mongo do balcao:', 'Procure Liveness e Readiness: tipo (exec, http, tcp), delay, timeout, período e falhas permitidas.', 'kubectl -n balcao describe statefulset'),
   P('Leia o detalhe em YAML:', 'timeoutSeconds: quanto a probe espera. No Mongo precisou ser 10: com o notebook carregado, 1 s não bastava e ele reiniciava à toa.', 'kubectl -n balcao get statefulset -o yaml'),
   P('Ache nos eventos se alguma probe falhou:', 'Unhealthy = probe falhou. Se vem seguido de Killing, foi a liveness.', 'kubectl get events -A --field-selector reason=Unhealthy'),
   P('Responda: um banco lento deve falhar a readiness ou a liveness?', 'Readiness. Lentidão não se cura reiniciando; reiniciar um banco piora tudo.')],
  veja='Probes com timeout generoso no Mongo e, se houver, eventos Unhealthy antigos.',
  erros=['Liveness que testa dependência externa (o banco): o banco cai e todos os apps reiniciam em cascata.'],
  resposta='Readiness: tira o pod do tráfego sem matar. Liveness só para travamento de verdade.')
E('k9', T, 3, 15, 'kubernetes', 'Requests, limits e QoS',
  'Ler quanto cada pod reserva e quanto pode usar, e o que acontece quando passa.',
  'Request é a reserva: o agendador só põe o pod num nó com aquela folga. Limit é o teto: passou da memória, o container é morto (OOMKilled); passou da CPU, ele é freado (throttling). A combinação dá a classe de QoS: Guaranteed, Burstable ou BestEffort (o primeiro a ser despejado).',
  [P('Quanto o nó tem reservado:', 'Allocated resources mostra a soma dos requests e limits contra a capacidade.', 'kubectl describe node docker-desktop'),
   P('Requests e limits de cada pod do balcao:', 'custom-columns monta uma tabela com os campos que você escolher.', 'kubectl -n balcao get pods -o custom-columns=POD:.metadata.name,REQ_MEM:.spec.containers[*].resources.requests.memory,LIM_MEM:.spec.containers[*].resources.limits.memory,QOS:.status.qosClass'),
   P('Pelo Prometheus, o teto de memória somado do balcao:', 'kube-state-metrics expõe os limits de cada container.', 'sum(kube_pod_container_resource_limits{namespace="balcao",resource="memory"}) / 1e6'),
   P('Veja o LimitRange e a cota do tf-lab:', 'Cota limita o namespace inteiro; LimitRange põe padrão em container sem limite.', 'kubectl -n tf-lab describe quota,limitrange')],
  veja='Pods Burstable no balcao e a cota do tf-lab com 4 pods e 256 Mi.',
  erros=['Limit de CPU muito baixo e o app ficar lento sem nenhum erro (é o throttling).'],
  check={'pergunta': 'Quantos MB de limite de memória os pods do balcao somam? (±5%)', 'q': 'sum(kube_pod_container_resource_limits{namespace="balcao",resource="memory"}) / 1e6', 'tol': 0.05, 'rel': True})
E('k5', T, 4, 20, 'kubernetes', 'Volumes e o MinIO',
  'Entender PVC, PV e StorageClass: onde os dados moram quando o pod morre.',
  'Pod é descartável; dado não. O PVC é o pedido de disco ("quero 1 Gi"); o PV é o disco de verdade; a StorageClass é quem cria o PV sob demanda. No Docker Desktop a StorageClass hostpath cria uma pasta dentro da VM do Docker.',
  [P('Os pedidos de disco:', 'STATUS Bound = o pedido foi atendido por um PV.', 'kubectl get pvc -A'),
   P('Detalhe do pedido do MinIO:', 'Volume = o PV ligado; StorageClass = quem criou.', 'kubectl describe pvc -n balcao <nome>'),
   P('Os discos e quem os cria:', 'Reclaim Policy Delete = apagar o PVC apaga o dado. Retain = o dado fica.', 'kubectl get pv; kubectl get storageclass'),
   P('Explique em uma frase onde os dados do MinIO ficam no disco.', 'Numa pasta hostpath dentro da VM do Docker Desktop, não no C: do Windows direto.')],
  veja='PVCs Bound no balcao, StorageClass hostpath (padrão).',
  erros=['Apagar o PVC para "limpar" e perder o dado (Reclaim Policy Delete).'])
E('k10', T, 4, 15, 'kubernetes', 'RBAC: o que o Atlas pode e não pode',
  'Ler e testar permissões no Kubernetes com Role, RoleBinding e kubectl auth can-i.',
  'RBAC dá a cada identidade (usuário ou ServiceAccount) só o que ela precisa. Role lista verbos (get, list, patch, delete) sobre recursos num namespace; RoleBinding liga a Role a alguém. O Atlas tem a conta atlas no balcao: lê pods e logs e só altera o deployment mongo-exporter.',
  [P('A Role do Atlas:', 'Leia rules: apiGroups, resources, resourceNames e verbs.', 'kubectl -n balcao get role atlas-treino -o yaml'),
   P('O Atlas pode apagar pod?', '--as finge ser outra identidade. Deve responder no.', 'kubectl auth can-i delete pods -n balcao --as=system:serviceaccount:balcao:atlas'),
   P('Pode escalar o mongo-exporter?', 'resourceNames restringe a um objeto só. Deve responder yes.', 'kubectl auth can-i patch deployment/mongo-exporter -n balcao --as=system:serviceaccount:balcao:atlas'),
   P('E em outro namespace?', 'Role vale só no namespace dela. Deve responder no.', 'kubectl auth can-i get pods -n kube-system --as=system:serviceaccount:balcao:atlas'),
   P('Liste tudo o que ele pode no balcao:', 'Útil para auditoria.', 'kubectl auth can-i --list -n balcao --as=system:serviceaccount:balcao:atlas')],
  veja='no, yes, no, e uma lista curta de permissões.',
  erros=['Dar ClusterRole cluster-admin para "funcionar logo": é a porta aberta clássica.'])
E('k11', T, 4, 15, 'kubernetes', 'Rollout, histórico e rollback',
  'Atualizar um Deployment sem derrubar nada e voltar uma revisão quando der errado.',
  'Rolling update troca os pods aos poucos: sobe um novo, espera ficar pronto, derruba um antigo. Cada mudança no template vira uma revisão (um ReplicaSet). rollout undo volta para a anterior em segundos. É o botão de pânico mais usado em produção.',
  [P('Force uma revisão nova sem mudar a imagem:', 'restart muda uma anotação no template: o Kubernetes recria os pods com rolling update.', 'kubectl -n balcao rollout restart deploy/mongo-exporter'),
   P('Acompanhe até terminar:', 'rollout status espera o rollout acabar ou falhar. Ótimo em pipeline.', 'kubectl -n balcao rollout status deploy/mongo-exporter'),
   P('Veja o histórico e os ReplicaSets:', 'Cada revisão é um ReplicaSet; os antigos ficam com 0 réplicas para permitir o undo.', 'kubectl -n balcao rollout history deploy/mongo-exporter; kubectl -n balcao get rs'),
   P('Volte para a revisão anterior:', 'undo sem --to-revision volta uma. Com --to-revision=N, vai direto para a N.', 'kubectl -n balcao rollout undo deploy/mongo-exporter')],
  veja='Um pod novo substituindo o antigo sem o alvo do Prometheus cair.',
  erros=['Fazer kubectl edit e não anotar o motivo: use kubectl annotate deploy/x kubernetes.io/change-cause="motivo" para o histórico ficar legível.'])
E('k12', T, 5, 25, 'kubernetes', 'Manifesto do zero, pronto para produção',
  'Escrever um Deployment + Service com probes, recursos e segurança, e validar no servidor antes de aplicar.',
  'Um manifesto "pronto para produção" tem: réplicas, rótulos coerentes, requests e limits, readiness e liveness, securityContext sem root e um Service. --dry-run=server manda o manifesto para a API validar (inclusive cota e LimitRange) sem criar nada.',
  [P(f'No servidor, crie {LAB}\\lab\\k8s-treino\\web.yaml com um Deployment nginx:alpine de 1 réplica no namespace tf-lab.', 'Use labels app: treino-web no metadata, no selector e no template: o selector precisa casar com os rótulos do template.'),
   P('Acrescente resources (requests 16Mi/10m, limits 48Mi/100m), readinessProbe e livenessProbe httpGet na porta 80.', 'A cota do tf-lab é pequena (4 pods, 256 Mi): sem limits o pod é recusado.'),
   P('Acrescente um Service ClusterIP na porta 80 e valide:', 'O servidor confere tudo, inclusive a cota, e responde "created (server dry run)".', 'kubectl apply -f web.yaml --dry-run=server'),
   P('Aplique, teste e apague:', 'port-forward abre um túnel da sua máquina até o Service. Apague no fim: o lab tem pouca memória.', 'kubectl apply -f web.yaml; kubectl -n tf-lab port-forward svc/treino-web 8099:80; kubectl delete -f web.yaml')],
  veja='"created (server dry run)" e depois o nginx respondendo em http://localhost:8099 no servidor.',
  erros=['selector diferente dos labels do template: a API recusa.', 'Esquecer limits e bater na cota.'],
  resposta='Deployment com selector.matchLabels = template.metadata.labels = {app: treino-web}, resources, probes httpGet / porta 80, e Service com o mesmo selector.')
E('k13', T, 5, 20, 'kubernetes', 'Depurar sem shell: kubectl debug',
  'Investigar um container que não tem shell nem ferramentas, sem mudar a imagem.',
  'Imagens de produção costumam ser mínimas (distroless): sem sh, sem curl. O kubectl debug injeta um container efêmero com ferramentas no mesmo pod, compartilhando a rede e (com --target) os processos do container alvo.',
  [P('Tente entrar no exportador:', 'Provavelmente falha: a imagem não tem shell.', 'kubectl -n balcao exec -it deploy/mongo-exporter -- sh'),
   P('Pegue o nome do pod e injete um container de depuração:', '--target compartilha os processos com o container alvo (no mongo-exporter ele se chama exporter).', 'kubectl -n balcao debug -it <pod> --image=busybox:1.36 --target=exporter'),
   P('Dentro, veja os processos e teste a porta das métricas:', 'ps mostra o processo do exportador; wget confere se as métricas respondem de dentro do pod.', 'ps; wget -qO- localhost:9216/metrics | head'),
   P('Saia com exit. O container efêmero fica registrado no pod até ele ser recriado.', 'Containers efêmeros não podem ser removidos; um rollout restart limpa.')],
  veja='A lista de processos do exportador e as primeiras linhas de métrica.',
  erros=['Usar exec com imagem distroless e concluir que "não dá para ver nada".'])

# ───────────────────────── Incidentes ─────────────────────────
T = 'incidentes'
E('i1', T, 1, 10, 'grafana', 'Os 4 sinais de ouro do Balcão',
  'Ler latência, tráfego, erros e saturação do Balcão em 5 minutos e escrever o status.',
  'Os 4 sinais de ouro (Google SRE) bastam para saber se um serviço vai bem: latência (quanto demora), tráfego (quanto pedem), erros (quanto falha) e saturação (quão cheio está o recurso que acaba primeiro). Num incidente, é a primeira olhada.',
  [P('Latência: p95 do Balcão (card do console ou Grafana).', 'Normal: abaixo de 200 ms. Acima de 800 ms, o cliente sente.', '1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))'),
   P('Tráfego: requisições por segundo.', 'Queda brusca de tráfego também é incidente: pode ser que ninguém esteja conseguindo chegar.', 'sum(rate(balcao_http_requests_total[2m]))'),
   P('Erros: porcentagem de 5xx.', '0% é o normal aqui.', '100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)'),
   P('Saturação: réplicas da API prontas para atender (o normal é 2).', 'No Balcão, o que acaba primeiro é réplica pronta: com 0, a borda não tem para onde mandar ninguém.', 'sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="balcao-api"})'),
   P('Escreva uma linha de status como se fosse para o time.', 'Ex.: "Balcão normal: p95 40 ms, 1,2 req/s, 0% de erro, 2/2 réplicas."')],
  veja='Os 4 números e uma linha de status curta.',
  erros=['Olhar CPU do servidor primeiro: é causa possível, não sintoma do cliente.'],
  abrir={'r': 'Grafana', 'p': 3000, 'c': '/dashboards'})
E('i4', T, 1, 15, 'prometheus', 'Alertas: firing x pending',
  'Entender o ciclo de vida de um alerta no Prometheus.',
  'Uma regra de alerta é uma consulta avaliada a cada intervalo. Se devolve resultado, o alerta vai para pending. Se continua devolvendo durante todo o "for", vira firing. Se para de devolver, volta a inactive. O for existe para não acordar ninguém por um pico de 10 segundos.',
  [P('Abra Prometheus → Alerts.', 'São as 16 regras do homelab, agrupadas por arquivo e grupo.'),
   P('Abra a regra BalcaoErros5xx e leia expr, for e labels.', 'expr é a condição; for é quanto tempo precisa durar; labels (severity) dizem a gravidade.'),
   P('Copie a expr para a aba Query e rode.', 'Se a consulta não devolve nada agora, o alerta está inactive.'),
   P('Explique com suas palavras a diferença entre inactive, pending e firing.', 'Pending é "estou desconfiado"; firing é "tenho certeza, avise alguém".'),
   P('Veja a métrica especial ALERTS:', 'Todo alerta pending ou firing vira uma série ALERTS com o rótulo alertstate.', 'ALERTS')],
  veja='As regras quase todas verdes (inactive) e ALERTS vazio ou com poucos.',
  erros=['Achar que firing manda notificação sozinho: quem entrega é o Alertmanager, e o homelab ainda não tem um.'],
  resposta='inactive: condição falsa. pending: verdadeira há menos tempo que o for. firing: verdadeira por todo o for.',
  abrir={'r': 'Prometheus · Alerts', 'p': 9090, 'c': '/alerts'})
E('i3', T, 2, 20, 'kubernetes', 'Logs em incidente, rápido',
  'Filtrar logs de um pod no terminal sem se afogar.',
  'No incidente, log é para responder uma pergunta, não para ler tudo. Limite pelo tempo (--since), pelo tamanho (--tail) e filtre pelo que interessa. Para histórico mais longo ou vários pods, o Loki é melhor.',
  [P('Os 500 dos últimos 10 minutos na borda:', '--since corta pelo tempo; deploy/balcao-borda escolhe o pod do Deployment sozinho; Select-String é o grep do PowerShell.', 'kubectl -n balcao logs deploy/balcao-borda --since=10m | Select-String "status=500"'),
   P('Acompanhar ao vivo as últimas 20 linhas da API (Ctrl+C para sair):', '-f segue o log como tail -f. Com 2 réplicas, -l app=balcao-api pega as duas.', 'kubectl -n balcao logs -l app=balcao-api --tail=20 -f'),
   P('Contar linhas, sem ler:', '.Count conta. Contar antes de ler mostra o tamanho do problema.', '(kubectl -n balcao logs deploy/balcao-borda --since=10m | Select-String "status=500").Count'),
   P('Escreva qual comando você usaria primeiro num incidente real e por quê.', 'Resposta boa: contar e quebrar por tipo antes de ler linha por linha.')],
  veja='Nenhuma linha em dia calmo; muitas durante o incidente "Erro 500".',
  erros=['kubectl logs sem --since nem --tail num pod antigo: despeja horas de log no terminal.'])
E('i5', T, 2, 15, 'docker', 'Recursos por container',
  'Achar o container que mais gasta CPU e memória.',
  'docker stats mostra CPU, memória, rede e disco de cada container agora. No Docker Desktop, o cAdvisor só vê a raiz; por isso o consumo por container no homelab vem do Zabbix (template Docker) e do próprio docker stats.',
  [P(f'No terminal, uma foto do momento:', '--no-stream tira uma leitura e sai. Sem ele, fica atualizando.', 'docker stats --no-stream --format "table {{.Name}}\\t{{.CPUPerc}}\\t{{.MemUsage}}"'),
   P('Quem é o maior consumidor de CPU? E de memória?', 'CPU acima de 100% é possível: 100% = um núcleo inteiro.'),
   P('Confirme no Portainer → Containers → Stats.', 'O Portainer mostra o mesmo dado em gráfico, por container.')],
  veja='O Mongo do Balcão, o Prometheus e o Zabbix entre os primeiros. Os pods do Kubernetes aparecem com nomes k8s_….',
  erros=['Comparar MemUsage com o limite errado: a segunda coluna (LIMIT) é o teto do container, não da máquina.'],
  abrir={'r': 'Portainer', 'p': 9000, 'c': ''})
E('i6', T, 2, 15, 'grafana', 'Pós-mortem em 10 linhas',
  'Escrever o pós-mortem do último incidente que você resolveu, sem culpados.',
  'Pós-mortem é o registro do que aconteceu e do que muda para não repetir. A regra é ser sem culpa (blameless): o problema é o sistema que deixou a falha acontecer, não a pessoa. As ações precisam ter dono e data.',
  [P('Resumo em uma frase: o que o cliente sentiu e por quanto tempo.'),
   P('Linha do tempo: início, detecção, diagnóstico, mitigação, fim.', 'O intervalo entre início e detecção é o MTTD; entre início e fim, o MTTR.'),
   P('Causa raiz e fatores que contribuíram.', 'Pergunte "por quê?" até chegar em algo que dá para mudar (os 5 porquês).'),
   P('O alerta pegou? Se não, por quê.'),
   P('Duas ações, cada uma com dono e prazo.', 'Ação vaga ("ter mais cuidado") não conta. Boa: "alerta de pool > 10 por 2 min, Ana, sexta".')],
  veja='Um texto de 10 linhas que outra pessoa entende sem ter estado lá.',
  erros=['Parar no primeiro porquê ("o banco ficou lento").', 'Ação sem dono.'])
E('i7', T, 3, 15, 'prometheus', 'Triagem em 5 minutos: RED e USE',
  'Ter um roteiro fixo para os primeiros minutos de qualquer incidente.',
  'RED olha o serviço de fora: Rate (tráfego), Errors, Duration (latência). USE olha cada recurso: Utilization, Saturation, Errors. Começa pelo RED (o cliente está sofrendo?) e desce para o USE (qual recurso acabou?). Com roteiro, você não fica perdido olhando 30 painéis.',
  [P('RED do Balcão: tráfego, % de erro e p95.', 'Responde: tem incidente? Quão grande?'),
   P('USE da máquina: CPU, memória e disco do notebook.', 'O notebook tem 2 núcleos: CPU alta afeta tudo ao mesmo tempo.', '100*(1-avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))'),
   P('USE do banco: conexões abertas no Mongo do laboratório e se ele está de pé.', 'Conexões subindo sem o tráfego subir = consultas demorando para devolver a conexão.', 'max(mongodb_ss_connections{job="k8s-balcao-mongodb",conn_type="current"})'),
   P('Alvos fora do Prometheus:', 'Monitor caído é ponto cego: confira antes de confiar nos painéis.', 'count(up == 0) or vector(0)'),
   P('Escreva o roteiro em 6 linhas num arquivo seu (lab\\runbooks\\triagem.md).', 'Esse arquivo vira o começo de todo runbook.')],
  veja='Um roteiro curto que você consegue repetir de cabeça.',
  erros=['Pular o RED e mergulhar no recurso que você conhece melhor.'])
E('i2', T, 3, 15, 'mongodb', 'Quem está no banco agora',
  'Ver as conexões e as operações em andamento no MongoDB.',
  'Cada cliente do Mongo abre conexões; cada pedido vira uma operação. currentOp mostra o que está rodando agora e há quanto tempo. Operação parada há segundos num sistema de milissegundos é o sinal de problema: consulta sem índice, lock ou rede lenta até o banco.',
  [P('Quantas conexões o Mongo do laboratório tem:', 'current = abertas agora; available = quantas ainda cabem. O kubectl exec roda o mongosh dentro do pod do banco.', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.serverStatus().connections"'),
   P('As operações em andamento:', 'secs_running = há quanto tempo. Em dia calmo, quase nada aparece: as operações terminam em milissegundos.', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.currentOp({active:true}).inprog.filter(o=>o.ns).map(o=>[o.op,o.ns,o.secs_running])"'),
   P('O mesmo número pelo Prometheus:', 'O exportador do Mongo traduz o serverStatus em métricas.', 'mongodb_ss_connections{job="k8s-balcao-mongodb",conn_type="current"}'),
   P('Responda: se as conexões sobem e o tráfego não, o que isso indica?')],
  veja='Algumas conexões abertas (as das 2 réplicas da API e a do exportador) e nenhuma operação longa.',
  erros=['Matar operação com db.killOp sem saber o que ela faz.'],
  resposta='Cada pedido segura a conexão por mais tempo: o banco (ou o caminho até ele) ficou lento.')
E('d1', T, 4, 20, 'mongodb', 'A consulta sem índice',
  'Provar com explain que uma consulta lê a coleção inteira e resolver com um índice.',
  'Sem um índice que sirva, o Mongo lê documento por documento para achar os que servem: a coleção inteira (COLLSCAN) ou, como aqui, andando pelo índice de data e conferindo um por um. Com o índice certo, vai direto neles. explain("executionStats") mostra o plano e quantos documentos foram lidos (totalDocsExamined) para devolver quantos (nReturned). Ler mil para devolver 20 é o sinal.',
  [P('A coleção de auditoria (uma linha por requisição) e os índices que ela tem:', 'Ela cresce ~1 documento por requisição. Há índice por data (Timestamp_-1, e ttl_7dias, que apaga o que passa de 7 dias) e por CorrelationId, mas não por usuário.', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "[db.AuditLogs.countDocuments(), db.AuditLogs.getIndexes().map(i=>i.name)]"'),
   P('As últimas 20 requisições da operadora do lab, com o plano:', 'O primeiro comando acha o id dela na coleção Users; o resto pede as 20 últimas linhas de auditoria dela. Compare os dois números: devolvidos (nReturned) e lidos (totalDocsExamined). Lê perto de mil para devolver 20.', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "var id=String(db.Users.findOne({Email:\'operadora@balcao-lab.local\'})._id); var s=db.AuditLogs.find({UserId:id}).sort({Timestamp:-1}).limit(20).explain(\'executionStats\').executionStats; [s.nReturned, s.totalDocsExamined, s.executionTimeMillis]"'),
   P('Crie o índice que atende o filtro e a ordenação:', 'A ordem importa: primeiro o campo do filtro (UserId), depois o da ordenação (Timestamp, decrescente).', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.AuditLogs.createIndex({UserId:1, Timestamp:-1}, {name:\'treino_usuario\'})"'),
   P('Rode o explain de novo (o mesmo comando de antes).', 'Agora lidos = devolvidos (20 e 20): o índice leva direto aos documentos dela, já na ordem certa. Índice custa um pouco na escrita e no disco; aqui vale muito.'),
   P('Para refazer o treino depois:', '', 'kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.AuditLogs.dropIndex(\'treino_usuario\')"')],
  veja='totalDocsExamined caindo de perto de mil para 20 depois do índice.',
  erros=['Índice com a ordem dos campos trocada: ele existe, mas não atende a ordenação.', 'Criar índice para toda consulta: cada índice deixa a escrita mais cara.'],
  resposta='Índice composto {UserId: 1, Timestamp: -1}: filtro primeiro, ordenação depois.')
E('i8', T, 4, 25, 'grafana', 'Runbook para o erro 500',
  'Escrever o runbook que qualquer pessoa de plantão seguiria às 3 da manhã.',
  'Runbook é a receita para um alerta: o que significa, como confirmar, como mitigar, quando escalar. Bom runbook é curto, tem comando pronto para copiar e começa pela mitigação. Todo alerta deveria apontar para um (anotação runbook_url).',
  [P(f'Crie {LAB}\\lab\\runbooks\\BalcaoErros5xx.md com 5 seções: Significado, Impacto, Confirmar, Mitigar, Escalar.'),
   P('Em Confirmar, cole as consultas: % de erro, quebra por rota e o log logfmt dos 5xx.', 'Quem está de plantão não precisa lembrar PromQL: copia e cola.'),
   P('Em Mitigar, ponha os passos em ordem do mais seguro para o mais arriscado.', 'Ex.: voltar a versão anterior (kubectl rollout undo) → reiniciar os pods (kubectl rollout restart) → escalar réplicas.'),
   P('Teste o runbook: ligue o incidente "Erro 500" e resolva lendo só o arquivo.', 'Se você precisou de algo que não estava escrito, acrescente.'),
   P('Acrescente na regra BalcaoErros5xx (rules.yml) uma anotação apontando para o arquivo e recarregue.', 'annotations: runbook_url aparece no alerta e, com Alertmanager, na notificação.', 'annotations:\n  runbook_url: "file:///C:/homelab-sre/lab/runbooks/BalcaoErros5xx.md"')],
  veja='Um arquivo que resolveu o incidente sem você pensar.',
  erros=['Runbook que explica teoria em vez de dar o comando.'])
E('i9', T, 4, 15, 'grafana', 'Comando do incidente: comunicação',
  'Comunicar um incidente com clareza: quem faz o quê e o que dizer para quem não é técnico.',
  'Em incidente grande, alguém coordena (incident commander) e não mexe no teclado; outro investiga; outro comunica. A comunicação segue um ritmo fixo (ex.: a cada 15 min), mesmo sem novidade, e diz impacto, o que já se sabe e o próximo horário de atualização.',
  [P('Escreva o primeiro aviso do incidente "O app está lento" para o time de atendimento.', 'Modelo: "Estamos investigando lentidão no app desde 14h10. Abrir campanhas e o chat pode demorar até 10 s. Próxima atualização às 14h30."'),
   P('Escreva a atualização de quando você achou a causa e mitigou.', 'Diga o que mudou para o cliente, não o detalhe técnico.'),
   P('Escreva o aviso de encerramento, com o horário de fim e a promessa do pós-mortem.'),
   P('Liste os três papéis (comando, investigação, comunicação) e diga qual você faria sozinho num time de dois.', 'Com duas pessoas: uma investiga, a outra comanda e comunica.')],
  veja='Três mensagens curtas que um gerente entende sem perguntar nada.',
  erros=['Ficar em silêncio até resolver.', 'Prometer horário de solução.'])
E('i10', T, 5, 30, 'prometheus', 'Game day: quebrar de propósito, com hipótese',
  'Testar a confiabilidade como experimento: hipótese, falha controlada, medição e conclusão.',
  'Engenharia do caos não é quebrar por quebrar. Você escreve uma hipótese ("se o banco ficar lento por 3 min, o alerta dispara em até 2 min e o app não passa de 5% de erro"), injeta a falha com prazo e mede. Se a hipótese falha, você achou um ponto fraco antes do cliente.',
  [P('Escreva a hipótese com números: o que vai acontecer, em quanto tempo, e qual o limite aceitável.'),
   P('Confira o estado das falhas antes:', 'Garante que nada está ligado. A atlas-api é quem liga e desliga as falhas do laboratório.', 'curl.exe -u aluno:SENHA http://localhost:8090/atlas-api/falhas'),
   P('Ligue a lentidão entre a API e o banco por 3 minutos e anote a hora:', 'secs=180 desliga sozinho no fim. O prazo é a sua rede de segurança.', 'curl.exe -u aluno:SENHA -X POST "http://localhost:8090/atlas-api/falhas/balcao:lento?secs=180"'),
   P('Meça: quando o p95 passou de 800 ms, quando o alerta foi para pending e firing, e o pico de 5xx.', 'ALERTS com alertstate mostra o momento exato.', 'ALERTS{alertstate="firing"}'),
   P('Conclusão: a hipótese se confirmou? O que você muda (limiar, for, timeout, runbook)?', 'O resultado vira ação, como num pós-mortem, só que sem cliente afetado.')],
  veja='Uma tabela hipótese × medido e uma ação concreta.',
  erros=['Ligar falha sem prazo.', 'Não escrever a hipótese antes: sem ela, qualquer resultado parece aceitável.'])
E('i11', T, 5, 20, 'prometheus', 'MTTD e MTTR com números',
  'Medir quanto tempo leva para perceber e para resolver, e achar onde o tempo vai.',
  'MTTD (tempo para detectar) e MTTR (tempo para restaurar) resumem a resposta a incidentes. Diminuir MTTD é alerta melhor; diminuir MTTR é runbook, painel e treino. Medir separa o que melhora de verdade do que só parece.',
  [P('No Atlas, vá em Progresso e pegue o tempo dos seus últimos incidentes.', 'O histórico guarda o tempo de cada um, se foi sozinho ou com guia, e as dicas usadas.'),
   P('Para um deles, ache no Prometheus quando o sinal começou e quando o alerta disparou:', 'ALERTS_FOR_STATE guarda o momento em que o alerta entrou em pending.', 'ALERTS_FOR_STATE'),
   P('Calcule MTTD (início → alerta) e MTTR (início → fim).'),
   P('Onde foi o maior pedaço do tempo: perceber, achar a causa ou corrigir?', 'Isso diz o que treinar: alertas, investigação ou comandos.')],
  veja='Dois números por incidente e uma frase sobre onde melhorar.',
  erros=['Medir só o tempo de correção e ignorar o tempo até alguém perceber.'])

# ───────────────────────── Alertas ─────────────────────────
T = 'monitoramento'
E('m6', T, 1, 5, 'prometheus', 'Uptime da máquina',
  'Calcular há quanto tempo o notebook está ligado.',
  'Muitas métricas são timestamps (segundos desde 1970). time() é a hora atual do Prometheus. A diferença dá a idade de alguma coisa: boot, último backup, última coleta.',
  [P('A hora do boot:', 'Um número grande: segundos desde 1/1/1970.', 'windows_system_boot_time_timestamp'),
   P('Há quanto tempo, em horas:', 'time() - boot = segundos ligado; / 3600 = horas.', '(time() - windows_system_boot_time_timestamp)/3600')],
  veja='As horas desde o último reinício do servidor.',
  erros=['Esquecer o /3600 e ler segundos como horas.'],
  resposta='(time() - windows_system_boot_time_timestamp)/3600',
  abrir=PROM)
E('m4', T, 1, 10, 'prometheus', 'Sondas dos serviços',
  'Ver como o blackbox exporter mede se cada serviço está no ar, de fora para dentro.',
  'O blackbox faz o que o cliente faria: abre a URL e mede. probe_success diz se deu certo (1 ou 0); probe_duration_seconds diz quanto demorou. Mede o serviço de fora, sem precisar que ele exponha métrica nenhuma.',
  [P('Quem está no ar:', 'Uma série por serviço do Hub.', 'probe_success{job="hub-services"}'),
   P('Quanto cada um demora:', 'Inclui DNS, conexão e resposta.', 'probe_duration_seconds{job="hub-services"}'),
   P('Qual serviço responde mais devagar?', 'topk(1, …) responde direto.', 'topk(1, probe_duration_seconds{job="hub-services"})')],
  veja='Todos com 1 e tempos de milissegundos.',
  erros=['Achar que up do blackbox = serviço no ar: up diz que o blackbox respondeu; probe_success diz se o serviço respondeu.'],
  abrir=PROM)
E('m1', T, 1, 10, 'Z', 'Hosts e problemas no Zabbix',
  'Navegar pelo Zabbix: hosts, problemas e dados recentes.',
  'O Zabbix trabalha com hosts (máquinas), itens (o que coletar), triggers (quando é problema) e templates (pacotes de itens e triggers prontos). O agente 2 roda no host homelab e coleta Windows e Docker. Os 8 hosts de demonstração estão desativados de propósito.',
  [P('Monitoring → Problems.', 'Os problemas abertos agora, por severidade.'),
   P('Monitoring → Hosts: veja a disponibilidade (ícone ZBX verde) de cada host.', 'ZBX verde = o agente responde.'),
   P('Abra Latest data do host homelab e ache a CPU.', 'Latest data mostra o último valor de cada item. Filtre por "cpu".'),
   P('Data collection → Hosts → homelab → Templates: quais templates ele usa?', 'É dali que vêm os itens e triggers do host.')],
  veja='O host homelab disponível e alguns itens de CPU e Docker com valores recentes.',
  erros=['Reativar os hosts demo sem ligar o mock: eles ficam vermelhos e enchem a tela de problemas.'],
  abrir={'r': 'Zabbix', 'p': 8080, 'c': ''})
E('m3', T, 2, 15, 'prometheus', 'Ler uma regra de alerta',
  'Entender a regra BalcaoErros5xx linha por linha e calcular quanto ela demora para tocar.',
  'Uma regra tem expr (a condição), for (a duração), labels (gravidade, time) e annotations (o texto humano). O tempo até tocar = tempo até a expr ficar verdadeira + for + intervalo de avaliação.',
  [P('Prometheus → Alerts → BalcaoErros5xx. Leia expr, for, labels e annotations.'),
   P('Rode a expr na aba Query e veja o valor agora.', 'Uma regra que devolve vazio está inactive.'),
   P('Responda: com rate de 2m, for de 1m e avaliação a cada 15 s, quanto tempo depois do primeiro 5xx o alerta toca?', 'O rate precisa de parte da janela para refletir o erro, depois o for conta 1 min, e a avaliação soma até 15 s.')],
  veja='A regra com expr baseada em taxa de 5xx acima de 5%.',
  erros=['Esquecer que o rate também atrasa: a janela de 2m suaviza o começo do problema.'],
  resposta='Na prática de 1,5 a 3 minutos: o rate leva parte da janela para passar de 5%, mais o for de 1 min, mais até 15 s de avaliação.',
  abrir={'r': 'Prometheus · Alerts', 'p': 9090, 'c': '/alerts'})
E('m2', T, 2, 20, 'Z', 'Trigger de CPU no Zabbix',
  'Criar uma trigger que avisa CPU acima de 90% por 5 minutos.',
  'Trigger é uma expressão sobre os dados de um item. Funções como avg, min e last olham uma janela. Usar avg em 5 minutos evita disparar por um pico curto, igual ao for do Prometheus.',
  [P('Data collection → Hosts → homelab → Triggers → Create trigger.'),
   P('Expressão (use o botão Add para montar):', 'avg da utilização de CPU nos últimos 5 minutos acima de 90.', 'avg(/homelab/system.cpu.util,5m)>90'),
   P('Severidade High. Em Recovery expression, use < 80.', 'Recuperar abaixo de 80 evita o pisca-pisca quando a CPU fica em volta de 90 (histerese).'),
   P('Ligue o incidente "Servidor engasgando" e veja o problema aparecer em Monitoring → Problems.')],
  veja='A trigger criada e, durante o incidente, um problema High.',
  erros=['Usar last() e receber alarme a cada pico de 1 coleta.'],
  abrir={'r': 'Zabbix', 'p': 8080, 'c': ''})
E('m5', T, 2, 15, 'grafana', 'Alerta no Grafana',
  'Criar uma regra de alerta no Grafana para o disco C: acima de 90%.',
  'O Grafana também avalia alertas: consulta, reduz a um número, compara com o limiar, e espera o pending period. Útil quando a regra depende de várias fontes ou quando o time vive no Grafana.',
  [P('Grafana → Alerting → Alert rules → New alert rule. Fonte Prometheus.'),
   P('Consulta:', 'Porcentagem usada do C:.', '100 * (1 - windows_logical_disk_free_bytes{volume="C:"} / windows_logical_disk_size_bytes{volume="C:"})'),
   P('Threshold acima de 90, avaliação a cada 1m, pending period 5m. Pasta "Treino".'),
   P('Teste com o botão Preview: a regra mostra Normal e o valor atual.')],
  veja='A regra Normal, com o valor do disco no preview.',
  erros=['Esquecer o pending period e disparar com uma leitura só.'],
  abrir={'r': 'Grafana · Alerting', 'p': 3000, 'c': '/alerting/list'})
E('m7', T, 3, 20, 'prometheus', 'Alerta bom x alerta ruim',
  'Revisar os 16 alertas do homelab e separar sintoma de causa.',
  'Alerta que acorda alguém tem que indicar sofrimento do cliente (sintoma): erro, lentidão, serviço fora. Causa (CPU alta, disco 80%) vira aviso ou painel: CPU em 95% com o cliente feliz não é emergência. Cada alerta precisa ter uma ação: se ninguém faz nada quando ele toca, apague.',
  [P('Prometheus → Alerts: liste as 16 regras num papel.'),
   P('Classifique cada uma: sintoma (o cliente sente) ou causa (pode levar a problema).', 'BalcaoErros5xx é sintoma; CPU alta é causa.'),
   P('Para cada uma, escreva a ação de quem recebe.', 'Se a ação é "olhar e esperar", é aviso, não página.'),
   P('Escolha uma regra para mudar (limiar, for ou severidade) e justifique em uma linha.')],
  veja='Uma lista com sintoma/causa e ação para cada alerta.',
  erros=['Manter alerta que dispara toda semana e todo mundo ignora: ensina o time a ignorar alertas.'])
E('m8', T, 3, 15, 'prometheus', 'for, keep_firing_for e alerta que pisca',
  'Evitar alerta que liga e desliga sem parar (flapping).',
  'Uma métrica que oscila em volta do limiar faz o alerta piscar: firing, resolved, firing. Três remédios: janela maior no rate (suaviza), for maior (exige duração) e keep_firing_for (segura o firing um tempo depois que a condição some).',
  [P('Veja como o 5xx oscila com janelas diferentes:', 'Compare [1m] e [5m] no gráfico: a de 5m é bem mais lisa.', '100*sum(rate(balcao_http_requests_total{status=~"5.."}[1m]))/clamp_min(sum(rate(balcao_http_requests_total[1m])),0.001)'),
   P('Leia no rules.yml se alguma regra usa keep_firing_for.', 'keep_firing_for: 5m = depois que a condição some, continua firing por 5 min. Evita o "resolveu, voltou".'),
   P('Desenhe numa folha: métrica oscilando entre 4% e 6% com limiar 5%. Como fica o alerta com for: 0, for: 2m e keep_firing_for: 5m?')],
  veja='A diferença de suavidade entre as janelas.',
  erros=['Resolver flapping só subindo o limiar: o alerta para de pegar o problema real.'],
  abrir=PROM)
E('m9', T, 4, 25, 'prometheus', 'Testar uma regra antes de subir',
  'Validar a sintaxe e escrever teste de unidade para uma regra de alerta com promtool.',
  'promtool vem com o Prometheus. check rules valida o arquivo; test rules roda cenários: você descreve séries no tempo e o que espera do alerta em cada momento. Em empresa, isso roda no CI e impede regra quebrada de chegar em produção.',
  [P(f'No servidor, valide o arquivo de regras pelo contêiner do Prometheus:', 'docker ps -qf name=prometheus devolve o id do contêiner. Confira em prometheus.yml (rule_files) o caminho do rules.yml dentro dele.', 'docker exec (docker ps -qf name=prometheus) promtool check rules /etc/prometheus/rules.yml'),
   P(f'Crie {LAB}\\prometheus\\testes.yml com um teste para a BalcaoErros5xx:', 'input_series descreve as séries ao longo do tempo ("0+10x20" = começa em 0 e soma 10 a cada passo, 20 vezes). alert_rule_test diz o que deve estar firing em cada instante.', 'rule_files: [rules.yml]\nevaluation_interval: 15s\ntests:\n  - interval: 15s\n    input_series:\n      - series: \'balcao_http_requests_total{status="500",route="/api/pedidos"}\'\n        values: "0+10x40"\n      - series: \'balcao_http_requests_total{status="200",route="/api/pedidos"}\'\n        values: "0+10x40"\n    alert_rule_test:\n      - eval_time: 8m\n        alertname: BalcaoErros5xx\n        exp_alerts:\n          - exp_labels: {severity: critical}'),
   P('Rode o teste (ajuste o caminho e a severidade para os da sua regra):', 'Se a severidade ou os rótulos não baterem, o promtool mostra a diferença.', 'docker exec (docker ps -qf name=prometheus) promtool test rules /etc/prometheus/testes.yml'),
   P('Quebre o teste de propósito (mude o eval_time para 30s) e leia a falha.', 'Teste que nunca falha não testa nada.')],
  veja='"SUCCESS" no check e no test.',
  erros=['O testes.yml fora da pasta montada no contêiner: o promtool não acha o arquivo.'])
E('m10', T, 4, 25, 'Z', 'Zabbix: template próprio e descoberta',
  'Criar um template seu e entender a descoberta automática (LLD).',
  'Template é como o Zabbix escala: você define itens e triggers uma vez e aplica em mil hosts. LLD (low-level discovery) cria itens sozinho para o que existe no host: cada disco, cada interface, cada container. É assim que o template Docker acha os containers.',
  [P('Data collection → Templates → Create template: "Treino Balcão", grupo Templates.'),
   P('Nele, crie um item HTTP agent que lê http://host.docker.internal:30502/health (a saúde do Balcão, pela borda) a cada 30 s.', 'Item HTTP agent: o próprio servidor Zabbix faz a requisição, sem agente.'),
   P('Crie a trigger: o item não respondeu nas últimas 3 coletas.', 'nodata ou count resolvem. Exige 3 falhas seguidas, não 1.'),
   P('Ligue o template no host homelab e veja os dados em Latest data.'),
   P('Abra o template "Docker by Zabbix agent 2" → Discovery rules e leia a regra de containers.', 'A regra descobre a lista; os item prototypes viram um item por container encontrado.')],
  veja='O item novo com dados e os itens descobertos do Docker.',
  erros=['Criar item direto no host em vez do template: não escala.'],
  abrir={'r': 'Zabbix', 'p': 8080, 'c': ''})
E('m11', T, 5, 30, 'prometheus', 'Alertmanager: rotas, agrupamento e silêncio',
  'Desenhar como os alertas chegam às pessoas: rota, agrupamento, inibição e silêncio.',
  'O Prometheus só decide que um alerta está firing. O Alertmanager decide quem recebe, como agrupa (10 alertas do mesmo incidente viram 1 mensagem), o que inibe (se o servidor caiu, não avisa de cada serviço dele) e o que silencia (manutenção). O homelab ainda não tem um: falta você escolher o canal.',
  [P(f'Crie {LAB}\\lab\\alertmanager\\alertmanager.yml com uma rota padrão e uma rota para severity=critical.', 'group_by: [alertname] junta alertas iguais; group_wait 30s espera chegar o resto; repeat_interval 4h lembra se continuar.'),
   P('Use um receiver de teste (webhook para um endereço qualquer) e acrescente uma inhibit_rule: AlvoPrometheusFora inibe os outros alertas do mesmo job.'),
   P('Valide sem subir nada:', 'amtool vem na imagem do Alertmanager. --rm apaga o contêiner no fim.', f'docker run --rm -v {LAB}\\lab\\alertmanager:/c --entrypoint amtool prom/alertmanager check-config /c/alertmanager.yml'),
   P('Teste a rota de um alerta imaginário:', 'Mostra qual receiver receberia um alerta com esses rótulos.', f'docker run --rm -v {LAB}\\lab\\alertmanager:/c --entrypoint amtool prom/alertmanager config routes test --config.file=/c/alertmanager.yml severity=critical alertname=BalcaoErros5xx'),
   P('Escreva qual canal você quer de verdade (e-mail, Telegram…) e o que mudaria no arquivo.', 'Essa decisão está pendente no homelab.')],
  veja='"SUCCESS" no check-config e o nome do receiver certo no teste de rota.',
  erros=['Não agrupar: um incidente vira 40 mensagens.', 'Silenciar sem prazo.'])
E('m12', T, 5, 25, 'prometheus', 'Alerta de SLO por burn rate',
  'Trocar alertas de limiar fixo por alertas de queima de error budget em duas janelas.',
  'Alerta de burn rate pergunta "nesse ritmo, quando acaba o budget?". Duas janelas juntas dão rapidez e precisão: a longa (1h) confirma que é sério; a curta (5m) confirma que ainda está acontecendo. Burn 14,4 em 1h e em 5m = página. Burn 6 em 6h e em 30m = ticket.',
  [P('Burn rate de 1 hora (SLO 99,5% → budget 0,005):', 'Faça o o13 antes se ainda não fez.', '(sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005'),
   P('A mesma conta em 5 minutos. Escreva a regra com as duas condições juntas:', 'and exige as duas ao mesmo tempo.', '(sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005 > 14.4\nand\n(sum(rate(balcao_http_requests_total{status=~"5.."}[5m])) / sum(rate(balcao_http_requests_total[5m]))) / 0.005 > 14.4'),
   P('Acrescente como regra BalcaoQueimaBudgetRapida no rules.yml (for: 2m, severity: critical), valide com promtool e recarregue.'),
   P('Ligue o incidente "Erro 500" e compare quando toca a BalcaoErros5xx e quando toca a sua.', 'O burn rate costuma tocar um pouco depois, mas não toca por pico curto que não ameaça o mês.')],
  veja='A regra nova em /alerts, inactive em dia calmo e firing durante o incidente.',
  erros=['Usar só a janela longa: o alerta continua tocando muito depois de o problema acabar.'],
  abrir={'r': 'Prometheus · Alerts', 'p': 9090, 'c': '/alerts'})

# ───────────────────────── Terraform ─────────────────────────
T = 'terraform'
TF = f'{LAB}\\lab\\terraform'
E('t1', T, 1, 15, 'terraform', 'Primeiro apply: um site declarado',
  'Criar um site em contêiner sem docker run: você declara o que quer e o Terraform cria.',
  'Terraform é declarativo: você escreve o estado final ("quero um contêiner nginx na porta 8095"), não os passos. init baixa os providers (o plugin que sabe falar com Docker); plan compara o código com a realidade e mostra o que faria; apply executa. Nunca pule o plan.',
  [P(f'No terminal: cd {TF}\\site'),
   P('Abra o main.tf e complete os dois TODO (a imagem e o contêiner).', 'resource "tipo" "nome": o tipo vem do provider; o nome é seu, para referenciar depois.'),
   P('Baixe o provider:', 'Cria a pasta .terraform e o arquivo de trava de versões.', 'terraform init'),
   P('Veja o plano:', '"2 to add" = vai criar a imagem e o contêiner. Nada mudou ainda.', 'terraform plan'),
   P('Aplique (responda yes) e abra http://localhost:8095', 'O apply mostra o plano de novo e pede confirmação.', 'terraform apply')],
  veja='Apply complete! Resources: 2 added, e o site no ar.',
  erros=['Rodar o apply em outra pasta (o Terraform lê só os .tf da pasta atual).'],
  resposta=f'Gabarito em {TF}\\gabarito\\t1-site',
  abrir={'r': 'Site do lab', 'p': 8095, 'c': '/'})
E('t2', T, 1, 15, 'terraform', 'Variáveis, validação e outputs',
  'Tirar os valores fixos do código: variáveis com padrão e validação, e um output com o endereço.',
  'Variável é a entrada do código; output é a saída. validation barra valor errado antes de tocar em qualquer coisa. Mudar como o código está escrito sem mudar o resultado dá "No changes": é assim que você refatora com segurança.',
  [P('Crie variables.tf com as variáveis nome (padrão "tf-web") e porta (padrão 8095, com validation aceitando só 8095 e 8096).', 'validation { condition = contains([8095, 8096], var.porta) error_message = "…" }'),
   P('No main.tf, troque os valores fixos por var.nome e var.porta. Crie outputs.tf com output "url".'),
   P('Confira:', 'O certo é "No changes": você mudou a escrita, não a infraestrutura.', 'terraform plan'),
   P('Simule outra porta, sem aplicar:', '"must be replaced": trocar a porta recria o contêiner. Bom saber antes.', 'terraform plan -var porta=8096'),
   P('Teste a validação e leia o output:', 'A validação barra 9999 sem tocar em nada.', 'terraform plan -var porta=9999; terraform output url')],
  veja='No changes, depois "must be replaced", depois o erro da validação.',
  erros=['Aplicar o plan com porta 8096 sem querer e derrubar o site por alguns segundos.'],
  resposta=f'Gabarito em {TF}\\gabarito\\t2-variaveis')
E('t3', T, 1, 10, 'terraform', 'O que o Terraform lembra: o state',
  'Entender o state: a memória do Terraform sobre o que ele criou, e o que acontece quando a realidade muda por fora.',
  'O state (terraform.tfstate) liga cada recurso do código a um objeto real (o id do contêiner). Sem ele, o Terraform não sabe o que é dele. O plan compara três coisas: código, state e realidade.',
  [P('O que ele lembra:', '', 'terraform state list'),
   P('O detalhe de um recurso:', 'id, nome, portas: tudo que ele leu da realidade no último apply.', 'terraform state show docker_container.web'),
   P('Mude a realidade por fora e pergunte ao Terraform:', 'O contêiner "must be replaced" porque deveria estar rodando (must_run).', 'docker stop tf-web; terraform plan'),
   P('Reconcilie:', 'O código manda. Confira :8095 de novo.', 'terraform apply')],
  veja='O plan detectando o contêiner parado e o apply devolvendo o site.',
  erros=['Editar o terraform.tfstate na mão.', 'Apagar o state "para começar do zero" com os recursos ainda existindo.'],
  resposta='Regra de ouro: o state é a memória. Nunca edite na mão; use os comandos terraform state.')
E('t9', T, 2, 15, 'terraform', 'Antes de aplicar: fmt, validate e plan salvo',
  'Ter a rotina de segurança que todo pipeline de Terraform usa.',
  'fmt padroniza a escrita (diff limpo no git); validate confere a sintaxe e as referências sem tocar na realidade; plan -out salva o plano num arquivo, e apply desse arquivo aplica exatamente o que foi revisado, nada a mais.',
  [P(f'Na pasta site ({TF}\\site), formate:', '-check só diz se está fora do padrão (útil no CI); sem ele, corrige.', 'terraform fmt -check; terraform fmt'),
   P('Valide:', 'Pega variável inexistente, tipo errado, bloco mal fechado.', 'terraform validate'),
   P('Salve o plano e leia em texto:', 'O arquivo é binário; show mostra legível.', 'terraform plan -out plano.tfplan; terraform show plano.tfplan'),
   P('Aplique exatamente o plano salvo:', 'Não pergunta de novo: a revisão foi no plan. Se a realidade mudou desde então, o Terraform recusa o plano velho.', 'terraform apply plano.tfplan')],
  veja='fmt sem diferenças, "Success! The configuration is valid." e o apply do plano salvo.',
  erros=['Fazer plan, esperar uma hora e dar apply sem -out: o que aplica pode não ser o que você revisou.'])
E('t4', T, 2, 20, 'terraform', 'O mesmo site no Kubernetes',
  'Usar o provider do Kubernetes: um data source lê o namespace tf-lab e você cria o Deployment e o Service.',
  'Resource cria e gerencia; data source só lê algo que já existe. O namespace tf-lab é do homelab, não seu: por isso você o lê com data, e o Terraform nunca vai tentar apagá-lo.',
  [P(f'cd {TF}\\k8s e complete os dois TODO do main.tf.'),
   P('Prepare e veja o plano:', 'Repare: o data source é lido, não criado.', 'terraform init; terraform plan'),
   P('Aplique e confira no cluster:', '', 'terraform apply; kubectl -n tf-lab get deploy,pods,svc'),
   P('Abra http://localhost:30095', 'NodePort 30095 expõe o Service na porta do nó.')],
  veja='O Deployment com 1 réplica pronta e o site respondendo em :30095.',
  erros=['Criar o namespace como resource: o Terraform passaria a ser "dono" e apagaria no destroy.'],
  resposta=f'Gabarito em {TF}\\gabarito\\t4-k8s',
  abrir={'r': 'Site no Kubernetes', 'p': 30095, 'c': '/'})
E('t7', T, 3, 20, 'terraform', 'count e for_each sem dor',
  'Criar vários recursos parecidos e entender por que for_each é mais seguro que count.',
  'count cria N cópias numeradas (web[0], web[1]). Tirar o item do meio renumera tudo e o Terraform recria o que não devia. for_each usa chaves (web["azul"], web["verde"]): tirar uma chave mexe só nela.',
  [P(f'Numa pasta nova ({TF}\\multi), crie 2 contêineres nginx com count = 2, portas 8097 e 8098.', 'Use count.index para variar nome e porta.'),
   P('Aplique, depois mude para count = 1 e rode o plan.', 'Destrói o [1]. Até aqui, tudo bem.'),
   P('Agora refaça com for_each:', 'each.key é a chave; each.value, o valor.', 'locals { sites = { azul = 8097, verde = 8098 } }\nresource "docker_container" "web" {\n  for_each = local.sites\n  name     = "tf-${each.key}"\n  image    = docker_image.nginx.image_id\n  ports { internal = 80 external = each.value }\n}'),
   P('Tire "azul" do mapa e rode o plan.', 'Só o tf-azul é destruído; o verde nem aparece no plano.'),
   P('No fim:', 'O lab tem pouca memória.', 'terraform destroy')],
  veja='Com for_each, o plano mexendo só na chave removida.',
  erros=['Usar count com lista de nomes: tirar o primeiro da lista recria todos.'])
E('t5', T, 3, 20, 'terraform', 'Módulo reutilizável, sem recriar nada',
  'Transformar o site num módulo e reaproveitar, com blocos moved para o Terraform não destruir o que já existe.',
  'Módulo é uma pasta de .tf com entradas (variables) e saídas (outputs), chamada como uma função. Mover recurso para dentro de módulo muda o endereço dele no state; sem o bloco moved, o Terraform acha que é outro recurso e recria.',
  [P('Na pasta site, crie modules\\site\\ com main.tf, variables.tf e outputs.tf e mova os recursos para lá.'),
   P('No main.tf da raiz, chame o módulo passando nome e porta:', '', 'module "site" {\n  source = "./modules/site"\n  nome   = var.nome\n  porta  = var.porta\n}'),
   P('Adicione os blocos moved:', 'Diz ao Terraform: é o mesmo recurso, só mudou de endereço.', 'moved {\n  from = docker_container.web\n  to   = module.site.docker_container.web\n}'),
   P('Confira:', 'O certo é "has moved" e "0 to destroy". Se aparecer destroy, falta um moved.', 'terraform init; terraform plan'),
   P('Chame o módulo de novo como site2 na porta 8096, aplique, abra :8096 e depois apague o site2 do código e aplique.')],
  veja='"has moved" com 0 to destroy; depois o segundo site subindo e saindo.',
  erros=['Esquecer o moved da imagem e ela ser recriada.'],
  resposta=f'Gabarito em {TF}\\gabarito\\t5-modulo')
E('t6', T, 3, 15, 'terraform', 'Adotar o que foi criado na mão (import)',
  'Trazer para o Terraform um contêiner que alguém criou na mão, sem destruir nada.',
  'Import liga um objeto real a um endereço do state, sem mexer nele. Com -generate-config-out o Terraform escreve o código a partir da realidade. Regra: importar nunca pode destruir; se o plan quer recriar, o código ainda não descreve a realidade.',
  [P('Crie o "intruso" e pegue o id:', '', 'docker run -d --name tf-importado -m 32m --memory-swap 32m nginx:alpine; docker inspect -f "{{.Id}}" tf-importado'),
   P('Numa pasta nova (com o terraform {} e o provider docker), escreva o bloco import:', '', 'import {\n  to = docker_container.importado\n  id = "<o ID>"\n}'),
   P('Gere o código:', '', 'terraform plan -generate-config-out=gerado.tf'),
   P('Rode o plan de novo: "must be replaced" por causa do env. No gerado.tf, acrescente no recurso:', 'O plan certo diz "1 to import, 0 to destroy".', 'lifecycle { ignore_changes = [env] }'),
   P('Aplique e veja "1 imported". No fim, destroy.', '', 'terraform apply; terraform destroy')],
  veja='1 to import, 0 to destroy.',
  erros=['Aplicar com "must be replaced": o contêiner que você queria adotar é destruído.'],
  resposta=f'Gabarito em {TF}\\gabarito\\t6-import')
E('t8', T, 4, 20, 'terraform', 'Ambientes: workspaces ou pastas',
  'Ter teste e produção com o mesmo código, e saber quando usar workspaces e quando usar pastas.',
  'Workspace = mais de um state para o mesmo código (terraform.workspace diz qual). Serve para cópias quase iguais. Pastas separadas (envs/teste, envs/prod) chamando o mesmo módulo são mais explícitas e é o que a maioria das empresas usa para produção.',
  [P('Na pasta site, crie um workspace de teste:', 'Cada workspace tem seu próprio state em terraform.tfstate.d.', 'terraform workspace new teste; terraform workspace list'),
   P('Use o workspace no código: nome = "tf-web-${terraform.workspace}" e porta 8096 quando não for default.', 'Assim os dois ambientes não brigam pelo mesmo nome e porta.'),
   P('Aplique no teste e volte para o default:', 'O default nem percebe: states separados.', 'terraform apply; terraform workspace select default; terraform plan'),
   P('Destrua o teste e apague o workspace:', '', 'terraform workspace select teste; terraform destroy; terraform workspace select default; terraform workspace delete teste'),
   P('Escreva em 2 linhas quando você usaria pastas em vez de workspaces.', 'Quando teste e produção diferem em mais que nome e tamanho, ou têm credenciais diferentes.')],
  veja='Dois sites (8095 e 8096) vindos do mesmo código, e depois só o default.',
  erros=['Esquecer em qual workspace está e destruir o errado: rode terraform workspace show antes.'])
E('t10', T, 5, 25, 'terraform', 'Testes nativos: terraform test',
  'Escrever testes automáticos para o seu módulo com o framework nativo do Terraform.',
  'terraform test roda arquivos .tftest.hcl: cada run faz um plan ou apply com variáveis e confere asserts. Com command = plan, testa sem criar nada. É como provar que o módulo recusa entrada errada e gera o que promete.',
  [P('Na pasta do módulo (site\\modules\\site), crie tests\\site.tftest.hcl.'),
   P('Um teste que só planeja e confere o nome:', 'assert falha se a condição for falsa e mostra a mensagem.', 'run "nome_e_porta" {\n  command = plan\n  variables {\n    nome  = "teste-web"\n    porta = 8096\n  }\n  assert {\n    condition     = docker_container.web.name == "teste-web"\n    error_message = "o nome do contêiner não veio da variável"\n  }\n}'),
   P('Um teste que espera erro de validação:', 'expect_failures diz que a validação da variável deve barrar.', 'run "porta_invalida" {\n  command = plan\n  variables { porta = 9999 }\n  expect_failures = [var.porta]\n}'),
   P('Rode na pasta do módulo:', '', 'terraform init; terraform test')],
  veja='2 passed, 0 failed.',
  erros=['Usar command = apply sem precisar: cria e destrói de verdade, mais lento.'])
E('t11', T, 5, 30, 'terraform', 'State remoto com trava (backend S3 no MinIO)',
  'Tirar o state do disco local e guardar num bucket compartilhado, com trava contra dois applies ao mesmo tempo.',
  'State local só funciona para uma pessoa. Em time, o state fica num backend remoto (S3, GCS, Azure) com trava: se dois rodam apply juntos, o segundo espera. O MinIO do cluster fala a API do S3, então dá para treinar o backend s3 sem nuvem.',
  [P('Ache a porta da API S3 do MinIO e crie um bucket tfstate pelo console (:30901).', 'O console é a porta 30901; a API costuma ser outra. Veja no Service.', 'kubectl -n balcao get svc'),
   P('Na pasta site, acrescente o backend:', 'use_path_style e skip_* são necessários fora da AWS. use_lockfile trava pelo próprio bucket (Terraform 1.10+).', 'terraform {\n  backend "s3" {\n    bucket                      = "tfstate"\n    key                         = "site/terraform.tfstate"\n    region                      = "us-east-1"\n    endpoints                   = { s3 = "http://localhost:<porta-da-api>" }\n    use_path_style              = true\n    skip_credentials_validation = true\n    skip_requesting_account_id  = true\n    skip_region_validation      = true\n    use_lockfile                = true\n  }\n}'),
   P('Passe as credenciais por variável de ambiente, nunca no código:', 'No PowerShell do servidor. As credenciais do MinIO estão no Secret dele.', '$env:AWS_ACCESS_KEY_ID="..."; $env:AWS_SECRET_ACCESS_KEY="..."'),
   P('Migre o state:', '-migrate-state copia o state local para o bucket.', 'terraform init -migrate-state'),
   P('Confira o arquivo no bucket e rode um plan. Depois, para voltar: tire o bloco backend e rode terraform init -migrate-state de novo.')],
  veja='O arquivo site/terraform.tfstate no bucket e "No changes" no plan.',
  erros=['Pôr access key no .tf e subir para o git.', 'Esquecer o use_path_style: o cliente tenta tfstate.localhost e falha.'])

# ───────────────────────── Terminal (PowerShell e cmd) ─────────────────────────
# Tudo roda no terminal do Atlas (›_ no menu), que já abre no servidor em C:\homelab-sre.
T = 'terminal'
E('w1', T, 1, 10, 'terminal', 'Onde estou e o que tem aqui',
  'Andar pelas pastas do servidor sem abrir o Explorer.',
  'O PowerShell trabalha sempre "dentro" de uma pasta (a pasta atual). Os comandos dele têm nome Verbo-Substantivo: Get-Location (ler onde estou), Set-Location (ir para outra pasta), Get-ChildItem (listar o que tem). Para facilitar, existem apelidos: pwd, cd, ls e dir fazem a mesma coisa.',
  [P('Abra o terminal do Atlas (›_ no menu, à esquerda) e veja onde você está:', 'O terminal abre em C:\\homelab-sre, a pasta raiz do homelab. Tudo o que roda aqui (Prometheus, Grafana, o laboratório do Balcão) foi descrito em arquivos dessa pasta.', 'Get-Location'),
   P('Liste o que tem na pasta:', 'Mode mostra se é pasta (d----) ou arquivo (-a---). Length é o tamanho em bytes. Repare em docker-compose.yml: é a receita dos containers do monitoramento.', 'Get-ChildItem'),
   P('Entre na pasta do Prometheus e liste:', 'cd é apelido de Set-Location. Caminho sem C:\\ na frente é relativo à pasta atual.', 'cd prometheus; Get-ChildItem'),
   P('Volte uma pasta:', '.. é sempre a pasta de cima. cd ~ leva para a sua pasta de usuário (C:\\Users\\voce).', 'cd ..'),
   P('Procure os .yml do Prometheus e do Loki de uma vez:', '-Recurse entra nas subpastas; -Filter é aplicado pelo próprio Windows, então é rápido. Select-Object escolhe só as colunas que interessam.', 'Get-ChildItem prometheus, loki -Recurse -Filter *.yml | Select-Object FullName, Length')],
  veja='Os caminhos completos de prometheus.yml, rules.yml e do config do Loki, com o tamanho de cada um.',
  erros=['Escrever cd.. colado: no PowerShell funciona, mas no Linux não. Use cd .. com espaço e acostume a mão.',
         'Esquecer em que pasta está e rodar um comando com caminho relativo. Na dúvida, Get-Location.'],
  resposta='Get-Location mostra o caminho; Get-ChildItem -Recurse -Filter *.yml acha os arquivos de configuração.',
  alem='Tab completa nomes de pasta e de arquivo: digite cd prom e aperte Tab. Apertar de novo mostra a próxima opção.')
E('w2', T, 1, 10, 'terminal', 'Ler um arquivo de configuração sem abrir editor',
  'Ler e procurar dentro de arquivos pelo terminal: o jeito mais rápido de conferir uma configuração.',
  'Get-Content lê um arquivo linha a linha (apelidos: cat, type). Cada linha vira um item, então dá para contar, filtrar e pegar só o começo ou o fim. Select-String é o "grep" do PowerShell: procura um texto ou expressão regular e diz o arquivo e o número da linha.',
  [P('As 20 primeiras linhas do compose do monitoramento:', '-TotalCount 20 lê só o começo; em arquivo grande, não carrega tudo.', 'Get-Content docker-compose.yml -TotalCount 20'),
   P('Quantas linhas tem o arquivo de regras de alerta:', 'Os parênteses rodam o comando primeiro; .Count conta os itens (as linhas).', '(Get-Content prometheus\\rules.yml).Count'),
   P('Todas as regras de alerta, com o número da linha:', 'Cada regra do Prometheus começa com "- alert:". Select-String devolve arquivo:linha:texto.', 'Select-String -Path prometheus\\rules.yml -Pattern "alert:"'),
   P('A mesma busca com 2 linhas de contexto depois:', '-Context 0,2 mostra 0 linhas antes e 2 depois: dá para ver a expressão (expr) de cada alerta.', 'Select-String -Path prometheus\\rules.yml -Pattern "alert:" -Context 0,2 | Select-Object -First 3')],
  veja='A lista das regras (CPU alta, Balcão lento, alvo fora…), cada uma com a linha onde está no arquivo.',
  erros=['Abrir .env ou a pasta secrets com Get-Content em tela compartilhada ou gravando: lá tem senha. Confira o nome do arquivo antes do Enter.',
         'Esquecer as aspas num padrão com espaço ou com |: o PowerShell entende como outro comando.'],
  resposta='Select-String -Path prometheus\\rules.yml -Pattern "alert:" lista todas as regras com o número da linha.',
  alem='Get-Content arquivo -Tail 20 -Wait é o tail -f do Windows: fica mostrando o que entra no fim do arquivo. Ctrl+C sai.')
E('w3', T, 1, 10, 'terminal', 'O mesmo no cmd',
  'Reconhecer o cmd (o prompt antigo do Windows) e saber os equivalentes do dia a dia.',
  'O cmd é o shell antigo do Windows, ainda muito usado em scripts .bat e em tutoriais. Ele trabalha só com texto, não com objetos. Muitos comandos têm o mesmo nome (dir, cd, type), mas as opções usam barra (/s, /b) em vez de hífen. Troque para cmd no botão do topo do terminal.',
  [P('No terminal do Atlas, clique em "cmd" (no topo do painel) e liste a pasta:', 'O cmd abre na mesma pasta. dir /b mostra só os nomes, sem data e tamanho.', 'dir /b'),
   P('Leia o arquivo de regras, uma página por vez:', 'type mostra o arquivo inteiro; | more pausa a cada página (Espaço avança, q sai).', 'type prometheus\\rules.yml | more'),
   P('Procure texto com o findstr:', '/n mostra o número da linha, /i ignora maiúsculas. É o "grep" do cmd.', 'findstr /n /i "alert:" prometheus\\rules.yml'),
   P('Variáveis de ambiente no cmd:', 'No cmd a variável fica entre %; no PowerShell é $env:NOME.', 'echo %USERNAME% %CD%'),
   P('Volte para o PowerShell (botão no topo) e compare:', 'O mesmo resultado, com a sintaxe do PowerShell.', 'echo $env:USERNAME (Get-Location).Path')],
  veja='O mesmo conteúdo nos dois shells, com sintaxes diferentes: /opção no cmd, -Parâmetro no PowerShell.',
  erros=['Usar | findstr dentro do PowerShell num resultado que é objeto: às vezes funciona (vira texto), às vezes corta colunas. No PowerShell prefira Where-Object ou Select-String.',
         'Copiar um comando do cmd com %VAR% para o PowerShell: lá não expande.'],
  resposta='dir /b, type e findstr /n /i são os equivalentes de Get-ChildItem -Name, Get-Content e Select-String.',
  alem='help no cmd lista todos os comandos internos; qualquer comando com /? mostra a ajuda dele (ex.: findstr /?).')
E('w4', T, 1, 10, 'terminal', 'Ajuda sem sair do terminal',
  'Descobrir comandos e parâmetros sozinho, sem depender de busca na internet.',
  'O PowerShell se descreve: Get-Command procura comandos pelo nome (aceita *), Get-Help mostra como usar (com -Examples, só os exemplos) e Get-Member revela o que tem dentro do objeto que um comando devolve. Com esses três você aprende qualquer cmdlet novo.',
  [P('Todos os comandos que mexem com serviços:', '* é curinga: qualquer coisa antes de "-Service".', 'Get-Command *-Service'),
   P('De onde vêm o kubectl e o docker:', 'Get-Command também acha programas .exe e diz o caminho. É o "which" do Windows (no cmd: where kubectl).', 'Get-Command kubectl, docker'),
   P('Exemplos de uso do Get-Process:', 'Sem a ajuda baixada ela vem resumida; Update-Help baixa a completa (precisa de admin).', 'Get-Help Get-Process -Examples'),
   P('O que um processo tem por dentro:', 'Get-Member lista propriedades (dados) e métodos (ações). WS, CPU, Id e StartTime são as mais usadas.', 'Get-Process -Id $PID | Get-Member -MemberType Property | Select-Object -First 15')],
  veja='A lista de cmdlets de serviço (Get-, Start-, Stop-, Restart-Service…), o caminho do kubectl.exe do Docker Desktop e as propriedades de um processo.',
  erros=['Achar que o resultado é texto. É objeto: o que aparece na tela é só um resumo. Get-Member mostra tudo o que dá para usar.'],
  resposta='Get-Command acha, Get-Help ensina, Get-Member mostra o que o objeto tem.',
  alem='Em qualquer comando, digite um hífen e aperte Ctrl+Espaço: o PowerShell lista os parâmetros possíveis.')

E('w5', T, 2, 15, 'terminal', 'Objetos no pipe: quem está usando a máquina',
  'Usar o pipe do PowerShell para ordenar, filtrar e escolher colunas.',
  'O | (pipe) passa o resultado de um comando para o próximo. No PowerShell passam objetos inteiros, não texto: por isso dá para ordenar por memória (WS), filtrar por nome e escolher colunas sem recortar texto. Os três que você vai usar sempre: Where-Object (filtrar), Sort-Object (ordenar) e Select-Object (escolher).',
  [P('Os 5 processos que mais usam memória:', 'WS (Working Set) é a memória em uso agora, em bytes. -Descending põe o maior primeiro.', 'Get-Process | Sort-Object WS -Descending | Select-Object -First 5 Name, Id, WS'),
   P('A mesma lista, com a memória em MB:', '@{n=...; e={...}} cria uma coluna calculada: n é o nome, e é a conta, e $_ é o processo da vez.', 'Get-Process | Sort-Object WS -Descending | Select-Object -First 5 Name, @{n="MB"; e={[int]($_.WS/1MB)}}'),
   P('Só os processos do Docker e do WSL:', 'Where-Object deixa passar só quem bate com a condição. -like aceita curinga.', 'Get-Process | Where-Object { $_.Name -like "*docker*" -or $_.Name -like "vmmem*" } | Select-Object Name, @{n="MB"; e={[int]($_.WS/1MB)}}'),
   P('Quanto de memória todos juntos usam, em GB:', 'Measure-Object soma (ou faz média, máximo) uma propriedade.', '(Get-Process | Measure-Object WS -Sum).Sum / 1GB')],
  veja='O vmmem (a máquina virtual do WSL, onde rodam os containers) no topo da lista, e o total em GB perto do que o console mostra em Memória.',
  erros=['Cortar com -First antes de ordenar: a ordem no pipe importa. Ordene primeiro, depois corte.',
         'Comparar com > e <: no PowerShell isso é redirecionamento para arquivo. Use -gt e -lt.'],
  resposta='Get-Process | Sort-Object WS -Descending | Select-Object -First 5 mostra quem mais come memória.',
  alem='Group-Object agrupa: Get-Process | Group-Object Name | Sort-Object Count -Descending | Select-Object -First 5 mostra os programas com mais processos abertos.')
E('w6', T, 2, 10, 'terminal', 'Serviços do Windows',
  'Ver, filtrar e entender os serviços que mantêm o servidor de pé.',
  'Serviço é um programa que o Windows liga sozinho, sem ninguém logado na tela (o "daemon" do Linux). Cada um tem Status (Running, Stopped) e StartType (Automatic, Manual, Disabled). O Docker Desktop depende do serviço com.docker.service; o cliente de DNS do Windows (traduz nomes em IPs) é o Dnscache.',
  [P('Quantos serviços estão rodando:', 'Where-Object filtra; Measure-Object conta.', 'Get-Service | Where-Object Status -eq Running | Measure-Object'),
   P('Os serviços que importam para o homelab:', 'Dá para pedir vários nomes de uma vez, com curinga.', 'Get-Service com.docker*, Dnscache, WSLService -ErrorAction SilentlyContinue | Select-Object Name, Status, StartType'),
   P('Tudo sobre o serviço do SSH:', 'Format-List * mostra todas as propriedades: de quais serviços ele depende e quem depende dele.', 'Get-Service Dnscache | Format-List *'),
   P('O mesmo pelo cmd (troque o shell no topo):', 'sc query é o jeito antigo; aparece muito em tutoriais e scripts .bat.', 'sc query Dnscache')],
  veja='Dnscache e com.docker.service com Status Running e StartType Automatic: se o servidor reiniciar, eles voltam sozinhos.',
  erros=['Rodar Restart-Service num PowerShell sem administrador: dá acesso negado.',
         'Achar que Stopped é problema: muitos serviços são Manual e só ligam quando alguém precisa.'],
  resposta='Get-Service | Where-Object Status -eq Running | Measure-Object conta os serviços no ar.',
  alem='Get-CimInstance Win32_Service -Filter "Name=\'Dnscache\'" | Select-Object Name, PathName, StartName mostra o executável e com qual usuário o serviço roda.')
E('w7', T, 2, 10, 'terminal', 'Variáveis e o resultado de um comando',
  'Guardar resultados em variáveis e reaproveitar, em vez de rodar tudo de novo.',
  'No PowerShell, toda variável começa com $. Ela guarda qualquer coisa: texto, número ou o resultado inteiro de um comando (uma lista). Variáveis de ambiente do Windows ficam em $env:NOME. $LASTEXITCODE guarda se o último programa externo (kubectl, docker) deu certo: 0 é sucesso.',
  [P('Guarde os pods do namespace balcao:', '-o name devolve só tipo/nome, uma linha por pod: bom para script.', '$pods = kubectl -n balcao get pods -o name'),
   P('Quantos são e qual o primeiro:', '$pods é uma lista; .Count conta e [0] pega o primeiro.', '$pods.Count; $pods[0]'),
   P('O kubectl deu certo?', '0 = sucesso. Qualquer outro número = erro. Scripts usam isso para decidir o próximo passo.', '$LASTEXITCODE'),
   P('Agora force um erro e veja o código mudar:', 'Pod que não existe: o kubectl escreve o erro e sai com 1.', 'kubectl -n balcao get pod nao-existe; $LASTEXITCODE'),
   P('Onde o Windows procura programas:', 'Path é a lista de pastas, separadas por ;. -split quebra a lista em linhas.', '$env:Path -split ";" | Select-String docker')],
  veja='A contagem de pods do balcao, $LASTEXITCODE 0 no primeiro e 1 no segundo, e a pasta do Docker no Path.',
  erros=['Escrever pods = ... sem o $: o PowerShell tenta rodar um comando chamado "pods".',
         'Confiar em $? para programas externos: prefira $LASTEXITCODE.'],
  resposta='$LASTEXITCODE diz se o último kubectl/docker deu certo (0) ou não.',
  alem='Get-Variable lista todas as variáveis da sessão. Remove-Variable pods apaga uma.')

E('w8', T, 3, 15, 'terminal', 'Rede pelo terminal: quem ouve em qual porta',
  'Diagnosticar "não conecta": a porta está aberta? Quem é o dono? Responde?',
  'Todo serviço de rede escuta numa porta: Prometheus 9090, Grafana 3000, Hub 8090. Quando algo "não abre", há três perguntas: o processo está ouvindo (Listen)? A porta aceita conexão? Responde certo? O PowerShell responde as três sem instalar nada.',
  [P('As portas em escuta, com o processo dono:', 'State Listen = esperando conexão. OwningProcess é o PID; com ele você acha o programa.', 'Get-NetTCPConnection -State Listen | Sort-Object LocalPort | Select-Object LocalAddress, LocalPort, OwningProcess -First 25'),
   P('Quem é o dono da porta 8090 (o Hub):', 'Get-Process -Id pega o processo pelo PID. No Docker Desktop, o dono é o com.docker.backend: ele repassa a porta para o container.', 'Get-Process -Id (Get-NetTCPConnection -LocalPort 8090 -State Listen)[0].OwningProcess'),
   P('A porta do Prometheus aceita conexão?', 'É o telnet do PowerShell. TcpTestSucceeded True = a porta aceitou.', 'Test-NetConnection localhost -Port 9090'),
   P('O mesmo no cmd:', 'netstat -ano lista conexões com o PID; findstr filtra a porta.', 'netstat -ano | findstr :9090')],
  veja='Muitas portas do com.docker.backend (cada container publicado) e TcpTestSucceeded: True no 9090.',
  erros=['Ver a porta em Listen só em 127.0.0.1 e estranhar que outra máquina não alcança: 127.0.0.1 só aceita conexão da própria máquina; 0.0.0.0 aceita de todas.',
         'Concluir que "o serviço está bom" só porque a porta responde: porta aberta não quer dizer resposta certa. O próximo exercício testa o HTTP.'],
  resposta='Get-NetTCPConnection -State Listen + Get-Process -Id acha quem ouve em cada porta.',
  alem='Test-NetConnection 192.168.0.1 -TraceRoute mostra o caminho até o roteador; Resolve-DnsName google.com testa o DNS.')
E('w9', T, 3, 15, 'terminal', 'Chamar uma API do terminal',
  'Consultar o Prometheus pela API, direto do terminal, e transformar a resposta em tabela.',
  'Quase tudo no homelab tem API HTTP que responde JSON. Invoke-RestMethod chama a API e já converte o JSON em objeto, então dá para navegar com ponto (.data.result). Atenção: no PowerShell 5.1, "curl" é apelido do Invoke-WebRequest; para o curl de verdade, escreva curl.exe.',
  [P('O Prometheus está pronto?', 'curl.exe é o curl real. -s tira a barra de progresso. /-/ready é a checagem de saúde do Prometheus.', 'curl.exe -s http://localhost:9090/-/ready'),
   P('Pergunte quais alvos estão no ar (a métrica up):', 'Invoke-RestMethod faz a chamada e transforma o JSON em objeto. A consulta é a mesma da aba Query.', '$r = Invoke-RestMethod "http://localhost:9090/api/v1/query?query=up"'),
   P('Vire uma tabela legível:', 'Cada item de .data.result tem .metric (os rótulos) e .value (hora e valor). Colunas calculadas tiram só o que interessa.', '$r.data.result | Select-Object @{n="job"; e={$_.metric.job}}, @{n="alvo"; e={$_.metric.instance}}, @{n="up"; e={$_.value[1]}} | Sort-Object job'),
   P('Só quem está fora:', 'Filtra pelo valor. Se não aparecer nada, todos os alvos estão no ar.', '$r.data.result | Where-Object { $_.value[1] -eq "0" } | ForEach-Object { $_.metric.job }')],
  veja='"Prometheus Server is Ready." e uma tabela com cada job, seu alvo e up = 1.',
  erros=['Usar curl -s no PowerShell 5.1: dá erro de parâmetro, porque curl ali é o Invoke-WebRequest.',
         'Esquecer as aspas na URL com ? e &: o & no PowerShell tem outro significado.'],
  resposta='Invoke-RestMethod devolve objeto; .data.result tem um item por série, com .metric e .value.',
  alem='$r | ConvertTo-Json -Depth 5 mostra o objeto inteiro como JSON de novo: útil para entender a estrutura antes de escolher os campos.')
E('w10', T, 3, 15, 'terminal', 'Achar o erro no log sem abrir o arquivo',
  'Filtrar logs de pod e de contêiner pelo terminal, como num incidente de verdade.',
  'Num incidente você não lê o log inteiro: você filtra. kubectl logs e docker logs escrevem parte na saída normal e parte na saída de erro (canal 2); 2>&1 junta as duas para o filtro pegar tudo. Select-String aceita expressão regular: "ERR|500" pega qualquer uma das duas.',
  [P('As últimas 200 linhas da API do Balcão, só com erro:', '--tail 200 corta antes de filtrar, então é rápido. ERR é como o log da API marca erro ([12:00:00 ERR]).', 'kubectl -n balcao logs -l app=balcao-api --tail=200 2>&1 | Select-String -Pattern "ERR\\]|Exception|Status: 5"'),
   P('Quantas requisições deram 500 na última hora, pela borda:', '--since 1h filtra pelo tempo; .Count conta as linhas que sobraram.', '(kubectl -n balcao logs deploy/balcao-borda --since=1h 2>&1 | Select-String "status=500").Count'),
   P('O mesmo para um contêiner Docker, o Prometheus:', 'docker logs funciona igual para o que roda fora do Kubernetes.', 'docker logs homelab-cockpit-prometheus-1 --tail 100 2>&1 | Select-String -Pattern "level=error|level=warn"'),
   P('Acompanhe ao vivo (Ctrl+C para sair):', '-f segue o log enquanto ele é escrito: as linhas da carga simulada chegam a cada segundo.', 'kubectl -n balcao logs -f --tail=5 deploy/balcao-borda')],
  veja='Poucas ou nenhuma linha de erro com o Balcão saudável; num incidente de erro 500, as linhas aparecem com o horário e a rota.',
  erros=['Esquecer o 2>&1 e achar que "não tem erro": parte dos programas escreve erro só no canal 2.',
         'Rodar logs sem --tail num pod antigo: despeja horas de log na tela.'],
  resposta='kubectl -n balcao logs <pod> --tail=N 2>&1 | Select-String -Pattern "ERR" é o filtro de log de todo dia.',
  alem='No Loki (Grafana › Explore) o mesmo filtro vale para todos os pods de uma vez: {namespace="balcao"} |= "Exception".')
E('w11', T, 4, 20, 'terminal', 'Seu primeiro script de checagem (.ps1)',
  'Juntar comandos num script que confere a saúde do homelab de uma vez.',
  'Um script .ps1 é só uma lista de comandos num arquivo. O Windows bloqueia scripts por padrão (ExecutionPolicy); -ExecutionPolicy Bypass libera só para aquela execução, sem mudar a regra da máquina. Um bom script de checagem termina com exit 0 (tudo certo) ou exit 1 (algo errado): é assim que agendadores e CI sabem o resultado.',
  [P('Crie a pasta dos seus scripts e entre nela:', '-Force não reclama se a pasta já existe; Out-Null esconde a saída.', 'New-Item -ItemType Directory -Force lab\\meus | Out-Null; cd lab\\meus'),
   P('Baixe o modelo de script do próprio Hub para a pasta:', 'É um script curto, comentado linha por linha. Invoke-WebRequest -OutFile grava a resposta no arquivo.', 'Invoke-WebRequest http://localhost:8090/homelab/checa-modelo.ps1 -UseBasicParsing -OutFile checa.ps1'),
   P('Leia o script antes de rodar (sempre):', 'Três testes: alvos do Prometheus, pods do balcao e containers parados. Cada falha soma 1; o script sai com esse número.', 'Get-Content .\\checa.ps1'),
   P('Rode o script:', '-NoProfile sobe mais rápido. Bypass vale só para esta execução.', 'powershell -NoProfile -ExecutionPolicy Bypass -File .\\checa.ps1; "saiu com: $LASTEXITCODE"'),
   P('Mude uma coisa: abra no Bloco de Notas e acrescente um teste seu (ex.: Test-NetConnection na porta 3000 do Grafana).', 'Editar e rodar de novo é como se aprende script: um teste por vez.', 'notepad .\\checa.ps1')],
  veja='Três linhas de status e "saiu com: 0". Rode de novo durante um incidente de treino e veja o código mudar.',
  erros=['Rodar script baixado sem ler: é assim que se instala coisa ruim. Get-Content antes, sempre.',
         'Mudar a ExecutionPolicy da máquina para Unrestricted só para rodar um script: prefira -ExecutionPolicy Bypass por execução.'],
  resposta='Um .ps1 com exit 0/1 vira uma checagem que qualquer agendador entende.',
  alem='O VS Code com a extensão PowerShell mostra erros enquanto você digita e deixa rodar linha por linha (F8).')
E('w12', T, 4, 15, 'terminal', 'Quando dá erro: try, catch e o que fazer',
  'Fazer o script reagir a erro em vez de seguir em frente quebrado.',
  'O PowerShell tem dois tipos de erro: o que para tudo (terminating) e o que só avisa e continua (non-terminating, o mais comum). try/catch só pega o primeiro tipo; -ErrorAction Stop transforma o aviso em erro que para, para o catch pegar. Programas externos (kubectl, docker) não disparam catch: confira $LASTEXITCODE.',
  [P('Um erro que só avisa e segue:', 'O texto vermelho aparece, mas o próximo comando roda mesmo assim.', 'Get-Item C:\\nao-existe; "continuou mesmo assim"'),
   P('Agora pegando o erro:', '-ErrorAction Stop faz o erro parar o bloco; o catch recebe o erro em $_.', 'try { Get-Item C:\\nao-existe -ErrorAction Stop; "achou" } catch { "não achei: $($_.Exception.Message)" }'),
   P('Erro de rede com tempo máximo:', '-TimeoutSec evita que o script fique preso esperando um serviço que caiu.', 'try { Invoke-RestMethod http://localhost:9999 -TimeoutSec 3 } catch { "serviço fora: $($_.Exception.Message)" }'),
   P('Programa externo: confira o código de saída:', 'O catch não pega erro do kubectl. $LASTEXITCODE sim. 2>$null esconde a mensagem dele.', 'kubectl -n balcao get deploy nao-existe 2>$null; if ($LASTEXITCODE -ne 0) { "kubectl falhou com $LASTEXITCODE" }')],
  veja='O primeiro segue depois do erro; os outros três caem no tratamento com uma mensagem clara.',
  erros=['Envolver kubectl num try/catch e achar que está protegido: não está.',
         'Pôr $ErrorActionPreference = "Stop" no topo do script e esquecer: aí qualquer aviso derruba tudo. É útil, mas saiba que está lá.'],
  resposta='try/catch + -ErrorAction Stop para cmdlets; $LASTEXITCODE para programas externos.',
  alem='finally { } roda sempre, com erro ou sem: é onde se desfaz o que o script mudou (como o -Desfazer do treino.ps1).')

E('w13', T, 5, 20, 'terminal', 'Agendar a checagem (e desfazer)',
  'Fazer o Windows rodar seu script sozinho, de 15 em 15 minutos, guardando o resultado.',
  'O Agendador de Tarefas é o cron do Windows. Uma tarefa tem três partes: a ação (o que roda), o gatilho (quando) e as configurações (o que fazer se falhar). Aqui você agenda o checa.ps1 do exercício anterior e grava o resultado num log. No fim, apaga a tarefa: o servidor volta como estava.',
  [P('O que vai rodar:', 'O próprio PowerShell rodando o seu script; *>> manda toda a saída para o fim do checa.log.', '$acao = New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -ExecutionPolicy Bypass -Command & C:\\homelab-sre\\lab\\meus\\checa.ps1 *>> C:\\homelab-sre\\lab\\meus\\checa.log"'),
   P('Quando: daqui a 1 minuto e depois de 15 em 15:', '-Once -At + -RepetitionInterval = repete a partir desse horário.', '$quando = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)'),
   P('Registre a tarefa:', 'Fica em Agendador de Tarefas › Biblioteca. Sem -User, roda só com você logado e não pede senha.', 'Register-ScheduledTask -TaskName "MeuChecaHomelab" -Action $acao -Trigger $quando'),
   P('Rode agora e veja o resultado:', 'LastTaskResult 0 = o script saiu com exit 0.', 'Start-ScheduledTask MeuChecaHomelab; Start-Sleep 8; Get-ScheduledTaskInfo MeuChecaHomelab | Select-Object LastRunTime, LastTaskResult; Get-Content C:\\homelab-sre\\lab\\meus\\checa.log -Tail 3'),
   P('Desfaça: apague a tarefa:', 'Sempre deixe o servidor como achou. -Confirm:$false não pergunta.', 'Unregister-ScheduledTask MeuChecaHomelab -Confirm:$false')],
  veja='LastTaskResult 0 e as linhas de status no checa.log. Depois do último passo, Get-ScheduledTask MeuChecaHomelab dá erro (não existe mais).',
  erros=['Usar caminho relativo na tarefa: o Agendador não roda na sua pasta. Use sempre o caminho completo.',
         'Esquecer de apagar tarefas de teste: elas ficam rodando para sempre, gastando máquina e enchendo log.'],
  resposta='Ação + gatilho + Register-ScheduledTask; Get-ScheduledTaskInfo mostra o resultado; Unregister desfaz.',
  alem='Em produção, o resultado iria para o Prometheus (um arquivo .prom lido pelo windows_exporter) e um alerta avisaria; aí ninguém precisa ler log.')
E('w14', T, 5, 15, 'terminal', 'Terminal produtivo: histórico, atalhos e perfil',
  'Trabalhar rápido no terminal: achar comandos antigos, criar atalhos e guardar tudo no perfil.',
  'O PSReadLine (a parte do PowerShell que cuida da linha que você digita) guarda o histórico de todas as sessões. Ctrl+R busca nele. Funções curtas viram atalhos (kw em vez de kubectl -n balcao). O arquivo $PROFILE roda toda vez que um PowerShell abre: o que você puser lá vale sempre.',
  [P('O histórico desta sessão:', 'Get-History (apelido h) mostra o que você rodou aqui. O PSReadLine guarda também o das sessões anteriores.', 'Get-History | Select-Object -Last 10'),
   P('Busque um comando antigo: aperte Ctrl+R e digite "logs".', 'Ctrl+R de novo vai para o anterior; Enter roda; Esc desiste. É o atalho que mais economiza tempo.'),
   P('Crie um atalho para o namespace do homelab:', '@args repassa tudo o que você digitar depois. kw get pods = kubectl -n balcao get pods.', 'function kw { kubectl -n balcao @args }; kw get pods'),
   P('Onde fica o seu perfil:', 'O arquivo pode ainda não existir; Test-Path diz.', '$PROFILE; Test-Path $PROFILE'),
   P('Guarde o atalho no perfil (vale em todo terminal novo):', 'Cria a pasta do perfil se faltar e acrescenta a função no fim (Add-Content não apaga o que já tem). Depois clique em "reconectar" e teste kw get pods.', 'New-Item -ItemType Directory -Force (Split-Path $PROFILE) | Out-Null; Add-Content $PROFILE "function kw { kubectl -n balcao @args }"')],
  veja='kw get pods funcionando também depois de reconectar o terminal.',
  erros=['Criar o perfil com New-Item -ItemType File -Force: se ele já existir, vira um arquivo vazio. Para acrescentar, use Add-Content.',
         'Pôr comandos lentos no perfil: todo terminal novo fica lento para abrir.'],
  resposta='Ctrl+R busca no histórico; funções no $PROFILE viram atalhos permanentes.',
  alem='Set-PSReadLineOption -PredictionSource History mostra em cinza a sugestão do histórico enquanto você digita (precisa do PSReadLine 2.1+; Get-Module PSReadLine mostra a versão).')

# ─────────────── explicações dos incidentes (passo a passo, glossário e o porquê) ───────────────
# --- incidentes ---------------------------------------------------------------
# zero e drift seguem os do trilhas.json (com estes textos). Todo o resto é do laboratório Balcão:
# borda (balcao-borda) -> API em Python (balcao-api, 2 réplicas) -> mongo-proxy (Toxiproxy) -> MongoDB, no namespace balcao.
# Cada incidente é ligado pela atlas-api (falhas balcao:*) e se fecha sozinho quando o aluno roda o conserto.
INC = {
    'zero': dict(
        conceitos=[['Deployment', 'Objeto que guarda quantas réplicas de um pod você quer e cuida para existirem.'],
                   ['Réplicas = 0', 'Não é falha: alguém pediu zero. O Kubernetes obedeceu.'],
                   ['Eventos', 'O histórico recente do que o Kubernetes fez com um objeto. Mostram o "Scaled down".']],
        porque='O deployment mongo-exporter foi escalado para 0. Sem pod, não há métricas do Mongo e o alvo some. O Kubernetes não vê nada de errado: o estado atual bate com o pedido.',
        explica=['O sintoma está na coleta: o alvo sumiu.',
                 '0/0 é diferente de 0/1: ninguém está tentando criar pod.',
                 'Os eventos contam o que mudou, e quando.',
                 'Pedir 1 réplica de novo faz o controlador criar o pod.',
                 'Conferir no Prometheus fecha o ciclo: a coleta voltou.',
                 'Mudança manual sem registro é o problema de fundo: o repositório deveria mandar.']),
    'drift': dict(
        conceitos=[['Drift', 'Diferença entre o que o código declara e o que existe de verdade.'],
                   ['Fonte da verdade', 'Com Terraform, o código manda. O plan mostra o drift; o apply corrige.'],
                   ['Reconciliar', 'Trazer a realidade de volta ao declarado.']],
        porque='Alguém escalou o deployment tf-web para 0 réplicas direto no cluster, sem passar pelo Terraform. O código continua dizendo 1; a realidade diz 0. O site cai, e o state do Terraform não sabe de nada até o próximo plan.',
        explica=['O sintoma: o site saiu do ar para quem acessa.',
                 'O cluster mostra que não é falha: pediram 0.',
                 'O plan compara código e realidade e mostra exatamente o que difere.',
                 'Apply devolve o cluster ao que o código declara.',
                 'A sonda confirma que o site voltou.',
                 'Plan agendado detecta drift antes de virar incidente.']),
}

AUD = '{namespace="balcao", app="balcao-api"}'
BORDA = '{namespace="balcao", app="balcao-borda"}'
PAT = '<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>'
Q_ERROS = '100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)'
Q_P95 = '1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))'
Q_500 = 'sum(rate(balcao_http_requests_total{status="500"}[2m])) or vector(0)'
Q_503 = 'sum(rate(balcao_http_requests_total{status="503"}[2m])) or vector(0)'
Q_ROTA = 'topk(5, 1000*histogram_quantile(0.95, sum by (le, rota)(rate(balcao_http_request_duration_seconds_bucket[2m]))))'
Q_API_P95 = f'quantile_over_time(0.95, {AUD} |= "Audit" != "Path: /health" | pattern "{PAT}" | unwrap dur [5m]) by (app)'
Q_REP = lambda d: f'sum(kube_deployment_status_replicas_available{{namespace="balcao",deployment="{d}"}}) or vector(0)'
Q_ESPEC = lambda d: f'sum(kube_deployment_spec_replicas{{namespace="balcao",deployment="{d}"}})'
TOX = 'kubectl get --raw /api/v1/namespaces/balcao/services/mongo-proxy:api/proxy/proxies/mongo/toxics'
TRI = ['incidentes', 'kubernetes', 'observabilidade', 'logs']

NOVOS_INC = [
    dict(id='erros', nivel=1, min=12, trilhas=TRI, titulo='Clientes vendo “Erro interno”', cluster=True,
         relato='Atendimento: “Desde a atualização de hoje, alguns clientes abrem o app e aparece ‘Erro interno no servidor’. Às vezes funciona, às vezes não.”',
         ativo_q=Q_500,
         sinais=[['erros', 'Erros 5xx', '%'], ['e500', '500 por segundo', '/s'], ['rps', 'Requisições/s', '/s']],
         causas=['A versão nova da borda (1.5.0, “cache v2”) quebra parte das requisições', 'O MongoDB caiu', 'A API ficou sem réplicas', 'Os clientes estão digitando a senha errada'],
         certa=0,
         dicas=['Primeiro o tamanho: quanto por cento está errando? Veja a taxa de 5xx.',
                'Leia o motivo no log da borda (Grafana › Explore › Loki): {namespace="balcao", app="balcao-borda"}',
                'O que mudou hoje? kubectl -n balcao rollout history deploy/balcao-borda'],
         passos=[dict(t='Medir o tamanho', d='Uma parte grande das requisições volta 500. Senha errada daria 401 (erro do cliente), não 500 (erro do servidor).', q=Q_ERROS, un='%'),
                 dict(t='Ver se é uma rota ou todas', d='Quebre os 500 por rota: todas aparecem. Quando tudo erra igual, a causa é algo por onde todas passam.', q='sum by (rota)(rate(balcao_http_requests_total{status="500"}[2m]))', un='/s'),
                 dict(t='Ler o motivo no log', d=f'Busque {BORDA} |= "status=500". Cada linha traz versao=1.5.0 e motivo="cache v2: chave de cache nula". O erro nasce na borda, antes de chegar na API.', q=f'sum(count_over_time({BORDA} |= "cache v2" [5m]))', un='linhas', fonte='loki'),
                 dict(t='Achar o que mudou', d='O histórico mostra a última revisão: “borda 1.5.0: cache v2”. Os erros começaram junto com ela.', cmd='kubectl -n balcao rollout history deploy/balcao-borda'),
                 dict(t='Voltar a versão (mitigar)', d='O undo devolve a borda à revisão anterior (1.4.0). O Kubernetes sobe o pod novo antes de tirar o velho: ninguém fica sem atendimento.', cmd='kubectl -n balcao rollout undo deploy/balcao-borda', fix=True),
                 dict(t='Confirmar', d='Os 500 caem para zero em 1 a 2 minutos (a taxa olha os últimos 2 minutos, então demora um pouco para “esquecer”).', q=Q_500, un='/s'),
                 dict(t='Prevenir', d='Versão nova primeiro para uma parte pequena dos clientes (canary), com volta automática se a taxa de erro subir. E o alerta BalcaoErros5xx avisa em 2 minutos.')],
         tipo='auto', falhas=['balcao:erros'],
         aprende=['Diferenciar erro do cliente (4xx) de erro do servidor (5xx)', 'Ir da métrica ao log para achar o motivo', 'Desfazer uma versão com rollout undo'],
         conceitos=[['5xx x 4xx', '5xx é culpa do servidor (bug, queda). 4xx é culpa do pedido (sem login, página que não existe). Só 5xx é incidente nosso.'],
                    ['Borda (gateway)', 'A porta de entrada: recebe o pedido do cliente e repassa para a API. Se ela quebra, tudo atrás dela parece quebrado.'],
                    ['Rollout undo', 'Volta o Deployment para a revisão anterior. É o “Ctrl+Z” do Kubernetes.']],
         porque='A borda foi atualizada para a 1.5.0 com um “cache v2” que tem um bug: em parte das requisições a chave do cache vem vazia e ela devolve 500 sem nem chamar a API. Como toda requisição passa pela borda, todas as rotas sofrem igual. Voltar a versão tira o bug do caminho; consertar o código fica para depois, com calma.',
         explica=['Começar pelo tamanho diz a urgência: 1% de erro é diferente de 30%.',
                  'Se só uma rota errasse, a suspeita seria o código dela. Todas juntas apontam para algo comum.',
                  'A métrica diz quanto; o log diz por quê. Aqui ele até diz a versão.',
                  'Quase todo incidente começa com uma mudança. O histórico de revisões é o primeiro lugar a olhar.',
                  'Mitigar primeiro devolve o serviço ao cliente; a causa raiz você investiga depois.',
                  'Só termina quando a métrica confirma. “Acho que resolveu” não fecha incidente.',
                  'Canary limita o estrago de uma versão ruim a poucos clientes.']),

    dict(id='fora', nivel=1, min=10, trilhas=TRI, titulo='O app saiu do ar', cluster=True,
         relato='Gerente: “Ninguém consegue entrar no Balcão. Aparece ‘Serviço indisponível’ para todo mundo.”',
         ativo_q=f'1 - clamp_max({Q_ESPEC("balcao-api")}, 1)',
         sinais=[['repApi', 'Réplicas da API prontas', ''], ['e503', '503 por segundo', '/s'], ['erros', 'Erros 5xx', '%']],
         causas=['O deployment da API foi escalado para zero réplicas', 'A versão da borda tem bug', 'O banco ficou lento', 'A internet dos clientes caiu'],
         certa=0,
         dicas=['Tudo falha com 503: a borda está de pé, mas não acha ninguém para repassar o pedido.',
                'kubectl -n balcao get deploy: compare o READY da balcao-api com o normal (2/2).',
                'Os eventos do deployment contam quem mexeu: kubectl -n balcao describe deploy balcao-api'],
         passos=[dict(t='Medir o tamanho', d='Quase 100% de erro. Quando tudo cai de uma vez, procure algo que derruba tudo de uma vez.', q=Q_ERROS, un='%'),
                 dict(t='Ler o motivo na borda', d=f'Em {BORDA} as linhas dizem motivo="sem conexão com a API". A borda funciona; do outro lado é que não tem ninguém.', q=f'sum(count_over_time({BORDA} |= "sem conexão com a API" [5m]))', un='linhas', fonte='loki'),
                 dict(t='Olhar a API no cluster', d='READY 0/0. Zero de zero: não é pod quebrado, é que ninguém pediu pod nenhum.', cmd='kubectl -n balcao get deploy balcao-api'),
                 dict(t='Descobrir o que aconteceu', d='Nos eventos, no fim da saída: “Scaled down replica set … to 0”. Alguém (ou um script) escalou para zero.', cmd='kubectl -n balcao describe deploy balcao-api'),
                 dict(t='Voltar as réplicas (mitigar)', d='Pede 2 de novo. Os pods sobem em uns 20 s; o Kubernetes só manda tráfego quando o /health responde que está tudo bem.', cmd='kubectl -n balcao scale deploy/balcao-api --replicas=2', fix=True),
                 dict(t='Confirmar', d='2 réplicas prontas e os 503 somem.', q=Q_REP('balcao-api'), un='réplicas'),
                 dict(t='Prevenir', d='Mudança no cluster deveria passar por revisão (GitOps: o repositório manda). E o alerta BalcaoSemReplicaPronta avisa em 1 minuto.')],
         tipo='auto', falhas=['balcao:fora'],
         aprende=['Ler o READY de um Deployment', 'Usar eventos para saber o que mudou', 'Escalar réplicas com kubectl'],
         conceitos=[['Réplica', 'Uma cópia do programa rodando. Com 2, se uma cai a outra atende.'],
                    ['503', 'Service Unavailable: quem respondeu está de pé, mas não tem como atender agora.'],
                    ['kubectl scale', 'Muda quantas réplicas o Deployment deve ter. O Kubernetes cria ou apaga pods até bater.']],
         porque='O deployment balcao-api foi escalado para 0 réplicas. Sem nenhum pod da API, a borda tenta repassar o pedido e não encontra ninguém: devolve 503. O Kubernetes não acha que há problema, porque o estado atual (0) bate com o pedido (0).',
         explica=['O tamanho do erro já sugere uma queda total, não um bug pontual.',
                  'O log da borda separa “a API errou” de “a API não está lá”.',
                  '0/0 é diferente de 0/2: ninguém está tentando criar pod.',
                  'Eventos são o diário do Kubernetes: o que mudou, e quando.',
                  'Pedir 2 réplicas faz o controlador recriar os pods.',
                  'Conferir na métrica fecha o ciclo.',
                  'Sem registro de quem mudou, a mesma queda volta.']),

    dict(id='lento', nivel=2, min=15, trilhas=TRI, titulo='O app ficou lento', cluster=True,
         relato='Operadora: “Está tudo muito lento. A lista de clientes demora segundos para abrir e o chat trava.”',
         ativo_q=f'({Q_P95} > 400) or vector(0)',
         sinais=[['p95', 'Latência p95', 'ms'], ['cpu', 'CPU do servidor', '%'], ['erros', 'Erros 5xx', '%']],
         causas=['Apareceu um atraso na rede entre a API e o banco', 'A API ficou sem CPU', 'Os clientes estão com internet ruim', 'O disco do MinIO encheu'],
         certa=0,
         dicas=['Meça o p95 e depois separe: é uma rota ou todas?',
                'A CPU está alta? Se não, a API não está trabalhando: está esperando alguém.',
                f'Entre a API e o Mongo existe o mongo-proxy. Veja se ele tem algum “toxic”: {TOX}'],
         passos=[dict(t='Medir o que o cliente sente', d='O p95 passou de 1 s. O normal aqui fica abaixo de 200 ms.', q=Q_P95, un='ms'),
                 dict(t='Ver se é tudo ou uma rota', d='Todas as rotas que usam o banco subiram juntas. Se fosse uma só, a suspeita seria o código dela.', q=Q_ROTA, un='ms'),
                 dict(t='Conferir dentro da API', d=f'O log de auditoria da API ({AUD}) tem “Duration” em cada pedido. Ele também está alto: o tempo é gasto dentro da API.', q=Q_API_P95, un='ms', fonte='loki'),
                 dict(t='A máquina está sem fôlego?', d='A CPU está folgada. Então a API não está trabalhando demais: está esperando alguma coisa responder.', q='100*(1-avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))', un='%'),
                 dict(t='Olhar o caminho até o banco', d='O mongo-proxy (o cano entre a API e o Mongo) tem um toxic chamado “latencia”: 700 ms a mais em cada resposta do banco. É a rede degradada.', cmd=TOX),
                 dict(t='Tirar o atraso (mitigar)', d='Reiniciar o proxy faz ele voltar com a configuração limpa, sem o atraso. Na vida real seria trocar a rota de rede ou o nó com problema.', cmd='kubectl -n balcao rollout restart deploy/mongo-proxy', fix=True),
                 dict(t='Confirmar', d='O p95 volta para baixo de 200 ms em 1 a 2 minutos.', q=Q_P95, un='ms'),
                 dict(t='Prevenir', d='O alerta BalcaoLatenciaAlta avisa quando o p95 passa de 800 ms. E medir o tempo de cada consulta ao banco mostra a camada culpada sem adivinhar.')],
         tipo='auto', falhas=['balcao:lento'],
         aprende=['Ler latência com p95', 'Separar as camadas: cliente, API, rede, banco', 'Distinguir “ocupado” de “esperando”'],
         conceitos=[['p95', '95% dos pedidos foram mais rápidos que esse número. Mostra o que os clientes mais lentos sentem (a média esconde isso).'],
                    ['Latência', 'Quanto tempo leva do pedido à resposta. Cada camada (borda, API, rede, banco) soma o seu pedaço.'],
                    ['Proxy', 'Programa no meio do caminho que repassa a conexão. Aqui, o mongo-proxy fica entre a API e o Mongo e consegue simular rede ruim.']],
         porque='O proxy entre a API e o MongoDB passou a segurar cada resposta do banco por 700 ms (± 300). Uma tela do app faz várias consultas; os atrasos somam e passam de 1 s. A CPU fica baixa porque a API está parada esperando a rede, não calculando.',
         explica=['Medir o sintoma do cliente antes de tudo.',
                  'Uma rota só = código; todas = algo em comum (rede, banco, máquina).',
                  'O log da própria API confirma que o tempo some lá dentro, não antes dela.',
                  'CPU alta = trabalhando; CPU baixa e lento = esperando. Essa diferença economiza horas.',
                  'Seguir o caminho do pedido, camada por camada, até achar onde o tempo some.',
                  'Mitigar é tirar a causa do caminho. A investigação profunda fica para o pós-mortem.',
                  'A taxa de 2 minutos demora para esquecer o período ruim: espere antes de declarar resolvido.',
                  'Alerta no sintoma (p95) + métrica por camada = diagnóstico em minutos.']),

    dict(id='banco', nivel=2, min=15, trilhas=TRI, titulo='Tudo trava e depois dá erro', cluster=True,
         relato='Operadora: “Clico em qualquer coisa, fica carregando uns 5 segundos e aparece erro. Com todo mundo da equipe.”',
         ativo_q=f'1 - clamp_max({Q_ESPEC("mongo-proxy")}, 1)',
         sinais=[['p95', 'Latência p95', 'ms'], ['naoProntoApi', 'Pods da API não prontos', ''], ['repProxy', 'Proxy do banco no ar', '']],
         causas=['A API perdeu o caminho até o banco (o mongo-proxy está com zero réplicas)', 'A API foi escalada para zero', 'A borda tem bug', 'A CPU do servidor está no limite'],
         certa=0,
         dicas=['5 segundos cravados é cara de tempo limite (timeout): alguém não respondeu e a API desistiu.',
                f'Procure erros no log da API: {AUD} |= "ERR"',
                'Quem está entre a API e o Mongo? kubectl -n balcao get deploy'],
         passos=[dict(t='Medir o que o cliente sente', d='O p95 fica em 5 s ou mais. Número redondo assim é tempo limite, não lentidão comum.', q=Q_P95, un='ms'),
                 dict(t='Ler o erro da API', d=f'Em {AUD} |= "ERR" aparece: “A timeout occurred after 5000ms selecting a server … mongo-proxy:27017”. A API não acha o banco.', q=f'sum(count_over_time({AUD} |= "selecting a server" [5m]))', un='linhas', fonte='loki'),
                 dict(t='Ver os pods da API', d='STATUS Running, mas READY 0/1. O processo está vivo, porém reprovado no teste de prontidão (readiness).', cmd='kubectl -n balcao get pods -l app=balcao-api'),
                 dict(t='Ler por que não está pronto', d='Nos eventos: “Readiness probe failed … statuscode: 503”. O /health da API checa o Mongo e responde que não está saudável.', cmd='kubectl -n balcao describe pod -l app=balcao-api'),
                 dict(t='Seguir o caminho até o banco', d='mongo-proxy está 0/0: o cano entre a API e o Mongo foi desligado. O Mongo em si está bem (mongodb-0 segue Running).', cmd='kubectl -n balcao get deploy,statefulset'),
                 dict(t='Religar o proxy (mitigar)', d='O proxy volta, o /health passa a responder 200 e o Kubernetes devolve os pods da API ao tráfego sozinho.', cmd='kubectl -n balcao scale deploy/mongo-proxy --replicas=1', fix=True),
                 dict(t='Confirmar', d='As 2 réplicas da API ficam prontas de novo e o p95 cai.', q=Q_REP('balcao-api'), un='réplicas'),
                 dict(t='Prevenir', d='Alerta para dependência fora (proxy ou banco com 0 réplicas) aponta a causa direto, em vez de só o sintoma. E um tempo limite menor faz o cliente receber o erro antes.')],
         tipo='auto', falhas=['balcao:banco'],
         aprende=['Reconhecer um timeout pelo número', 'Ler readiness e eventos de um pod', 'Seguir a dependência até a causa'],
         conceitos=[['Timeout', 'Tempo máximo que alguém espera uma resposta antes de desistir. Aqui, 5 s para achar o banco.'],
                    ['Readiness', 'Teste que o Kubernetes faz para saber se o pod pode receber clientes. Reprovado = sai do tráfego, mas não é reiniciado.'],
                    ['Dependência', 'Algo de que o serviço precisa para funcionar. A API depende do Mongo; se o caminho até ele some, ela para junto.']],
         porque='O mongo-proxy, que liga a API ao MongoDB, foi escalado para zero. Cada pedido que precisa do banco espera os 5 s do tempo limite e volta 500. O /health também falha, então o Kubernetes marca os pods da API como não prontos. A API está viva; quem sumiu foi a dependência dela.',
         explica=['O formato do número (5 s cravados) já é uma pista.',
                  'O log diz exatamente o que a API tentou e não conseguiu.',
                  'Running não quer dizer pronto. READY é o que conta para o tráfego.',
                  'O evento da sonda liga o sintoma do pod ao /health, que olha o banco.',
                  'Seguir a dependência, um salto de cada vez, até achar quem caiu.',
                  'Religar a dependência resolve; a API se recupera sozinha.',
                  'Conferir que os pods voltaram ao tráfego fecha o incidente.',
                  'Alertar a causa (dependência fora) poupa a investigação inteira.']),

    dict(id='imagem', nivel=2, min=15, trilhas=TRI, titulo='A versão nova não chega', cluster=True,
         relato='Dev: “Mandei a versão lab-2 da API faz 10 minutos e o deploy não termina. O app segue funcionando, mas na versão velha.”',
         ativo_q='sum(kube_pod_container_status_waiting_reason{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)',
         sinais=[['waitApi', 'Contêineres esperando', ''], ['repApi', 'Réplicas prontas', ''], ['erros', 'Erros 5xx', '%']],
         causas=['A imagem balcao-api:lab-2 não existe', 'O banco caiu', 'Faltou memória no servidor', 'A borda bloqueou o deploy'],
         certa=0,
         dicas=['O app está no ar? Então o problema não é o tráfego: é o deploy que não termina.',
                'kubectl -n balcao get pods -l app=balcao-api: tem um pod com STATUS diferente dos outros.',
                'kubectl -n balcao describe pod -l app=balcao-api e leia o evento de pull da imagem.'],
         passos=[dict(t='Confirmar que o cliente está bem', d='Sem erro para o cliente: os pods antigos continuam atendendo enquanto o novo não fica pronto.', q=Q_ERROS, un='%'),
                 dict(t='Achar o pod novo', d='Um pod está em ErrImagePull ou ImagePullBackOff: o Kubernetes não consegue baixar a imagem.', cmd='kubectl -n balcao get pods -l app=balcao-api'),
                 dict(t='Ler o motivo', d='Evento: Failed to pull image "balcao-api:lab-2" … pull access denied / does not exist. A tag não existe em lugar nenhum.', cmd='kubectl -n balcao describe pod -l app=balcao-api'),
                 dict(t='Ver qual revisão trouxe', d='A última revisão diz “Balcão lab-2 (nova versão)”. A anterior, lab-1, funcionava.', cmd='kubectl -n balcao rollout history deploy/balcao-api'),
                 dict(t='Voltar (mitigar)', d='O undo volta para a lab-1 e apaga o pod que não conseguia nascer.', cmd='kubectl -n balcao rollout undo deploy/balcao-api', fix=True),
                 dict(t='Confirmar', d='Nenhum contêiner esperando imagem.', q='sum(kube_pod_container_status_waiting_reason{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)', un='esperando'),
                 dict(t='Prevenir', d='O pipeline só troca a imagem depois de conferir que ela existe no registro. E tag que não muda (ou o digest) evita surpresa.')],
         tipo='auto', falhas=['balcao:imagem'],
         aprende=['Ler o STATUS de um pod', 'Entender o rolling update', 'Desfazer um deploy quebrado'],
         conceitos=[['Imagem', 'O pacote com o programa pronto para rodar. O Kubernetes baixa a imagem antes de subir o contêiner.'],
                    ['ImagePullBackOff', 'Não consegui baixar a imagem; vou esperar cada vez mais entre as tentativas.'],
                    ['Rolling update', 'A troca de versão é gradual: o pod velho só sai quando o novo fica pronto. Por isso o app segue no ar.']],
         porque='O deployment recebeu a imagem balcao-api:lab-2, que nunca foi construída. O pod novo não consegue nascer, e o rolling update (com maxUnavailable 0) mantém os dois pods antigos atendendo. O app segue de pé, mas a versão nova nunca chega e o deploy fica pendurado.',
         explica=['Primeiro saber se tem cliente sofrendo: aqui não tem, então dá para investigar com calma.',
                  'O STATUS do pod já dá o nome do problema.',
                  'Os eventos dizem o motivo exato do pull falhar.',
                  'O histórico mostra qual revisão trouxe a imagem errada.',
                  'Voltar a revisão tira o pod quebrado na hora.',
                  'Sem contêiner esperando, o rollout estabilizou.',
                  'Validar a imagem no pipeline evita o deploy quebrado chegar no cluster.']),

    dict(id='crash', nivel=3, min=20, trilhas=TRI, titulo='A API reinicia sem parar', cluster=True,
         relato='Plantão: “Chegou alerta de contêiner reiniciando na API. O app ainda funciona, mas o pod novo nunca fica pronto. Alguém mexeu na configuração de porta.”',
         ativo_q='sum(kube_pod_status_ready{namespace="balcao",pod=~"balcao-api.*",condition="false"}) or vector(0)',
         sinais=[['reinApi', 'Reinícios da API', ''], ['naoProntoApi', 'Pods não prontos', ''], ['erros', 'Erros 5xx', '%']],
         causas=['A variável APP_URLS tem erro de digitação na porta (50O2, com a letra O)', 'A imagem não existe', 'O banco está lento', 'Falta memória no servidor'],
         certa=0,
         dicas=['RESTARTS subindo quer dizer que alguém mata o contêiner. Quem? Leia os eventos do pod.',
                '“Liveness probe failed … connection refused”: ninguém escuta na porta 5002. Em que porta a API subiu? Veja o log.',
                'Compare a configuração: kubectl -n balcao get deploy balcao-api -o yaml (procure env).'],
         passos=[dict(t='Ver os reinícios', d='O contador de reinícios da API sobe a cada minuto.', q='sum(kube_pod_container_status_restarts_total{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)', un='reinícios'),
                 dict(t='Olhar os pods', d='Um pod com READY 0/1 e RESTARTS crescendo. Os outros dois seguem atendendo (é o rolling update protegendo o cliente).', cmd='kubectl -n balcao get pods -l app=balcao-api'),
                 dict(t='Ler quem mata o contêiner', d='“Liveness probe failed … connect: connection refused” e “will be restarted”. O Kubernetes bate na porta 5002, ninguém atende, e ele reinicia o contêiner.', cmd='kubectl -n balcao describe pod -l app=balcao-api'),
                 dict(t='Ver em que porta a API subiu', d=f'Busque {AUD} |= "50O2". O log diz que o servidor sobe em http://+:50O2. Leia devagar: é a letra O, não o zero. A porta não vale e a API não escuta onde deveria.', q=f'sum(count_over_time({AUD} |= "50O2" [10m]))', un='linhas', fonte='loki'),
                 dict(t='Achar a mudança', d='A última revisão: “porta configurável por variável”. Foi ela que trouxe a variável APP_URLS errada.', cmd='kubectl -n balcao rollout history deploy/balcao-api'),
                 dict(t='Voltar (mitigar)', d='O undo devolve a configuração anterior, sem a variável. O pod quebrado sai.', cmd='kubectl -n balcao rollout undo deploy/balcao-api', fix=True),
                 dict(t='Confirmar', d='Zero pods não prontos e os reinícios param de subir.', q='sum(kube_pod_status_ready{namespace="balcao",pod=~"balcao-api.*",condition="false"}) or vector(0)', un='pods'),
                 dict(t='Prevenir', d='Validar a configuração no pipeline (porta é número) e usar startupProbe para separar “ainda subindo” de “quebrado”.')],
         tipo='auto', falhas=['balcao:crash'],
         aprende=['Ler RESTARTS e eventos de liveness', 'Achar no log o que o programa realmente fez', 'Comparar revisões para achar a mudança'],
         conceitos=[['Liveness', 'Teste que o Kubernetes faz para saber se o programa está vivo. Reprovado várias vezes = ele reinicia o contêiner.'],
                    ['CrashLoopBackOff', 'O contêiner cai, volta, cai de novo; o Kubernetes espera cada vez mais entre as tentativas.'],
                    ['Variável de ambiente', 'Configuração passada ao programa de fora, sem mudar o código. Um caractere errado nela muda tudo.']],
         porque='A revisão nova pôs APP_URLS=http://+:50O2 (com a letra O). A API sobe, mas não escuta na porta 5002. A sonda de vida bate na 5002, ninguém atende, e o Kubernetes reinicia o contêiner sem parar. Os pods antigos seguram o tráfego, então o cliente quase não sente, mas o deploy nunca termina.',
         explica=['O contador de reinícios é o sintoma que gerou o alerta.',
                  'READY 0/1 com RESTARTS subindo = o processo está sendo morto, não morrendo de fome.',
                  'Os eventos dizem quem mata e por quê.',
                  'O log mostra o que o programa fez de fato; aqui, a porta errada.',
                  'Comparar revisões encontra a mudança que trouxe o problema.',
                  'Undo volta para a configuração que funcionava.',
                  'Conferir que os reinícios pararam fecha o ciclo.',
                  'Teste de configuração antes do deploy pega o erro sem ninguém acordar.']),

    dict(id='tempestade', nivel=3, min=20, trilhas=TRI, titulo='Lento e com erro ao mesmo tempo', cluster=True,
         relato='Diretoria: “O app está lento E dando erro. Resolvam já.”',
         ativo_q=Q_500,
         sinais=[['p95', 'Latência p95', 'ms'], ['e500', '500 por segundo', '/s'], ['erros', 'Erros 5xx', '%']],
         causas=['Duas causas ao mesmo tempo: atraso na rede até o banco e a versão 1.5.0 da borda', 'Uma causa só: o banco caiu', 'A API está sem réplicas', 'O tráfego dobrou'],
         certa=0,
         dicas=['São dois sintomas. Trate como duas perguntas: por que está lento? por que dá 500?',
                'O motivo dos 500 está no log da borda. O da lentidão está no caminho até o banco.',
                'Conserte um e confira o outro. Sintoma que fica = causa que falta.'],
         passos=[dict(t='Separar os sintomas', d='Tem 500 (erro) e p95 alto (lentidão). Podem ter causas diferentes: não conclua antes de olhar cada um.', q=Q_500, un='/s'),
                 dict(t='Motivo dos 500', d=f'Em {BORDA} |= "status=500" o motivo é “cache v2” na versão 1.5.0. Não tem nada a ver com o banco.', q=f'sum(count_over_time({BORDA} |= "cache v2" [5m]))', un='linhas', fonte='loki'),
                 dict(t='Motivo da lentidão', d='O proxy do banco tem o toxic “latencia” (700 ms). Isso explica a lentidão, não os 500.', cmd=TOX),
                 dict(t='Mitigar os 500', d='Volte a borda. Os 500 somem, mas o app continua lento: prova de que eram duas causas.', cmd='kubectl -n balcao rollout undo deploy/balcao-borda'),
                 dict(t='Mitigar a lentidão', d='Reinicie o proxy para tirar o atraso. Só agora as duas causas saíram.', cmd='kubectl -n balcao rollout restart deploy/mongo-proxy', fix=True),
                 dict(t='Confirmar', d='p95 de volta para baixo de 200 ms e nenhum 500.', q=Q_P95, un='ms'),
                 dict(t='Prevenir', d='No pós-mortem, registre as duas causas separadas. Juntar tudo numa explicação só esconde a segunda até ela voltar.')],
         tipo='auto', falhas=['balcao:lento', 'balcao:erros'],
         aprende=['Separar sintomas antes de concluir', 'Investigar duas causas em paralelo', 'Usar mitigação parcial como prova'],
         conceitos=[['Duas causas', 'Sintomas ao mesmo tempo não são, por força, uma causa só.'],
                    ['500 x lentidão', '500 é a aplicação errando. Lentidão é alguém demorando. Cada um tem seu caminho.'],
                    ['Mitigação parcial', 'Resolver uma causa e ver o sintoma diminuir sem sumir é sinal de que há outra.']],
         porque='Duas falhas ao mesmo tempo: a borda 1.5.0 devolve 500 numa parte dos pedidos, e o proxy do banco atrasa cada resposta em 700 ms. Quem procura uma causa só acha uma, conserta, e o app continua ruim.',
         explica=['Dois sintomas, duas perguntas.',
                  'O log dos 500 mostra que eles nascem na borda, sem passar pelo banco.',
                  'A lentidão tem outro endereço: o caminho até o banco.',
                  'Consertar uma e ver o resto ficar é a prova de que havia duas.',
                  'Duas causas, duas mitigações.',
                  'Só termina quando os dois sinais voltaram ao normal.',
                  'Registrar as duas evita que a segunda volte esquecida.']),

    dict(id='silencio', nivel=2, min=15, trilhas=['monitoramento', 'incidentes'], titulo='Ninguém foi avisado', cluster=True,
         relato='Cliente, por e-mail: “Faz um tempo que o app dá erro. Vocês não estavam sabendo?”',
         ativo_q=Q_500,
         sinais=[['erros', 'Erros 5xx', '%'], ['e500', '500 por segundo', '/s']],
         causas=['O alerta disparou, mas não existe Alertmanager para entregar o aviso', 'A regra de alerta foi apagada', 'O Prometheus está fora', 'O limiar do alerta está alto demais'],
         certa=0,
         dicas=['Primeiro confirme o problema: a taxa de 5xx.', 'Abra Prometheus › Alerts. A regra BalcaoErros5xx disparou?',
                'Disparar não é avisar. Quem entrega o alerta para uma pessoa? Veja Status › Runtime & Build Information, campo Alertmanagers.'],
         passos=[dict(t='Confirmar o problema', d='A taxa de 5xx está alta há minutos.', q=Q_ERROS, un='%'),
                 dict(t='Ver se o alerta disparou', d='BalcaoErros5xx está em firing: a detecção funcionou.', q='count(ALERTS{alertname="BalcaoErros5xx",alertstate="firing"}) or vector(0)', un='alertas'),
                 dict(t='Achar onde o aviso parou', d='O Prometheus não conhece nenhum Alertmanager: o alerta fica só na tela dele, ninguém recebe.', q='prometheus_notifications_alertmanagers_discovered', un='alertmanagers'),
                 dict(t='Mitigar (o cliente primeiro)', d='Volte a borda para a versão anterior: os 500 param.', cmd='kubectl -n balcao rollout undo deploy/balcao-borda', fix=True),
                 dict(t='Prevenir', d='Ligar um Alertmanager com um canal (e-mail, Telegram) e um alerta “Watchdog” que sempre dispara: se ele parar de chegar, o caminho do aviso quebrou.')],
         tipo='auto', falhas=['balcao:erros'],
         aprende=['Separar detectar de avisar', 'Seguir o caminho do alerta até a pessoa', 'Watchdog: alerta que prova que o aviso funciona'],
         conceitos=[['Firing não é aviso', 'O Prometheus decide que o alerta está firing; quem manda para uma pessoa é o Alertmanager.'],
                    ['Alertmanager', 'Recebe os alertas, agrupa, silencia e envia para e-mail, chat ou telefone.'],
                    ['Watchdog', 'Alerta que sempre dispara. Se para de chegar, o caminho do aviso quebrou.']],
         porque='A regra funcionou: o alerta foi para firing. Mas o homelab não tem Alertmanager, então o alerta fica só na tela do Prometheus. Detecção sem entrega é o mesmo que não ter alerta para quem não está olhando.',
         explica=['Confirmar o impacto antes de investigar o monitoramento.',
                  'Se a regra não tivesse disparado, o problema seria a regra. Disparou: o problema está depois dela.',
                  'Essa métrica diz quantos Alertmanagers o Prometheus conhece. Zero = ninguém para entregar.',
                  'O cliente vem antes do monitoramento.',
                  'Watchdog é o teste contínuo do caminho de aviso.']),
]
CHECKS = {   # gabaritos conferidos no lab (None = exercício sem conferência automática)
    'o7': dict(pergunta='Quantos MB as 2 réplicas da API usam somadas? (±25%)', q='sum(container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"}) / 1e6', tol=0.25, rel=True),
    'o3': dict(pergunta='Qual o p95 do Balcão agora, em ms? (±40%)', q=Q_P95, tol=0.4, rel=True),
    'l1': dict(pergunta='Quantas linhas a API do Balcão escreveu nos últimos 5 minutos? (±20%)', q='sum(count_over_time({namespace="balcao", app="balcao-api"}[5m]))', tol=0.2, rel=True, fonte='loki'),
    'l2': dict(pergunta='Quantos POST a API recebeu nos últimos 15 minutos? (±3)', q='sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: POST" [15m])) or vector(0)', tol=3, fonte='loki'),
    'l3': dict(pergunta='Qual o p95 do Duration da API nos últimos 5 minutos, em ms? (±50%)', q='max(quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>` | unwrap dur [5m]))', tol=0.5, rel=True, fonte='loki'),
    'i1': dict(pergunta='Quantas requisições por segundo o Balcão recebe agora? (±40%)', q='sum(rate(balcao_http_requests_total[2m]))', tol=0.4, rel=True),
    'd1': None,
}
def _explore_loki(expr):
    import urllib.parse
    p = {'a': {'datasource': 'loki', 'queries': [{'refId': 'A', 'expr': expr, 'queryType': 'range', 'editorMode': 'code', 'datasource': {'type': 'loki', 'uid': 'loki'}}], 'range': {'from': 'now-15m', 'to': 'now'}}}
    return {'r': 'Grafana · Explore (Loki)', 'p': 3000, 'c': '/explore?schemaVersion=1&orgId=1&panes=' + urllib.parse.quote(json.dumps(p, separators=(',', ':')))}


ABRIR = {   # links que abrem a ferramenta já com a consulta do lab (None = sem link pronto)
    'l1': _explore_loki('{namespace="balcao", app="balcao-api"}'),
    'l2': _explore_loki('{namespace="balcao", app="balcao-api"} |= "Method: POST"'),
    'l3': _explore_loki('{namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>`'),
    'd1': None,
}
ORDEM_INC = ['erros', 'fora', 'lento', 'banco', 'imagem', 'zero', 'silencio', 'drift', 'crash', 'tempestade']
CONQUISTA_CACADOR = ['cacador', 'Caçador de gargalo', 'achou sozinho a lentidão entre a API e o banco']


def main():
    d = json.load(open(ARQ, encoding='utf-8'))
    antigos = {e['id']: e for e in d['exercicios']}
    for e in EX:   # o que foi testado no homelab continua: check e link de abrir
        a = antigos.get(e['id'])
        if a:
            if 'check' not in e and a.get('check'): e['check'] = a['check']
            if 'abrir' not in e and a.get('abrir'): e['abrir'] = a['abrir']
    for e in EX:
        if e['id'] in CHECKS:
            if CHECKS[e['id']]: e['check'] = CHECKS[e['id']]
            else: e.pop('check', None)
        if e['id'] in ABRIR:
            if ABRIR[e['id']]: e['abrir'] = ABRIR[e['id']]
            else: e.pop('abrir', None)
    from aulas_extra import ZERO, ZERO_TRILHA, AULAS_ZERO, DESAFIOS
    from aulas_docker import DOCKER, DOCKER_TRILHA, AULAS_DOCKER, DESAFIOS_DOCKER
    EX[:0] = [x for x in ZERO + DOCKER if x['id'] not in {e['id'] for e in EX}]
    DESAFIOS = {**DESAFIOS, **DESAFIOS_DOCKER}
    ids = [e['id'] for e in EX]
    assert len(ids) == len(set(ids)), 'id repetido'
    faltam = set(antigos) - set(ids)
    assert not faltam, f'exercícios antigos sem versão nova: {faltam}'
    for c in d['certificacoes']:
        for p in c['pratica']: assert p in ids, (c['id'], p)
    # padrão de curso: cada exercício é uma aula com exercício de múltipla escolha e "o que aprendemos" (aulas_conteudo.py)
    from aulas_conteudo import AULAS
    AULAS = {**AULAS, **AULAS_ZERO, **AULAS_DOCKER}
    assert set(AULAS) == set(ids), ('aulas sem conteúdo ou sobrando', set(AULAS) ^ set(ids))
    for e in EX:
        p, alts, apr = AULAS[e['id']]
        assert sum(1 for a in alts if a[1]) == 1 and len(alts) >= 3 and len(apr) >= 2, e['id']
        e['mc'] = {'p': p, 'alts': [[t, bool(c), com] for t, c, com in alts]}
        e['apr'] = apr
    import re as _re
    assert set(DESAFIOS) == set(ids), ('aulas sem desafio ou sobrando', set(DESAFIOS) ^ set(ids))
    for e in EX:
        tipo, t, val, sol, por = DESAFIOS[e['id']]
        dz = {'tipo': tipo, 't': t, 'sol': sol, 'por': por}
        if tipo == 'rx': _re.compile(val); dz['rx'] = val
        elif tipo == 'num': q, tol, rel, fonte = val; dz['check'] = {'q': q, 'tol': tol, **({'rel': True} if rel else {}), **({'fonte': fonte} if fonte else {})}
        else: assert tipo == 'eu', e['id']
        e['desafio'] = dz
    d['formacao'] = FORMACAO
    d['docs'] = DOCS
    d['trilhas'] = [ZERO_TRILHA, DOCKER_TRILHA] + [t for t in TRILHAS if t['id'] not in ('zero', 'docker')]
    d['niveisEx'] = NIVEIS_EX
    d['exercicios'] = EX
    velhos = {i['id']: i for i in d['incidentes']}
    incs = {}
    for k, v in INC.items():   # os que continuam do arquivo (monitor do Mongo e drift do Terraform)
        i = velhos[k]; i['conceitos'] = v['conceitos']; i['porque'] = v['porque']
        assert len(v['explica']) == len(i['passos']), (k, len(v['explica']), len(i['passos']))
        for p, x in zip(i['passos'], v['explica']): p['e'] = x
        incs[k] = i
    for n in NOVOS_INC:
        n = json.loads(json.dumps(n)); ex = n.pop('explica')
        assert len(ex) == len(n['passos']), (n['id'], len(ex), len(n['passos']))
        assert sum(1 for p in n['passos'] if p.get('fix')) == 1, n['id']
        assert all(k in SINAIS_OK for k, _, _ in n['sinais']), n['id']
        for p, x in zip(n['passos'], ex): p['e'] = x
        incs[n['id']] = n
    assert set(incs) == set(ORDEM_INC), set(incs) ^ set(ORDEM_INC)
    d['incidentes'] = [incs[k] for k in ORDEM_INC]
    d['conquistas'] = [CONQUISTA_CACADOR if c[0] == 'cacador' else c for c in d['conquistas']]
    json.dump(d, open(ARQ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(EX), 'exercícios ·', dict(Counter((e['trilha'], e['nivel']) for e in EX)))
    print(len(d['incidentes']), 'incidentes:', ', '.join(f"{i['id']}(n{i['nivel']})" for i in d['incidentes']))


FORMACAO = {
    'nome': 'Formação SRE na prática',
    'desc': 'Do terminal ao pós-mortem, operando o Balcão de verdade no laboratório: medir, ler logs, cuidar do Kubernetes, '
            'alertar, automatizar com Terraform e resolver incidentes reais.',
    'ordem': ['zero', 'docker', 'kubernetes', 'terminal', 'observabilidade', 'logs', 'monitoramento', 'terraform', 'incidentes'],
}
# "Para saber mais": a documentação oficial de cada ferramenta (sempre a mesma página de entrada, estável)
DOCS = {
    'prometheus': [['Documentação do Prometheus', 'https://prometheus.io/docs/introduction/overview/'], ['Guia do PromQL', 'https://prometheus.io/docs/prometheus/latest/querying/basics/']],
    'grafana': [['Documentação do Grafana', 'https://grafana.com/docs/grafana/latest/'], ['LogQL (Loki)', 'https://grafana.com/docs/loki/latest/query/']],
    'kubernetes': [['Conceitos do Kubernetes (em português)', 'https://kubernetes.io/pt-br/docs/concepts/'], ['Referência do kubectl', 'https://kubernetes.io/docs/reference/kubectl/']],
    'terminal': [['Documentação do PowerShell (em português)', 'https://learn.microsoft.com/pt-br/powershell/'], ['Comandos do cmd', 'https://learn.microsoft.com/pt-br/windows-server/administration/windows-commands/windows-commands']],
    'terraform': [['Documentação do Terraform', 'https://developer.hashicorp.com/terraform/docs'], ['Tutoriais oficiais', 'https://developer.hashicorp.com/terraform/tutorials']],
    'Z': [['Manual do Zabbix (em português)', 'https://www.zabbix.com/documentation/current/pt/manual']],
    'mongodb': [['Manual do MongoDB', 'https://www.mongodb.com/docs/manual/'], ['explain e planos de consulta', 'https://www.mongodb.com/docs/manual/reference/explain-results/']],
    'docker': [['Documentação do Docker', 'https://docs.docker.com/']],
    'sre': [['Livro de SRE do Google (grátis, em inglês)', 'https://sre.google/sre-book/table-of-contents/']],
}


SINAIS_OK = {'p95', 'erros', 'e500', 'e503', 'rps', 'repApi', 'repProxy', 'waitApi', 'naoProntoApi', 'reinApi', 'mongoUp', 'cpu',
             'alvosFora', 'repMongo', 'pods', 'espera', 'reinBalcao', 'repTf', 'siteTf'}


if __name__ == '__main__':
    main()
