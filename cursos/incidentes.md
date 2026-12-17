# Incidentes de treino

Cada incidente quebra o laboratório de verdade, por um prazo. Quem conserta é você; se o prazo acabar, o Atlas desfaz.
Ligue pelo console (aba **Incidentes**): ele mostra o relato, as dicas, o modo guiado e confere quando o problema some.

Leia a resolução só depois de tentar.

[← todos os cursos](README.md)

## Clientes vendo “Erro interno”

*Nível 1 · até 12 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Atendimento: “Desde a atualização de hoje, alguns clientes abrem o app e aparece ‘Erro interno no servidor’. Às vezes funciona, às vezes não.”

**O que treina:** Diferenciar erro do cliente (4xx) de erro do servidor (5xx); Ir da métrica ao log para achar o motivo; Desfazer uma versão com rollout undo.

<details><summary>Dicas (uma de cada vez)</summary>

1. Primeiro o tamanho: quanto por cento está errando? Veja a taxa de 5xx.
2. Leia o motivo no log da borda (Grafana › Explore › Loki): {namespace="balcao", app="balcao-borda"}
3. O que mudou hoje? kubectl -n balcao rollout history deploy/balcao-borda

</details>

<details><summary>Resolução</summary>

**Causa:** A versão nova da borda (1.5.0, “cache v2”) quebra parte das requisições

1. **Medir o tamanho**: Uma parte grande das requisições volta 500. Senha errada daria 401 (erro do cliente), não 500 (erro do servidor).
   ```
   100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)
   ```
2. **Ver se é uma rota ou todas**: Quebre os 500 por rota: todas aparecem. Quando tudo erra igual, a causa é algo por onde todas passam.
   ```
   sum by (rota)(rate(balcao_http_requests_total{status="500"}[2m]))
   ```
3. **Ler o motivo no log**: Busque {namespace="balcao", app="balcao-borda"} |= "status=500". Cada linha traz versao=1.5.0 e motivo="cache v2: chave de cache nula". O erro nasce na borda, antes de chegar na API.
   ```
   sum(count_over_time({namespace="balcao", app="balcao-borda"} |= "cache v2" [5m]))
   ```
4. **Achar o que mudou**: O histórico mostra a última revisão: “borda 1.5.0: cache v2”. Os erros começaram junto com ela.
   ```
   kubectl -n balcao rollout history deploy/balcao-borda
   ```
5. **Voltar a versão (mitigar)**: O undo devolve a borda à revisão anterior (1.4.0). O Kubernetes sobe o pod novo antes de tirar o velho: ninguém fica sem atendimento.
   ```
   kubectl -n balcao rollout undo deploy/balcao-borda
   ```
6. **Confirmar**: Os 500 caem para zero em 1 a 2 minutos (a taxa olha os últimos 2 minutos, então demora um pouco para “esquecer”).
   ```
   sum(rate(balcao_http_requests_total{status="500"}[2m])) or vector(0)
   ```
7. **Prevenir**: Versão nova primeiro para uma parte pequena dos clientes (canary), com volta automática se a taxa de erro subir. E o alerta BalcaoErros5xx avisa em 2 minutos.

**Por que aconteceu:** A borda foi atualizada para a 1.5.0 com um “cache v2” que tem um bug: em parte das requisições a chave do cache vem vazia e ela devolve 500 sem nem chamar a API. Como toda requisição passa pela borda, todas as rotas sofrem igual. Voltar a versão tira o bug do caminho; consertar o código fica para depois, com calma.

</details>

## O app saiu do ar

*Nível 1 · até 10 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Gerente: “Ninguém consegue entrar no Balcão. Aparece ‘Serviço indisponível’ para todo mundo.”

**O que treina:** Ler o READY de um Deployment; Usar eventos para saber o que mudou; Escalar réplicas com kubectl.

<details><summary>Dicas (uma de cada vez)</summary>

1. Tudo falha com 503: a borda está de pé, mas não acha ninguém para repassar o pedido.
2. kubectl -n balcao get deploy: compare o READY da balcao-api com o normal (2/2).
3. Os eventos do deployment contam quem mexeu: kubectl -n balcao describe deploy balcao-api

</details>

<details><summary>Resolução</summary>

**Causa:** O deployment da API foi escalado para zero réplicas

1. **Medir o tamanho**: Quase 100% de erro. Quando tudo cai de uma vez, procure algo que derruba tudo de uma vez.
   ```
   100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)
   ```
