// "Entender o comando": quebra um comando em pedaços e diz o que cada um faz. Sem IA, só dicionário.
// Cobre kubectl, docker, terraform, curl.exe, PowerShell (cmdlets, parâmetros, operadores) e cmd.
// explica(cmd) → [{ t: 'pedaço', d: 'o que faz', k: 'prog|sub|flag|val|op|arg' }]

const OP = {
  '|': 'pipe: manda o resultado para o próximo comando (no PowerShell vão objetos inteiros; no cmd, texto)',
  ';': 'separa dois comandos na mesma linha: roda um, depois o outro',
  '&&': 'só roda o próximo se o anterior deu certo (cmd e PowerShell 7; no PowerShell 5.1 use ;)',
  '||': 'só roda o próximo se o anterior falhou',
  '>': 'grava a saída num arquivo (apaga o que tinha)',
  '>>': 'acrescenta a saída no fim do arquivo',
  '2>&1': 'junta os erros (canal 2) na saída normal (canal 1), para o pipe ou o arquivo pegarem os dois',
  '2>$null': 'joga os erros fora',
  '--': 'daqui em diante, tudo é do comando de dentro (não do kubectl/docker)',
  '&': 'no PowerShell: roda o programa cujo caminho vem a seguir; no cmd: separa dois comandos',
};

