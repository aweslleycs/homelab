# Curso 6: Logs com Loki

LogQL, Alloy e investigação pelo log: o porquê que a métrica não conta.

**Meta:** Achar a linha certa em segundos, transformar log em número e cortar o ruído na coleta.

[← todos os cursos](README.md) · 8 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Primeira busca de log](#1-primeira-busca-de-log)
2. [Filtrar como um grep](#2-filtrar-como-um-grep)
#### Nível 2 · Operação

3. [Logfmt da borda: o motivo de cada erro](#3-logfmt-da-borda-o-motivo-de-cada-erro)
#### Nível 3 · Diagnóstico

4. [Do texto ao número: o parser pattern](#4-do-texto-ao-número-o-parser-pattern)
5. [Log de pod que já morreu](#5-log-de-pod-que-já-morreu)
#### Nível 4 · Avançado

6. [Log vira alerta](#6-log-vira-alerta)
7. [Cortar ruído no Alloy](#7-cortar-ruído-no-alloy)
#### Nível 5 · Especialista

8. [Métrica e log no mesmo painel](#8-métrica-e-log-no-mesmo-painel)

---

### 1. Primeira busca de log

*Fundamentos · 10 min · grafana*

**Objetivo:** Achar o log de um pod sem kubectl logs: escolher o fluxo pelo rótulo e ler a linha.

**Explicação**

O Loki indexa só os rótulos (job, namespace, app, pod…), não o texto. Toda consulta começa escolhendo fluxos pelo rótulo entre chaves {…}; depois você filtra o texto. Por isso o Loki é barato: ele não guarda um índice gigante de palavras.

**Faça como eu fiz**

1. Grafana → Explore → fonte Loki, editor em Code.
2. Escolha o fluxo da API do Balcão:
   ```
   {namespace="balcao", app="balcao-api"}
   ```
   <br>*Por quê:* Entre chaves vai sempre rótulo. Aqui, todas as linhas que os pods da API escreveram (são 2 réplicas, então 2 fluxos).
3. Abra uma linha que tenha "Audit" e leia: usuário, método, caminho, status e duração.
   <br>*Por quê:* A API escreve uma linha de auditoria por requisição. Duration é o tempo que a API levou, em milissegundos.
4. Veja os outros rótulos em Label browser: job, namespace, app, pod, container.
   <br>*Por quê:* Rótulo bom tem poucos valores e descreve a origem. Conteúdo da linha nunca vira rótulo no índice.
5. Transforme em número:
   ```
   sum(count_over_time({namespace="balcao", app="balcao-api"}[5m]))
   ```
   <br>*Por quê:* count_over_time conta as linhas numa janela. Com sum, vira um total só.

**O que você deve ver:** Linhas de auditoria chegando a cada segundo, vindas de 2 pods.

**Travei aqui (erros comuns)**

- Tentar buscar só por texto, sem chaves: o LogQL exige um seletor de rótulo.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantas linhas o banco (container mongodb do namespace balcao) escreveu nos últimos 10 minutos?

<details><summary>Solução</summary>

`sum(count_over_time({namespace="balcao", container="mongodb"}[10m]))`

Troca o seletor (outro container) e a janela; count_over_time conta as linhas.

</details>

**Exercício**

Por que toda consulta no Loki começa com um seletor entre chaves, como {namespace="balcao"}?

- Porque o Loki indexa só os rótulos; primeiro você escolhe os fluxos, depois filtra o texto.
- Porque é obrigatório informar o namespace do Kubernetes.
- Porque sem chaves a busca vira PromQL.

<details><summary>Resposta comentada</summary>

- ✅ **Porque o Loki indexa só os rótulos; primeiro você escolhe os fluxos, depois filtra o texto.** Isso. É o que deixa o Loki barato: ele não indexa cada palavra.
- ❌ **Porque é obrigatório informar o namespace do Kubernetes.** Qualquer rótulo serve (job, container, app...). Não precisa ser namespace.
- ❌ **Porque sem chaves a busca vira PromQL.** LogQL e PromQL se parecem, mas o motivo das chaves é o índice por rótulo.

</details>

<details><summary>Resposta da prática</summary>

sum(count_over_time({namespace="balcao", app="balcao-api"}[5m]))

</details>

**O que aprendemos**

- O Loki indexa rótulos (job, namespace, app, pod), não o texto.
- O seletor {…} escolhe os fluxos; o resto da consulta filtra.
- count_over_time transforma linhas em número.

**Para ir além:** Ajuda: C:\homelab-sre\lab\loki\LEIA-ME.md

---

### 2. Filtrar como um grep

*Fundamentos · 15 min · grafana*

**Objetivo:** Usar os filtros de linha do LogQL para achar só o que interessa.

**Explicação**

Depois do seletor vêm os filtros de linha: |= contém, != não contém, |~ casa com regex, !~ não casa. Eles rodam em sequência, então ponha primeiro o que corta mais. É o jeito mais barato de buscar no Loki.

**Faça como eu fiz**

1. Só os POST:
   ```
   {namespace="balcao", app="balcao-api"} |= "Method: POST"
   ```
   <br>*Por quê:* |= é busca de texto simples, sensível a maiúsculas. No Balcão, POST é login e mensagem de chat.
2. Tirando o barulho:
   ```
   {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" != "Path: / |"
   ```
   <br>*Por quê:* O Kubernetes visita /health (readiness) e / (liveness) a cada poucos segundos para saber se o pod está bem. Essas linhas não são de cliente: tire-as.
3. Só respostas 4xx e 5xx, com regex:
   ```
   {namespace="balcao", app="balcao-api"} |~ "Status: (4|5)[0-9][0-9]"
   ```
   <br>*Por quê:* |~ usa regex RE2. O padrão casa com "Status: " seguido de 4 ou 5 e mais dois dígitos.
4. Conte os POST dos últimos 15 minutos:
   ```
   sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: POST" [15m]))
   ```
   <br>*Por quê:* Filtro de linha também funciona dentro do count_over_time.

**O que você deve ver:** Só as linhas que passam nos filtros; a contagem bate com o tráfego de escrita (logins e mensagens).

**Travei aqui (erros comuns)**

- Esquecer de escapar as aspas dentro da string.
- Regex pesada (.*algo.*) no lugar de |= simples.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantas linhas de auditoria com método GET a API escreveu nos últimos 10 minutos?

<details><summary>Solução</summary>

`sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: GET" [10m]))`

Mesmo filtro de linha da aula, outro método e outra janela.

</details>

**Exercício**

Qual filtro mostra só as linhas com status 4xx ou 5xx?

- |~ "Status: (4|5)[0-9][0-9]"
- |= "Status: 4|5"
- != "Status: 200"

<details><summary>Resposta comentada</summary>

- ✅ **|~ "Status: (4|5)[0-9][0-9]"** Certo: |~ usa expressão regular, e (4|5) pega os dois casos.
- ❌ **|= "Status: 4|5"** |= procura o texto literal, com a barra e tudo. Não interpreta "ou".
- ❌ **!= "Status: 200"** Tira só o 200: sobram 201, 204, 302... não só erros.

</details>

<details><summary>Resposta da prática</summary>

sum(count_over_time({namespace="balcao", app="balcao-api"} |= "Method: POST" [15m]))

</details>

**O que aprendemos**

- |= contém, != não contém, |~ casa regex, !~ não casa.
- Os filtros rodam em sequência: ponha primeiro o que corta mais.
- Filtro de linha é o jeito mais barato de buscar no Loki.

---

### 3. Logfmt da borda: o motivo de cada erro

*Operação · 15 min · grafana*

**Objetivo:** Ler log estruturado: transformar chave=valor em campos e filtrar por eles.

**Explicação**

Log estruturado (logfmt ou JSON) já vem com campos. O parser | logfmt transforma cada chave=valor em rótulo temporário, e aí você filtra por número (status >= 500) em vez de procurar texto. A borda do Balcão (o proxy na frente da API) escreve uma linha por 5xx e por requisição acima de 1 s, com rota, metodo, status, ms, versao e motivo.

**Faça como eu fiz**

1. As linhas da borda, já quebradas em campos:
   ```
   {namespace="balcao", app="balcao-borda"} | logfmt
   ```
   <br>*Por quê:* Abra uma linha: cada chave virou um campo clicável.
2. Só erros de servidor:
   ```
   {namespace="balcao", app="balcao-borda"} | logfmt | status >= 500
   ```
   <br>*Por quê:* Depois do parser, dá para comparar número. status >= 500 é mais seguro que procurar "500" no texto.
3. Contagem por motivo na última hora:
   ```
   sum by (motivo) (count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | motivo != "" [1h]))
   ```
   <br>*Por quê:* O motivo diz o porquê. A métrica conta quantos; o log conta por quê.
4. As lentas, por rota:
   ```
   sum by (rota) (count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | ms > 1000 [15m]))
   ```
   <br>*Por quê:* Se todas as rotas ficaram lentas juntas, o gargalo é comum a todas (o banco, por exemplo). Se é uma rota só, o problema é dela.

**O que você deve ver:** Em dia calmo, poucas ou nenhuma linha. Rode de novo durante um incidente e compare.

**Travei aqui (erros comuns)**

- Filtrar status > "500" com aspas: vira comparação de texto.

**Desafio** (desafio)

Pela borda: qual rota teve mais linhas de log (erro ou lentidão) na última hora?

<details><summary>Solução</summary>

```
topk(1, sum by (rota)(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt [1h])))
```

logfmt dá o campo rota; sum by (rota) conta por rota. Vazio = a borda não escreveu nada (dia calmo).

</details>

**Exercício**

O que o | logfmt faz numa linha como "rota=/api/x status=500 ms=812"?

- Transforma cada chave=valor em campo, e aí dá para filtrar por número: | status >= 500.
- Formata a linha com cores para ler melhor.
- Converte a linha em métrica do Prometheus.

<details><summary>Resposta comentada</summary>

- ✅ **Transforma cada chave=valor em campo, e aí dá para filtrar por número: | status >= 500.** Isso. Com campos, você compara valores em vez de procurar texto.
- ❌ **Formata a linha com cores para ler melhor.** Não muda a aparência: cria campos para filtrar e agrupar.
- ❌ **Converte a linha em métrica do Prometheus.** Continua sendo log no Loki; os campos são temporários, só na consulta.

</details>

<details><summary>Resposta da prática</summary>

sum(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt [15m]))

</details>

**O que aprendemos**

- Log estruturado (logfmt, JSON) já vem com campos.
- | logfmt cria os campos; | status >= 500 filtra por valor.
- sum by (motivo)(count_over_time(...)) conta erros por motivo.

**Para ir além:** Ligue o incidente "Erro 500" e conte as linhas por motivo e por versao enquanto ele está ativo.

---

### 4. Do texto ao número: o parser pattern

*Diagnóstico · 20 min · grafana*

**Objetivo:** Quebrar uma linha sem estrutura em campos e calcular latência a partir do log.

**Explicação**

Quando o log não é logfmt nem JSON, o | pattern descreve o formato da linha: <nome> captura um campo, <_> ignora. Com o campo extraído, | unwrap transforma texto em número, e as funções _over_time calculam percentis, médias e máximos. É como ter métrica onde não tem.

**Faça como eu fiz**

1. Descreva a linha de auditoria da API:
   ```
   {namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>`
   ```
   <br>*Por quê:* Cada <nome> vira um campo. O texto fixo (" | Status: ", "ms") precisa bater exatamente com a linha.
2. Filtre por campo:
   ```
   {namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> Audit | CorrelationId: <_> | UserId: <usuario> | Method: <metodo> | Path: <caminho> | Status: <status> | Duration: <dur>ms <_>` | status != "200"
   ```
   <br>*Por quê:* Agora status é um campo; dá para comparar sem regex.
3. Contagem por status:
   ```
   sum by (status) (count_over_time({namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> | Status: <status> | <_>` [5m]))
   ```
   <br>*Por quê:* Capture só o que vai usar: menos campos, consulta mais leve.
4. p95 do tempo de resposta pelo log, sem as sondas:
   ```
   max(quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>` | unwrap dur [5m]))
   ```
   <br>*Por quê:* unwrap dur usa o valor do campo como número (aqui já em ms). quantile_over_time calcula o percentil na janela; max junta os 2 pods.
5. Compare com o p95 da métrica no console.
   <br>*Por quê:* Log e métrica contam a mesma história por caminhos diferentes. A métrica é barata e precisa; o log serve quando não há métrica.

**O que você deve ver:** Um p95 em ms um pouco menor que o da métrica: a borda mede também o caminho até a API.

**Travei aqui (erros comuns)**

- Um espaço a mais ou a menos no pattern e nada casa.
- Deixar as sondas /health no cálculo: elas não são de cliente e puxam o percentil.

**Desafio** (desafio)

Usando o pattern, calcule o p95 da duração só da rota /api/customers nos últimos 15 minutos.

<details><summary>Solução</summary>

```
quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" | pattern `<_> Path: <caminho> | Status: <_> | Duration: <dur>ms <_>` | caminho = "/api/customers" | unwrap dur [15m])
```

Filtra o campo caminho depois do pattern e transforma dur em número com unwrap.

</details>

**Exercício**

A linha de auditoria não é logfmt nem JSON. Como extrair a duração dela?

- Com | pattern, descrevendo o formato da linha e capturando <dur>; depois | unwrap dur para virar número.
- Com | logfmt, que entende qualquer formato.
- Não dá: só métrica tem duração.

<details><summary>Resposta comentada</summary>

- ✅ **Com | pattern, descrevendo o formato da linha e capturando <dur>; depois | unwrap dur para virar número.** Isso. pattern dá nome às partes; unwrap transforma texto em número.
- ❌ **Com | logfmt, que entende qualquer formato.** logfmt só entende chave=valor. Essa linha usa "Chave: valor | ...".
- ❌ **Não dá: só métrica tem duração.** Dá sim: com pattern e unwrap você calcula percentis direto do log.

</details>

<details><summary>Resposta da prática</summary>

max(quantile_over_time(0.95, {namespace="balcao", app="balcao-api"} |= "Audit" != "Path: /health" | pattern `<_> | Duration: <dur>ms <_>` | unwrap dur [5m]))

</details>

**O que aprendemos**

- | pattern descreve a linha: <nome> captura, <_> ignora.
- | unwrap campo transforma texto em número para as funções _over_time.
- Com isso dá para ter "métrica" onde o app não exporta nenhuma.

---

### 5. Log de pod que já morreu

*Diagnóstico · 15 min · kubernetes*

**Objetivo:** Ler log de pods pelo Loki, que guarda o que o kubectl logs perde quando o pod é recriado.

**Explicação**

O kubectl logs lê do nó, e só da vida atual do container (mais a anterior com --previous). Pod apagado ou recriado leva o log junto. O Alloy lê os pods pela API e manda para o Loki, que guarda 7 dias. É assim que se investiga o que aconteceu às 3 da manhã.

**Faça como eu fiz**

1. Todos os pods do namespace balcao:
   ```
   {namespace="balcao"}
   ```
   <br>*Por quê:* No Kubernetes os rótulos mudam: namespace, pod, container, app.
2. Só avisos do Mongo:
   ```
   {namespace="balcao", container="mongodb"} |= "\"s\":\"W\""
   ```
   <br>*Por quê:* O Mongo escreve JSON; "s":"W" é a severidade Warning.
3. Compare no terminal:
   ```
   kubectl -n balcao logs deploy/mongo-exporter --previous
   ```
   <br>*Por quê:* Depois de um restart o kubectl só tem a vida anterior. O Loki tem todas.
4. Quantos pods diferentes escreveram na última hora:
   ```
   count(sum by (pod) (count_over_time({namespace="balcao"}[1h])))
   ```
   <br>*Por quê:* O sum by (pod) cria uma série por pod; o count conta as séries.

**O que você deve ver:** Os pods do balcao (mongo, minio, exporter) com log; o --previous pode dar erro se o pod nunca reiniciou.

**Travei aqui (erros comuns)**

- Procurar o pod pelo nome antigo: depois de recriado, o nome muda. Filtre por app ou container.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantos containers diferentes escreveram log no namespace balcao na última hora?

<details><summary>Solução</summary>

`count(sum by (container)(count_over_time({namespace="balcao"}[1h])))`

Igual à aula, agrupando por container em vez de pod.

</details>

**Exercício**

O pod foi recriado e o kubectl logs não mostra o erro de ontem à noite. Onde achar?

- No Loki, que recebeu os logs do pod antigo e guarda 7 dias.
- Com kubectl logs --since=24h.
- No describe do pod novo.

<details><summary>Resposta comentada</summary>

- ✅ **No Loki, que recebeu os logs do pod antigo e guarda 7 dias.** Isso. O kubectl logs lê só a vida atual (e a anterior com --previous); o Loki guarda o histórico.
- ❌ **Com kubectl logs --since=24h.** --since só filtra o que ainda existe no nó. O pod antigo levou o log junto.
- ❌ **No describe do pod novo.** O describe mostra eventos e estado, não o log da aplicação.

</details>

<details><summary>Resposta da prática</summary>

count(sum by (pod) (count_over_time({namespace="balcao"}[1h])))

</details>

**O que aprendemos**

- kubectl logs lê do nó e só da vida atual do container.
- O Alloy manda os logs para o Loki, que guarda 7 dias.
- É assim que se investiga o que aconteceu de madrugada.

---

### 6. Log vira alerta

*Avançado · 20 min · grafana*

**Objetivo:** Criar uma regra de alerta no Grafana a partir de uma consulta LogQL.

**Explicação**

Às vezes o sinal só existe no log (uma mensagem de erro específica, um "timeout" de terceiro). O Grafana avalia uma consulta LogQL métrica (count_over_time, rate) como avalia uma do Prometheus e dispara quando passa do limiar.

**Faça como eu fiz**

1. Grafana → Alerting → Alert rules → New alert rule. Fonte: Loki.
2. Consulta (modo Code):
   ```
   sum(count_over_time({namespace="balcao", app="balcao-borda"} | logfmt | status >= 500 [1m]))
   ```
   <br>*Por quê:* Uma métrica a partir do log: erros de servidor por minuto na API do Balcão.
3. Expressions: Reduce (Last) e Threshold acima de 5.
   <br>*Por quê:* O Grafana reduz a série a um número e compara com o limiar.
4. Pending period: 2m. Pasta "Treino", grupo "logs", avaliação a cada 1m.
   <br>*Por quê:* Pending = quanto tempo a condição precisa durar antes de disparar. Evita alarme por um pico de 10 s.
5. Salve e ligue o incidente "Erro 500" para ver a regra ir para Pending e Firing.
   <br>*Por quê:* Se não houver contact point configurado, o alerta dispara mas não avisa ninguém: o mesmo problema do Prometheus sem Alertmanager.

**O que você deve ver:** A regra Normal em dia calmo e Firing durante o incidente.

**Travei aqui (erros comuns)**

- Usar consulta de log (sem count_over_time) numa regra: alerta precisa de número.

**Desafio** (desafio)

Crie uma regra no Grafana que avisa quando a API escreve mais de 3 linhas com “timeout” em 5 minutos.

<details><summary>Solução</summary>

```
sum(count_over_time({namespace="balcao", app="balcao-api"} |~ "(?i)timeout" [5m])) com Threshold acima de 3 e pending 2m.
```

(?i) ignora maiúsculas; ligue o incidente “Tudo trava” para ver a regra disparar.

</details>

**Exercício**

Quando faz sentido um alerta a partir de log em vez de métrica?

- Quando o sinal só existe no log, como uma mensagem de erro específica.
- Sempre: alerta de log é mais rápido.
- Nunca: o Grafana não alerta com Loki.

<details><summary>Resposta comentada</summary>

- ✅ **Quando o sinal só existe no log, como uma mensagem de erro específica.** Isso. Se já existe métrica, ela é mais barata e estável; log entra quando não há outra fonte.
- ❌ **Sempre: alerta de log é mais rápido.** Não é: consultar log custa mais que ler uma série pronta.
- ❌ **Nunca: o Grafana não alerta com Loki.** Alerta, sim: avalia consultas LogQL de métrica (count_over_time, rate).

</details>

**O que aprendemos**

- O Grafana avalia uma consulta LogQL de métrica como avalia uma PromQL.
- Reduce (Last) + Threshold + Pending period formam a regra.
- Teste a regra com um incidente: Normal → Pending → Firing.

---

### 7. Cortar ruído no Alloy

*Avançado · 25 min · grafana*

**Objetivo:** Achar quem mais escreve à toa e descartar o ruído na coleta, antes de chegar ao Loki.

**Explicação**

Log também custa: disco, memória e tempo de busca. O lugar mais barato de cortar ruído é na coleta. No Alloy, um stage.match com action "drop" descarta as linhas que casam com um seletor LogQL antes de enviar.

**Faça como eu fiz**

1. Quem mais escreve:
   ```
   topk(5, sum by (container) (count_over_time({job=~".+"}[5m])))
   ```
   <br>*Por quê:* topk em cima das contagens por contêiner.
2. Veja o campeão de ruído:
   ```
   {container="ruido-mongodb"} |~ "Connection (accepted|ended)"
   ```
   <br>*Por quê:* É um healthcheck de MongoDB abrindo e fechando conexão a cada 5 s (o contêiner ruido-mongodb imita um). Útil para ninguém.
3. No servidor: notepad C:\homelab-sre\alloy\config.alloy
   <br>*Por quê:* A pasta do Alloy é montada inteira no contêiner: editou, recarrega.
4. Dentro de loki.process "limpa", crie um stage.match com o seletor acima (aspas escapadas com \") e action = "drop".
   <br>*Por quê:* stage.match aplica os estágios de dentro só nas linhas que casam. Com action "drop", a linha some ali.
5. Recarregue (tem que responder "config reloaded"):
   ```
   curl.exe -X POST http://localhost:12345/-/reload
   ```
   <br>*Por quê:* Erro de sintaxe aparece na resposta e o Alloy mantém a config antiga.
6. Abra http://localhost:12345, componente loki.process.limpa, e espere 2 minutos.

**O que você deve ver:** Zero linhas "Connection ended" do ruido-mongodb nos últimos 2 minutos.

**Travei aqui (erros comuns)**

- Cortar com regex larga demais e perder log útil do Mongo.
- Editar o arquivo e esquecer o reload.

**Desafio** (desafio)

Ache o segundo container que mais escreve e diga se o que ele escreve é ruído (com um exemplo de linha).

<details><summary>Solução</summary>

```
topk(5, sum by (container)(count_over_time({job=~".+"}[5m]))) e depois {container="<o segundo>"} para ler as linhas.
```

Ruído é o que se repete sem ajudar a investigar (conexão aberta/fechada, health check).

</details>

**Exercício**

Onde é mais barato cortar log que não serve para nada?

- Na coleta (no Alloy), antes de enviar ao Loki.
- No Grafana, escondendo na consulta.
- Apagando o Loki toda semana.

<details><summary>Resposta comentada</summary>

- ✅ **Na coleta (no Alloy), antes de enviar ao Loki.** Isso. Linha descartada na coleta não ocupa disco, memória nem tempo de busca.
- ❌ **No Grafana, escondendo na consulta.** Esconder na consulta não economiza nada: a linha já foi guardada.
- ❌ **Apagando o Loki toda semana.** Perde-se o que importa junto com o ruído.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\loki\gabarito\l5-trecho.alloy

</details>

**O que aprendemos**

- Log também custa: disco, memória e tempo de busca.
- topk(5, sum by (container)(count_over_time(...))) acha quem mais escreve.
- stage.match com action "drop" no Alloy descarta na origem.

---

### 8. Métrica e log no mesmo painel

*Especialista · 25 min · grafana*

**Objetivo:** Montar o painel de investigação: o gráfico mostra quando, o log mostra por quê, no mesmo período.

**Explicação**

Na investigação você vai e volta entre "quando piorou" (métrica) e "o que estava acontecendo" (log). Num dashboard com os dois, mudar o período muda os dois juntos. Data links levam do ponto do gráfico para o Explore já filtrado.

**Faça como eu fiz**

1. Dashboard novo. Painel 1 (Prometheus): p95 do Balcão por rota.
   <br>*Por quê:* Se fez o o11, use balcao:p95_ms:2m.
2. Painel 2 (Loki), visualização Logs:
   ```
   {namespace="balcao", app="balcao-borda"} | logfmt | status >= 500 or ms > 1000
   ```
   <br>*Por quê:* O painel de logs respeita o período do dashboard.
3. Se a linha acima der erro, use dois filtros separados.
   <br>*Por quê:* No LogQL, "or" só funciona entre comparações de campo depois do parser, não entre seletores inteiros.
4. No painel 1: Data links → link para o Explore do Loki com ${__from} e ${__to}.
   <br>*Por quê:* Clicar num pico abre os logs daquele intervalo exato.
5. Ligue o incidente "Checkout lento" e investigue só pelo painel.
   <br>*Por quê:* Se você achou a consulta lenta sem abrir outra tela, o painel está bom.

**O que você deve ver:** Os picos do gráfico coincidindo com as linhas de erro e de lentidão no painel de logs.

**Travei aqui (erros comuns)**

- Painéis com períodos diferentes (time shift): a correlação some.

**Desafio** (desafio)

No painel de investigação, acrescente um terceiro painel com os 500 da API (não da borda), no mesmo período.

<details><summary>Solução</summary>

`{namespace="balcao", app="balcao-api"} |= "Status: 500"`

O período do dashboard vale para todos os painéis: os picos se alinham sozinhos.

</details>

**Exercício**

Por que juntar métrica e log no mesmo dashboard?

- O gráfico mostra quando piorou e o log mostra por quê, no mesmo período.
- Porque o Loki só funciona dentro de dashboards.
- Para economizar consultas ao Prometheus.

<details><summary>Resposta comentada</summary>

- ✅ **O gráfico mostra quando piorou e o log mostra por quê, no mesmo período.** Isso. Mudar o período muda os dois juntos e a investigação fica num lugar só.
- ❌ **Porque o Loki só funciona dentro de dashboards.** O Loki funciona no Explore também. O ganho é ver os dois lado a lado.
- ❌ **Para economizar consultas ao Prometheus.** Não economiza: são duas fontes consultadas. O ganho é de leitura.

</details>

**O que aprendemos**

- Métrica diz quando; log diz por quê.
- Um painel de Logs com filtro de 5xx e lentidão acompanha o gráfico.
- Data links levam do ponto do gráfico ao Explore já filtrado.

---

## Projeto final: incidentes desta área

Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.

- **Clientes vendo “Erro interno”** (nível 1, até 12 min) · [ver em incidentes.md](incidentes.md#clientes-vendo-erro-interno)
- **O app saiu do ar** (nível 1, até 10 min) · [ver em incidentes.md](incidentes.md#o-app-saiu-do-ar)
- **O app ficou lento** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-app-ficou-lento)
- **Tudo trava e depois dá erro** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#tudo-trava-e-depois-dá-erro)
- **A versão nova não chega** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#a-versão-nova-não-chega)
- **A API reinicia sem parar** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#a-api-reinicia-sem-parar)
- **Lento e com erro ao mesmo tempo** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#lento-e-com-erro-ao-mesmo-tempo)