2. **Ler o motivo na borda**: Em {namespace="balcao", app="balcao-borda"} as linhas dizem motivo="sem conexão com a API". A borda funciona; do outro lado é que não tem ninguém.
   ```
   sum(count_over_time({namespace="balcao", app="balcao-borda"} |= "sem conexão com a API" [5m]))
   ```
3. **Olhar a API no cluster**: READY 0/0. Zero de zero: não é pod quebrado, é que ninguém pediu pod nenhum.
   ```
   kubectl -n balcao get deploy balcao-api
   ```
4. **Descobrir o que aconteceu**: Nos eventos, no fim da saída: “Scaled down replica set … to 0”. Alguém (ou um script) escalou para zero.
   ```
   kubectl -n balcao describe deploy balcao-api
   ```
5. **Voltar as réplicas (mitigar)**: Pede 2 de novo. Os pods sobem em uns 20 s; o Kubernetes só manda tráfego quando o /health responde que está tudo bem.
   ```
   kubectl -n balcao scale deploy/balcao-api --replicas=2
   ```
6. **Confirmar**: 2 réplicas prontas e os 503 somem.
   ```
   sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="balcao-api"}) or vector(0)
   ```
7. **Prevenir**: Mudança no cluster deveria passar por revisão (GitOps: o repositório manda). E o alerta BalcaoSemReplicaPronta avisa em 1 minuto.

**Por que aconteceu:** O deployment balcao-api foi escalado para 0 réplicas. Sem nenhum pod da API, a borda tenta repassar o pedido e não encontra ninguém: devolve 503. O Kubernetes não acha que há problema, porque o estado atual (0) bate com o pedido (0).

</details>

## O app ficou lento

*Nível 2 · até 15 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Operadora: “Está tudo muito lento. A lista de clientes demora segundos para abrir e o chat trava.”

**O que treina:** Ler latência com p95; Separar as camadas: cliente, API, rede, banco; Distinguir “ocupado” de “esperando”.

<details><summary>Dicas (uma de cada vez)</summary>

1. Meça o p95 e depois separe: é uma rota ou todas?
2. A CPU está alta? Se não, a API não está trabalhando: está esperando alguém.
3. Entre a API e o Mongo existe o mongo-proxy. Veja se ele tem algum “toxic”: kubectl get --raw /api/v1/namespaces/balcao/services/mongo-proxy:api/proxy/proxies/mongo/toxics

</details>

<details><summary>Resolução</summary>

**Causa:** Apareceu um atraso na rede entre a API e o banco

1. **Medir o que o cliente sente**: O p95 passou de 1 s. O normal aqui fica abaixo de 200 ms.
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
2. **Ver se é tudo ou uma rota**: Todas as rotas que usam o banco subiram juntas. Se fosse uma só, a suspeita seria o código dela.
   ```
   topk(5, 1000*histogram_quantile(0.95, sum by (le, rota)(rate(balcao_http_request_duration_seconds_bucket[2m]))))
   ```
3. **Conferir dentro da API**: O log de auditoria da API ({namespace="balcao", app="balcao-api"}) tem “Duration” em cada pedido. Ele também está alto: o tempo é gasto dentro da API.
   ```
   quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern "<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>" | unwrap dur [5m]) by (app)
   ```
4. **A máquina está sem fôlego?**: A CPU está folgada. Então a API não está trabalhando demais: está esperando alguma coisa responder.
   ```
   100*(1-avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))
   ```
5. **Olhar o caminho até o banco**: O mongo-proxy (o cano entre a API e o Mongo) tem um toxic chamado “latencia”: 700 ms a mais em cada resposta do banco. É a rede degradada.
   ```
   kubectl get --raw /api/v1/namespaces/balcao/services/mongo-proxy:api/proxy/proxies/mongo/toxics
   ```
6. **Tirar o atraso (mitigar)**: Reiniciar o proxy faz ele voltar com a configuração limpa, sem o atraso. Na vida real seria trocar a rota de rede ou o nó com problema.
   ```
   kubectl -n balcao rollout restart deploy/mongo-proxy
   ```
7. **Confirmar**: O p95 volta para baixo de 200 ms em 1 a 2 minutos.
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
8. **Prevenir**: O alerta BalcaoLatenciaAlta avisa quando o p95 passa de 800 ms. E medir o tempo de cada consulta ao banco mostra a camada culpada sem adivinhar.