const KUBECTL = {
  sub: {
    get: 'lista recursos, um por linha', describe: 'mostra tudo de um recurso, com os eventos no fim: o primeiro lugar para olhar quando algo não sobe',
    logs: 'mostra o que o container escreveu na saída (stdout e stderr)', top: 'uso atual de CPU e memória (vem do metrics-server)',
    rollout: 'controla a troca de versão de um Deployment', apply: 'cria ou atualiza a partir de um YAML (declarativo: o cluster fica igual ao arquivo)',
    delete: 'apaga o recurso; se um controlador cuida dele (Deployment, StatefulSet), ele cria outro', exec: 'roda um comando dentro de um container que já está rodando',
    scale: 'muda o número de réplicas', set: 'muda um campo direto (imagem, recursos, variável)', edit: 'abre o YAML do recurso no editor e aplica ao salvar',
    'port-forward': 'abre um túnel da máquina até um pod ou serviço', auth: 'pergunta ao RBAC sobre permissões', 'can-i': 'a conta pode fazer isso? responde yes ou no',
    config: 'mostra e troca a configuração do kubectl (cluster, usuário, contexto)', explain: 'documentação de um campo do YAML, direto do cluster',
    debug: 'cria um container de depuração ao lado do pod', events: 'lista os eventos do cluster', label: 'põe ou tira um rótulo', patch: 'altera só um pedaço do recurso',
    annotate: 'põe uma anotação (metadado livre)', cordon: 'marca o nó para não receber pods novos', drain: 'esvazia o nó (move os pods)', version: 'versão do cliente e do cluster',
    status: 'acompanha a troca de versão até terminar', history: 'lista as versões (revisões) anteriores', undo: 'volta para a versão anterior (rollback)',
    restart: 'recria os pods aos poucos, sem mudar nada no YAML', 'cluster-info': 'endereço do cluster e dos serviços principais', 'api-resources': 'todos os tipos de recurso que o cluster conhece',
    image: 'troca a imagem de um container', resources: 'muda pedidos e limites de CPU e memória', env: 'mostra ou muda variáveis de ambiente',
    'current-context': 'qual cluster o kubectl está usando agora', 'get-contexts': 'todos os clusters configurados', 'use-context': 'troca de cluster',
  },
  rec: {
    pods: 'pods: a menor unidade que roda (um ou mais containers juntos)', pod: 'pod', po: 'pods (abreviado)',
    deploy: 'Deployment: mantém N cópias de um app sem estado e troca versões aos poucos', deployment: 'Deployment', deployments: 'Deployments',
    svc: 'Service: endereço fixo na frente dos pods', service: 'Service', services: 'Services',
    ns: 'namespaces: pastas lógicas do cluster', namespace: 'namespace', namespaces: 'namespaces',
    nodes: 'nós: as máquinas do cluster', node: 'nó', no: 'nós (abreviado)', events: 'eventos: o diário do cluster (o que aconteceu e por quê)', ev: 'eventos',
    rs: 'ReplicaSet: o que o Deployment cria para cada versão', replicaset: 'ReplicaSet', replicasets: 'ReplicaSets',
    sts: 'StatefulSet: como o Deployment, mas com nome e disco fixos (bancos)', statefulset: 'StatefulSet', statefulsets: 'StatefulSets',
    cm: 'ConfigMap: configuração em texto', configmap: 'ConfigMap', configmaps: 'ConfigMaps', secret: 'Secret: configuração sensível', secrets: 'Secrets',
    pvc: 'PersistentVolumeClaim: o pedido de disco', pv: 'PersistentVolume: o disco em si', ingress: 'Ingress: entrada HTTP de fora', ing: 'Ingress',
    hpa: 'HorizontalPodAutoscaler: aumenta e diminui réplicas sozinho', job: 'Job: roda até terminar', jobs: 'Jobs', cronjob: 'CronJob: Job com horário', cronjobs: 'CronJobs',
    ds: 'DaemonSet: um pod em cada nó', daemonset: 'DaemonSet', sa: 'ServiceAccount: a identidade de um app no cluster', serviceaccount: 'ServiceAccount',
    role: 'Role: lista do que pode ser feito num namespace', rolebinding: 'RoleBinding: liga uma Role a uma conta', endpoints: 'Endpoints: os IPs reais atrás de um Service', ep: 'Endpoints',
    all: 'os tipos mais comuns de uma vez', deploy_: '',
  },
  flag: {
    '-n': 'em qual namespace (sem isso, o kubectl olha o "default")', '--namespace': 'em qual namespace', '-A': 'em todos os namespaces', '--all-namespaces': 'em todos os namespaces',
    '-o': 'formato da saída', '--output': 'formato da saída', '-l': 'filtra por rótulo (label), ex.: app=balcao-api', '--selector': 'filtra por rótulo',
    '--tail': 'só as últimas N linhas', '-f': 'continua mostrando o que chega (Ctrl+C sai); no apply/delete: arquivo YAML', '--follow': 'continua mostrando o que chega',
    '-w': 'fica olhando e mostra cada mudança (Ctrl+C sai)', '--watch': 'fica olhando e mostra cada mudança', '-p': 'log do container ANTERIOR, o que morreu: essencial em CrashLoopBackOff',
    '--previous': 'log do container anterior, o que morreu', '--sort-by': 'ordena pela coluna ou campo', '-c': 'qual container do pod', '--container': 'qual container do pod',
    '--since': 'só o que aconteceu nesse tempo (ex.: 10m)', '--replicas': 'quantas cópias', '--to-revision': 'para qual revisão voltar', '-it': 'interativo, com terminal (para entrar no container)',
    '-i': 'mantém a entrada aberta', '-t': 'aloca um terminal', '--dry-run': 'simula sem mudar nada (client = nem manda ao cluster)', '--show-labels': 'mostra os rótulos de cada item',
    '--field-selector': 'filtra por campo (ex.: status.phase=Running)', '--target': 'em qual container do pod o debug entra', '--image': 'qual imagem usar', '--containers': 'mostra o uso por container',
    '--as': 'finge ser outra conta (para testar permissão)', '--context': 'em qual cluster', '--timestamps': 'põe a hora em cada linha do log', '--grace-period': 'quantos segundos esperar o pod terminar',
    '--revision': 'detalhes de uma revisão', '--limits': 'limites de CPU e memória', '--requests': 'pedidos de CPU e memória', '--record': '(antigo) anota o comando no histórico',
    '-k': 'aplica uma pasta kustomize', '--for': 'condição para o wait', '--timeout': 'quanto tempo esperar', '--recursive': 'mostra todos os campos de dentro',
  },
  val: { wide: 'tabela com mais colunas (nó, IP)', yaml: 'o recurso inteiro em YAML', json: 'o recurso inteiro em JSON', name: 'só tipo/nome, bom para scripts', memory: 'por memória', cpu: 'por CPU', client: 'simula aqui, sem enviar', server: 'o cluster valida mas não grava' },
};

