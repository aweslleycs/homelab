# -*- coding: utf-8 -*-
"""Conteúdo das aulas no padrão de curso (sem IA): para cada exercício do currículo,
um exercício de múltipla escolha com comentário em cada alternativa e o "o que aprendemos".

Formato: id: (pergunta, [(alternativa, certa?, comentário), ...], [aprendemos, ...])
A primeira alternativa listada é a certa só por convenção de escrita; a tela embaralha a ordem
de um jeito fixo por aula (o mesmo para todo mundo). O curriculo.py junta isto no trilhas.json
como ex['mc'] e ex['apr'] e falha se faltar alguma aula.
"""

AULAS = {
# ------------------------------------------------------------------ Métricas (observabilidade)
'o1': ('O Prometheus mostra up = 0 para um alvo. O que isso quer dizer?', [
    ('A última visita do Prometheus àquele endereço falhou, então os dados dele param de chegar.', 1, 'Isso. O Prometheus vai buscar as métricas (scrape); up = 0 é a visita que não deu certo.'),
    ('O serviço mandou 0 métricas para o Prometheus.', 0, 'O Prometheus não recebe métricas enviadas: é ele que vai buscar em cada alvo.'),
    ('O alvo está no ar, mas sem tráfego de clientes.', 0, 'Tráfego zero não mexe no up. Um serviço parado de clientes ainda responde à coleta com up = 1.'),
], ['O Prometheus busca as métricas em cada alvo (scrape), em intervalos fixos.',
    'Cada visita gera a métrica up: 1 respondeu, 0 falhou.',
    'count(up == 1) conta os alvos no ar e up == 0 mostra quem caiu.']),

'o7': ('Você consultou container_memory_working_set_bytes e apareceu 152000000. Como ler isso?', [
    ('São bytes: dividindo por 1e6 dá cerca de 152 MB.', 1, 'Certo. O Prometheus guarda tudo em unidade base (bytes, segundos); você converte na leitura.'),
    ('São 152 milhões de requisições atendidas pelo pod.', 0, 'O nome da métrica diz o que ela mede: memory ... bytes. Requisição seria um counter de requests.'),
    ('É um counter: precisa de rate() antes de ler.', 0, 'Memória é gauge (sobe e desce). Lê-se direto; rate() é para counter, que só sobe.'),
], ['Gauge é um valor que sobe e desce e se lê direto, como um termômetro.',
    'O Prometheus guarda em bytes e segundos; dividir por 1e6 dá MB.',
    'Filtrar pelos rótulos certos (namespace, pod) separa a API do resto do cluster.']),

'o5': ('Como achar uma métrica quando você não sabe o nome exato dela?', [
    ('Digitar o começo do nome (ex.: windows_logical) na aba Query e ver o que o autocompletar sugere.', 1, 'É o caminho mais rápido. As métricas de um exportador começam com o mesmo prefixo.'),
    ('Abrir o rules.yml e procurar lá.', 0, 'O rules.yml só tem as métricas usadas em alertas, não todas as que existem.'),
    ('Reiniciar o Prometheus para ele listar tudo.', 0, 'Reiniciar não ajuda e ainda cria um buraco nos dados.'),
], ['Métricas do Windows vêm do windows_exporter e começam com windows_.',
    'O autocompletar da aba Query é o catálogo de métricas.',
    'Duas métricas com os mesmos rótulos podem ser divididas para virar porcentagem.']),

'o2': ('Por que windows_cpu_time_seconds_total sozinho não diz se a CPU está alta?', [
    ('É um counter que só sobe desde o boot; o que interessa é a velocidade de subida, que o rate() calcula.', 1, 'Exato. O valor cru é o acumulado; rate() dá quanto subiu por segundo na janela.'),
    ('Porque está em segundos e precisa ser convertido para minutos.', 0, 'A unidade não é o problema: mesmo convertido, o total acumulado não diz nada sobre agora.'),
    ('Porque só mede o núcleo 0.', 0, 'A métrica tem uma série por núcleo (rótulo core). O problema é ser counter.'),
], ['Counter só sobe (e zera quando o processo reinicia).',
    'rate(x[2m]) é a velocidade média do counter na janela, já tratando os zeramentos.',
    'Uso de CPU = 100 × (1 − fração do tempo em idle).']),

'o8': ('Você quer saber "quantas requisições o Balcão recebeu na última hora". Qual função usar?', [
    ('increase(balcao_http_requests_total[1h]), somado.', 1, 'Isso. increase responde "quantos no período"; rate responde "quantos por segundo".'),
    ('rate(balcao_http_requests_total[1h]).', 0, 'Daria a média por segundo na hora. Para o total, multiplique por 3600 ou use increase.'),
    ('balcao_http_requests_total direto.', 0, 'O valor cru é o total desde que o contador começou, não o da última hora.'),
], ['rate = por segundo; increase = total no período.',
    'increase(x[1h]) ≈ rate(x[1h]) × 3600.',
    'Gráficos e alertas usam rate; perguntas de "quantos" usam increase.']),

'o9': ('O tráfego total subiu e você quer saber de qual rota veio. Qual consulta ajuda?', [
    ('sum by (rota)(rate(balcao_http_requests_total[5m]))', 1, 'Certo: by (rota) mantém uma linha por rota e mostra quem puxa o número.'),
    ('sum(rate(balcao_http_requests_total[5m]))', 0, 'Sem by vira um número só e a pista some.'),
    ('sum without (rota)(rate(balcao_http_requests_total[5m]))', 0, 'without (rota) faz o contrário: joga fora justamente o rótulo que você quer ver.'),
], ['Toda série tem rótulos; agregadores juntam séries.',
    'by escolhe os rótulos que ficam; without escolhe os que saem.',
    'Quebrar por dimensão (rota, status) é o primeiro passo de qualquer investigação.']),

'o4': ('Por que o painel mostra a taxa de erro em % e não o número de erros?', [
    ('Porque o número absoluto engana quando o tráfego muda; a razão erros/total diz quantos clientes sofrem.', 1, 'Isso. 50 erros em 100 pedidos é grave; 50 em 100 mil, não.'),
    ('Porque o Grafana não sabe mostrar números inteiros.', 0, 'Ele mostra qualquer unidade; a escolha é de leitura, não de ferramenta.'),
    ('Porque erro em número só funciona no Zabbix.', 0, 'Não tem relação com a ferramenta: é uma questão de comparar com o tráfego.'),
], ['Painel bom responde uma pergunta de negócio e tem título que diz qual.',
    'Taxa de erro é razão: erros ÷ total. clamp_min evita divisão por zero.',
    'Unidade certa e limiar (threshold) visível deixam o painel legível em 2 segundos.']),

'o3': ('O p95 da API é 180 ms. O que isso significa?', [
    ('95% das requisições foram mais rápidas que 180 ms; 5% demoraram mais.', 1, 'Isso. O percentil mostra a experiência de quase todos, inclusive a cauda que a média esconde.'),
    ('A média das requisições foi 180 ms.', 0, 'Média é outra conta e costuma ser bem menor: poucos pedidos lentos quase não mexem nela.'),
    ('95 requisições levaram 180 ms.', 0, 'O 95 é porcentagem, não quantidade.'),
], ['A média esconde o cliente que esperou muito; o p95 mostra.',
    'Latência é guardada em baldes (le = "menor ou igual a").',
    'histogram_quantile(0.95, sum by (le)(rate(..._bucket[2m]))) estima o p95.']),

'o6': ('Para que serve o Explore do Grafana numa investigação?', [
    ('Testar consultas e comparar séries rapidamente, sem criar nem salvar painel.', 1, 'É o rascunho do Grafana: rápido para perguntar e descartar.'),
    ('Publicar um dashboard para o time.', 0, 'Dashboard é outra tela. No Explore nada é salvo para o time.'),
    ('Configurar alertas.', 0, 'Alertas ficam em Alerting. O Explore é só para consultar.'),
], ['O Explore é o rascunho: consulta, compara e descarta.',
    'p95 por rota = histogram_quantile com by (le, rota).',
    'Split põe duas consultas lado a lado no mesmo período.']),

'o10': ('Um pod da API usa 95% do limite de memória. O que acontece se ele passar de 100%?', [
    ('O container é morto (OOMKilled) e reinicia.', 1, 'Isso. Limite de memória é teto duro; passou, o processo morre.'),
    ('Ele fica mais lento, mas continua rodando.', 0, 'Isso acontece com CPU (throttling). Memória não tem como frear: o processo é morto.'),
    ('O Kubernetes aumenta o limite sozinho.', 0, 'O limite só muda se alguém mudar o manifesto (ou um autoscaler vertical, que não existe aqui).'),
], ['Saturação é quão cheio está o recurso que acaba primeiro.',
    'Uso ÷ limite mostra a distância até o OOMKilled.',
    'max_over_time e offset 1d comparam o agora com o pico e com ontem.']),

'o11': ('Qual a vantagem de uma recording rule?', [
    ('A conta pesada roda uma vez a cada intervalo e todos leem a série pronta, igual para todos.', 1, 'Certo: mais rápido, mais barato e sem cada painel com uma versão da conta.'),
    ('Ela dispara alertas por e-mail.', 0, 'Quem dispara é a regra de alerta (alert:). A de gravação (record:) só grava uma série nova.'),
    ('Ela apaga métricas antigas para economizar disco.', 0, 'Retenção é configuração do Prometheus; recording rule cria dados, não apaga.'),
], ['record: grava o resultado de uma expressão como métrica nova.',
    'Convenção de nome: nível:métrica:operação (balcao:p95_ms:2m).',
    'Depois de editar o rules.yml, recarregue o Prometheus e confira em /rules.']),

'o12': ('Por que pôr o id do usuário como rótulo de uma métrica é perigoso?', [
    ('Cada valor diferente vira uma série nova; com milhares de usuários, a memória do Prometheus explode.', 1, 'Isso é a cardinalidade explodindo. Rótulo deve ter poucos valores possíveis.'),
    ('Porque o Prometheus não aceita números em rótulos.', 0, 'Aceita. O problema é a quantidade de valores diferentes, não o tipo.'),
    ('Porque expõe dados pessoais no Grafana.', 0, 'Também é um cuidado, mas o problema técnico aqui é a quantidade de séries.'),
], ['Cada combinação de rótulos é uma série guardada na memória.',
    'prometheus_tsdb_head_series diz quantas séries estão ativas.',
    'Status → TSDB Status mostra quais métricas e rótulos pesam mais.']),

'o13': ('Com SLO de 99,5% em 30 dias, o que é o error budget?', [
    ('Os 0,5% de requisições que podem falhar no período sem quebrar a meta.', 1, 'Isso. Gastou o budget, a prioridade vira confiabilidade em vez de novidade.'),
    ('O dinheiro reservado para pagar multa ao cliente.', 0, 'É uma "verba" de erros, não de dinheiro (multa é assunto de SLA).'),
    ('O tempo máximo para resolver um incidente.', 0, 'Isso seria uma meta de MTTR, outra coisa.'),
], ['SLI é a medida; SLO é a meta; error budget é o erro que a meta permite.',
    'SLI = requisições boas ÷ total, numa janela.',
    'Burn rate = quão rápido o budget está sendo gasto (1 = no ritmo exato).']),

'o14': ('Por que guardar o JSON do dashboard no git e provisionar?', [
    ('Porque painel feito só na tela some se o Grafana for recriado; como código, volta igual e tem histórico.', 1, 'Isso. Dashboard como código é versionado, revisado e recriável.'),
    ('Porque o Grafana não salva dashboards.', 0, 'Salva, no banco dele. O problema é que o banco pode ser perdido e não tem revisão.'),
    ('Porque variáveis só funcionam em JSON.', 0, 'Variáveis funcionam na tela; o JSON só registra tudo.'),
], ['Variáveis ($rota, $__rate_interval) fazem um painel servir para vários casos.',
    'Settings → JSON Model exporta o painel inteiro.',
    'O provisioning carrega dashboards de arquivos quando o Grafana sobe.']),

# ------------------------------------------------------------------ Logs
'l1': ('Por que toda consulta no Loki começa com um seletor entre chaves, como {namespace="balcao"}?', [
    ('Porque o Loki indexa só os rótulos; primeiro você escolhe os fluxos, depois filtra o texto.', 1, 'Isso. É o que deixa o Loki barato: ele não indexa cada palavra.'),
    ('Porque é obrigatório informar o namespace do Kubernetes.', 0, 'Qualquer rótulo serve (job, container, app...). Não precisa ser namespace.'),
    ('Porque sem chaves a busca vira PromQL.', 0, 'LogQL e PromQL se parecem, mas o motivo das chaves é o índice por rótulo.'),
], ['O Loki indexa rótulos (job, namespace, app, pod), não o texto.',
    'O seletor {…} escolhe os fluxos; o resto da consulta filtra.',
    'count_over_time transforma linhas em número.']),

'l2': ('Qual filtro mostra só as linhas com status 4xx ou 5xx?', [
    ('|~ "Status: (4|5)[0-9][0-9]"', 1, 'Certo: |~ usa expressão regular, e (4|5) pega os dois casos.'),
    ('|= "Status: 4|5"', 0, '|= procura o texto literal, com a barra e tudo. Não interpreta "ou".'),
    ('!= "Status: 200"', 0, 'Tira só o 200: sobram 201, 204, 302... não só erros.'),
], ['|= contém, != não contém, |~ casa regex, !~ não casa.',
    'Os filtros rodam em sequência: ponha primeiro o que corta mais.',
    'Filtro de linha é o jeito mais barato de buscar no Loki.']),

'l6': ('O que o | logfmt faz numa linha como "rota=/api/x status=500 ms=812"?', [
    ('Transforma cada chave=valor em campo, e aí dá para filtrar por número: | status >= 500.', 1, 'Isso. Com campos, você compara valores em vez de procurar texto.'),
    ('Formata a linha com cores para ler melhor.', 0, 'Não muda a aparência: cria campos para filtrar e agrupar.'),
    ('Converte a linha em métrica do Prometheus.', 0, 'Continua sendo log no Loki; os campos são temporários, só na consulta.'),
], ['Log estruturado (logfmt, JSON) já vem com campos.',
    '| logfmt cria os campos; | status >= 500 filtra por valor.',
    'sum by (motivo)(count_over_time(...)) conta erros por motivo.']),

'l3': ('A linha de auditoria não é logfmt nem JSON. Como extrair a duração dela?', [
    ('Com | pattern, descrevendo o formato da linha e capturando <dur>; depois | unwrap dur para virar número.', 1, 'Isso. pattern dá nome às partes; unwrap transforma texto em número.'),
    ('Com | logfmt, que entende qualquer formato.', 0, 'logfmt só entende chave=valor. Essa linha usa "Chave: valor | ...".'),
    ('Não dá: só métrica tem duração.', 0, 'Dá sim: com pattern e unwrap você calcula percentis direto do log.'),
], ['| pattern descreve a linha: <nome> captura, <_> ignora.',
    '| unwrap campo transforma texto em número para as funções _over_time.',
    'Com isso dá para ter "métrica" onde o app não exporta nenhuma.']),

'l4': ('O pod foi recriado e o kubectl logs não mostra o erro de ontem à noite. Onde achar?', [
    ('No Loki, que recebeu os logs do pod antigo e guarda 7 dias.', 1, 'Isso. O kubectl logs lê só a vida atual (e a anterior com --previous); o Loki guarda o histórico.'),
    ('Com kubectl logs --since=24h.', 0, '--since só filtra o que ainda existe no nó. O pod antigo levou o log junto.'),
    ('No describe do pod novo.', 0, 'O describe mostra eventos e estado, não o log da aplicação.'),
], ['kubectl logs lê do nó e só da vida atual do container.',
    'O Alloy manda os logs para o Loki, que guarda 7 dias.',
    'É assim que se investiga o que aconteceu de madrugada.']),

'l7': ('Quando faz sentido um alerta a partir de log em vez de métrica?', [
    ('Quando o sinal só existe no log, como uma mensagem de erro específica.', 1, 'Isso. Se já existe métrica, ela é mais barata e estável; log entra quando não há outra fonte.'),
    ('Sempre: alerta de log é mais rápido.', 0, 'Não é: consultar log custa mais que ler uma série pronta.'),
    ('Nunca: o Grafana não alerta com Loki.', 0, 'Alerta, sim: avalia consultas LogQL de métrica (count_over_time, rate).'),
], ['O Grafana avalia uma consulta LogQL de métrica como avalia uma PromQL.',
    'Reduce (Last) + Threshold + Pending period formam a regra.',
    'Teste a regra com um incidente: Normal → Pending → Firing.']),

'l5': ('Onde é mais barato cortar log que não serve para nada?', [
    ('Na coleta (no Alloy), antes de enviar ao Loki.', 1, 'Isso. Linha descartada na coleta não ocupa disco, memória nem tempo de busca.'),
    ('No Grafana, escondendo na consulta.', 0, 'Esconder na consulta não economiza nada: a linha já foi guardada.'),
    ('Apagando o Loki toda semana.', 0, 'Perde-se o que importa junto com o ruído.'),
], ['Log também custa: disco, memória e tempo de busca.',
    'topk(5, sum by (container)(count_over_time(...))) acha quem mais escreve.',
    'stage.match com action "drop" no Alloy descarta na origem.']),

'l8': ('Por que juntar métrica e log no mesmo dashboard?', [
    ('O gráfico mostra quando piorou e o log mostra por quê, no mesmo período.', 1, 'Isso. Mudar o período muda os dois juntos e a investigação fica num lugar só.'),
    ('Porque o Loki só funciona dentro de dashboards.', 0, 'O Loki funciona no Explore também. O ganho é ver os dois lado a lado.'),
    ('Para economizar consultas ao Prometheus.', 0, 'Não economiza: são duas fontes consultadas. O ganho é de leitura.'),
], ['Métrica diz quando; log diz por quê.',
    'Um painel de Logs com filtro de 5xx e lentidão acompanha o gráfico.',
    'Data links levam do ponto do gráfico ao Explore já filtrado.']),

# ------------------------------------------------------------------ Kubernetes
'k1': ('Quase nunca se cria um pod direto. Quem cria e mantém os pods do balcao?', [
    ('Um Deployment (ou StatefulSet), que recria o pod se ele morrer.', 1, 'Isso. Pod sozinho que morre fica morto; o controlador garante o número certo.'),
    ('O Docker Desktop, um por container.', 0, 'O Docker Desktop só hospeda o cluster. Quem decide os pods é o Kubernetes.'),
    ('O namespace balcao.', 0, 'Namespace é só uma pasta lógica: agrupa, mas não cria nada.'),
], ['Namespace é uma pasta lógica do cluster.',
    'Pod é a menor unidade que roda: um ou mais containers juntos.',
    'kubectl get pods -A -o wide mostra tudo, com o nó e o IP.']),

'k4': ('No kubectl top, um pod aparece com 250m de CPU. Quanto é isso?', [
    ('Um quarto de núcleo (1000m = 1 núcleo).', 1, 'Isso. m = millicores.'),
    ('250 MB de memória.', 0, 'Memória aparece em Mi; o m na coluna de CPU é milésimo de núcleo.'),
    ('250 minutos de uso.', 0, 'É uso atual, não tempo acumulado.'),
], ['O metrics-server mede CPU e memória atuais de cada pod.',
    'kubectl top pods -A --sort-by=memory ordena pelos maiores.',
    'CPU em millicores: 1000m = 1 núcleo.']),

'k7': ('Onde ver o que aconteceu recentemente com um pod (imagem baixada, probe falhou)?', [
    ('Na seção Events, no fim do kubectl describe pod.', 1, 'Isso. Os eventos são o histórico recente do pod.'),
    ('No kubectl get pod -o yaml.', 0, 'O YAML traz o estado guardado, mas não o histórico de eventos.'),
    ('No log da aplicação.', 0, 'O log é o que o app escreve; eventos são o que o cluster fez com o pod.'),
], ['describe é o raio-x legível: imagem, estado, probes e eventos.',
    'get -o yaml é a verdade crua que o cluster guarda.',
    'jsonpath extrai um campo só, como a imagem.']),

'k6': ('Entre os eventos, quais merecem atenção primeiro?', [
    ('Os de type Warning.', 1, 'Isso. Normal é o dia a dia (pod agendado, imagem baixada).'),
    ('Os mais antigos.', 0, 'Eventos duram cerca de 1 hora; o que importa é o tipo, não a idade.'),
    ('Todos igualmente.', 0, 'Ler todos é afogar-se em ruído. Comece pelos avisos.'),
], ['Eventos são o diário do cluster e duram cerca de 1 hora.',
    '--sort-by=.lastTimestamp ordena; --field-selector type=Warning filtra.',
    'Para cada aviso, pergunte: é ruído ou problema?']),

'k3': ('Você pediu 2 réplicas e apagou um pod na mão. O que acontece?', [
    ('O controlador vê 1 em vez de 2 e cria outro pod.', 1, 'Isso é o laço de reconciliação: desejado × real, até bater.'),
    ('Fica 1 réplica até você rodar scale de novo.', 0, 'O Deployment guarda o desejado (2) e corrige sozinho.'),
    ('O Deployment é apagado junto.', 0, 'Apagar o pod não mexe no Deployment.'),
], ['O Deployment guarda quantas réplicas você quer.',
    'O controlador cria ou apaga pods até o real bater com o desejado.',
    'kubectl scale muda o desejado; -w assiste ao vivo.']),

'k2': ('O describe mostra Last State: Terminated, Reason: OOMKilled, Exit Code: 137. O que houve?', [
    ('O container passou do limite de memória e foi morto.', 1, 'Isso. 137 = morto por sinal; OOMKilled diz que foi por memória.'),
    ('O app terminou normalmente.', 0, 'Término normal seria Completed com código 0.'),
    ('A imagem não foi encontrada.', 0, 'Imagem errada nem deixa o container começar (ErrImagePull).'),
], ['Reinício alto é sintoma: o processo morreu ou a liveness mandou reiniciar.',
    'Last State, Reason e Exit Code dizem como foi a última morte.',
    'kubectl logs --previous lê o log da vida anterior.']),

'k8': ('O banco ficou lento por um minuto. Qual probe deveria falhar?', [
    ('A readiness: o pod sai do Service até voltar, sem ser reiniciado.', 1, 'Isso. Reiniciar um banco lento só piora; tirar do tráfego dá tempo.'),
    ('A liveness, para reiniciar logo.', 0, 'Reiniciar por lentidão vira um ciclo de reinícios. Liveness é para processo travado.'),
    ('Nenhuma: probe só olha se a porta abre.', 0, 'Probe pode ser HTTP, comando ou TCP, e checa o que você configurar.'),
], ['Readiness: "pode receber tráfego?" Se falha, sai do Service.',
    'Liveness: "está travado?" Se falha, reinicia o container.',
    'Probe mal configurada reinicia app saudável ou manda tráfego para app que não está pronto.']),

'k9': ('Um container passou do limit de CPU. O que acontece?', [
    ('Ele é freado (throttling) e fica mais lento, mas não morre.', 1, 'Isso. CPU dá para frear; memória não, por isso memória mata e CPU freia.'),
    ('Ele é morto e reinicia.', 0, 'Isso acontece com memória (OOMKilled).'),
    ('O nó inteiro desliga.', 0, 'O limite protege justamente o nó: só aquele container é contido.'),
], ['Request é reserva (usado para agendar); limit é teto.',
    'Passou da memória: OOMKilled. Passou da CPU: throttling.',
    'QoS: Guaranteed, Burstable, BestEffort (o primeiro a sair se faltar recurso).']),

'k5': ('O pod do MinIO foi recriado. Os arquivos somem?', [
    ('Não: ficam no volume (PV) pedido pelo PVC, que sobrevive ao pod.', 1, 'Isso. Pod é descartável; o dado mora no volume.'),
    ('Sim, tudo que estava no pod se perde.', 0, 'Só o que estivesse fora de volume se perderia. O MinIO grava no PVC.'),
    ('Só se a StorageClass for apagada.', 0, 'A StorageClass cria discos novos; apagá-la não apaga os que já existem.'),
], ['PVC é o pedido de disco; PV é o disco; StorageClass cria o PV sob demanda.',
    'kubectl get pvc -A mostra os pedidos e se estão Bound.',
    'No Docker Desktop, a classe hostpath cria uma pasta dentro da VM.']),

'k10': ('Como saber, sem testar de verdade, se a conta atlas pode apagar pods?', [
    ('kubectl auth can-i delete pods -n balcao --as=system:serviceaccount:balcao:atlas', 1, 'Isso. can-i pergunta ao cluster sem executar nada.'),
    ('Tentar apagar um pod com a conta e ver se dá erro.', 0, 'Funciona, mas se puder, você apagou um pod de verdade.'),
    ('Ler o log do atlas-api.', 0, 'O log mostra o que ele fez, não o que ele pode fazer.'),
], ['Role lista verbos sobre recursos; RoleBinding liga a Role a alguém.',
    'auth can-i responde yes/no sem executar.',
    'Menor privilégio: cada conta só com o que precisa.']),

'k11': ('A versão nova está dando erro. Qual o jeito mais rápido de voltar?', [
    ('kubectl rollout undo, que volta para a revisão anterior.', 1, 'Isso. É o botão de pânico mais usado: volta em segundos.'),
    ('Apagar o Deployment e criar de novo.', 0, 'Derruba tudo e demora mais. O undo troca aos poucos sem parar.'),
    ('Reiniciar o nó.', 0, 'Reiniciar o nó derruba o cluster inteiro e a versão ruim continua lá.'),
], ['Rolling update troca os pods aos poucos, sem derrubar o serviço.',
    'Cada mudança no template é uma revisão (um ReplicaSet).',
    'rollout history mostra as revisões; rollout undo volta.']),

'k12': ('O que o --dry-run=server faz?', [
    ('Manda o manifesto para a API validar (inclusive cota e LimitRange) sem criar nada.', 1, 'Isso. É o ensaio geral com as regras reais do cluster.'),
    ('Cria o recurso num servidor de teste.', 0, 'Nada é criado em lugar nenhum.'),
    ('Só confere a indentação do YAML no seu PC.', 0, 'Isso seria o --dry-run=client, mais fraco. O server valida com o cluster.'),
], ['Manifesto pronto: réplicas, requests/limits, probes, securityContext e Service.',
    '--dry-run=server valida com as regras do cluster sem criar.',
    'port-forward testa um Service sem expor porta.']),

'k13': ('A imagem do exportador não tem sh. Como investigar dentro do pod?', [
    ('kubectl debug com uma imagem de ferramentas (busybox) e --target no container alvo.', 1, 'Isso. Entra um container efêmero que vê a rede e os processos do alvo.'),
    ('Mudar a imagem de produção para uma com shell.', 0, 'Mudar a imagem só para depurar altera o que roda e exige rollout.'),
    ('kubectl exec com --force.', 0, 'Não existe esse atalho: sem sh na imagem, exec não tem o que rodar.'),
], ['Imagens mínimas (distroless) não têm shell nem ferramentas.',
    'kubectl debug injeta um container efêmero no mesmo pod.',
    '--target compartilha os processos do container alvo.']),

# ------------------------------------------------------------------ Incidentes
'i1': ('Quais são os 4 sinais de ouro?', [
    ('Latência, tráfego, erros e saturação.', 1, 'Isso. Com os quatro você sabe em minutos se o serviço vai bem.'),
    ('CPU, memória, disco e rede.', 0, 'Esses são recursos da máquina (o lado USE). Os sinais de ouro olham o serviço.'),
    ('Uptime, backups, logs e alertas.', 0, 'São coisas importantes, mas não respondem "o cliente está sendo bem atendido?".'),
], ['Latência: quanto demora. Tráfego: quanto pedem.',
    'Erros: quanto falha. Saturação: quão cheio está o recurso que acaba primeiro.',
    'Num incidente, os 4 sinais são a primeira olhada.']),

'i4': ('Um alerta com for: 2m ficou verdadeiro há 30 segundos. Em que estado ele está?', [
    ('Pending: espera os 2 minutos inteiros antes de virar firing.', 1, 'Isso. O for evita acordar alguém por um pico de segundos.'),
    ('Firing: já está avisando.', 0, 'Só vira firing depois de ficar verdadeiro durante todo o for.'),
    ('Inactive: ainda não aconteceu nada.', 0, 'Inactive é quando a expressão não devolve nada. Aqui ela já devolve.'),
], ['Inactive → pending (condição verdadeira) → firing (durou o for).',
    'O for filtra picos curtos.',
    'A métrica ALERTS lista os alertas pending e firing.']),

'i3': ('No incidente, qual comando de log usar primeiro?', [
    ('Um recorte curto e filtrado: --since=10m e Select-String no que interessa.', 1, 'Isso. Log no incidente responde uma pergunta; ler tudo afoga.'),
    ('kubectl logs sem opção nenhuma, para não perder nada.', 0, 'Traz milhares de linhas e esconde a que importa.'),
    ('Reiniciar o pod e ler o log novo.', 0, 'Reiniciar apaga a evidência e pode esconder a causa.'),
], ['Limite pelo tempo (--since), tamanho (--tail) e texto (Select-String).',
    '-f acompanha ao vivo; Ctrl+C sai.',
    'Para histórico longo ou vários pods, o Loki é melhor.']),

'i5': ('docker stats mostra um container com 180% de CPU. Isso é possível?', [
    ('Sim: 100% é um núcleo; 180% é quase dois núcleos inteiros.', 1, 'Isso. A porcentagem é relativa a um núcleo.'),
    ('Não, é erro de leitura.', 0, 'É normal em máquina com vários núcleos.'),
    ('Sim, mas só se o container travou.', 0, 'Uso alto não quer dizer travado: pode ser trabalho legítimo.'),
], ['docker stats --no-stream tira uma foto do momento.',
    '--format escolhe as colunas.',
    'Os pods do Kubernetes aparecem como containers k8s_….']),

'i6': ('O que torna um pós-mortem "sem culpa" (blameless)?', [
    ('Ele procura a falha no sistema que permitiu o erro, não a pessoa que errou.', 1, 'Isso. Assim as pessoas contam o que houve de verdade e o sistema melhora.'),
    ('Ele não cita nomes nem horários.', 0, 'Horários são essenciais. Não ter culpado não é esconder fatos.'),
    ('Ele é escrito só pela gestão.', 0, 'Quem participou do incidente é quem melhor escreve.'),
], ['Pós-mortem registra o que aconteceu e o que muda.',
    'Linha do tempo: início, detecção, diagnóstico, mitigação, fim.',
    'Toda ação precisa de dono e prazo.']),

'i7': ('Por onde começar a triagem: RED ou USE?', [
    ('Pelo RED (o cliente está sofrendo?) e depois descer ao USE (qual recurso acabou?).', 1, 'Isso. Primeiro o impacto, depois a causa.'),
    ('Pelo USE, porque a causa está sempre na máquina.', 0, 'Nem sempre é a máquina; e sem saber o impacto você não sabe a urgência.'),
    ('Tanto faz, desde que olhe 30 painéis.', 0, 'O objetivo do roteiro é justamente não ficar perdido em 30 painéis.'),
], ['RED: Rate, Errors, Duration (o serviço visto de fora).',
    'USE: Utilization, Saturation, Errors (cada recurso).',
    'Um roteiro fixo de 6 linhas tira o pânico dos primeiros minutos.']),

'i2': ('As conexões com o Mongo sobem e o tráfego não. O que isso indica?', [
    ('Operações estão demorando e prendendo conexões: banco lento, lock ou rede lenta até ele.', 1, 'Isso. Mesmo tráfego com mais conexões abertas quer dizer que cada uma fica presa mais tempo.'),
    ('Mais clientes usando o app.', 0, 'Mais clientes apareceriam como mais tráfego.'),
    ('Está tudo normal.', 0, 'Conexões subindo sem motivo são um aviso precoce.'),
], ['serverStatus().connections mostra as conexões abertas.',
    'currentOp mostra o que roda agora e há quantos segundos.',
    'Operação de segundos num sistema de milissegundos é o sinal.']),

'd1': ('O explain mostra nReturned 20 e totalDocsExamined perto de 1000. O que fazer?', [
    ('Criar um índice que sirva ao filtro e à ordenação ({UserId:1, Timestamp:-1}).', 1, 'Isso. Com o índice certo, o banco vai direto nos 20.'),
    ('Aumentar a memória do Mongo.', 0, 'Ajuda pouco: ele continuaria lendo mil documentos para devolver 20.'),
    ('Diminuir o limit para 10.', 0, 'Muda o que você pede, não resolve como o banco procura.'),
], ['explain("executionStats") mostra o plano e quanto foi lido.',
    'Ler muito mais do que devolve é o sinal de índice faltando.',
    'O índice certo segue o filtro e depois a ordenação.']),

'i8': ('Por que o runbook começa pela mitigação e não pela causa?', [
    ('Porque às 3 da manhã a prioridade é o cliente voltar a ser atendido; a causa raiz vem depois.', 1, 'Isso. Mitigar primeiro, investigar com calma depois.'),
    ('Porque a causa nunca é descoberta.', 0, 'A causa é descoberta, só que normalmente depois que o cliente já está bem.'),
    ('Porque a ordem não importa.', 0, 'Importa muito: o tempo do cliente sofrendo é o que mais conta.'),
], ['Runbook: Significado, Impacto, Confirmar, Mitigar, Escalar.',
    'Comandos prontos para copiar, do mais seguro ao mais arriscado.',
    'A anotação runbook_url liga o alerta ao arquivo.']),

'i9': ('Num incidente grande, o que faz o incident commander?', [
    ('Coordena: decide prioridades, distribui tarefas e garante a comunicação, sem mexer no teclado.', 1, 'Isso. Quem coordena e investiga ao mesmo tempo perde a visão geral.'),
    ('É quem digita os comandos mais difíceis.', 0, 'Esse é o papel de quem investiga.'),
    ('É o chefe que decide quem foi o culpado.', 0, 'Culpa não é assunto de incidente nem de pós-mortem.'),
], ['Três papéis: comando, investigação e comunicação.',
    'Atualizações em ritmo fixo, mesmo sem novidade.',
    'Aviso bom: impacto, o que se sabe e quando vem a próxima atualização.']),

'i10': ('O que separa um game day de "quebrar por quebrar"?', [
    ('Uma hipótese com números escrita antes, falha com prazo e medição do resultado.', 1, 'Isso. É um experimento: se a hipótese falha, você achou um ponto fraco antes do cliente.'),
    ('Ser feito em produção.', 0, 'Pode ser em qualquer ambiente; o que define é o método.'),
    ('Quebrar sem avisar ninguém.', 0, 'Game day é combinado; surpresa sem controle é só incidente.'),
], ['Hipótese: o que acontece, em quanto tempo, qual o limite aceitável.',
    'Falha controlada e com prazo.',
    'Hipótese × medido gera uma ação concreta.']),

'i11': ('O alerta tocou 9 minutos depois do problema começar. Que número é esse?', [
    ('O tempo para detectar (MTTD).', 1, 'Isso. Diminuir MTTD é ter alerta melhor.'),
    ('O tempo para restaurar (MTTR).', 0, 'MTTR vai do início até o serviço voltar.'),
    ('O error budget.', 0, 'Budget é a margem de erro do SLO, não um tempo.'),
], ['MTTD: início → detecção. MTTR: início → serviço restaurado.',
    'MTTD melhora com alerta; MTTR com runbook, painel e treino.',
    'Medir mostra onde o tempo realmente vai.']),

# ------------------------------------------------------------------ Alertas (monitoramento)
'm6': ('O que (time() - windows_system_boot_time_timestamp) / 3600 calcula?', [
    ('Há quantas horas a máquina ligou.', 1, 'Isso: hora atual menos a hora do boot, em segundos, dividida por 3600.'),
    ('Quantas vezes a máquina reiniciou.', 0, 'Contagem de reinícios seria outra métrica. Aqui é uma diferença de horários.'),
    ('O uso de CPU desde o boot.', 0, 'Não há CPU na conta: só dois horários.'),
], ['Muitas métricas são timestamps (segundos desde 1970).',
    'time() é a hora atual do Prometheus.',
    'time() − timestamp = idade de alguma coisa (boot, backup, coleta).']),

'm4': ('O que o blackbox exporter mede que o próprio serviço não mede?', [
    ('Se o serviço responde de fora, como o cliente veria.', 1, 'Isso. Ele abre a URL e mede, sem o serviço precisar expor métrica.'),
    ('A memória usada pelo serviço.', 0, 'Isso vem de dentro (cAdvisor, exportadores).'),
    ('Quantas linhas de log o serviço escreveu.', 0, 'Log é com o Loki.'),
], ['O blackbox testa o serviço de fora para dentro.',
    'probe_success: 1 deu certo, 0 falhou.',
    'probe_duration_seconds: quanto a resposta demorou.']),

'm1': ('No Zabbix, o que é um template?', [
    ('Um pacote de itens e triggers prontos que se aplica a vários hosts.', 1, 'Isso. É como o Zabbix escala: define uma vez, usa em mil hosts.'),
    ('Um modelo de dashboard.', 0, 'Dashboards são outra coisa. Template define o que coletar e quando é problema.'),
    ('Um host desativado.', 0, 'Host desativado é só um host com a coleta parada.'),
], ['Host é a máquina; item é o que coletar; trigger é quando vira problema.',
    'Template reúne itens e triggers para reaproveitar.',
    'Monitoring → Problems mostra o que está errado agora.']),

'm3': ('Com rate de 2m, for de 1m e avaliação a cada 15 s, o alerta toca em torno de quanto tempo depois do primeiro erro?', [
    ('Uns 2 a 3 minutos: a taxa precisa subir, depois esperar o for e a próxima avaliação.', 1, 'Isso. Tempo até tocar = expressão ficar verdadeira + for + intervalo de avaliação.'),
    ('Na hora, no primeiro erro.', 0, 'A janela do rate e o for existem justamente para não tocar no primeiro erro.'),
    ('Só depois de 15 minutos.', 0, 'Nenhum dos tempos da regra chega perto disso.'),
], ['Uma regra tem expr, for, labels e annotations.',
    'Atraso até tocar = condição verdadeira + for + avaliação.',
    'Rodar a expr na aba Query mostra o valor de agora.']),

'm2': ('Por que usar avg(...,5m) > 90 em vez de last(...) > 90 numa trigger de CPU?', [
    ('Para não disparar por um pico curto: só avisa se ficar alto em média por 5 minutos.', 1, 'Isso. É o mesmo papel do for no Prometheus.'),
    ('Porque last não existe no Zabbix.', 0, 'last existe. A diferença é olhar uma janela em vez de um ponto.'),
    ('Para a trigger ficar mais rápida.', 0, 'Fica mais lenta, de propósito, para evitar alarme falso.'),
], ['Trigger é uma expressão sobre os dados de um item.',
    'avg, min e last olham uma janela ou um ponto.',
    'Recovery expression (< 80) evita o problema piscar.']),

'm5': ('O que o pending period faz num alerta do Grafana?', [
    ('Espera a condição ficar verdadeira por um tempo antes de disparar.', 1, 'Isso. É o for do Prometheus com outro nome.'),
    ('Define de quanto em quanto tempo a regra é avaliada.', 0, 'Isso é o intervalo de avaliação, outro campo.'),
    ('Silencia o alerta por um período.', 0, 'Silêncio é configuração de notificação, não da regra.'),
], ['O Grafana avalia: consulta → reduce → threshold → pending.',
    'Preview mostra o valor atual e o estado antes de salvar.',
    'Serve quando o time vive no Grafana ou a regra usa várias fontes.']),

'm7': ('Qual destes alertas deveria acordar alguém de madrugada?', [
    ('Clientes recebendo erro acima de 5% (sintoma).', 1, 'Isso. Alerta que acorda tem que indicar sofrimento do cliente.'),
    ('CPU do servidor em 95% (causa).', 0, 'Com o cliente feliz, CPU alta é aviso ou painel, não emergência.'),
    ('Disco em 80%.', 0, 'Importante, mas dá para tratar de manhã: vira ticket.'),
], ['Sintoma (o cliente sente) acorda; causa vira aviso ou painel.',
    'Todo alerta precisa ter uma ação para quem recebe.',
    'Se ninguém faz nada quando toca, apague o alerta.']),

'm8': ('Um alerta liga e desliga sem parar. Qual destes ajuda?', [
    ('keep_firing_for, que segura o firing um tempo depois que a condição some.', 1, 'Isso. Janela maior no rate e for maior também ajudam.'),
    ('Diminuir o for para 0.', 0, 'Com for 0, cada pico vira alerta: piora o pisca-pisca.'),
    ('Avaliar a regra com mais frequência.', 0, 'Avaliar mais vezes pega ainda mais oscilações.'),
], ['Métrica oscilando em volta do limiar faz o alerta piscar (flapping).',
    'Remédios: janela maior, for maior e keep_firing_for.',
    'Desenhar o cenário no papel ajuda a escolher.']),

'm9': ('O que o promtool test rules permite?', [
    ('Descrever séries no tempo e conferir se o alerta dispara quando deveria, antes de subir a regra.', 1, 'Isso. Teste de unidade para alerta, rodando no CI.'),
    ('Disparar o alerta de verdade em produção.', 0, 'Nada vai para produção: é tudo simulado.'),
    ('Formatar o rules.yml.', 0, 'Formatar não é testar. check rules valida a sintaxe; test rules valida o comportamento.'),
], ['promtool check rules valida a sintaxe.',
    'promtool test rules roda cenários com séries inventadas.',
    'Em empresa isso roda no CI e barra regra quebrada.']),

'm10': ('O que o LLD (low-level discovery) faz no Zabbix?', [
    ('Cria itens sozinho para o que existe no host: cada disco, interface ou container.', 1, 'Isso. É assim que o template Docker acha os containers.'),
    ('Descobre hosts novos na rede.', 0, 'Isso é a descoberta de rede (network discovery), outra função.'),
    ('Apaga itens que pararam de coletar.', 0, 'Ele pode marcar itens perdidos, mas a função principal é criar.'),
], ['Template próprio: itens e triggers definidos uma vez.',
    'Item HTTP agent lê uma URL a cada intervalo.',
    'LLD cria itens para cada coisa descoberta no host.']),

'm11': ('O servidor caiu e 10 alertas dos serviços dele dispararam. Qual recurso do Alertmanager evita as 10 mensagens?', [
    ('Inibição (inhibit_rule): o alerta do servidor fora cala os dos serviços dele.', 1, 'Isso. Agrupamento também ajuda, juntando o mesmo incidente numa mensagem.'),
    ('Silêncio permanente para todos os alertas.', 0, 'Silêncio é para manutenção programada; permanente esconde problema real.'),
    ('Aumentar o for de todas as regras.', 0, 'Só atrasa as 10 mensagens; elas continuam chegando.'),
], ['O Prometheus decide o firing; o Alertmanager decide quem recebe.',
    'Rotas, agrupamento, inibição e silêncio.',
    'amtool check-config e config routes test validam sem subir nada.']),

'm12': ('Por que o alerta de burn rate usa duas janelas (1h e 5m) juntas?', [
    ('A longa confirma que é sério; a curta confirma que ainda está acontecendo.', 1, 'Isso. Juntas dão rapidez e evitam alerta de problema que já passou.'),
    ('Para gastar menos memória.', 0, 'São duas consultas: gasta mais, não menos.'),
    ('Porque o Prometheus exige duas condições.', 0, 'Não exige; é uma escolha de desenho.'),
], ['Burn rate: nesse ritmo, quando acaba o budget?',
    'Burn 14,4 em 1h e 5m = página; 6 em 6h e 30m = ticket.',
    'Alerta de SLO substitui limiar fixo com menos alarme falso.']),

# ------------------------------------------------------------------ Terraform
't1': ('Qual a ordem segura no Terraform?', [
    ('init → plan → apply (sempre ler o plan antes).', 1, 'Isso. O plan mostra o que vai mudar; pular ele é aplicar no escuro.'),
    ('apply → plan → init.', 0, 'Sem init não há provider; sem plan você não sabe o que vai acontecer.'),
    ('init → apply, o plan é opcional.', 0, 'O apply até mostra um plano, mas o hábito de rodar e ler o plan é o que evita surpresa.'),
], ['Terraform é declarativo: você descreve o estado final.',
    'init baixa os providers; plan compara; apply executa.',
    'Nunca pule o plan.']),

't2': ('Você trocou valores fixos por variáveis e o plan diz "No changes". Isso é bom?', [
    ('Sim: o código mudou de forma, mas o resultado é o mesmo. É refatorar com segurança.', 1, 'Isso. "No changes" prova que você não alterou nada na realidade.'),
    ('Não: o Terraform ignorou as variáveis.', 0, 'Ele usou, e como os padrões são os valores antigos, o resultado é igual.'),
    ('Não: precisa rodar apply para ver.', 0, 'O plan já diz que nada mudaria; o apply não faria nada.'),
], ['Variável é entrada; output é saída.',
    'validation barra valor errado antes de tocar em algo.',
    'plan -var testa outro valor sem aplicar.']),

't3': ('Alguém parou o contêiner tf-web na mão. O que o terraform plan mostra?', [
    ('Que a realidade difere do código e propõe trazer de volta.', 1, 'Isso. O plan compara código, state e realidade.'),
    ('Nada: o Terraform não percebe mudanças feitas por fora.', 0, 'Percebe: ele consulta a realidade a cada plan (refresh).'),
    ('Um erro, e o state fica corrompido.', 0, 'Mudança por fora é normal; o state continua apontando para o recurso.'),
], ['O state liga cada recurso do código a um objeto real.',
    'state list e state show mostram o que ele lembra.',
    'plan compara código, state e realidade; apply reconcilia.']),

't9': ('Por que salvar o plano (plan -out) e aplicar o arquivo?', [
    ('Para aplicar exatamente o que foi revisado, nada a mais.', 1, 'Isso. Entre o plan e o apply a realidade pode mudar; o arquivo trava o que foi aprovado.'),
    ('Porque o apply sem arquivo não funciona.', 0, 'Funciona, mas recalcula o plano na hora.'),
    ('Para o plan rodar mais rápido.', 0, 'Velocidade não é o motivo; o motivo é segurança.'),
], ['fmt padroniza a escrita; validate confere sem tocar em nada.',
    'plan -out salva o plano; show mostra em texto.',
    'apply plano.tfplan aplica só o que foi revisado.']),

't4': ('Por que o namespace tf-lab é lido com data e não criado com resource?', [
    ('Porque ele não é seu: data só lê, e o Terraform nunca vai tentar apagá-lo.', 1, 'Isso. resource é dono; data é só consulta.'),
    ('Porque resource não funciona com Kubernetes.', 0, 'Funciona; você cria o Deployment e o Service com resource.'),
    ('Porque data é mais rápido.', 0, 'O motivo é posse, não velocidade.'),
], ['resource cria e gerencia; data source só lê.',
    'O provider do Kubernetes cria Deployment e Service.',
    'Não gerencie com Terraform o que não é seu.']),

't7': ('Com count = 3, você tira o item do meio. O que pode acontecer?', [
    ('Os índices mudam e o Terraform recria recursos que não deveria.', 1, 'Isso. Com for_each, cada recurso tem uma chave fixa e só a removida muda.'),
    ('Só o item do meio é apagado.', 0, 'Isso é o que acontece com for_each, não com count.'),
    ('Nada, o count ignora a ordem.', 0, 'O count é justamente baseado na posição.'),
], ['count cria cópias numeradas (web[0], web[1]).',
    'for_each usa chaves (web["azul"]).',
    'Para listas que mudam, for_each é mais seguro.']),

't5': ('Você moveu um recurso para dentro de um módulo. Sem o bloco moved, o que o plan faz?', [
    ('Quer destruir o antigo e criar um novo, porque o endereço mudou.', 1, 'Isso. O moved diz que é o mesmo recurso com endereço novo.'),
    ('Nada, o Terraform percebe sozinho.', 0, 'Ele só percebe com o bloco moved (ou com state mv).'),
    ('Dá erro de sintaxe.', 0, 'A sintaxe está certa; o problema é o plano de destruir e recriar.'),
], ['Módulo é uma pasta de .tf com entradas e saídas.',
    'Mover para um módulo muda o endereço no state.',
    'O bloco moved evita destruir o que já existe.']),

't6': ('Ao importar um contêiner criado na mão, o plan diz "must be replaced". O que fazer?', [
    ('Ajustar o código até ele descrever a realidade (ou ignorar o campo que difere).', 1, 'Isso. Importar nunca pode destruir; se quer recriar, o código ainda não bate.'),
    ('Aplicar mesmo assim, é normal.', 0, 'Aplicaria destruindo o contêiner que você queria adotar.'),
    ('Apagar o state e começar de novo.', 0, 'Perde o vínculo e não resolve a diferença.'),
], ['import liga um objeto real a um endereço, sem mexer nele.',
    '-generate-config-out escreve o código a partir da realidade.',
    'lifecycle { ignore_changes } aceita diferenças conhecidas.']),

't8': ('Para produção, a maioria das empresas prefere workspaces ou pastas separadas?', [
    ('Pastas separadas (envs/teste, envs/prod) chamando o mesmo módulo, por serem mais explícitas.', 1, 'Isso. Workspaces servem para cópias quase iguais e é fácil esquecer em qual você está.'),
    ('Workspaces, sempre.', 0, 'Funcionam, mas o risco de aplicar no ambiente errado é maior.'),
    ('Um arquivo só com if para cada ambiente.', 0, 'Fica difícil de ler e de revisar.'),
], ['Workspace = vários states para o mesmo código.',
    'terraform.workspace diz em qual você está.',
    'Pastas por ambiente são o padrão em produção.']),

't10': ('O que o expect_failures = [var.porta] testa?', [
    ('Que a validação da variável porta recusa o valor errado.', 1, 'Isso. O teste passa quando o erro esperado acontece.'),
    ('Que o apply falha por falta de permissão.', 0, 'Aqui o teste é da validação da variável, não de permissão.'),
    ('Que a porta está ocupada.', 0, 'Com command = plan nada é criado; não há porta em uso.'),
], ['terraform test roda arquivos .tftest.hcl.',
    'command = plan testa sem criar nada.',
    'assert confere resultado; expect_failures confere erro esperado.']),

't11': ('Por que usar state remoto com trava em time?', [
    ('Para todos usarem o mesmo state e dois applies ao mesmo tempo não se atropelarem.', 1, 'Isso. Com use_lockfile o segundo espera o primeiro.'),
    ('Para o Terraform rodar na nuvem.', 0, 'Ele continua rodando no seu terminal; só o state muda de lugar.'),
    ('Para criptografar o código.', 0, 'O código continua no git; o que vai para o bucket é o state.'),
], ['State local só serve para uma pessoa.',
    'Backend remoto (S3, GCS, Azure) com trava é o padrão em time.',
    'O MinIO fala a API S3, então dá para treinar sem nuvem.']),

# ------------------------------------------------------------------ Terminal
'w1': ('Qual comando mostra em que pasta você está no PowerShell?', [
    ('Get-Location (ou o apelido pwd).', 1, 'Isso. O terminal sempre trabalha "dentro" de uma pasta.'),
    ('Get-ChildItem.', 0, 'Esse lista o que tem na pasta, não diz qual é.'),
    ('Set-Location.', 0, 'Esse muda de pasta (cd).'),
], ['Comandos do PowerShell são Verbo-Substantivo.',
    'Get-Location, Set-Location e Get-ChildItem = pwd, cd e ls.',
    '-Recurse e -Filter procuram em subpastas.']),

'w2': ('Como achar em que linha do rules.yml está cada "alert:"?', [
    ('Select-String -Path prometheus\\rules.yml -Pattern "alert:"', 1, 'Isso. Select-String é o grep do PowerShell e mostra o número da linha.'),
    ('Get-Content prometheus\\rules.yml -TotalCount 20', 0, 'Mostra só as 20 primeiras linhas, sem procurar nada.'),
    ('(Get-Content prometheus\\rules.yml).Count', 0, 'Conta as linhas do arquivo inteiro.'),
], ['Get-Content lê linha a linha (cat, type).',
    '-TotalCount e -Tail pegam o começo e o fim.',
    'Select-String procura texto ou regex, com -Context para ver em volta.']),

'w3': ('No cmd, como se passam opções para os comandos?', [
    ('Com barra: dir /b, findstr /n.', 1, 'Isso. No PowerShell é com hífen: -Recurse, -Filter.'),
    ('Com hífen, igual ao PowerShell.', 0, 'O cmd usa barra. Alguns programas aceitam os dois, mas o padrão é /.'),
    ('Com ponto e vírgula.', 0, 'Ponto e vírgula separa comandos no PowerShell.'),
], ['O cmd é o shell antigo e trabalha só com texto.',
    'Opções com barra (/s, /b); variáveis com %NOME%.',
    'No PowerShell: opções com hífen e variáveis com $env:NOME.']),

'w4': ('Você não sabe usar um cmdlet novo. Qual comando mostra exemplos prontos?', [
    ('Get-Help <comando> -Examples', 1, 'Isso. Get-Help ensina; -Examples vai direto aos exemplos.'),
    ('Get-Command <comando>', 0, 'Get-Command acha comandos, mas não explica como usar.'),
    ('Get-Member', 0, 'Get-Member mostra o que tem dentro de um objeto, não exemplos de uso.'),
], ['Get-Command acha comandos (aceita *).',
    'Get-Help ensina a usar; -Examples mostra exemplos.',
    'Get-Member revela propriedades e métodos de um objeto.']),

'w5': ('No PowerShell, o que passa pelo pipe (|)?', [
    ('Objetos inteiros, por isso dá para ordenar por WS e escolher colunas sem recortar texto.', 1, 'Isso. É a grande diferença para o cmd e o bash, que passam texto.'),
    ('Só texto, como no cmd.', 0, 'No PowerShell são objetos com propriedades.'),
    ('Nada: o pipe só funciona no Linux.', 0, 'O pipe existe no PowerShell, e ainda mais poderoso.'),
], ['Where-Object filtra, Sort-Object ordena, Select-Object escolhe.',
    '@{n="MB"; e={...}} cria uma coluna calculada.',
    'Measure-Object -Sum soma uma propriedade.']),

'w6': ('Um serviço com StartType Automatic e Status Stopped. O que isso quer dizer?', [
    ('Deveria ligar sozinho com o Windows, mas agora está parado: algo o derrubou ou ele falhou.', 1, 'Isso. É um sinal para investigar.'),
    ('Está tudo normal, ele liga quando precisar.', 0, 'Esse seria o comportamento de Manual.'),
    ('O serviço foi desinstalado.', 0, 'Desinstalado não apareceria na lista.'),
], ['Serviço é um programa que o Windows liga sem ninguém logado.',
    'Status (Running, Stopped) e StartType (Automatic, Manual, Disabled).',
    'Dnscache e com.docker.service mantêm o homelab de pé.']),

'w7': ('Depois de rodar um kubectl, $LASTEXITCODE vale 1. O que isso indica?', [
    ('Que o último programa externo falhou (0 é sucesso).', 1, 'Isso. É assim que um script sabe se o comando deu certo.'),
    ('Que retornou 1 resultado.', 0, 'Não é contagem: é o código de saída do programa.'),
    ('Que o terminal tem 1 variável.', 0, 'Não tem relação com variáveis.'),
], ['Variáveis começam com $ e guardam qualquer coisa, até listas.',
    '$env:NOME lê variáveis de ambiente.',
    '$LASTEXITCODE: 0 deu certo; outro número, falhou.']),

'w8': ('O Grafana "não abre". Qual a primeira pergunta a responder no servidor?', [
    ('Tem algum processo ouvindo (Listen) na porta 3000?', 1, 'Isso. Se ninguém ouve, o problema é o serviço; se ouve, siga para conexão e resposta.'),
    ('Qual a versão do Windows?', 0, 'Raramente é a causa e não ajuda a localizar o problema.'),
    ('Quantos dashboards existem?', 0, 'Não diz nada sobre a página abrir.'),
], ['Três perguntas: está ouvindo? aceita conexão? responde certo?',
    'Get-NetTCPConnection -State Listen mostra portas e donos.',
    'Test-NetConnection testa uma porta; netstat -ano é o equivalente no cmd.']),

'w9': ('No PowerShell 5.1, por que escrever curl.exe e não só curl?', [
    ('Porque curl é apelido do Invoke-WebRequest; curl.exe chama o curl de verdade.', 1, 'Isso. As opções são diferentes e o apelido confunde.'),
    ('Porque o curl não existe no Windows.', 0, 'Existe desde o Windows 10, como curl.exe.'),
    ('Tanto faz, os dois são iguais.', 0, 'Não são: o apelido aceita outras opções e devolve outro tipo de resultado.'),
], ['Invoke-RestMethod chama a API e converte o JSON em objeto.',
    'Navega-se com ponto: $r.data.result.',
    'No PowerShell 5.1, curl é apelido; use curl.exe.']),

'w10': ('Para que serve o 2>&1 antes do Select-String?', [
    ('Junta a saída de erro com a normal, para o filtro pegar as duas.', 1, 'Isso. Muitos programas escrevem log no canal de erro.'),
    ('Pega só as 2 primeiras linhas.', 0, 'Isso seria -First 2 ou -TotalCount 2.'),
    ('Roda o comando duas vezes.', 0, 'Não repete nada; só redireciona um canal.'),
], ['Num incidente você filtra o log, não lê inteiro.',
    '2>&1 junta erro e saída normal.',
    'Select-String com regex ("ERR|500") pega vários padrões.']),

'w11': ('Por que o script de checagem termina com exit 0 ou exit 1?', [
    ('Para o agendador ou o CI saberem se deu certo sem ler o texto.', 1, 'Isso. O código de saída é a resposta para máquinas.'),
    ('Para fechar a janela mais rápido.', 0, 'Fecha de qualquer jeito; o código é o que importa.'),
    ('Porque o PowerShell exige.', 0, 'Não exige; é uma boa prática.'),
], ['Script .ps1 é uma lista de comandos num arquivo.',
    '-ExecutionPolicy Bypass libera só aquela execução.',
    'Leia um script antes de rodar, sempre.']),

'w12': ('Por que o catch não pegou o erro do Get-Item?', [
    ('Porque era um erro que só avisa; precisa de -ErrorAction Stop para virar erro que para.', 1, 'Isso. try/catch só pega erros terminating.'),
    ('Porque try/catch não existe no PowerShell.', 0, 'Existe; só pega o tipo certo de erro.'),
    ('Porque faltou aspas no caminho.', 0, 'O caminho estava certo; o tipo do erro é o que importa.'),
], ['Erros que param (terminating) e que só avisam (non-terminating).',
    '-ErrorAction Stop transforma aviso em erro para o catch.',
    'Programa externo: confira $LASTEXITCODE.']),

'w13': ('Quais as três partes de uma tarefa agendada?', [
    ('Ação (o que roda), gatilho (quando) e configurações (o que fazer se falhar).', 1, 'Isso. New-ScheduledTaskAction, New-ScheduledTaskTrigger e Register-ScheduledTask.'),
    ('Usuário, senha e pasta.', 0, 'São detalhes de execução, não as partes da tarefa.'),
    ('Início, meio e fim.', 0, 'Não são termos do Agendador de Tarefas.'),
], ['O Agendador de Tarefas é o cron do Windows.',
    'LastTaskResult 0 quer dizer que rodou certo.',
    'Unregister-ScheduledTask desfaz: o servidor volta como estava.']),

'w14': ('Onde guardar um atalho (função) para ele valer em todo terminal novo?', [
    ('No arquivo $PROFILE, que roda toda vez que um PowerShell abre.', 1, 'Isso. O que estiver lá vale sempre.'),
    ('No histórico (Get-History).', 0, 'O histórico só lembra comandos; não recria funções.'),
    ('Numa variável $atalho.', 0, 'Variáveis somem quando o terminal fecha.'),
], ['O PSReadLine guarda o histórico; Ctrl+R busca nele.',
    'Funções curtas viram atalhos (kw = kubectl -n balcao).',
    '$PROFILE roda a cada terminal novo.']),
}