**Por que aconteceu:** O proxy entre a API e o MongoDB passou a segurar cada resposta do banco por 700 ms (± 300). Uma tela do app faz várias consultas; os atrasos somam e passam de 1 s. A CPU fica baixa porque a API está parada esperando a rede, não calculando.

</details>

## Tudo trava e depois dá erro

*Nível 2 · até 15 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Operadora: “Clico em qualquer coisa, fica carregando uns 5 segundos e aparece erro. Com todo mundo da equipe.”

**O que treina:** Reconhecer um timeout pelo número; Ler readiness e eventos de um pod; Seguir a dependência até a causa.

<details><summary>Dicas (uma de cada vez)</summary>

1. 5 segundos cravados é cara de tempo limite (timeout): alguém não respondeu e a API desistiu.
2. Procure erros no log da API: {namespace="balcao", app="balcao-api"} |= "ERR"
3. Quem está entre a API e o Mongo? kubectl -n balcao get deploy

</details>

<details><summary>Resolução</summary>

**Causa:** A API perdeu o caminho até o banco (o mongo-proxy está com zero réplicas)

1. **Medir o que o cliente sente**: O p95 fica em 5 s ou mais. Número redondo assim é tempo limite, não lentidão comum.
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
2. **Ler o erro da API**: Em {namespace="balcao", app="balcao-api"} |= "ERR" aparece: “A timeout occurred after 5000ms selecting a server … mongo-proxy:27017”. A API não acha o banco.
   ```
   sum(count_over_time({namespace="balcao", app="balcao-api"} |= "selecting a server" [5m]))
   ```
3. **Ver os pods da API**: STATUS Running, mas READY 0/1. O processo está vivo, porém reprovado no teste de prontidão (readiness).
   ```
   kubectl -n balcao get pods -l app=balcao-api
   ```
4. **Ler por que não está pronto**: Nos eventos: “Readiness probe failed … statuscode: 503”. O /health da API checa o Mongo e responde que não está saudável.
   ```
   kubectl -n balcao describe pod -l app=balcao-api
   ```
5. **Seguir o caminho até o banco**: mongo-proxy está 0/0: o cano entre a API e o Mongo foi desligado. O Mongo em si está bem (mongodb-0 segue Running).
   ```
   kubectl -n balcao get deploy,statefulset
   ```
6. **Religar o proxy (mitigar)**: O proxy volta, o /health passa a responder 200 e o Kubernetes devolve os pods da API ao tráfego sozinho.
   ```
   kubectl -n balcao scale deploy/mongo-proxy --replicas=1
   ```
7. **Confirmar**: As 2 réplicas da API ficam prontas de novo e o p95 cai.
   ```
   sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="balcao-api"}) or vector(0)
   ```
8. **Prevenir**: Alerta para dependência fora (proxy ou banco com 0 réplicas) aponta a causa direto, em vez de só o sintoma. E um tempo limite menor faz o cliente receber o erro antes.

**Por que aconteceu:** O mongo-proxy, que liga a API ao MongoDB, foi escalado para zero. Cada pedido que precisa do banco espera os 5 s do tempo limite e volta 500. O /health também falha, então o Kubernetes marca os pods da API como não prontos. A API está viva; quem sumiu foi a dependência dela.

</details>

## A versão nova não chega

*Nível 2 · até 15 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Dev: “Mandei a versão lab-2 da API faz 10 minutos e o deploy não termina. O app segue funcionando, mas na versão velha.”

**O que treina:** Ler o STATUS de um pod; Entender o rolling update; Desfazer um deploy quebrado.

<details><summary>Dicas (uma de cada vez)</summary>

1. O app está no ar? Então o problema não é o tráfego: é o deploy que não termina.
2. kubectl -n balcao get pods -l app=balcao-api: tem um pod com STATUS diferente dos outros.
3. kubectl -n balcao describe pod -l app=balcao-api e leia o evento de pull da imagem.

</details>

<details><summary>Resolução</summary>

**Causa:** A imagem balcao-api:lab-2 não existe

1. **Confirmar que o cliente está bem**: Sem erro para o cliente: os pods antigos continuam atendendo enquanto o novo não fica pronto.
   ```
   100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)
   ```
2. **Achar o pod novo**: Um pod está em ErrImagePull ou ImagePullBackOff: o Kubernetes não consegue baixar a imagem.
   ```
   kubectl -n balcao get pods -l app=balcao-api
   ```