const DOCKER = {
  sub: {
    ps: 'lista os containers rodando', logs: 'o que o container escreveu na saída', stats: 'CPU, memória, rede e disco de cada container, ao vivo',
    inspect: 'tudo sobre o container em JSON (rede, volumes, variáveis, estado)', exec: 'roda um comando dentro do container', restart: 'para e liga de novo',
    stop: 'para o container (manda SIGTERM, espera, depois SIGKILL)', start: 'liga um container parado', compose: 'Docker Compose: vários containers descritos num YAML',
    images: 'lista as imagens baixadas', top: 'processos rodando dentro do container', rm: 'apaga um container parado', pull: 'baixa uma imagem', run: 'cria e liga um container novo',
    network: 'redes do Docker', volume: 'volumes (discos) do Docker', system: 'comandos do Docker como um todo', df: 'quanto disco imagens, containers e volumes ocupam',
    version: 'versão do cliente e do motor', info: 'resumo do motor do Docker', events: 'eventos ao vivo (container criou, morreu, reiniciou)', cp: 'copia arquivo entre o container e a máquina',
    up: 'sobe tudo o que está no compose', down: 'derruba e remove os containers do compose', config: 'mostra o compose final, já com variáveis', ls: 'lista', prune: 'apaga o que não é usado',
  },
  flag: {
    '-a': 'inclui os parados', '--all': 'inclui os parados', '--format': 'escolhe as colunas (modelo Go: {{.Names}})', '--no-stream': 'mostra uma vez só e sai',
    '--tail': 'só as últimas N linhas', '-f': 'continua mostrando o que chega (Ctrl+C sai)', '--follow': 'continua mostrando o que chega', '--since': 'só desde esse tempo (ex.: 10m)',
    '-it': 'interativo, com terminal', '-d': 'em segundo plano', '--filter': 'filtra (ex.: status=exited)', '-q': 'só os IDs', '-t': 'com terminal; no logs, com hora', '--timestamps': 'com a hora de cada linha',
    '-p': 'publica uma porta: máquina:container', '--rm': 'apaga o container quando ele sair', '--name': 'nome do container', '-e': 'variável de ambiente', '-v': 'volume ou pasta montada',
    '--no-build': 'não reconstrói a imagem', '--build': 'reconstrói a imagem antes de subir', '-n': 'só as últimas N linhas',
  },
};

const TERRAFORM = {
  sub: {
    init: 'prepara a pasta: baixa os providers e configura onde fica o state', plan: 'mostra o que mudaria, sem mudar nada', apply: 'faz as mudanças (pede "yes")',
    destroy: 'apaga tudo o que este código criou', fmt: 'arruma a formatação dos arquivos .tf', validate: 'confere se o código está correto, sem acessar nada',
    show: 'mostra o state ou um plano salvo', output: 'mostra os valores de saída', state: 'mexe no state (o registro do que o Terraform criou)', list: 'lista os recursos no state',
    mv: 'renomeia um recurso no state sem recriar', rm: 'esquece um recurso (não apaga de verdade)', import: 'adota algo que já existe para o Terraform cuidar',
    console: 'calculadora interativa de expressões', workspace: 'troca entre states separados (ex.: dev e prod)', providers: 'quais providers o código usa', graph: 'o grafo de dependências',
    refresh: 'relê o mundo real e atualiza o state', taint: '(antigo) marca para recriar', test: 'roda os testes .tftest.hcl', version: 'versão do Terraform e dos providers', 'force-unlock': 'tira uma trava presa do state',
  },
  flag: {
    '-auto-approve': 'não pergunta "yes" (cuidado)', '-target': 'só este recurso (para emergência, não para o dia a dia)', '-var': 'define uma variável', '-var-file': 'arquivo de variáveis',
    '-out': 'salva o plano num arquivo para aplicar exatamente ele depois', '-destroy': 'planeja a destruição', '-replace': 'força recriar este recurso', '-refresh-only': 'só atualiza o state com o mundo real',
    '-chdir': 'roda como se estivesse nessa pasta', '-recursive': 'inclui as subpastas', '-check': 'só confere, sem mudar os arquivos', '-json': 'saída em JSON', '-upgrade': 'atualiza os providers dentro das versões permitidas',
    '-input': 'pergunta ou não as variáveis que faltam', '-lock': 'trava o state durante a operação', '-detailed-exitcode': 'código de saída 2 quando há mudanças (bom para CI)',
  },
};

const CURL = {
  '-s': 'silencioso: sem barra de progresso', '-S': 'mas mostra erros', '-I': 'só os cabeçalhos da resposta', '-i': 'inclui os cabeçalhos na saída', '-o': 'grava a resposta num arquivo',
  '-w': 'escreve um resumo no fim (ex.: %{http_code} %{time_total})', '-u': 'usuário:senha (Basic Auth)', '-X': 'método HTTP (GET, POST, DELETE…)', '-H': 'cabeçalho extra', '-d': 'corpo da requisição',
  '-k': 'aceita certificado inválido (só em teste)', '-L': 'segue redirecionamentos', '-v': 'mostra a conversa inteira com o servidor', '-m': 'tempo máximo em segundos', '--max-time': 'tempo máximo em segundos',
  '-f': 'falha (código de saída) se o HTTP for erro', '--data-urlencode': 'corpo codificado como formulário',
};

