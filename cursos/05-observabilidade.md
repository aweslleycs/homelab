# Curso 5: Métricas com Prometheus e Grafana

PromQL, painéis, histogramas, SLO.

**Meta:** Ler qualquer métrica, montar painéis que respondem perguntas e definir SLOs com error budget.

[← todos os cursos](README.md) · 14 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Quantos alvos o Prometheus coleta?](#1-quantos-alvos-o-prometheus-coleta)
2. [Memória dos pods da API do Balcão](#2-memória-dos-pods-da-api-do-balcão)
3. [Quanto de disco sobra no C:](#3-quanto-de-disco-sobra-no-c)
4. [CPU por núcleo em PromQL](#4-cpu-por-núcleo-em-promql)
#### Nível 2 · Operação

5. [Requisições por segundo: rate x increase](#5-requisições-por-segundo-rate-x-increase)
6. [Agregar com by e without](#6-agregar-com-by-e-without)
7. [Painel novo: taxa de erros do Balcão](#7-painel-novo-taxa-de-erros-do-balcão)
#### Nível 3 · Diagnóstico

8. [Latência p95 do Balcão na mão](#8-latência-p95-do-balcão-na-mão)
9. [Explore: a rota mais lenta do Balcão](#9-explore-a-rota-mais-lenta-do-balcão)
10. [Saturação: memória perto do limite e o tempo](#10-saturação-memória-perto-do-limite-e-o-tempo)
#### Nível 4 · Avançado

11. [Recording rule: o p95 pré-calculado](#11-recording-rule-o-p95-pré-calculado)
12. [Cardinalidade: o que pesa no Prometheus](#12-cardinalidade-o-que-pesa-no-prometheus)
#### Nível 5 · Especialista

13. [SLO: disponibilidade e error budget](#13-slo-disponibilidade-e-error-budget)
14. [Painel como código, com variáveis](#14-painel-como-código-com-variáveis)

---

### 1. Quantos alvos o Prometheus coleta?

*Fundamentos · 10 min · prometheus*

**Objetivo:** Entender de onde vêm as métricas: cada alvo é um endereço que o Prometheus visita a cada intervalo.

**Explicação**

O Prometheus não recebe métricas: ele vai buscar (scrape). Cada endereço que ele visita é um alvo (target), e cada visita gera a métrica up: 1 se respondeu, 0 se não. Se up é 0, todos os gráficos daquele alvo ficam vazios.

**Faça como eu fiz**

1. Abra o Prometheus em Status → Targets.
   <br>*Por quê:* É a lista de tudo que o Prometheus tenta coletar, agrupada por job (o nome que demos ao grupo no prometheus.yml).
2. Conte os alvos com estado UP e leia a coluna Last Scrape.
   <br>*Por quê:* Last Scrape mostra há quanto tempo foi a última visita. Se passa muito do intervalo, o alvo está lento ou travando.
3. Confirme com PromQL na aba Query:
   ```
   count(up == 1)
   ```
   <br>*Por quê:* up existe para todo alvo. Filtrar == 1 deixa só os que responderam, e count conta quantas séries sobraram.
4. Agora veja quem está fora:
   ```
   up == 0
   ```
   <br>*Por quê:* Se der "Empty query result", ninguém está fora. Ótimo.

**O que você deve ver:** Um número inteiro igual ao total de alvos verdes na tela Targets.

**Travei aqui (erros comuns)**

- Usar sum(up) e contar errado quando algum alvo some de vez (sem série, não entra na soma).
- Confundir job (grupo) com instance (endereço de um alvo).

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantos alvos têm o nome do job começando com k8s? Escreva a consulta com um filtro de regex no rótulo job.

<details><summary>Solução</summary>

`count(up{job=~"k8s.*"})`

=~ casa uma expressão regular no rótulo; .* é “qualquer coisa depois”.

</details>

**Exercício**

O Prometheus mostra up = 0 para um alvo. O que isso quer dizer?

- A última visita do Prometheus àquele endereço falhou, então os dados dele param de chegar.
- O serviço mandou 0 métricas para o Prometheus.
- O alvo está no ar, mas sem tráfego de clientes.

<details><summary>Resposta comentada</summary>

- ✅ **A última visita do Prometheus àquele endereço falhou, então os dados dele param de chegar.** Isso. O Prometheus vai buscar as métricas (scrape); up = 0 é a visita que não deu certo.
- ❌ **O serviço mandou 0 métricas para o Prometheus.** O Prometheus não recebe métricas enviadas: é ele que vai buscar em cada alvo.
- ❌ **O alvo está no ar, mas sem tráfego de clientes.** Tráfego zero não mexe no up. Um serviço parado de clientes ainda responde à coleta com up = 1.

</details>

<details><summary>Resposta da prática</summary>

count(up == 1) conta os alvos que responderam na última visita.

</details>

**O que aprendemos**

- O Prometheus busca as métricas em cada alvo (scrape), em intervalos fixos.
- Cada visita gera a métrica up: 1 respondeu, 0 falhou.
- count(up == 1) conta os alvos no ar e up == 0 mostra quem caiu.

**Para ir além:** Rode count by (job)(up == 1) e diga qual job tem mais alvos.

---

### 2. Memória dos pods da API do Balcão

*Fundamentos · 5 min · prometheus*

**Objetivo:** Ler uma métrica simples (gauge), filtrar pelos rótulos certos e converter a unidade.

**Explicação**

Um gauge é um valor que sobe e desce, como um termômetro: memória, conexões abertas, temperatura. Você lê direto, sem conta. O Prometheus guarda tudo em unidades base (bytes, segundos), então quase sempre você divide para ler. No Kubernetes, quem mede a memória de cada contêiner é o cAdvisor, que roda dentro do próprio nó.

**Faça como eu fiz**

1. Na aba Query, consulte:
   ```
   container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"}
   ```
   <br>*Por quê:* container_memory_working_set_bytes é a memória que o contêiner usa de verdade, e é ela que conta para o limite. namespace="balcao" escolhe o laboratório do Balcão; pod=~"balcao-api.*" escolhe só os pods da API (o ~ liga a regex, e .* quer dizer "qualquer coisa depois").
2. Converta para MB:
   ```
   container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"} / 1e6
   ```
   <br>*Por quê:* Dividir por 1e6 transforma bytes em megabytes (1e6 = 1.000.000). Aparece uma linha por pod: a API roda em 2 réplicas.
3. Some as réplicas:
   ```
   sum(container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"}) / 1e6
   ```
   <br>*Por quê:* sum junta os pods num número só: quanto a API inteira ocupa.
4. Troque para a aba Graph e olhe a última hora.
   <br>*Por quê:* Um valor parado num patamar é normal. Uma rampa que só sobe é cara de vazamento de memória. Se passar do limite (400 MiB no manifesto), o Kubernetes mata o contêiner: OOMKilled.

**O que você deve ver:** Duas linhas, uma por pod, cada uma com algo entre 80 e 250 MB, estáveis.

**Travei aqui (erros comuns)**

- Esquecer o filtro de pod e somar o namespace inteiro (Mongo, MinIO, borda…).
- Confundir MB (1e6) com MiB (1024²): o limite do Kubernetes é em MiB.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quanto de memória, em MB, o pod do banco (mongodb-0) usa agora?

<details><summary>Solução</summary>

```
sum(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod="mongodb-0"}) / 1e6
```

Mesma métrica da aula, filtrando outro pod; dividir por 1e6 dá MB.

</details>

**Exercício**

Você consultou container_memory_working_set_bytes e apareceu 152000000. Como ler isso?

- São bytes: dividindo por 1e6 dá cerca de 152 MB.
- São 152 milhões de requisições atendidas pelo pod.
- É um counter: precisa de rate() antes de ler.

<details><summary>Resposta comentada</summary>

- ✅ **São bytes: dividindo por 1e6 dá cerca de 152 MB.** Certo. O Prometheus guarda tudo em unidade base (bytes, segundos); você converte na leitura.
- ❌ **São 152 milhões de requisições atendidas pelo pod.** O nome da métrica diz o que ela mede: memory ... bytes. Requisição seria um counter de requests.
- ❌ **É um counter: precisa de rate() antes de ler.** Memória é gauge (sobe e desce). Lê-se direto; rate() é para counter, que só sobe.

</details>

<details><summary>Resposta da prática</summary>

container_memory_working_set_bytes{job="k8s-cadvisor", namespace="balcao", pod=~"balcao-api.*"} / 1e6

</details>

**O que aprendemos**

- Gauge é um valor que sobe e desce e se lê direto, como um termômetro.
- O Prometheus guarda em bytes e segundos; dividir por 1e6 dá MB.
- Filtrar pelos rótulos certos (namespace, pod) separa a API do resto do cluster.

---

### 3. Quanto de disco sobra no C:

*Fundamentos · 10 min · prometheus*

**Objetivo:** Achar uma métrica sem saber o nome exato e fazer conta entre duas métricas.

**Explicação**

Métricas do Windows vêm do windows_exporter e começam com windows_. Quando você não sabe o nome, digite o começo na aba Query: o autocompletar mostra as opções. Duas métricas com os mesmos rótulos podem ser divididas uma pela outra.

**Faça como eu fiz**

1. Comece a digitar windows_logical_disk e veja as opções.
   <br>*Por quê:* free_bytes é o espaço livre; size_bytes é o tamanho total do volume.
2. Filtre o disco C: e converta para GB:
   ```
   windows_logical_disk_free_bytes{volume="C:"} / 1e9
   ```
   <br>*Por quê:* O rótulo volume separa cada disco. 1e9 transforma bytes em gigabytes.
3. Agora calcule a porcentagem usada:
   ```
   100 * (1 - windows_logical_disk_free_bytes{volume="C:"} / windows_logical_disk_size_bytes{volume="C:"})
   ```
   <br>*Por quê:* livre / total dá a fração livre; 1 menos isso é a fração usada; vezes 100 vira porcentagem. A divisão funciona porque as duas séries têm os mesmos rótulos.

**O que você deve ver:** O espaço livre em GB, parecido com o que o Explorador de Arquivos do servidor mostra.

**Travei aqui (erros comuns)**

- Dividir por 1024³ e achar que é GB "errado": 1e9 dá GB decimal (o do fabricante), 1024³ dá GiB (o do Windows).

**Desafio** (conferido pelo número no Prometheus/Loki)

Qual o tamanho total do disco C:, em GB (não o espaço livre)?

<details><summary>Solução</summary>

`windows_logical_disk_size_bytes{volume="C:"} / 1e9`

Ache pelo autocompletar a métrica de tamanho (size), não a de livre (free).

</details>

**Exercício**

Como achar uma métrica quando você não sabe o nome exato dela?

- Digitar o começo do nome (ex.: windows_logical) na aba Query e ver o que o autocompletar sugere.
- Abrir o rules.yml e procurar lá.
- Reiniciar o Prometheus para ele listar tudo.

<details><summary>Resposta comentada</summary>

- ✅ **Digitar o começo do nome (ex.: windows_logical) na aba Query e ver o que o autocompletar sugere.** É o caminho mais rápido. As métricas de um exportador começam com o mesmo prefixo.
- ❌ **Abrir o rules.yml e procurar lá.** O rules.yml só tem as métricas usadas em alertas, não todas as que existem.
- ❌ **Reiniciar o Prometheus para ele listar tudo.** Reiniciar não ajuda e ainda cria um buraco nos dados.

</details>

<details><summary>Resposta da prática</summary>

windows_logical_disk_free_bytes{volume="C:"}/1e9

</details>

**O que aprendemos**

- Métricas do Windows vêm do windows_exporter e começam com windows_.
- O autocompletar da aba Query é o catálogo de métricas.
- Duas métricas com os mesmos rótulos podem ser divididas para virar porcentagem.

---

### 4. CPU por núcleo em PromQL

*Fundamentos · 10 min · prometheus*

**Objetivo:** Entender counter e rate: a dupla mais usada do PromQL.

**Explicação**

Um counter só sobe (segundos de CPU, pedidos atendidos, bytes enviados) e zera quando o processo reinicia. O valor cru não diz nada; o que importa é quanto ele subiu por segundo. É isso que rate() faz: a velocidade média do counter numa janela, já tratando os zeramentos.

**Faça como eu fiz**

1. Veja o counter cru:
   ```
   windows_cpu_time_seconds_total{mode="idle"}
   ```
   <br>*Por quê:* São os segundos que cada núcleo passou em cada modo (idle, user, privileged…) desde que a máquina ligou. Número enorme e sempre crescendo.
2. Aplique rate numa janela de 2 minutos:
   ```
   rate(windows_cpu_time_seconds_total{mode="idle"}[2m])
   ```
   <br>*Por quê:* rate dá "segundos de idle por segundo": 0,8 quer dizer 80% do tempo parado. A janela precisa ter pelo menos 4 coletas; com coleta de 15 s, 2m é seguro.
3. Transforme em uso por núcleo:
   ```
   100 * (1 - sum by (core)(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))
   ```
   <br>*Por quê:* 1 - idle = ocupado. sum by (core) junta os modos e deixa um valor por núcleo.
4. Compare com o card de CPU do console do homelab.
   <br>*Por quê:* O console usa a média de todos os núcleos (avg sem by). Os valores têm que bater.

**O que você deve ver:** Uma linha por núcleo lógico, entre 0 e 100.

**Travei aqui (erros comuns)**

- Usar rate num gauge (memória, por exemplo): o resultado não significa nada.
- Janela curta demais ([15s]) e o gráfico fica com buracos.

**Desafio** (conferido pelo número no Prometheus/Loki)

Qual o uso médio de CPU de todos os núcleos juntos, em %?

<details><summary>Solução</summary>

`100 * (1 - avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))`

avg em vez de by (core) junta os núcleos numa média só.

</details>

**Exercício**

Por que windows_cpu_time_seconds_total sozinho não diz se a CPU está alta?

- É um counter que só sobe desde o boot; o que interessa é a velocidade de subida, que o rate() calcula.
- Porque está em segundos e precisa ser convertido para minutos.
- Porque só mede o núcleo 0.

<details><summary>Resposta comentada</summary>

- ✅ **É um counter que só sobe desde o boot; o que interessa é a velocidade de subida, que o rate() calcula.** Exato. O valor cru é o acumulado; rate() dá quanto subiu por segundo na janela.
- ❌ **Porque está em segundos e precisa ser convertido para minutos.** A unidade não é o problema: mesmo convertido, o total acumulado não diz nada sobre agora.
- ❌ **Porque só mede o núcleo 0.** A métrica tem uma série por núcleo (rótulo core). O problema é ser counter.

</details>

<details><summary>Resposta da prática</summary>

count(count by (core)(windows_cpu_time_seconds_total)) conta os núcleos lógicos.

</details>

**O que aprendemos**

- Counter só sobe (e zera quando o processo reinicia).
- rate(x[2m]) é a velocidade média do counter na janela, já tratando os zeramentos.
- Uso de CPU = 100 × (1 − fração do tempo em idle).

---

### 5. Requisições por segundo: rate x increase

*Operação · 10 min · prometheus*

**Objetivo:** Medir tráfego do Balcão e saber quando usar rate e quando usar increase.

**Explicação**

rate() responde "quantos por segundo"; increase() responde "quantos no total nesse período". São a mesma conta com unidades diferentes: increase(x[1h]) ≈ rate(x[1h]) × 3600. Use rate em gráficos e alertas; increase quando a pergunta é "quantas requisições na última hora".

**Faça como eu fiz**

1. Tráfego total do Balcão agora:
   ```
   sum(rate(balcao_http_requests_total[2m]))
   ```
   <br>*Por quê:* balcao_http_requests_total conta toda requisição que passou pela borda. sum junta todas as rotas e status.
2. Quantas requisições na última hora:
   ```
   sum(increase(balcao_http_requests_total[1h]))
   ```
   <br>*Por quê:* increase extrapola o crescimento na janela inteira, por isso às vezes dá número quebrado. É normal.
3. Compare com o horário.
   <br>*Por quê:* A carga simulada (clientes e operadoras fictícios) segue o relógio de Brasília: expediente ~1,3 req/s, almoço ~0,8, noite e fim de semana ~0,6. Olhe o gráfico das últimas 24 h e ache o almoço.

**O que você deve ver:** Um valor perto de 1,3 req/s em horário comercial e perto de 0,6 à noite.

**Travei aqui (erros comuns)**

- Fazer rate(sum(...)): sempre rate primeiro, sum depois. Somar counters antes do rate esconde os zeramentos.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantas requisições com status 200 o Balcão recebeu nos últimos 15 minutos?

<details><summary>Solução</summary>

`sum(increase(balcao_http_requests_total{status="200"}[15m]))`

“Quantas no período” é increase; o filtro {status="200"} deixa só as que deram certo.

</details>

**Exercício**

Você quer saber "quantas requisições o Balcão recebeu na última hora". Qual função usar?

- increase(balcao_http_requests_total[1h]), somado.
- rate(balcao_http_requests_total[1h]).
- balcao_http_requests_total direto.

<details><summary>Resposta comentada</summary>

- ✅ **increase(balcao_http_requests_total[1h]), somado.** Isso. increase responde "quantos no período"; rate responde "quantos por segundo".
- ❌ **rate(balcao_http_requests_total[1h]).** Daria a média por segundo na hora. Para o total, multiplique por 3600 ou use increase.
- ❌ **balcao_http_requests_total direto.** O valor cru é o total desde que o contador começou, não o da última hora.

</details>

<details><summary>Resposta da prática</summary>

sum(rate(balcao_http_requests_total[2m]))

</details>

**O que aprendemos**

- rate = por segundo; increase = total no período.
- increase(x[1h]) ≈ rate(x[1h]) × 3600.
- Gráficos e alertas usam rate; perguntas de "quantos" usam increase.

---

### 6. Agregar com by e without

*Operação · 15 min · prometheus*

**Objetivo:** Quebrar uma métrica por dimensão para achar de onde vem o número.

**Explicação**

Toda série tem rótulos (rota, status, metodo…). Agregadores como sum, avg e max juntam séries; by escolhe quais rótulos manter, without escolhe quais jogar fora. Quebrar por dimensão é o passo número 1 de qualquer investigação.

**Faça como eu fiz**

1. Tráfego por rota:
   ```
   sum by (rota)(rate(balcao_http_requests_total[5m]))
   ```
   <br>*Por quê:* Uma linha para cada valor de rota. Agora você vê quem puxa o tráfego.
2. Tráfego por status:
   ```
   sum by (status)(rate(balcao_http_requests_total[5m]))
   ```
   <br>*Por quê:* Mesma métrica, outra dimensão. Em dia bom, quase tudo é 200.
3. As 3 rotas mais usadas:
   ```
   topk(3, sum by (rota)(rate(balcao_http_requests_total[5m])))
   ```
   <br>*Por quê:* topk devolve as k séries de maior valor. Ótimo para painel de "quem mais".
4. Quantas rotas diferentes existem:
   ```
   count(count by (rota)(balcao_http_requests_total))
   ```
   <br>*Por quê:* O count de dentro cria uma série por rota; o de fora conta as séries.

**O que você deve ver:** /api/auth/me e /api/customers no topo; status 200 dominando.

**Travei aqui (erros comuns)**

- sum sem by: vira um número só e você perde a pista.
- Agrupar por rótulo que não existe: o resultado vem com o rótulo vazio.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantos códigos de status diferentes o Balcão já devolveu?

<details><summary>Solução</summary>

`count(count by (status)(balcao_http_requests_total))`

O count de dentro faz uma série por status; o de fora conta as séries.

</details>

**Exercício**

O tráfego total subiu e você quer saber de qual rota veio. Qual consulta ajuda?

- sum by (rota)(rate(balcao_http_requests_total[5m]))
- sum(rate(balcao_http_requests_total[5m]))
- sum without (rota)(rate(balcao_http_requests_total[5m]))

<details><summary>Resposta comentada</summary>

- ✅ **sum by (rota)(rate(balcao_http_requests_total[5m]))** Certo: by (rota) mantém uma linha por rota e mostra quem puxa o número.
- ❌ **sum(rate(balcao_http_requests_total[5m]))** Sem by vira um número só e a pista some.
- ❌ **sum without (rota)(rate(balcao_http_requests_total[5m]))** without (rota) faz o contrário: joga fora justamente o rótulo que você quer ver.

</details>

<details><summary>Resposta da prática</summary>

count(count by (rota)(balcao_http_requests_total))

</details>

**O que aprendemos**

- Toda série tem rótulos; agregadores juntam séries.
- by escolhe os rótulos que ficam; without escolhe os que saem.
- Quebrar por dimensão (rota, status) é o primeiro passo de qualquer investigação.

---

### 7. Painel novo: taxa de erros do Balcão

*Operação · 20 min · grafana*

**Objetivo:** Criar no Grafana um painel útil para o time, com unidade, limiar e título que respondem uma pergunta.

**Explicação**

Um painel bom responde uma pergunta de negócio ("os clientes estão recebendo erro?"), tem unidade certa e mostra o limite que importa. Taxa de erro é sempre razão: erros divididos por total. Número absoluto de erros engana quando o tráfego muda.

**Faça como eu fiz**

1. Grafana → Dashboards → New → Add visualization → fonte Prometheus.
2. Consulta (modo Code):
   ```
   100 * sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) / clamp_min(sum(rate(balcao_http_requests_total[2m])), 0.001)
   ```
   <br>*Por quê:* Erros 5xx por segundo divididos por todas as requisições por segundo. clamp_min evita divisão por zero de madrugada.
3. Em Standard options, unidade Percent (0-100); em Thresholds, vermelho a partir de 5.
   <br>*Por quê:* O limiar desenha a linha que separa normal de problema. 5% é o mesmo número do alerta BalcaoErros5xx.
4. Título: "Clientes recebendo erro (%)". Salve o dashboard como "Treino · erros Balcão".
   <br>*Por quê:* Título que é pergunta ou afirmação de negócio é lido em 1 segundo num incidente.

**O que você deve ver:** Uma linha perto de 0% com a faixa vermelha em 5%.

**Travei aqui (erros comuns)**

- Usar increase em vez de rate e o valor mudar com o zoom do gráfico.
- Esquecer a unidade e o painel mostrar 0.002 em vez de 0,2%.

**Desafio** (desafio)

No mesmo dashboard, crie sozinho um painel “Tempo de resposta p95 (ms)” com unidade milissegundos e vermelho a partir de 800.

<details><summary>Solução</summary>

```
Consulta: 1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m]))). Unit: Time › milliseconds (ms). Thresholds: vermelho em 800.
```

Painel bom: pergunta no título, unidade certa e o limite que importa visível.

</details>

**Exercício**

Por que o painel mostra a taxa de erro em % e não o número de erros?

- Porque o número absoluto engana quando o tráfego muda; a razão erros/total diz quantos clientes sofrem.
- Porque o Grafana não sabe mostrar números inteiros.
- Porque erro em número só funciona no Zabbix.

<details><summary>Resposta comentada</summary>

- ✅ **Porque o número absoluto engana quando o tráfego muda; a razão erros/total diz quantos clientes sofrem.** Isso. 50 erros em 100 pedidos é grave; 50 em 100 mil, não.
- ❌ **Porque o Grafana não sabe mostrar números inteiros.** Ele mostra qualquer unidade; a escolha é de leitura, não de ferramenta.
- ❌ **Porque erro em número só funciona no Zabbix.** Não tem relação com a ferramenta: é uma questão de comparar com o tráfego.

</details>

**O que aprendemos**

- Painel bom responde uma pergunta de negócio e tem título que diz qual.
- Taxa de erro é razão: erros ÷ total. clamp_min evita divisão por zero.
- Unidade certa e limiar (threshold) visível deixam o painel legível em 2 segundos.

**Para ir além:** Ligue o incidente "Erro 500" e veja o painel subir. Depois duplique o painel e quebre por rota (sum by (rota)).

---

### 8. Latência p95 do Balcão na mão

*Diagnóstico · 15 min · prometheus*

**Objetivo:** Entender histogramas e percentis: por que p95 e não média.

**Explicação**

A média esconde o cliente que esperou 5 s. O p95 diz: 95% das requisições foram mais rápidas que isso. O Prometheus guarda latência em baldes (buckets): quantas requisições levaram até 0,05 s, até 0,1 s, até 0,25 s… O rótulo le ("less or equal") é o limite de cada balde. histogram_quantile estima o percentil a partir dos baldes.

**Faça como eu fiz**

1. Veja os baldes:
   ```
   balcao_http_request_duration_seconds_bucket{rota="/api/campaigns/me"}
   ```
   <br>*Por quê:* Cada série é um balde, com le diferente. O balde le="+Inf" conta tudo.
2. Taxa por balde, somando as rotas:
   ```
   sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m]))
   ```
   <br>*Por quê:* rate primeiro (são counters). sum by (le) junta as rotas mas mantém os baldes: o histogram_quantile precisa do le.
3. O p95 em ms:
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
   <br>*Por quê:* × 1000 converte segundos em ms.
4. Compare com a média:
   ```
   1000*sum(rate(balcao_http_request_duration_seconds_sum[2m]))/sum(rate(balcao_http_request_duration_seconds_count[2m]))
   ```
   <br>*Por quê:* sum/count dá a média. Quase sempre bem menor que o p95: é a cauda que os clientes sentem.

**O que você deve ver:** Um p95 abaixo de 200 ms em dia normal, bem maior que a mediana (p50, perto de 15 ms): poucos pedidos lentos puxam a cauda.

**Travei aqui (erros comuns)**

- Tirar o le do by: histogram_quantile devolve vazio.
- Fazer avg de p95 de várias rotas: percentil não se tira média.

**Desafio** (conferido pelo número no Prometheus/Loki)

Qual o p99 (e não o p95) do Balcão agora, em ms, com janela de 5 minutos?

<details><summary>Solução</summary>

```
1000*histogram_quantile(0.99,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[5m])))
```

Troque 0.95 por 0.99: o 1% mais lento. Costuma ser bem maior que o p95.

</details>

**Exercício**

O p95 da API é 180 ms. O que isso significa?

- 95% das requisições foram mais rápidas que 180 ms; 5% demoraram mais.
- A média das requisições foi 180 ms.
- 95 requisições levaram 180 ms.

<details><summary>Resposta comentada</summary>

- ✅ **95% das requisições foram mais rápidas que 180 ms; 5% demoraram mais.** Isso. O percentil mostra a experiência de quase todos, inclusive a cauda que a média esconde.
- ❌ **A média das requisições foi 180 ms.** Média é outra conta e costuma ser bem menor: poucos pedidos lentos quase não mexem nela.
- ❌ **95 requisições levaram 180 ms.** O 95 é porcentagem, não quantidade.

</details>

<details><summary>Resposta da prática</summary>

1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))

</details>

**O que aprendemos**

- A média esconde o cliente que esperou muito; o p95 mostra.
- Latência é guardada em baldes (le = "menor ou igual a").
- histogram_quantile(0.95, sum by (le)(rate(..._bucket[2m]))) estima o p95.

---

### 9. Explore: a rota mais lenta do Balcão

*Diagnóstico · 15 min · grafana*

**Objetivo:** Usar o Explore do Grafana para investigar sem montar painel.

**Explicação**

O Explore é o rascunho do Grafana: você testa consultas, compara séries e ajusta o período sem salvar nada. Na investigação, ele é mais rápido que criar painel.

**Faça como eu fiz**

1. Grafana → Explore → fonte Prometheus.
2. p95 por rota:
   ```
   histogram_quantile(0.95, sum by (le, rota)(rate(balcao_http_request_duration_seconds_bucket[5m])))
   ```
   <br>*Por quê:* Agora by (le, rota): um percentil para cada rota.
3. Na legenda, clique no cabeçalho para ordenar pelo valor (ou use o modo tabela).
   <br>*Por quê:* A campeã costuma ser o login (/api/auth/login): a senha é conferida com BCrypt, lento de propósito para dificultar quem tenta adivinhar senhas.
4. Use Split (botão no topo) e ponha o tráfego por rota do outro lado.
   <br>*Por quê:* Lenta e rara incomoda pouco; lenta e muito usada é prioridade.

**O que você deve ver:** Uma rota bem acima das outras.

**Travei aqui (erros comuns)**

- Janela de 5m em rota com pouco tráfego dá buracos: aumente para 15m.

**Desafio** (desafio)

Sem montar painel: qual rota recebeu mais respostas 4xx na última hora? Use o Explore.

<details><summary>Solução</summary>

`topk(1, sum by (rota)(increase(balcao_http_requests_total{status=~"4.."}[1h])))`

Filtra 4xx, quebra por rota e pega a maior.

</details>

**Exercício**

Para que serve o Explore do Grafana numa investigação?

- Testar consultas e comparar séries rapidamente, sem criar nem salvar painel.
- Publicar um dashboard para o time.
- Configurar alertas.

<details><summary>Resposta comentada</summary>

- ✅ **Testar consultas e comparar séries rapidamente, sem criar nem salvar painel.** É o rascunho do Grafana: rápido para perguntar e descartar.
- ❌ **Publicar um dashboard para o time.** Dashboard é outra tela. No Explore nada é salvo para o time.
- ❌ **Configurar alertas.** Alertas ficam em Alerting. O Explore é só para consultar.

</details>

**O que aprendemos**

- O Explore é o rascunho: consulta, compara e descarta.
- p95 por rota = histogram_quantile com by (le, rota).
- Split põe duas consultas lado a lado no mesmo período.

---

### 10. Saturação: memória perto do limite e o tempo

*Diagnóstico · 15 min · prometheus*

**Objetivo:** Medir saturação e comparar o agora com o passado (offset e funções over_time).

**Explicação**

Saturação é quão cheio está um recurso limitado. No Kubernetes, cada contêiner da API tem limite de memória: chegou nele, o processo é morto (OOMKilled). Comparar com ontem (offset) diz se o agora é anormal.

**Faça como eu fiz**

1. Quanto do limite de memória cada pod da API usa:
   ```
   100 * sum by (pod)(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod=~"balcao-api.*"}) / sum by (pod)(kube_pod_container_resource_limits{namespace="balcao",container="api",resource="memory"})
   ```
   <br>*Por quê:* Memória usada dividida pelo limite declarado no manifesto, vezes 100. kube_pod_container_resource_limits vem do kube-state-metrics, que lê os objetos do cluster.
2. O pico dos últimos 30 minutos:
   ```
   max_over_time((100 * sum by (pod)(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod=~"balcao-api.*"}) / sum by (pod)(kube_pod_container_resource_limits{namespace="balcao",container="api",resource="memory"}))[30m:1m])
   ```
   <br>*Por quê:* max_over_time pega o maior valor na janela. O [30m:1m] é uma subconsulta: avalia a expressão a cada minuto nos últimos 30.
3. Tráfego agora contra o mesmo horário de ontem:
   ```
   sum(rate(balcao_http_requests_total[10m])) / sum(rate(balcao_http_requests_total[10m] offset 1d))
   ```
   <br>*Por quê:* offset 1d desloca a consulta 24 h para trás. A divisão dá a razão: 1,2 = 20% a mais que ontem. Nas primeiras 24 h do laboratório ainda não existe "ontem": o resultado vem vazio.
4. Pense: a 1,3 requisição por segundo, cada uma fazendo 3 consultas ao Mongo de 5 ms, quantas conexões com o banco ficam ocupadas ao mesmo tempo? E se cada consulta virar 1 s?
   <br>*Por quê:* Lei de Little: ocupação = taxa × tempo. 1,3 × 3 × 0,005 ≈ 0,02 conexão. Com 1 s por consulta, ≈ 4. É por isso que banco lento enche filas: a taxa é a mesma, mas cada pedido fica preso muito mais tempo.

**O que você deve ver:** Uso de memória abaixo de 60% do limite e a razão de tráfego perto de 1.

**Travei aqui (erros comuns)**

- Usar offset no lugar errado: ele vai dentro, colado no seletor, não no fim da expressão.
- Dividir séries com rótulos diferentes sem o "sum by (pod)": o Prometheus não sabe casar uma com a outra.

**Desafio** (conferido pelo número no Prometheus/Loki)

Qual foi o pico de memória do pod mongodb-0, em MB, nos últimos 30 minutos?

<details><summary>Solução</summary>

```
max_over_time(sum(container_memory_working_set_bytes{job="k8s-cadvisor",namespace="balcao",pod="mongodb-0"})[30m:1m]) / 1e6
```

A subconsulta [30m:1m] cria a série no tempo; max_over_time pega o maior valor dela.

</details>

**Exercício**

Um pod da API usa 95% do limite de memória. O que acontece se ele passar de 100%?

- O container é morto (OOMKilled) e reinicia.
- Ele fica mais lento, mas continua rodando.
- O Kubernetes aumenta o limite sozinho.

<details><summary>Resposta comentada</summary>

- ✅ **O container é morto (OOMKilled) e reinicia.** Isso. Limite de memória é teto duro; passou, o processo morre.
- ❌ **Ele fica mais lento, mas continua rodando.** Isso acontece com CPU (throttling). Memória não tem como frear: o processo é morto.
- ❌ **O Kubernetes aumenta o limite sozinho.** O limite só muda se alguém mudar o manifesto (ou um autoscaler vertical, que não existe aqui).

</details>

<details><summary>Resposta da prática</summary>

Ocupação = taxa × tempo: 1,3 × 3 × 0,005 ≈ 0,02; com 1 s por consulta, ≈ 4 conexões ocupadas.

</details>

**O que aprendemos**

- Saturação é quão cheio está o recurso que acaba primeiro.
- Uso ÷ limite mostra a distância até o OOMKilled.
- max_over_time e offset 1d comparam o agora com o pico e com ontem.

---

### 11. Recording rule: o p95 pré-calculado

*Avançado · 20 min · prometheus*

**Objetivo:** Criar uma regra de gravação para deixar consultas pesadas baratas e consistentes.

**Explicação**

Uma recording rule calcula uma expressão a cada intervalo e grava o resultado como métrica nova. Painéis e alertas passam a ler a série pronta: mais rápido, mais barato e todo mundo usa a mesma conta. Convenção de nome: nível:métrica:operação (ex.: balcao:p95_ms:2m).

**Faça como eu fiz**

1. Abra o arquivo de regras: notepad C:\homelab-sre\prometheus\rules.yml
   <br>*Por quê:* É o mesmo arquivo dos 16 alertas. Regras de gravação e de alerta convivem no mesmo grupo ou em grupos separados.
2. Crie um grupo novo no fim do arquivo:
   ```
   groups:
  - name: gravacoes
    interval: 30s
    rules:
      - record: balcao:p95_ms:2m
        expr: 1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
   <br>*Por quê:* record é o nome da métrica nova; expr é a conta. Indentação de YAML com espaços, nunca TAB.
3. Se o arquivo já começa com groups:, acrescente só o bloco "- name: gravacoes" dentro dele.
   <br>*Por quê:* Dois "groups:" no mesmo arquivo é erro de YAML.
4. Recarregue o Prometheus:
   ```
   curl.exe -X POST http://localhost:9090/-/reload
   ```
   <br>*Por quê:* O reload relê prometheus.yml e as regras sem reiniciar. Se o YAML estiver errado, o Prometheus recusa e continua com as regras antigas.
5. Confira em Status → Rule health (ou /rules) e consulte a métrica nova:
   ```
   balcao:p95_ms:2m
   ```
   <br>*Por quê:* A série aparece depois da primeira avaliação (30 s).

**O que você deve ver:** A regra verde em /rules e a série balcao:p95_ms:2m com o mesmo valor do p95 do console.

**Travei aqui (erros comuns)**

- TAB no YAML.
- Esquecer o reload e achar que não funcionou.
- Nome com hífen: métrica só aceita letras, números, _ e :.

**Desafio** (desafio)

Crie no mesmo grupo a recording rule balcao:rps:2m (tráfego total por segundo), recarregue e confira em /rules.

<details><summary>Solução</summary>

```
- record: balcao:rps:2m
  expr: sum(rate(balcao_http_requests_total[2m]))
```

Mesmo formato da aula; depois consulte balcao:rps:2m e compare com a conta original.

</details>

**Exercício**

Qual a vantagem de uma recording rule?

- A conta pesada roda uma vez a cada intervalo e todos leem a série pronta, igual para todos.
- Ela dispara alertas por e-mail.
- Ela apaga métricas antigas para economizar disco.

<details><summary>Resposta comentada</summary>

- ✅ **A conta pesada roda uma vez a cada intervalo e todos leem a série pronta, igual para todos.** Certo: mais rápido, mais barato e sem cada painel com uma versão da conta.
- ❌ **Ela dispara alertas por e-mail.** Quem dispara é a regra de alerta (alert:). A de gravação (record:) só grava uma série nova.
- ❌ **Ela apaga métricas antigas para economizar disco.** Retenção é configuração do Prometheus; recording rule cria dados, não apaga.

</details>

<details><summary>Resposta da prática</summary>

O bloco do passo 2, dentro de groups:, mais o reload.

</details>

**O que aprendemos**

- record: grava o resultado de uma expressão como métrica nova.
- Convenção de nome: nível:métrica:operação (balcao:p95_ms:2m).
- Depois de editar o rules.yml, recarregue o Prometheus e confira em /rules.

**Para ir além:** Troque o p95 do painel do Grafana que você fez para usar balcao:p95_ms:2m e compare a velocidade.

---

### 12. Cardinalidade: o que pesa no Prometheus

*Avançado · 15 min · prometheus*

**Objetivo:** Saber quantas séries o Prometheus guarda, quem são as maiores e por que rótulo errado derruba o servidor.

**Explicação**

Cada combinação diferente de rótulos é uma série nova na memória. Um rótulo com valor livre (id de usuário, URL com parâmetro) cria milhares de séries: é a cardinalidade explodindo. No homelab o teto é de 2 GB e 30 dias, então isso importa.

**Faça como eu fiz**

1. Total de séries ativas na memória:
   ```
   prometheus_tsdb_head_series
   ```
   <br>*Por quê:* A "head" é o bloco das últimas ~2 h, ainda em RAM.
2. As 10 métricas com mais séries:
   ```
   topk(10, count by (__name__)({__name__=~".+"}))
   ```
   <br>*Por quê:* __name__ é o rótulo especial com o nome da métrica. A consulta é pesada: rode uma vez, não ponha em painel.
3. Abra Status → TSDB Status.
   <br>*Por quê:* A mesma informação, calculada pelo próprio Prometheus, mais os rótulos com mais valores.
4. Escolha a maior métrica e diga qual rótulo a faz crescer.
   <br>*Por quê:* Quase sempre é um rótulo como le (baldes), core, route ou pod. Num serviço real, rótulo com id de usuário é o vilão clássico.

**O que você deve ver:** Algumas dezenas de milhares de séries; métricas de kube-state-metrics e de histogramas no topo.

**Travei aqui (erros comuns)**

- Colocar a consulta {__name__=~".+"} num painel com atualização a cada 5 s.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantas séries a métrica balcao_http_request_duration_seconds_bucket tem agora?

<details><summary>Solução</summary>

`count(balcao_http_request_duration_seconds_bucket)`

Cada rota × balde (le) vira uma série: por isso histogramas pesam.

</details>

**Exercício**

Por que pôr o id do usuário como rótulo de uma métrica é perigoso?

- Cada valor diferente vira uma série nova; com milhares de usuários, a memória do Prometheus explode.
- Porque o Prometheus não aceita números em rótulos.
- Porque expõe dados pessoais no Grafana.

<details><summary>Resposta comentada</summary>

- ✅ **Cada valor diferente vira uma série nova; com milhares de usuários, a memória do Prometheus explode.** Isso é a cardinalidade explodindo. Rótulo deve ter poucos valores possíveis.
- ❌ **Porque o Prometheus não aceita números em rótulos.** Aceita. O problema é a quantidade de valores diferentes, não o tipo.
- ❌ **Porque expõe dados pessoais no Grafana.** Também é um cuidado, mas o problema técnico aqui é a quantidade de séries.

</details>

**O que aprendemos**

- Cada combinação de rótulos é uma série guardada na memória.
- prometheus_tsdb_head_series diz quantas séries estão ativas.
- Status → TSDB Status mostra quais métricas e rótulos pesam mais.

---

### 13. SLO: disponibilidade e error budget

*Especialista · 25 min · prometheus*

**Objetivo:** Definir um SLO para o Balcão, medir o SLI e calcular quanto erro ainda cabe no mês.

**Explicação**

SLI é a medida (porcentagem de requisições boas). SLO é a meta (ex.: 99,5% em 30 dias). Error budget é o erro que a meta permite: com 99,5%, 0,5% das requisições podem falhar. Gastou o budget, para de lançar novidade e cuida da confiabilidade. É como o Google decide entre velocidade e estabilidade.

**Faça como eu fiz**

1. SLI do último dia (requisições boas / total):
   ```
   100 * (1 - sum(increase(balcao_http_requests_total{status=~"5.."}[1d])) / sum(increase(balcao_http_requests_total[1d])))
   ```
   <br>*Por quê:* Boa = não 5xx. increase em 1 dia dá os totais do período.
2. Quanto do budget de 1 dia foi gasto (SLO 99,5%):
   ```
   (sum(increase(balcao_http_requests_total{status=~"5.."}[1d])) / sum(increase(balcao_http_requests_total[1d]))) / 0.005
   ```
   <br>*Por quê:* Taxa de erro dividida pelo erro permitido (0,005). 0,4 = 40% do budget usado. Acima de 1, estourou.
3. Burn rate da última hora:
   ```
   (sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005
   ```
   <br>*Por quê:* Burn rate 1 = gastando no ritmo exato da meta. 14,4 numa janela de 1 h = vai gastar 2% do budget do mês em 1 hora: é o limiar clássico de página urgente.
4. Escreva o SLO do Balcão em 3 linhas: o que é requisição boa, a meta e a janela.
   <br>*Por quê:* SLO bom é do ponto de vista do cliente: latência e erro do que ele usa, não CPU do servidor.

**O que você deve ver:** SLI acima de 99% em dia sem incidente; budget gasto perto de 0.

**Travei aqui (erros comuns)**

- Contar 4xx como erro: 404 de cliente digitando errado não é falha do serviço.
- SLO de 100%: não sobra budget para nada, nem para atualizar.

**Desafio** (conferido pelo número no Prometheus/Loki)

Qual o SLI de disponibilidade da última 1 hora (não de 1 dia), em %?

<details><summary>Solução</summary>

```
100 * (1 - (sum(increase(balcao_http_requests_total{status=~"5.."}[1h])) or vector(0)) / sum(increase(balcao_http_requests_total[1h])))
```

Mesma conta da aula com janela de 1h; or vector(0) evita resultado vazio quando não houve 5xx.

</details>

**Exercício**

Com SLO de 99,5% em 30 dias, o que é o error budget?

- Os 0,5% de requisições que podem falhar no período sem quebrar a meta.
- O dinheiro reservado para pagar multa ao cliente.
- O tempo máximo para resolver um incidente.

<details><summary>Resposta comentada</summary>

- ✅ **Os 0,5% de requisições que podem falhar no período sem quebrar a meta.** Isso. Gastou o budget, a prioridade vira confiabilidade em vez de novidade.
- ❌ **O dinheiro reservado para pagar multa ao cliente.** É uma "verba" de erros, não de dinheiro (multa é assunto de SLA).
- ❌ **O tempo máximo para resolver um incidente.** Isso seria uma meta de MTTR, outra coisa.

</details>

<details><summary>Resposta da prática</summary>

Ex.: "99,5% das requisições da API do Balcão sem 5xx, em 30 dias corridos."

</details>

**O que aprendemos**

- SLI é a medida; SLO é a meta; error budget é o erro que a meta permite.
- SLI = requisições boas ÷ total, numa janela.
- Burn rate = quão rápido o budget está sendo gasto (1 = no ritmo exato).

**Para ir além:** Faça uma recording rule para o SLI de 5 min e um painel de budget restante no Grafana.

---

### 14. Painel como código, com variáveis

*Especialista · 25 min · grafana*

**Objetivo:** Fazer um dashboard reutilizável (variáveis) e versionável (JSON no git e provisionado).

**Explicação**

Painel feito na mão some quando o Grafana é recriado. Em empresa, dashboard é código: JSON no git, carregado pelo provisioning. Variáveis ($rota, $intervalo) fazem um painel servir para várias coisas sem duplicar.

**Faça como eu fiz**

1. No seu dashboard "Treino · erros Balcão": Settings → Variables → New, tipo Query.
   <br>*Por quê:* A variável vira uma lista no topo do painel.
2. Consulta da variável:
   ```
   label_values(balcao_http_requests_total, rota)
   ```
   <br>*Por quê:* label_values lista os valores de um rótulo. Marque Multi-value e Include All.
3. No painel, use a variável no filtro:
   ```
   100 * sum(rate(balcao_http_requests_total{status=~"5..", rota=~"$rota"}[$__rate_interval])) / clamp_min(sum(rate(balcao_http_requests_total{rota=~"$rota"}[$__rate_interval])), 0.001)
   ```
   <br>*Por quê:* =~ porque com Multi-value o Grafana monta uma regex com as rotas escolhidas.
4. Settings → JSON Model: copie o JSON e salve no servidor em lab\dashboards\treino-erros.json.
   <br>*Por quê:* $__rate_interval é escolhido pelo Grafana conforme o zoom e o intervalo de coleta. Melhor que fixar [2m].
5. Leia como o homelab provisiona dashboards em grafana\provisioning e diga o que faltaria para o seu carregar sozinho.
   <br>*Por quê:* Provisioning = o Grafana lê arquivos de uma pasta ao subir. É assim que os 15 dashboards do lab voltam depois de reinstalar.

**O que você deve ver:** O painel com a lista de rotas no topo, e o JSON salvo no servidor.

**Travei aqui (erros comuns)**

- Usar = em vez de =~ com variável multi-valor.
- Salvar o JSON com o uid de datasource da sua máquina: no lab use uid "prometheus".

**Desafio** (desafio)

Acrescente uma segunda variável $status (valores do rótulo status) e use as duas no painel.

<details><summary>Solução</summary>

```
Variável: label_values(balcao_http_requests_total, status). Consulta: ...{rota=~"$rota", status=~"$status"}...
```

Cada variável vira um filtro no topo; =~ aceita “All”.

</details>

**Exercício**

Por que guardar o JSON do dashboard no git e provisionar?

- Porque painel feito só na tela some se o Grafana for recriado; como código, volta igual e tem histórico.
- Porque o Grafana não salva dashboards.
- Porque variáveis só funcionam em JSON.

<details><summary>Resposta comentada</summary>

- ✅ **Porque painel feito só na tela some se o Grafana for recriado; como código, volta igual e tem histórico.** Isso. Dashboard como código é versionado, revisado e recriável.
- ❌ **Porque o Grafana não salva dashboards.** Salva, no banco dele. O problema é que o banco pode ser perdido e não tem revisão.
- ❌ **Porque variáveis só funcionam em JSON.** Variáveis funcionam na tela; o JSON só registra tudo.

</details>

**O que aprendemos**

- Variáveis ($rota, $__rate_interval) fazem um painel servir para vários casos.
- Settings → JSON Model exporta o painel inteiro.
- O provisioning carrega dashboards de arquivos quando o Grafana sobe.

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