3. **Ler o motivo**: Evento: Failed to pull image "balcao-api:lab-2" … pull access denied / does not exist. A tag não existe em lugar nenhum.
   ```
   kubectl -n balcao describe pod -l app=balcao-api
   ```
4. **Ver qual revisão trouxe**: A última revisão diz “Balcão lab-2 (nova versão)”. A anterior, lab-1, funcionava.
   ```
   kubectl -n balcao rollout history deploy/balcao-api
   ```
5. **Voltar (mitigar)**: O undo volta para a lab-1 e apaga o pod que não conseguia nascer.
   ```
   kubectl -n balcao rollout undo deploy/balcao-api
   ```
6. **Confirmar**: Nenhum contêiner esperando imagem.
   ```
   sum(kube_pod_container_status_waiting_reason{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)
   ```
7. **Prevenir**: O pipeline só troca a imagem depois de conferir que ela existe no registro. E tag que não muda (ou o digest) evita surpresa.

**Por que aconteceu:** O deployment recebeu a imagem balcao-api:lab-2, que nunca foi construída. O pod novo não consegue nascer, e o rolling update (com maxUnavailable 0) mantém os dois pods antigos atendendo. O app segue de pé, mas a versão nova nunca chega e o deploy fica pendurado.

</details>

## O monitor do Mongo sumiu

*Nível 2 · até 15 min · áreas: Kubernetes, Alertas, Incidentes*

> Time de dados: “O painel do Mongo no Grafana parou. Ninguém lembra de ter mexido no cluster.”

**O que treina:** Ler o estado de um Deployment; Usar eventos para descobrir o que mudou; Escalar réplicas com kubectl.

<details><summary>Dicas (uma de cada vez)</summary>

1. Qual alvo do Prometheus está fora? Ele vive em qual namespace?
2. kubectl -n balcao get deploy: compare READY com o esperado.
3. kubectl -n balcao describe deploy mongo-exporter e leia os eventos.

</details>

<details><summary>Resolução</summary>

**Causa:** O deployment foi escalado para zero réplicas

1. **Ver o alvo fora**: O alvo do exportador do Mongo some do Prometheus.
   ```
   count(up == 0) or vector(0)
   ```
2. **Ler o Deployment**: kubectl mostra 0/0: não há pod nenhum, e ninguém está tentando criar.
   ```
   kubectl -n balcao get deploy mongo-exporter
   ```
3. **Descobrir o que mudou**: Os eventos mostram “Scaled down replica set … to 0”.
   ```
   kubectl -n balcao describe deploy mongo-exporter
   ```
4. **Voltar a réplica**: Escale de volta para 1. O pod sobe em segundos.
   ```
   kubectl -n balcao scale deploy/mongo-exporter --replicas=1
   ```
5. **Confirmar**: Réplicas disponíveis voltam a 1 e o alvo volta a UP.
   ```
   sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="mongo-exporter"})
   ```
6. **Prevenir**: Mudança manual no cluster some sem rastro: use GitOps (o repositório manda) e alerte em kube_deployment_spec_replicas == 0.

**Por que aconteceu:** O deployment mongo-exporter foi escalado para 0. Sem pod, não há métricas do Mongo e o alvo some. O Kubernetes não vê nada de errado: o estado atual bate com o pedido.

</details>

## Ninguém foi avisado

*Nível 2 · até 15 min · áreas: Alertas, Incidentes*

> Cliente, por e-mail: “Faz um tempo que o app dá erro. Vocês não estavam sabendo?”

**O que treina:** Separar detectar de avisar; Seguir o caminho do alerta até a pessoa; Watchdog: alerta que prova que o aviso funciona.

<details><summary>Dicas (uma de cada vez)</summary>

1. Primeiro confirme o problema: a taxa de 5xx.
2. Abra Prometheus › Alerts. A regra BalcaoErros5xx disparou?
3. Disparar não é avisar. Quem entrega o alerta para uma pessoa? Veja Status › Runtime & Build Information, campo Alertmanagers.

</details>

<details><summary>Resolução</summary>

**Causa:** O alerta disparou, mas não existe Alertmanager para entregar o aviso

1. **Confirmar o problema**: A taxa de 5xx está alta há minutos.
   ```
   100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)
   ```
2. **Ver se o alerta disparou**: BalcaoErros5xx está em firing: a detecção funcionou.
   ```
   count(ALERTS{alertname="BalcaoErros5xx",alertstate="firing"}) or vector(0)
   ```