const VERBO = {
  Get: 'ler', Set: 'mudar', New: 'criar', Remove: 'apagar', Start: 'ligar', Stop: 'parar', Restart: 'reiniciar', Test: 'testar', Invoke: 'chamar', Select: 'escolher', Where: 'filtrar',
  Sort: 'ordenar', Measure: 'medir', Format: 'formatar', Out: 'mandar para', Write: 'escrever', ConvertTo: 'converter para', ConvertFrom: 'converter de', Register: 'registrar', Unregister: 'desregistrar',
  Add: 'acrescentar', Enable: 'ativar', Disable: 'desativar', Import: 'importar', Export: 'exportar', Group: 'agrupar', ForEach: 'para cada', Copy: 'copiar', Move: 'mover', Clear: 'limpar', Wait: 'esperar', Resolve: 'resolver',
};
const CMDLET = {
  'get-location': 'mostra a pasta atual', 'set-location': 'entra numa pasta', 'get-childitem': 'lista o que tem na pasta', 'get-content': 'lê um arquivo (linha a linha)',
  'set-content': 'grava texto num arquivo (substitui)', 'add-content': 'acrescenta texto no fim do arquivo', 'out-file': 'grava a saída num arquivo', 'select-string': 'procura texto (o grep do PowerShell)',
  'get-process': 'processos rodando, com CPU e memória', 'stop-process': 'encerra um processo', 'get-service': 'serviços do Windows e o estado de cada um', 'restart-service': 'reinicia um serviço',
  'start-service': 'liga um serviço', 'stop-service': 'para um serviço', 'where-object': 'filtra: deixa passar só o que bate com a condição', 'sort-object': 'ordena', 'select-object': 'escolhe colunas ou os N primeiros',
  'measure-object': 'conta, soma, média, máximo', 'group-object': 'agrupa iguais e conta', 'foreach-object': 'faz algo com cada item do pipe', 'format-list': 'mostra cada item como lista (todas as propriedades)',
  'format-table': 'mostra como tabela', 'get-help': 'a ajuda de um comando', 'get-command': 'procura comandos (e diz de onde vêm)', 'get-member': 'mostra o que um objeto tem (propriedades e métodos)',
  'test-netconnection': 'testa se uma porta responde (o "telnet" do PowerShell)', 'get-nettcpconnection': 'conexões e portas abertas, com o processo dono', 'invoke-restmethod': 'chama uma API e já transforma o JSON em objeto',
  'invoke-webrequest': 'faz uma requisição HTTP e devolve a resposta inteira', 'get-history': 'os comandos que você já rodou nesta janela', 'register-scheduledtask': 'cria uma tarefa agendada',
  'unregister-scheduledtask': 'apaga uma tarefa agendada', 'new-scheduledtaskaction': 'o que a tarefa vai rodar', 'new-scheduledtasktrigger': 'quando a tarefa roda', 'get-scheduledtask': 'lista as tarefas agendadas',
  'start-scheduledtask': 'roda a tarefa agora', 'get-scheduledtaskinfo': 'quando a tarefa rodou e o resultado', 'get-date': 'data e hora', 'write-host': 'escreve na tela (não vai para o pipe)', 'write-output': 'manda para o pipe (e para a tela)',
  'convertto-json': 'transforma objeto em JSON', 'convertfrom-json': 'transforma JSON em objeto', 'get-ciminstance': 'consulta o Windows (WMI/CIM): discos, processos, sistema', 'get-winevent': 'lê o Visualizador de Eventos',
  'test-path': 'existe esse arquivo ou pasta?', 'new-item': 'cria arquivo ou pasta', 'remove-item': 'apaga arquivo ou pasta', 'copy-item': 'copia', 'get-item': 'um arquivo ou pasta como objeto', 'start-sleep': 'espera N segundos',
  'get-psdrive': 'unidades e espaço livre', 'get-volume': 'discos e espaço livre', 'get-netipaddress': 'os IPs da máquina', 'resolve-dnsname': 'consulta DNS', 'get-alias': 'os apelidos (ls, dir, cat…)',
  'set-psreadlineoption': 'ajusta a edição da linha (histórico, cores, previsão)', 'get-psreadlineoption': 'como a edição da linha está configurada', 'new-scheduledtasksettingsset': 'opções da tarefa (reiniciar se falhar, bateria…)',
  'get-counter': 'contadores de desempenho do Windows (os do Monitor de Desempenho)', 'tee-object': 'mostra na tela E grava no arquivo', 'compare-object': 'diferença entre duas listas', 'get-filehash': 'hash de um arquivo (conferir se mudou)',
};
const ALIAS = {
  ls: 'get-childitem', dir: 'get-childitem', gci: 'get-childitem', cd: 'set-location', sl: 'set-location', pwd: 'get-location', cat: 'get-content', gc: 'get-content', type: 'get-content',
  sls: 'select-string', '?': 'where-object', where: 'where-object', '%': 'foreach-object', foreach: 'foreach-object', select: 'select-object', sort: 'sort-object', measure: 'measure-object',
  ft: 'format-table', fl: 'format-list', ps: 'get-process', gps: 'get-process', kill: 'stop-process', echo: 'write-output', h: 'get-history', history: 'get-history', irm: 'invoke-restmethod',
  iwr: 'invoke-webrequest', curl: 'invoke-webrequest', wget: 'invoke-webrequest', gsv: 'get-service', gm: 'get-member', group: 'group-object', tee: 'tee-object', diff: 'compare-object', ni: 'new-item', rm: 'remove-item', del: 'remove-item', cls: 'clear-host', clear: 'clear-host',
};
const PARAM = {
  '-path': 'o caminho', '-filter': 'filtro de nome (ex.: *.yml)', '-recurse': 'inclui as subpastas', '-totalcount': 'só as N primeiras linhas', '-tail': 'só as N últimas linhas', '-wait': 'continua mostrando o que entra no arquivo (o tail -f)',
  '-pattern': 'o texto ou expressão a procurar', '-descending': 'do maior para o menor', '-first': 'só os N primeiros', '-last': 'só os N últimos', '-property': 'quais propriedades', '-name': 'pelo nome',
  '-port': 'a porta', '-state': 'o estado (ex.: Listen = esperando conexões)', '-examples': 'só os exemplos', '-online': 'abre a ajuda no navegador', '-executionpolicy': 'regra de execução de scripts (Bypass = só nesta execução)',
  '-file': 'roda este arquivo .ps1', '-noprofile': 'não carrega o perfil (sobe mais rápido e previsível)', '-timeoutsec': 'desiste depois de N segundos', '-method': 'método HTTP', '-headers': 'cabeçalhos', '-body': 'corpo',
  '-force': 'faz mesmo (inclui ocultos, sobrescreve)', '-encoding': 'codificação do texto', '-raw': 'o arquivo inteiro como um texto só', '-context': 'mostra N linhas antes e depois', '-simplematch': 'texto literal, sem expressão regular',
  '-casesensitive': 'diferencia maiúsculas', '-erroraction': 'o que fazer quando der erro (Stop = parar e cair no catch)', '-unique': 'sem repetidos', '-sum': 'soma', '-average': 'média', '-maximum': 'máximo', '-minimum': 'mínimo',
  '-id': 'pelo número do processo (PID)', '-value': 'o valor', '-itemtype': 'tipo (File ou Directory)', '-confirm': 'pede confirmação', '-computername': 'em qual máquina', '-taskname': 'nome da tarefa',
  '-action': 'o que rodar', '-trigger': 'quando rodar', '-execute': 'o programa', '-argument': 'os argumentos do programa', '-once': 'uma vez', '-at': 'a partir de quando', '-repetitioninterval': 'de quanto em quanto tempo repete',
  '-noexit': 'não fecha depois', '-command': 'roda este comando', '-list': 'lista', '-noun': 'pelo substantivo', '-verb': 'pelo verbo', '-type': 'pelo tipo', '-literalpath': 'o caminho sem interpretar curingas',
  '-informationlevel': 'quanto detalhe mostrar', '-quiet': 'responde só True ou False', '-autosize': 'ajusta a largura das colunas', '-wrap': 'quebra o texto em vez de cortar', '-expandproperty': 'devolve só o valor, sem a "caixa" do objeto',
  '-predictionsource': 'de onde vêm as sugestões', '-historysearchcursormovestoend': 'cursor no fim ao buscar no histórico', '-delimiter': 'separador', '-uri': 'o endereço', '-usebasicparsing': 'não usa o motor do Internet Explorer',
  '-logname': 'qual log', '-maxevents': 'quantos eventos no máximo', '-providername': 'qual origem', '-seconds': 'segundos', '-milliseconds': 'milissegundos', '-classname': 'qual classe do Windows (ex.: Win32_OperatingSystem)',
  '-sampleinterval': 'intervalo entre medições', '-maxsamples': 'quantas medições', '-counter': 'qual contador', '-referenceobject': 'a primeira lista', '-differenceobject': 'a segunda lista', '-algorithm': 'qual algoritmo',
};
const PSOP = {
  '-eq': 'igual a', '-ne': 'diferente de', '-gt': 'maior que', '-lt': 'menor que', '-ge': 'maior ou igual', '-le': 'menor ou igual', '-like': 'parecido com, aceita * (curinga)',
  '-notlike': 'não parecido com', '-match': 'bate com a expressão regular', '-notmatch': 'não bate com a expressão regular', '-contains': 'a lista contém', '-in': 'está na lista',
  '-split': 'quebra o texto em pedaços', '-join': 'junta a lista num texto', '-replace': 'troca texto (aceita expressão regular)', '-and': 'e', '-or': 'ou', '-not': 'não',
};
const CMD = {
  dir: 'lista a pasta', cd: 'entra numa pasta', type: 'mostra o conteúdo de um arquivo', findstr: 'procura texto (o grep do cmd)', more: 'mostra página por página', set: 'variáveis de ambiente',
  echo: 'escreve na tela', netstat: 'conexões e portas abertas', ipconfig: 'os endereços de rede da máquina', ping: 'testa se a máquina responde', tasklist: 'processos rodando', taskkill: 'encerra um processo',
  where: 'onde está o programa (qual .exe roda)', cls: 'limpa a tela', help: 'lista os comandos do cmd', copy: 'copia', del: 'apaga', mkdir: 'cria pasta', md: 'cria pasta', nslookup: 'consulta DNS',
  tracert: 'o caminho até um endereço, salto a salto', whoami: 'qual usuário está logado', hostname: 'o nome da máquina', systeminfo: 'resumo do sistema', sc: 'controla serviços (sc query, sc stop)',
  chcp: 'troca a página de código (65001 = UTF-8)', exit: 'sai do shell', powershell: 'abre o PowerShell (ou roda um comando nele)', 'powershell.exe': 'o PowerShell 5.1 do Windows', cmd: 'abre um cmd',
  ssh: 'entra em outra máquina por um canal criptografado', notepad: 'abre o Bloco de Notas', schtasks: 'tarefas agendadas pelo cmd', curl: 'no cmd, curl já é o curl de verdade',
};
const CMDFLAG = {
  '/n': 'mostra o número da linha', '/i': 'ignora maiúsculas', '/s': 'inclui as subpastas', '/b': 'só os nomes', '/?': 'a ajuda do comando', '-ano': 'todas as conexões, em número, com o PID do dono',
  '/f': 'força', '/pid': 'pelo número do processo', '/t': 'inclui os processos filhos', '/c': 'texto literal a procurar', '/r': 'expressão regular', '/v': 'linhas que NÃO têm o texto', '/a': 'inclui ocultos',
  '/all': 'tudo, com detalhes', '-n': 'quantas vezes', '/fi': 'filtro', '/k': 'roda e continua aberto', '/w': 'em colunas', '/o': 'ordenado',
};

