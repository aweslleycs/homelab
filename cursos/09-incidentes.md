# Curso 9: Resposta a incidentes

Triagem, diagnóstico, runbook, pós-mortem.

**Meta:** Conduzir um incidente do alerta ao pós-mortem: triagem em minutos, mitigação primeiro, causa raiz depois.

[← todos os cursos](README.md) · 12 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Os 4 sinais de ouro do Balcão](#1-os-4-sinais-de-ouro-do-balcão)
2. [Alertas: firing x pending](#2-alertas-firing-x-pending)
#### Nível 2 · Operação

3. [Logs em incidente, rápido](#3-logs-em-incidente-rápido)
4. [Recursos por container](#4-recursos-por-container)
5. [Pós-mortem em 10 linhas](#5-pós-mortem-em-10-linhas)
#### Nível 3 · Diagnóstico

6. [Triagem em 5 minutos: RED e USE](#6-triagem-em-5-minutos-red-e-use)
7. [Quem está no banco agora](#7-quem-está-no-banco-agora)
#### Nível 4 · Avançado

8. [A consulta sem índice](#8-a-consulta-sem-índice)
9. [Runbook para o erro 500](#9-runbook-para-o-erro-500)
10. [Comando do incidente: comunicação](#10-comando-do-incidente-comunicação)
#### Nível 5 · Especialista

11. [Game day: quebrar de propósito, com hipótese](#11-game-day-quebrar-de-propósito-com-hipótese)
12. [MTTD e MTTR com números](#12-mttd-e-mttr-com-números)

---

### 1. Os 4 sinais de ouro do Balcão

*Fundamentos · 10 min · grafana*

**Objetivo:** Ler latência, tráfego, erros e saturação do Balcão em 5 minutos e escrever o status.

**Explicação**

Os 4 sinais de ouro (Google SRE) bastam para saber se um serviço vai bem: latência (quanto demora), tráfego (quanto pedem), erros (quanto falha) e saturação (quão cheio está o recurso que acaba primeiro). Num incidente, é a primeira olhada.

**Faça como eu fiz**

1. Latência: p95 do Balcão (card do console ou Grafana).
   ```
   1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))
   ```
   <br>*Por quê:* Normal: abaixo de 200 ms. Acima de 800 ms, o cliente sente.
2. Tráfego: requisições por segundo.
   ```
   sum(rate(balcao_http_requests_total[2m]))
   ```
   <br>*Por quê:* Queda brusca de tráfego também é incidente: pode ser que ninguém esteja conseguindo chegar.
3. Erros: porcentagem de 5xx.
   ```
   100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)
   ```
   <br>*Por quê:* 0% é o normal aqui.
4. Saturação: réplicas da API prontas para atender (o normal é 2).
   ```
   sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="balcao-api"})
   ```
   <br>*Por quê:* No Balcão, o que acaba primeiro é réplica pronta: com 0, a borda não tem para onde mandar ninguém.
5. Escreva uma linha de status como se fosse para o time.
   <br>*Por quê:* Ex.: "Balcão normal: p95 40 ms, 1,2 req/s, 0% de erro, 2/2 réplicas."

**O que você deve ver:** Os 4 números e uma linha de status curta.

**Travei aqui (erros comuns)**

- Olhar CPU do servidor primeiro: é causa possível, não sintoma do cliente.

**Desafio** (desafio)

Escreva a linha de status dos 4 sinais só para a rota /api/customers.

<details><summary>Solução</summary>

```
Latência: histogram_quantile com {rota="/api/customers"}. Tráfego e erros: o mesmo filtro. Saturação: réplicas da API.
```

Os sinais valem para o serviço inteiro ou para uma rota: é só filtrar.

</details>

**Exercício**

Quais são os 4 sinais de ouro?

- Latência, tráfego, erros e saturação.
- CPU, memória, disco e rede.
- Uptime, backups, logs e alertas.

<details><summary>Resposta comentada</summary>

- ✅ **Latência, tráfego, erros e saturação.** Isso. Com os quatro você sabe em minutos se o serviço vai bem.
- ❌ **CPU, memória, disco e rede.** Esses são recursos da máquina (o lado USE). Os sinais de ouro olham o serviço.
- ❌ **Uptime, backups, logs e alertas.** São coisas importantes, mas não respondem "o cliente está sendo bem atendido?".

</details>

**O que aprendemos**

- Latência: quanto demora. Tráfego: quanto pedem.
- Erros: quanto falha. Saturação: quão cheio está o recurso que acaba primeiro.
- Num incidente, os 4 sinais são a primeira olhada.

---

### 2. Alertas: firing x pending

*Fundamentos · 15 min · prometheus*

**Objetivo:** Entender o ciclo de vida de um alerta no Prometheus.

**Explicação**

Uma regra de alerta é uma consulta avaliada a cada intervalo. Se devolve resultado, o alerta vai para pending. Se continua devolvendo durante todo o "for", vira firing. Se para de devolver, volta a inactive. O for existe para não acordar ninguém por um pico de 10 segundos.

**Faça como eu fiz**

1. Abra Prometheus → Alerts.
   <br>*Por quê:* São as 16 regras do homelab, agrupadas por arquivo e grupo.
2. Abra a regra BalcaoErros5xx e leia expr, for e labels.
   <br>*Por quê:* expr é a condição; for é quanto tempo precisa durar; labels (severity) dizem a gravidade.
3. Copie a expr para a aba Query e rode.
   <br>*Por quê:* Se a consulta não devolve nada agora, o alerta está inactive.
4. Explique com suas palavras a diferença entre inactive, pending e firing.
   <br>*Por quê:* Pending é "estou desconfiado"; firing é "tenho certeza, avise alguém".
5. Veja a métrica especial ALERTS:
   ```
   ALERTS
   ```
   <br>*Por quê:* Todo alerta pending ou firing vira uma série ALERTS com o rótulo alertstate.

**O que você deve ver:** As regras quase todas verdes (inactive) e ALERTS vazio ou com poucos.

**Travei aqui (erros comuns)**

- Achar que firing manda notificação sozinho: quem entrega é o Alertmanager, e o homelab ainda não tem um.

**Desafio** (desafio)

Ache a regra de alerta com o maior “for” e explique em uma frase por que ela espera tanto.

<details><summary>Solução</summary>

```
Prometheus › Alerts: compare os for. Regras de recurso (disco, memória) esperam mais que as de erro.
```

Quanto menos urgente e mais oscilante o sinal, maior o for.

</details>

**Exercício**

Um alerta com for: 2m ficou verdadeiro há 30 segundos. Em que estado ele está?

- Pending: espera os 2 minutos inteiros antes de virar firing.
- Firing: já está avisando.
- Inactive: ainda não aconteceu nada.

<details><summary>Resposta comentada</summary>

- ✅ **Pending: espera os 2 minutos inteiros antes de virar firing.** Isso. O for evita acordar alguém por um pico de segundos.
- ❌ **Firing: já está avisando.** Só vira firing depois de ficar verdadeiro durante todo o for.
- ❌ **Inactive: ainda não aconteceu nada.** Inactive é quando a expressão não devolve nada. Aqui ela já devolve.

</details>

<details><summary>Resposta da prática</summary>

inactive: condição falsa. pending: verdadeira há menos tempo que o for. firing: verdadeira por todo o for.

</details>

**O que aprendemos**

- Inactive → pending (condição verdadeira) → firing (durou o for).
- O for filtra picos curtos.
- A métrica ALERTS lista os alertas pending e firing.

---

### 3. Logs em incidente, rápido

*Operação · 20 min · kubernetes*

**Objetivo:** Filtrar logs de um pod no terminal sem se afogar.

**Explicação**

No incidente, log é para responder uma pergunta, não para ler tudo. Limite pelo tempo (--since), pelo tamanho (--tail) e filtre pelo que interessa. Para histórico mais longo ou vários pods, o Loki é melhor.

**Faça como eu fiz**

1. Os 500 dos últimos 10 minutos na borda:
   ```
   kubectl -n balcao logs deploy/balcao-borda --since=10m | Select-String "status=500"
   ```
   <br>*Por quê:* --since corta pelo tempo; deploy/balcao-borda escolhe o pod do Deployment sozinho; Select-String é o grep do PowerShell.
2. Acompanhar ao vivo as últimas 20 linhas da API (Ctrl+C para sair):
   ```
   kubectl -n balcao logs -l app=balcao-api --tail=20 -f
   ```
   <br>*Por quê:* -f segue o log como tail -f. Com 2 réplicas, -l app=balcao-api pega as duas.
3. Contar linhas, sem ler:
   ```
   (kubectl -n balcao logs deploy/balcao-borda --since=10m | Select-String "status=500").Count
   ```
   <br>*Por quê:* .Count conta. Contar antes de ler mostra o tamanho do problema.
4. Escreva qual comando você usaria primeiro num incidente real e por quê.
   <br>*Por quê:* Resposta boa: contar e quebrar por tipo antes de ler linha por linha.

**O que você deve ver:** Nenhuma linha em dia calmo; muitas durante o incidente "Erro 500".

**Travei aqui (erros comuns)**

- kubectl logs sem --since nem --tail num pod antigo: despeja horas de log no terminal.

**Desafio** (conferido pelo terminal do console)

Mostre as últimas 50 linhas do mongo-proxy dos últimos 30 minutos.

<details><summary>Solução</summary>

`kubectl -n balcao logs deploy/mongo-proxy --since=30m --tail=50`

--since limita o tempo; --tail limita o tamanho.

</details>

**Exercício**

No incidente, qual comando de log usar primeiro?

- Um recorte curto e filtrado: --since=10m e Select-String no que interessa.
- kubectl logs sem opção nenhuma, para não perder nada.
- Reiniciar o pod e ler o log novo.

<details><summary>Resposta comentada</summary>

- ✅ **Um recorte curto e filtrado: --since=10m e Select-String no que interessa.** Isso. Log no incidente responde uma pergunta; ler tudo afoga.
- ❌ **kubectl logs sem opção nenhuma, para não perder nada.** Traz milhares de linhas e esconde a que importa.
- ❌ **Reiniciar o pod e ler o log novo.** Reiniciar apaga a evidência e pode esconder a causa.

</details>

**O que aprendemos**

- Limite pelo tempo (--since), tamanho (--tail) e texto (Select-String).
- -f acompanha ao vivo; Ctrl+C sai.
- Para histórico longo ou vários pods, o Loki é melhor.

---

### 4. Recursos por container

*Operação · 15 min · docker*

**Objetivo:** Achar o container que mais gasta CPU e memória.

**Explicação**

docker stats mostra CPU, memória, rede e disco de cada container agora. No Docker Desktop, o cAdvisor só vê a raiz; por isso o consumo por container no homelab vem do Zabbix (template Docker) e do próprio docker stats.

**Faça como eu fiz**

1. No terminal, uma foto do momento:
   ```
   docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"
   ```
   <br>*Por quê:* --no-stream tira uma leitura e sai. Sem ele, fica atualizando.
2. Quem é o maior consumidor de CPU? E de memória?
   <br>*Por quê:* CPU acima de 100% é possível: 100% = um núcleo inteiro.
3. Confirme no Portainer → Containers → Stats.
   <br>*Por quê:* O Portainer mostra o mesmo dado em gráfico, por container.

**O que você deve ver:** O Mongo do Balcão, o Prometheus e o Zabbix entre os primeiros. Os pods do Kubernetes aparecem com nomes k8s_….

**Travei aqui (erros comuns)**

- Comparar MemUsage com o limite errado: a segunda coluna (LIMIT) é o teto do container, não da máquina.

**Desafio** (conferido pelo terminal do console)

Tire uma foto do consumo só dos contêineres do Prometheus e do Grafana.

<details><summary>Solução</summary>

`docker stats --no-stream homelab-cockpit-prometheus-1 homelab-cockpit-grafana-1`

Passar os nomes limita a foto a eles.

</details>

**Exercício**

docker stats mostra um container com 180% de CPU. Isso é possível?

- Sim: 100% é um núcleo; 180% é quase dois núcleos inteiros.
- Não, é erro de leitura.
- Sim, mas só se o container travou.

<details><summary>Resposta comentada</summary>

- ✅ **Sim: 100% é um núcleo; 180% é quase dois núcleos inteiros.** Isso. A porcentagem é relativa a um núcleo.
- ❌ **Não, é erro de leitura.** É normal em máquina com vários núcleos.
- ❌ **Sim, mas só se o container travou.** Uso alto não quer dizer travado: pode ser trabalho legítimo.

</details>

**O que aprendemos**

- docker stats --no-stream tira uma foto do momento.
- --format escolhe as colunas.
- Os pods do Kubernetes aparecem como containers k8s_….

---

### 5. Pós-mortem em 10 linhas

*Operação · 15 min · grafana*

**Objetivo:** Escrever o pós-mortem do último incidente que você resolveu, sem culpados.

**Explicação**

Pós-mortem é o registro do que aconteceu e do que muda para não repetir. A regra é ser sem culpa (blameless): o problema é o sistema que deixou a falha acontecer, não a pessoa. As ações precisam ter dono e data.

**Faça como eu fiz**

1. Resumo em uma frase: o que o cliente sentiu e por quanto tempo.
2. Linha do tempo: início, detecção, diagnóstico, mitigação, fim.
   <br>*Por quê:* O intervalo entre início e detecção é o MTTD; entre início e fim, o MTTR.
3. Causa raiz e fatores que contribuíram.
   <br>*Por quê:* Pergunte "por quê?" até chegar em algo que dá para mudar (os 5 porquês).
4. O alerta pegou? Se não, por quê.
5. Duas ações, cada uma com dono e prazo.
   <br>*Por quê:* Ação vaga ("ter mais cuidado") não conta. Boa: "alerta de pool > 10 por 2 min, Ana, sexta".

**O que você deve ver:** Um texto de 10 linhas que outra pessoa entende sem ter estado lá.

**Travei aqui (erros comuns)**

- Parar no primeiro porquê ("o banco ficou lento").
- Ação sem dono.

**Desafio** (desafio)

Escreva o pós-mortem de um incidente que você resolveu no laboratório, nas 5 partes da aula.

<details><summary>Solução</summary>

`Resumo, linha do tempo, causa raiz, o alerta pegou?, duas ações com dono e prazo.`

Sem culpados: o que no sistema deixou acontecer.

</details>

**Exercício**

O que torna um pós-mortem "sem culpa" (blameless)?

- Ele procura a falha no sistema que permitiu o erro, não a pessoa que errou.
- Ele não cita nomes nem horários.
- Ele é escrito só pela gestão.

<details><summary>Resposta comentada</summary>

- ✅ **Ele procura a falha no sistema que permitiu o erro, não a pessoa que errou.** Isso. Assim as pessoas contam o que houve de verdade e o sistema melhora.
- ❌ **Ele não cita nomes nem horários.** Horários são essenciais. Não ter culpado não é esconder fatos.
- ❌ **Ele é escrito só pela gestão.** Quem participou do incidente é quem melhor escreve.

</details>

**O que aprendemos**

- Pós-mortem registra o que aconteceu e o que muda.
- Linha do tempo: início, detecção, diagnóstico, mitigação, fim.
- Toda ação precisa de dono e prazo.

---

### 6. Triagem em 5 minutos: RED e USE

*Diagnóstico · 15 min · prometheus*

**Objetivo:** Ter um roteiro fixo para os primeiros minutos de qualquer incidente.

**Explicação**

RED olha o serviço de fora: Rate (tráfego), Errors, Duration (latência). USE olha cada recurso: Utilization, Saturation, Errors. Começa pelo RED (o cliente está sofrendo?) e desce para o USE (qual recurso acabou?). Com roteiro, você não fica perdido olhando 30 painéis.

**Faça como eu fiz**

1. RED do Balcão: tráfego, % de erro e p95.
   <br>*Por quê:* Responde: tem incidente? Quão grande?
2. USE da máquina: CPU, memória e disco do notebook.
   ```
   100*(1-avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))
   ```
   <br>*Por quê:* O notebook tem 2 núcleos: CPU alta afeta tudo ao mesmo tempo.
3. USE do banco: conexões abertas no Mongo do laboratório e se ele está de pé.
   ```
   max(mongodb_ss_connections{job="k8s-balcao-mongodb",conn_type="current"})
   ```
   <br>*Por quê:* Conexões subindo sem o tráfego subir = consultas demorando para devolver a conexão.
4. Alvos fora do Prometheus:
   ```
   count(up == 0) or vector(0)
   ```
   <br>*Por quê:* Monitor caído é ponto cego: confira antes de confiar nos painéis.
5. Escreva o roteiro em 6 linhas num arquivo seu (lab\runbooks\triagem.md).
   <br>*Por quê:* Esse arquivo vira o começo de todo runbook.

**O que você deve ver:** Um roteiro curto que você consegue repetir de cabeça.

**Travei aqui (erros comuns)**

- Pular o RED e mergulhar no recurso que você conhece melhor.

**Desafio** (desafio)

Rode o seu roteiro de triagem com o relógio: quanto tempo levou do primeiro ao último passo?

<details><summary>Solução</summary>

`Abaixo de 5 minutos é o alvo. Se passou, corte o passo que menos ajudou.`

Roteiro bom é curto o bastante para fazer de cabeça.

</details>

**Exercício**

Por onde começar a triagem: RED ou USE?

- Pelo RED (o cliente está sofrendo?) e depois descer ao USE (qual recurso acabou?).
- Pelo USE, porque a causa está sempre na máquina.
- Tanto faz, desde que olhe 30 painéis.

<details><summary>Resposta comentada</summary>

- ✅ **Pelo RED (o cliente está sofrendo?) e depois descer ao USE (qual recurso acabou?).** Isso. Primeiro o impacto, depois a causa.
- ❌ **Pelo USE, porque a causa está sempre na máquina.** Nem sempre é a máquina; e sem saber o impacto você não sabe a urgência.
- ❌ **Tanto faz, desde que olhe 30 painéis.** O objetivo do roteiro é justamente não ficar perdido em 30 painéis.

</details>

**O que aprendemos**

- RED: Rate, Errors, Duration (o serviço visto de fora).
- USE: Utilization, Saturation, Errors (cada recurso).
- Um roteiro fixo de 6 linhas tira o pânico dos primeiros minutos.

---

### 7. Quem está no banco agora

*Diagnóstico · 15 min · mongodb*

**Objetivo:** Ver as conexões e as operações em andamento no MongoDB.

**Explicação**

Cada cliente do Mongo abre conexões; cada pedido vira uma operação. currentOp mostra o que está rodando agora e há quanto tempo. Operação parada há segundos num sistema de milissegundos é o sinal de problema: consulta sem índice, lock ou rede lenta até o banco.

**Faça como eu fiz**

1. Quantas conexões o Mongo do laboratório tem:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.serverStatus().connections"
   ```
   <br>*Por quê:* current = abertas agora; available = quantas ainda cabem. O kubectl exec roda o mongosh dentro do pod do banco.
2. As operações em andamento:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.currentOp({active:true}).inprog.filter(o=>o.ns).map(o=>[o.op,o.ns,o.secs_running])"
   ```
   <br>*Por quê:* secs_running = há quanto tempo. Em dia calmo, quase nada aparece: as operações terminam em milissegundos.
3. O mesmo número pelo Prometheus:
   ```
   mongodb_ss_connections{job="k8s-balcao-mongodb",conn_type="current"}
   ```
   <br>*Por quê:* O exportador do Mongo traduz o serverStatus em métricas.
4. Responda: se as conexões sobem e o tráfego não, o que isso indica?

**O que você deve ver:** Algumas conexões abertas (as das 2 réplicas da API e a do exportador) e nenhuma operação longa.

**Travei aqui (erros comuns)**

- Matar operação com db.killOp sem saber o que ela faz.

**Desafio** (conferido pelo terminal do console)

Pelo mongosh, liste as coleções do banco BalcaoLab.

<details><summary>Solução</summary>

```
kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.getCollectionNames()"
```

Cada coleção é uma “tabela”: Users, Customers, Messages, AuditLogs…

</details>

**Exercício**

As conexões com o Mongo sobem e o tráfego não. O que isso indica?

- Operações estão demorando e prendendo conexões: banco lento, lock ou rede lenta até ele.
- Mais clientes usando o app.
- Está tudo normal.

<details><summary>Resposta comentada</summary>

- ✅ **Operações estão demorando e prendendo conexões: banco lento, lock ou rede lenta até ele.** Isso. Mesmo tráfego com mais conexões abertas quer dizer que cada uma fica presa mais tempo.
- ❌ **Mais clientes usando o app.** Mais clientes apareceriam como mais tráfego.
- ❌ **Está tudo normal.** Conexões subindo sem motivo são um aviso precoce.

</details>

<details><summary>Resposta da prática</summary>

Cada pedido segura a conexão por mais tempo: o banco (ou o caminho até ele) ficou lento.

</details>

**O que aprendemos**

- serverStatus().connections mostra as conexões abertas.
- currentOp mostra o que roda agora e há quantos segundos.
- Operação de segundos num sistema de milissegundos é o sinal.

---

### 8. A consulta sem índice

*Avançado · 20 min · mongodb*

**Objetivo:** Provar com explain que uma consulta lê a coleção inteira e resolver com um índice.

**Explicação**

Sem um índice que sirva, o Mongo lê documento por documento para achar os que servem: a coleção inteira (COLLSCAN) ou, como aqui, andando pelo índice de data e conferindo um por um. Com o índice certo, vai direto neles. explain("executionStats") mostra o plano e quantos documentos foram lidos (totalDocsExamined) para devolver quantos (nReturned). Ler mil para devolver 20 é o sinal.

**Faça como eu fiz**

1. A coleção de auditoria (uma linha por requisição) e os índices que ela tem:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "[db.AuditLogs.countDocuments(), db.AuditLogs.getIndexes().map(i=>i.name)]"
   ```
   <br>*Por quê:* Ela cresce ~1 documento por requisição. Há índice por data (Timestamp_-1, e ttl_7dias, que apaga o que passa de 7 dias) e por CorrelationId, mas não por usuário.
2. As últimas 20 requisições da operadora do lab, com o plano:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "var id=String(db.Users.findOne({Email:'operadora@balcao-lab.local'})._id); var s=db.AuditLogs.find({UserId:id}).sort({Timestamp:-1}).limit(20).explain('executionStats').executionStats; [s.nReturned, s.totalDocsExamined, s.executionTimeMillis]"
   ```
   <br>*Por quê:* O primeiro comando acha o id dela na coleção Users; o resto pede as 20 últimas linhas de auditoria dela. Compare os dois números: devolvidos (nReturned) e lidos (totalDocsExamined). Lê perto de mil para devolver 20.
3. Crie o índice que atende o filtro e a ordenação:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.AuditLogs.createIndex({UserId:1, Timestamp:-1}, {name:'treino_usuario'})"
   ```
   <br>*Por quê:* A ordem importa: primeiro o campo do filtro (UserId), depois o da ordenação (Timestamp, decrescente).
4. Rode o explain de novo (o mesmo comando de antes).
   <br>*Por quê:* Agora lidos = devolvidos (20 e 20): o índice leva direto aos documentos dela, já na ordem certa. Índice custa um pouco na escrita e no disco; aqui vale muito.
5. Para refazer o treino depois:
   ```
   kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.AuditLogs.dropIndex('treino_usuario')"
   ```

**O que você deve ver:** totalDocsExamined caindo de perto de mil para 20 depois do índice.

**Travei aqui (erros comuns)**

- Índice com a ordem dos campos trocada: ele existe, mas não atende a ordenação.
- Criar índice para toda consulta: cada índice deixa a escrita mais cara.

**Desafio** (conferido pelo terminal do console)

Mostre o plano (explain) da busca de um usuário por e-mail na coleção Users.

<details><summary>Solução</summary>

```
kubectl exec -n balcao mongodb-0 -- mongosh BalcaoLab --quiet --eval "db.Users.find({Email:'operadora@balcao-lab.local'}).explain('executionStats').executionStats.totalDocsExamined"
```

Com índice em Email, examina 1 para devolver 1.

</details>

**Exercício**

O explain mostra nReturned 20 e totalDocsExamined perto de 1000. O que fazer?

- Criar um índice que sirva ao filtro e à ordenação ({UserId:1, Timestamp:-1}).
- Aumentar a memória do Mongo.
- Diminuir o limit para 10.

<details><summary>Resposta comentada</summary>

- ✅ **Criar um índice que sirva ao filtro e à ordenação ({UserId:1, Timestamp:-1}).** Isso. Com o índice certo, o banco vai direto nos 20.
- ❌ **Aumentar a memória do Mongo.** Ajuda pouco: ele continuaria lendo mil documentos para devolver 20.
- ❌ **Diminuir o limit para 10.** Muda o que você pede, não resolve como o banco procura.

</details>

<details><summary>Resposta da prática</summary>

Índice composto {UserId: 1, Timestamp: -1}: filtro primeiro, ordenação depois.

</details>

**O que aprendemos**

- explain("executionStats") mostra o plano e quanto foi lido.
- Ler muito mais do que devolve é o sinal de índice faltando.
- O índice certo segue o filtro e depois a ordenação.

---

### 9. Runbook para o erro 500

*Avançado · 25 min · grafana*

**Objetivo:** Escrever o runbook que qualquer pessoa de plantão seguiria às 3 da manhã.

**Explicação**

Runbook é a receita para um alerta: o que significa, como confirmar, como mitigar, quando escalar. Bom runbook é curto, tem comando pronto para copiar e começa pela mitigação. Todo alerta deveria apontar para um (anotação runbook_url).

**Faça como eu fiz**

1. Crie C:\homelab-sre\lab\runbooks\BalcaoErros5xx.md com 5 seções: Significado, Impacto, Confirmar, Mitigar, Escalar.
2. Em Confirmar, cole as consultas: % de erro, quebra por rota e o log logfmt dos 5xx.
   <br>*Por quê:* Quem está de plantão não precisa lembrar PromQL: copia e cola.
3. Em Mitigar, ponha os passos em ordem do mais seguro para o mais arriscado.
   <br>*Por quê:* Ex.: voltar a versão anterior (kubectl rollout undo) → reiniciar os pods (kubectl rollout restart) → escalar réplicas.
4. Teste o runbook: ligue o incidente "Erro 500" e resolva lendo só o arquivo.
   <br>*Por quê:* Se você precisou de algo que não estava escrito, acrescente.
5. Acrescente na regra BalcaoErros5xx (rules.yml) uma anotação apontando para o arquivo e recarregue.
   ```
   annotations:
  runbook_url: "file:///C:/homelab-sre/lab/runbooks/BalcaoErros5xx.md"
   ```
   <br>*Por quê:* annotations: runbook_url aparece no alerta e, com Alertmanager, na notificação.

**O que você deve ver:** Um arquivo que resolveu o incidente sem você pensar.

**Travei aqui (erros comuns)**

- Runbook que explica teoria em vez de dar o comando.

**Desafio** (desafio)

Escreva o runbook do alerta BalcaoLatenciaAlta nas 5 seções.

<details><summary>Solução</summary>

```
Significado, Impacto, Confirmar (p95 por rota, log de lentidão da borda), Mitigar (proxy, réplicas), Escalar.
```

Mesmo formato; para lentidão, o primeiro suspeito é o caminho até o banco.

</details>

**Exercício**

Por que o runbook começa pela mitigação e não pela causa?

- Porque às 3 da manhã a prioridade é o cliente voltar a ser atendido; a causa raiz vem depois.
- Porque a causa nunca é descoberta.
- Porque a ordem não importa.

<details><summary>Resposta comentada</summary>

- ✅ **Porque às 3 da manhã a prioridade é o cliente voltar a ser atendido; a causa raiz vem depois.** Isso. Mitigar primeiro, investigar com calma depois.
- ❌ **Porque a causa nunca é descoberta.** A causa é descoberta, só que normalmente depois que o cliente já está bem.
- ❌ **Porque a ordem não importa.** Importa muito: o tempo do cliente sofrendo é o que mais conta.

</details>

**O que aprendemos**

- Runbook: Significado, Impacto, Confirmar, Mitigar, Escalar.
- Comandos prontos para copiar, do mais seguro ao mais arriscado.
- A anotação runbook_url liga o alerta ao arquivo.

---

### 10. Comando do incidente: comunicação

*Avançado · 15 min · grafana*

**Objetivo:** Comunicar um incidente com clareza: quem faz o quê e o que dizer para quem não é técnico.

**Explicação**

Em incidente grande, alguém coordena (incident commander) e não mexe no teclado; outro investiga; outro comunica. A comunicação segue um ritmo fixo (ex.: a cada 15 min), mesmo sem novidade, e diz impacto, o que já se sabe e o próximo horário de atualização.

**Faça como eu fiz**

1. Escreva o primeiro aviso do incidente "O app está lento" para o time de atendimento.
   <br>*Por quê:* Modelo: "Estamos investigando lentidão no app desde 14h10. Abrir campanhas e o chat pode demorar até 10 s. Próxima atualização às 14h30."
2. Escreva a atualização de quando você achou a causa e mitigou.
   <br>*Por quê:* Diga o que mudou para o cliente, não o detalhe técnico.
3. Escreva o aviso de encerramento, com o horário de fim e a promessa do pós-mortem.
4. Liste os três papéis (comando, investigação, comunicação) e diga qual você faria sozinho num time de dois.
   <br>*Por quê:* Com duas pessoas: uma investiga, a outra comanda e comunica.

**O que você deve ver:** Três mensagens curtas que um gerente entende sem perguntar nada.

**Travei aqui (erros comuns)**

- Ficar em silêncio até resolver.
- Prometer horário de solução.

**Desafio** (desafio)

Escreva as três mensagens (início, causa, fim) para o incidente “A API reinicia sem parar”.

<details><summary>Solução</summary>

```
Impacto, o que já se sabe, próxima atualização; depois causa e mitigação; depois fim e promessa do pós-mortem.
```

O ritmo fixo de atualização acalma quem espera.

</details>

**Exercício**

Num incidente grande, o que faz o incident commander?

- Coordena: decide prioridades, distribui tarefas e garante a comunicação, sem mexer no teclado.
- É quem digita os comandos mais difíceis.
- É o chefe que decide quem foi o culpado.

<details><summary>Resposta comentada</summary>

- ✅ **Coordena: decide prioridades, distribui tarefas e garante a comunicação, sem mexer no teclado.** Isso. Quem coordena e investiga ao mesmo tempo perde a visão geral.
- ❌ **É quem digita os comandos mais difíceis.** Esse é o papel de quem investiga.
- ❌ **É o chefe que decide quem foi o culpado.** Culpa não é assunto de incidente nem de pós-mortem.

</details>

**O que aprendemos**

- Três papéis: comando, investigação e comunicação.
- Atualizações em ritmo fixo, mesmo sem novidade.
- Aviso bom: impacto, o que se sabe e quando vem a próxima atualização.

---

### 11. Game day: quebrar de propósito, com hipótese

*Especialista · 30 min · prometheus*

**Objetivo:** Testar a confiabilidade como experimento: hipótese, falha controlada, medição e conclusão.

**Explicação**

Engenharia do caos não é quebrar por quebrar. Você escreve uma hipótese ("se o banco ficar lento por 3 min, o alerta dispara em até 2 min e o app não passa de 5% de erro"), injeta a falha com prazo e mede. Se a hipótese falha, você achou um ponto fraco antes do cliente.

**Faça como eu fiz**

1. Escreva a hipótese com números: o que vai acontecer, em quanto tempo, e qual o limite aceitável.
2. Confira o estado das falhas antes:
   ```
   curl.exe -u aluno:SENHA http://localhost:8090/atlas-api/falhas
   ```
   <br>*Por quê:* Garante que nada está ligado. A atlas-api é quem liga e desliga as falhas do laboratório.
3. Ligue a lentidão entre a API e o banco por 3 minutos e anote a hora:
   ```
   curl.exe -u aluno:SENHA -X POST "http://localhost:8090/atlas-api/falhas/balcao:lento?secs=180"
   ```
   <br>*Por quê:* secs=180 desliga sozinho no fim. O prazo é a sua rede de segurança.
4. Meça: quando o p95 passou de 800 ms, quando o alerta foi para pending e firing, e o pico de 5xx.
   ```
   ALERTS{alertstate="firing"}
   ```
   <br>*Por quê:* ALERTS com alertstate mostra o momento exato.
5. Conclusão: a hipótese se confirmou? O que você muda (limiar, for, timeout, runbook)?
   <br>*Por quê:* O resultado vira ação, como num pós-mortem, só que sem cliente afetado.

**O que você deve ver:** Uma tabela hipótese × medido e uma ação concreta.

**Travei aqui (erros comuns)**

- Ligar falha sem prazo.
- Não escrever a hipótese antes: sem ela, qualquer resultado parece aceitável.

**Desafio** (desafio)

Escreva a hipótese e meça um game day com outra falha: o banco inalcançável por 2 minutos.

<details><summary>Solução</summary>

```
Hipótese com números (ex.: alerta em até 2 min, 5xx acima de 50%), falha balcao:banco com secs=120, tabela hipótese × medido.
```

Outra falha, mesmo método: hipótese, falha com prazo, medição, conclusão.

</details>

**Exercício**

O que separa um game day de "quebrar por quebrar"?

- Uma hipótese com números escrita antes, falha com prazo e medição do resultado.
- Ser feito em produção.
- Quebrar sem avisar ninguém.

<details><summary>Resposta comentada</summary>

- ✅ **Uma hipótese com números escrita antes, falha com prazo e medição do resultado.** Isso. É um experimento: se a hipótese falha, você achou um ponto fraco antes do cliente.
- ❌ **Ser feito em produção.** Pode ser em qualquer ambiente; o que define é o método.
- ❌ **Quebrar sem avisar ninguém.** Game day é combinado; surpresa sem controle é só incidente.

</details>

**O que aprendemos**

- Hipótese: o que acontece, em quanto tempo, qual o limite aceitável.
- Falha controlada e com prazo.
- Hipótese × medido gera uma ação concreta.

---

### 12. MTTD e MTTR com números

*Especialista · 20 min · prometheus*

**Objetivo:** Medir quanto tempo leva para perceber e para resolver, e achar onde o tempo vai.

**Explicação**

MTTD (tempo para detectar) e MTTR (tempo para restaurar) resumem a resposta a incidentes. Diminuir MTTD é alerta melhor; diminuir MTTR é runbook, painel e treino. Medir separa o que melhora de verdade do que só parece.

**Faça como eu fiz**

1. No Atlas, vá em Progresso e pegue o tempo dos seus últimos incidentes.
   <br>*Por quê:* O histórico guarda o tempo de cada um, se foi sozinho ou com guia, e as dicas usadas.
2. Para um deles, ache no Prometheus quando o sinal começou e quando o alerta disparou:
   ```
   ALERTS_FOR_STATE
   ```
   <br>*Por quê:* ALERTS_FOR_STATE guarda o momento em que o alerta entrou em pending.
3. Calcule MTTD (início → alerta) e MTTR (início → fim).
4. Onde foi o maior pedaço do tempo: perceber, achar a causa ou corrigir?
   <br>*Por quê:* Isso diz o que treinar: alertas, investigação ou comandos.

**O que você deve ver:** Dois números por incidente e uma frase sobre onde melhorar.

**Travei aqui (erros comuns)**

- Medir só o tempo de correção e ignorar o tempo até alguém perceber.

**Desafio** (desafio)

Calcule MTTD e MTTR do seu último incidente com modo guiado e compare com um sem guia.

<details><summary>Solução</summary>

`Tempo até perceber e tempo até resolver dos dois; onde o guia economizou tempo.`

Comparar dois casos mostra onde o treino ajuda.

</details>

**Exercício**

O alerta tocou 9 minutos depois do problema começar. Que número é esse?

- O tempo para detectar (MTTD).
- O tempo para restaurar (MTTR).
- O error budget.

<details><summary>Resposta comentada</summary>

- ✅ **O tempo para detectar (MTTD).** Isso. Diminuir MTTD é ter alerta melhor.
- ❌ **O tempo para restaurar (MTTR).** MTTR vai do início até o serviço voltar.
- ❌ **O error budget.** Budget é a margem de erro do SLO, não um tempo.

</details>

**O que aprendemos**

- MTTD: início → detecção. MTTR: início → serviço restaurado.
- MTTD melhora com alerta; MTTR com runbook, painel e treino.
- Medir mostra onde o tempo realmente vai.

---

## Projeto final: incidentes desta área

Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.

- **Clientes vendo “Erro interno”** (nível 1, até 12 min) · [ver em incidentes.md](incidentes.md#clientes-vendo-erro-interno)
- **O app saiu do ar** (nível 1, até 10 min) · [ver em incidentes.md](incidentes.md#o-app-saiu-do-ar)
- **O app ficou lento** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-app-ficou-lento)
- **Tudo trava e depois dá erro** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#tudo-trava-e-depois-dá-erro)
- **A versão nova não chega** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#a-versão-nova-não-chega)
- **O monitor do Mongo sumiu** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-monitor-do-mongo-sumiu)
- **Ninguém foi avisado** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#ninguém-foi-avisado)
- **Alguém mexeu na mão** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#alguém-mexeu-na-mão)
- **A API reinicia sem parar** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#a-api-reinicia-sem-parar)
- **Lento e com erro ao mesmo tempo** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#lento-e-com-erro-ao-mesmo-tempo)