3. **Achar onde o aviso parou**: O Prometheus não conhece nenhum Alertmanager: o alerta fica só na tela dele, ninguém recebe.
   ```
   prometheus_notifications_alertmanagers_discovered
   ```
4. **Mitigar (o cliente primeiro)**: Volte a borda para a versão anterior: os 500 param.
   ```
   kubectl -n balcao rollout undo deploy/balcao-borda
   ```
5. **Prevenir**: Ligar um Alertmanager com um canal (e-mail, Telegram) e um alerta “Watchdog” que sempre dispara: se ele parar de chegar, o caminho do aviso quebrou.

**Por que aconteceu:** A regra funcionou: o alerta foi para firing. Mas o homelab não tem Alertmanager, então o alerta fica só na tela do Prometheus. Detecção sem entrega é o mesmo que não ter alerta para quem não está olhando.

</details>

## Alguém mexeu na mão

*Nível 2 · até 15 min · áreas: Terraform, Kubernetes, Incidentes*

> Plantão: “O site do lab no Kubernetes saiu do ar. No código do Terraform ninguém mudou nada.”

**O que treina:** Entender drift: a realidade diferente do código; Usar terraform plan como detector de mudanças; Reconciliar com terraform apply.

<details><summary>Dicas (uma de cada vez)</summary>

1. O código mudou? Rode terraform plan na pasta k8s e leia o que ele quer fazer.
2. kubectl -n tf-lab get deploy tf-web: quantas réplicas estão pedidas?
3. O plan mostra replicas "0" -> "1". Quem é a fonte da verdade, o código ou o cluster?

</details>

<details><summary>Resolução</summary>

**Causa:** Alguém escalou o deployment na mão (drift)

1. **Ver o site fora**: O Prometheus deixa de ver o site na porta 30095.
   ```
   max(probe_success{job="tf-lab",alvo="kubernetes"}) or vector(0)
   ```
2. **Ler o cluster**: O deployment existe, mas com 0 réplicas pedidas. Não é falha: alguém pediu zero.
   ```
   kubectl -n tf-lab get deploy tf-web
   ```
3. **Perguntar ao Terraform**: O plan compara o código com a realidade e mostra o drift: replicas "0" -> "1", 1 to change.
   ```
   cd C:\homelab-sre\lab\terraform\k8s && terraform plan
   ```
4. **Reconciliar**: Aplique: o código é a fonte da verdade e o Terraform devolve o cluster ao declarado.
   ```
   terraform apply
   ```
5. **Confirmar**: A réplica volta e o site responde de novo.
   ```
   sum(kube_deployment_status_replicas_available{namespace="tf-lab",deployment="tf-web"}) or vector(0)
   ```
6. **Prevenir**: Mudança manual vira drift. Rode terraform plan agendado (ou no CI) e alerte quando não der “No changes”; escrita no cluster, só pelo pipeline.

**Por que aconteceu:** Alguém escalou o deployment tf-web para 0 réplicas direto no cluster, sem passar pelo Terraform. O código continua dizendo 1; a realidade diz 0. O site cai, e o state do Terraform não sabe de nada até o próximo plan.

</details>

## A API reinicia sem parar

*Nível 3 · até 20 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Plantão: “Chegou alerta de contêiner reiniciando na API. O app ainda funciona, mas o pod novo nunca fica pronto. Alguém mexeu na configuração de porta.”

**O que treina:** Ler RESTARTS e eventos de liveness; Achar no log o que o programa realmente fez; Comparar revisões para achar a mudança.

<details><summary>Dicas (uma de cada vez)</summary>

1. RESTARTS subindo quer dizer que alguém mata o contêiner. Quem? Leia os eventos do pod.
2. “Liveness probe failed … connection refused”: ninguém escuta na porta 5002. Em que porta a API subiu? Veja o log.
3. Compare a configuração: kubectl -n balcao get deploy balcao-api -o yaml (procure env).

</details>

<details><summary>Resolução</summary>

**Causa:** A variável APP_URLS tem erro de digitação na porta (50O2, com a letra O)

1. **Ver os reinícios**: O contador de reinícios da API sobe a cada minuto.
   ```
   sum(kube_pod_container_status_restarts_total{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)
   ```
2. **Olhar os pods**: Um pod com READY 0/1 e RESTARTS crescendo. Os outros dois seguem atendendo (é o rolling update protegendo o cliente).
   ```
   kubectl -n balcao get pods -l app=balcao-api
   ```