const PROP = {   // propriedades que aparecem muito em Sort/Select/Where
  ws: 'WS (Working Set): memória que o processo usa agora', cpu: 'CPU: segundos de processador já gastos', name: 'Name: o nome', id: 'Id: o número do processo (PID)', status: 'Status: o estado (Running, Stopped)',
  starttype: 'StartType: como o serviço liga (Automatic, Manual)', localport: 'LocalPort: a porta', owningprocess: 'OwningProcess: o PID de quem abriu a porta', length: 'Length: o tamanho em bytes',
  lastwritetime: 'LastWriteTime: quando o arquivo mudou', fullname: 'FullName: o caminho completo', count: 'Count: quantos', displayname: 'DisplayName: o nome bonito do serviço', path: 'Path: o caminho do executável',
};

const PROGS = { kubectl: KUBECTL, docker: DOCKER, terraform: TERRAFORM };

function quebra(s) {   // separa por espaço respeitando aspas, {…}, @{…} e (…)
  const out = []; let cur = '', q = null, prof = 0;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { cur += ch; if (ch === q) q = null; continue; }
    if (ch === '"' || ch === "'") { q = ch; cur += ch; continue; }
    if ('{(['.includes(ch)) prof++;
    if ('})]'.includes(ch)) prof = Math.max(0, prof - 1);
    if (/\s/.test(ch) && !prof) { if (cur) out.push(cur); cur = ''; continue; }
    cur += ch;
  }
  if (cur) out.push(cur);
  return out;
}

function valor(t) {
  if (/^["'].*["']$/.test(t)) return 'texto entre aspas: vai inteiro, como um argumento só';
  if (/^\$\(/.test(t)) return 'subexpressão: roda o de dentro primeiro e usa o resultado';
  if (/^@\{/.test(t)) return 'propriedade calculada: n = nome da coluna, e = a conta feita com $_';
  if (/^\{/.test(t)) return 'bloco de script: o código que roda para cada item ($_ é o item atual)';
  if (/^\$_/.test(t)) return '$_ é o item atual do pipe; .Nome pega uma propriedade dele';
  if (/^\$env:/i.test(t)) return 'variável de ambiente do Windows';
  if (/^\$/.test(t)) return 'uma variável do PowerShell';
  if (/^%[^%]+%$/.test(t)) return 'variável de ambiente no cmd';
  if (/^https?:\/\//.test(t)) return 'o endereço chamado';
  if (/^\d+[smhd]?$/.test(t)) return 'um número (ou tempo: s, m, h, d)';
  if (/[\\/]|\.(ya?ml|tf|ps1|txt|log|json|conf|env)$/i.test(t)) return 'caminho de arquivo ou pasta';
  if (/^\*|\*$/.test(t)) return 'curinga: * casa com qualquer coisa';
  return '';
}

function explicaSegmento(toks, out) {
  if (!toks.length) return;
  const [p0, ...r] = toks, p = p0.toLowerCase().replace(/^\.\\/, '');
  const add = (t, d, k) => out.push({ t, d, k });
  // kubectl / docker / terraform
  const base = p.replace(/\.exe$/, '');
  if (PROGS[base]) {
    const D = PROGS[base];
    add(p0, { kubectl: 'o cliente do Kubernetes: conversa com a API do cluster', docker: 'o cliente do Docker: conversa com o motor dos containers', terraform: 'o Terraform: compara o código com o mundo real e aplica a diferença' }[base], 'prog');
    let espera = null, depoisRec = false;
    for (const t of r) {
      if (/^(logs|exec|debug|port-forward)$/.test(t) && D.sub[t]) { add(t, D.sub[t], 'sub'); depoisRec = 'pod'; continue; }
      if (t === '--') { add(t, OP['--'], 'op'); explicaSegmento(r.slice(r.indexOf('--') + 1), out); return; }
      if (espera) { add(t, (D.val && D.val[t]) || valor(t) || `valor de ${espera}`, 'val'); espera = null; continue; }
      const [f, v] = t.split(/=(.*)/s);
      if (f.startsWith('-')) {
        const d = (D.flag && (D.flag[f] || D.flag[f.toLowerCase()])) || 'opção';
        if (v !== undefined) add(t, `${d}${D.val && D.val[v] ? `: ${D.val[v]}` : /^jsonpath/.test(v) ? ': jsonpath, pega só os campos pedidos do JSON' : v ? `: ${v}` : ''}`, 'flag');
        else { add(t, d, 'flag'); if (/^(-n|--namespace|-o|-l|-c|--tail|--sort-by|--since|-var|-var-file|-target|--format|--filter|--context|--as|-e|-p|--name|-v|-H|-u|-X|-d)$/.test(f) && base !== 'terraform') espera = f; }
        continue;
      }
      const sub = D.sub && D.sub[t];
      if (sub) { add(t, sub, 'sub'); continue; }
      if (D.rec) {
        const [tp, nm] = t.split('/');
        if (nm !== undefined && D.rec[tp]) { add(t, `${D.rec[tp].split(':')[0]} chamado "${nm}" (tipo/nome)`, 'arg'); depoisRec = false; continue; }
        if (t.split(',').every((x) => D.rec[x])) { add(t, t.includes(',') ? 'vários tipos de uma vez: ' + t.split(',').map((x) => D.rec[x].split(':')[0]).join(', ') : D.rec[t], 'arg'); depoisRec = true; continue; }
      }
      add(t, valor(t) || (depoisRec === 'pod' ? 'o nome do pod (ou tipo/nome)' : depoisRec ? 'o nome do recurso' : base === 'docker' ? 'nome do container (ou da imagem)' : 'argumento'), 'val'); depoisRec = false;
    }
    return;
  }
  if (base === 'curl' && p.endsWith('.exe')) {
    add(p0, 'o curl de verdade. No PowerShell 5.1, "curl" sem .exe é apelido do Invoke-WebRequest, outra coisa', 'prog');
    let espera = null;
    for (const t of r) { if (espera) { add(t, valor(t) || `valor de ${espera}`, 'val'); espera = null; continue; } if (CURL[t]) { add(t, CURL[t], 'flag'); if (/^(-o|-w|-u|-X|-H|-d|-m|--max-time|--data-urlencode)$/.test(t)) espera = t; continue; } add(t, valor(t) || 'argumento', 'val'); }
    return;
  }
  // PowerShell: cmdlet, apelido ou cmd
  const cm = CMDLET[p] || (ALIAS[p] && CMDLET[ALIAS[p]]);
  const vn = /^([A-Za-z]+)-([A-Za-z]+)$/.exec(p0);
  if (cm || (vn && VERBO[vn[1][0].toUpperCase() + vn[1].slice(1).toLowerCase()])) {
    const nome = ALIAS[p] ? `apelido de ${ALIAS[p].replace(/(^|-)([a-z])/g, (m, a, b) => a + b.toUpperCase())}: ` : '';
    add(p0, nome + (cm || `cmdlet do PowerShell: Verbo-Substantivo (${VERBO[vn[1][0].toUpperCase() + vn[1].slice(1).toLowerCase()]} ${vn[2]})`), 'prog');
    for (const t of r) {
      const l = t.toLowerCase();
      if (PSOP[l]) { add(t, PSOP[l], 'op'); continue; }
      if (PARAM[l]) { add(t, PARAM[l], 'flag'); continue; }
      if (l.startsWith('-') && !/^-\d/.test(l)) { add(t, 'parâmetro do cmdlet', 'flag'); continue; }
      const pr = t.replace(/,$/, '').toLowerCase();
      if (PROP[pr]) { add(t, PROP[pr] + (t.endsWith(',') ? ' (a vírgula separa colunas)' : ''), 'val'); continue; }
      add(t, valor(t) || (t.endsWith(',') ? 'um item de uma lista (a vírgula separa do próximo)' : 'valor ou nome (o PowerShell liga ao parâmetro pela posição)'), 'val');
    }
    return;
  }
  if (CMD[p]) {
    add(p0, CMD[p], 'prog');
    for (const t of r) { const l = t.toLowerCase(); add(t, CMDFLAG[l] || (l === 'query' && p === 'sc' ? 'mostra o estado' : '') || (p === 'findstr' && !/^[/-]/.test(l) && !valor(t) ? 'o texto procurado' : '') || valor(t) || (l.startsWith('/') || l.startsWith('-') ? 'opção' : 'argumento'), l.startsWith('/') || l.startsWith('-') ? 'flag' : 'val'); }
    return;
  }
  if (/^\$/.test(p0)) { add(p0, valor(p0), 'val'); for (const t of r) add(t, t === '=' ? 'guarda o resultado na variável' : PSOP[t.toLowerCase()] || valor(t) || '', t === '=' ? 'op' : 'val'); return; }
  add(p0, 'programa ou comando', 'prog');
  for (const t of r) add(t, valor(t) || (t.startsWith('-') ? 'opção' : 'argumento'), t.startsWith('-') ? 'flag' : 'val');
}

export function explica(cmd) {
  const toks = quebra(String(cmd || '').trim()), out = []; let seg = [];
  for (const t of toks) {
    if (OP[t]) { explicaSegmento(seg, out); seg = []; out.push({ t, d: OP[t], k: 'op' }); continue; }
    seg.push(t);
  }
  explicaSegmento(seg, out);
  return out.filter((x) => x.d);
}

// é comando de terminal (vai para o PowerShell/cmd) ou consulta de Prometheus/Loki, caminho de tela etc.?
export function ehTerminal(c) {
  return /^(kubectl|docker|terraform|curl\.exe|helm|git|ping|nslookup|ipconfig|netstat|tasklist|taskkill|whoami|hostname|systeminfo|findstr|dir|cd|type|set|echo|where|sc|schtasks|notepad|powershell|cmd|\$|\.\\|[A-Za-z]+-[A-Za-z]+(\s|$)|ls|cat|pwd|ps\b|sls|irm|iwr|h\b|history)/i.test(String(c || '').trim()) && !/^ssh\s/.test(c);
}