3. **Ler quem mata o contêiner**: “Liveness probe failed … connect: connection refused” e “will be restarted”. O Kubernetes bate na porta 5002, ninguém atende, e ele reinicia o contêiner.
   ```
   kubectl -n balcao describe pod -l app=balcao-api
   ```
4. **Ver em que porta a API subiu**: Busque {namespace="balcao", app="balcao-api"} |= "50O2". O log diz que o servidor sobe em http://+:50O2. Leia devagar: é a letra O, não o zero. A porta não vale e a API não escuta onde deveria.
   ```
   sum(count_over_time({namespace="balcao", app="balcao-api"} |= "50O2" [10m]))
   ```
5. **Achar a mudança**: A última revisão: “porta configurável por variável”. Foi ela que trouxe a variável APP_URLS errada.
   ```
   kubectl -n balcao rollout history deploy/balcao-api
   ```
6. **Voltar (mitigar)**: O undo devolve a configuração anterior, sem a variável. O pod quebrado sai.
   ```
   kubectl -n balcao rollout undo deploy/balcao-api
   ```
7. **Confirmar**: Zero pods não prontos e os reinícios param de subir.
   ```
   sum(kube_pod_status_ready{namespace="balcao",pod=~"balcao-api.*",condition="false"}) or vector(0)
   ```
8. **Prevenir**: Validar a configuração no pipeline (porta é número) e usar startupProbe para separar “ainda subindo” de “quebrado”.

**Por que aconteceu:** A revisão nova pôs APP_URLS=http://+:50O2 (com a letra O). A API sobe, mas não escuta na porta 5002. A sonda de vida bate na 5002, ninguém atende, e o Kubernetes reinicia o contêiner sem parar. Os pods antigos seguram o tráfego, então o cliente quase não sente, mas o deploy nunca termina.

</details>

## Lento e com erro ao mesmo tempo

*Nível 3 · até 20 min · áreas: Incidentes, Kubernetes, Métricas, Logs*

> Diretoria: “O app está lento E dando erro. Resolvam já.”

**O que treina:** Separar sintomas antes de concluir; Investigar duas causas em paralelo; Usar mitigação parcial como prova.

<details><summary>Dicas (uma de cada vez)</summary>

1. São dois sintomas. Trate como duas perguntas: por que está lento? por que dá 500?
2. O motivo dos 500 está no log da borda. O da lentidão está no caminho até o banco.
3. Conserte um e confira o outro. Sintoma que fica = causa que falta.

</details>

<details><summary>Resolução</summary>

**Causa:** Duas causas ao mesmo tempo: atraso na rede até o banco e a versão 1.5.0 da borda

1. **Separar os sintomas**: Tem 500 (erro) e p95 alto (lentidão). Podem ter causas diferentes: não conclua antes de olhar cada um.
   ```
   sum(rate(balcao_http_requests_total{status="500"}[2m])) or vector(0)
   ```
2. **Motivo dos 500**: Em {namespace="balcao", app="balcao-borda"} |= "status=500" o motivo é “cache v2” na versão 1.5.0. Não tem nada a ver com o banco.
   ```
   sum(count_over_time({namespace="balcao", app="balcao-borda"} |= "cache v2" [5m]))
   ```
3. **Motivo da lentidão**: O proxy do banco tem o toxic “latencia” (700 ms). Isso explica a lentidão, não os 500.
   ```
   kubectl get --raw /api/v1/namespaces/balcao/services/mongo-proxy:api/proxy/proxies/mongo/toxics
   ```
4. **Mitigar os 500**: Volte a borda. Os 500 somem, mas o app continua lento: prova de que eram duas causas.
   ```
   kubectl -n balcao rollout undo deploy/balcao-borda
   ```
5. **Mitigar a lentidão**: Reinicie o proxy para tirar o atraso. Só agora as duas causas saíram.
   ```
   kubectl -n balcao rollout restart deploy/mongo-proxy
   ```
6. **Confirmar**: p95 de volta para baixo de 200 ms e nenhum 500.
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
7. **Prevenir**: No pós-mortem, registre as duas causas separadas. Juntar tudo numa explicação só esconde a segunda até ela voltar.

**Por que aconteceu:** Duas falhas ao mesmo tempo: a borda 1.5.0 devolve 500 numa parte dos pedidos, e o proxy do banco atrasa cada resposta em 700 ms. Quem procura uma causa só acha uma, conserta, e o app continua ruim.

</details>

