# Curso 1: Comece do zero: servidor, rede, HTTP e terminal

O básico para quem nunca mexeu com servidor: o laboratório, IP e porta, HTTP, linha de comando, contêiner, métrica e log.

**Meta:** Entender o laboratório e usar o terminal sem medo: saber o que é IP, porta, código HTTP, processo, contêiner, métrica, log e alerta.

[← todos os cursos](README.md) · 6 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [O laboratório: um app de verdade, rodando aqui](#1-o-laboratório-um-app-de-verdade-rodando-aqui)
2. [Rede: endereço IP e porta](#2-rede-endereço-ip-e-porta)
3. [HTTP: pedido, resposta e os códigos 200, 401, 404 e 500](#3-http-pedido-resposta-e-os-códigos-200-401-404-e-500)
4. [A linha de comando sem medo](#4-a-linha-de-comando-sem-medo)
5. [Processo, serviço e contêiner](#5-processo-serviço-e-contêiner)
6. [Como se descobre que algo quebrou: métrica, log e alerta](#6-como-se-descobre-que-algo-quebrou-métrica-log-e-alerta)

---

### 1. O laboratório: um app de verdade, rodando aqui

*Fundamentos · 10 min · kubernetes*

**Objetivo:** Saber o que é este laboratório, o que é o Balcão e por onde passa cada pedido de um cliente.

**Explicação**

Um servidor é um computador que fica ligado o tempo todo rodando programas para outras pessoas. Aqui, o servidor é o seu próprio computador, com Docker Desktop. Nele roda o Balcão, um app de atendimento: operadoras conversam com clientes pelo celular. Duas operadoras e 16 clientes de mentira usam o app sem parar, então tudo o que você vê nos gráficos é tráfego real. Quem liga e cuida dos programas é o Kubernetes.

**Faça como eu fiz**

1. Abra a aba Monitoramento (no topo da página) e ache os números do Balcão Lab: requisições por segundo, tempo de resposta e erros.
   <br>*Por quê:* Esses três números dizem, num olhar, se os clientes estão sendo bem atendidos.
2. Abra o cartão “primeira vez aqui?” na aba Início e leia o caminho de cada pedido: cliente → borda → API → proxy → banco.
   <br>*Por quê:* Todo problema acontece em algum ponto desse caminho. Investigar é andar por ele até achar onde.
3. Abra o terminal do Atlas (›_ no fim do menu) e liste os programas do laboratório:
   ```
   kubectl -n balcao get pods
   ```
   <br>*Por quê:* Cada linha é um pedaço do caminho: balcao-borda é a porta de entrada, balcao-api é o app (2 cópias), mongo-proxy é o cano até o banco e mongodb-0 é o banco.
4. Ache na lista quem é a porta de entrada, quem é o app e quem é o banco.
   <br>*Por quê:* Os nomes seguem o caminho do pedido. Os outros (carga, semente, minio, exporter) são ajudantes do laboratório.

**O que você deve ver:** Uma lista com balcao-borda, duas linhas balcao-api, mongo-proxy e mongodb-0, todos Running.

**Travei aqui (erros comuns)**

- Rodar o comando com o kubectl apontando para outro cluster: confira com kubectl config current-context (deve ser docker-desktop).
- Esquecer o -n balcao: sem ele, o kubectl olha outra pasta e mostra outros pods (ou nenhum).

**Desafio** (conferido pelo terminal do console)

Liste só os deployments do laboratório (não os pods).

<details><summary>Solução</summary>

`kubectl -n balcao get deploy`

Deployment é a ordem “quero N cópias”; cada um cria e mantém os pods.

</details>

**Exercício**

Um cliente fez um pedido no app. Qual o caminho dele dentro do laboratório?

- Borda → API → proxy → banco.
- Banco → API → borda.
- Direto do celular para o banco.

<details><summary>Resposta comentada</summary>

- ✅ **Borda → API → proxy → banco.** Isso. Cada pedido entra pela borda, é atendido pela API, que busca os dados no banco passando pelo proxy.
- ❌ **Banco → API → borda.** Esse é o caminho da resposta voltando, não o do pedido chegando.
- ❌ **Direto do celular para o banco.** O app nunca fala direto com o banco: sempre passa pela API.

</details>

**O que aprendemos**

- O laboratório é um servidor rodando o Balcão com usuários simulados.
- Todo pedido passa por borda, API, proxy e banco.
- kubectl -n balcao get pods lista os programas do laboratório.

---

### 2. Rede: endereço IP e porta

*Fundamentos · 10 min · terminal*

**Objetivo:** Entender o que é um endereço IP, o que é uma porta e por que o endereço do homelab tem “:8090” no fim.

**Explicação**

Na rede, cada máquina tem um endereço, o IP (o servidor é localhost). Numa mesma máquina rodam vários programas, e cada um atende numa porta, como os apartamentos de um prédio: o IP é o prédio, a porta é o apartamento. O Hub atende na porta 8090, o Grafana na 3000, o Prometheus na 9090. “localhost” quer dizer “esta própria máquina”.

**Faça como eu fiz**

1. No terminal do Atlas, veja o IP do servidor:
   ```
   ipconfig | findstr IPv4
   ```
   <br>*Por quê:* O ipconfig mostra a configuração de rede; o findstr filtra só as linhas com IPv4. Uma delas é localhost.
2. Teste se a porta do Hub está aberta:
   ```
   Test-NetConnection localhost -Port 8090
   ```
   <br>*Por quê:* TcpTestSucceeded: True quer dizer que há um programa atendendo nessa porta.
3. Agora uma porta onde ninguém atende:
   ```
   Test-NetConnection localhost -Port 9999
   ```
   <br>*Por quê:* Demora alguns segundos e dá False: o prédio existe, mas esse apartamento está vazio.
4. Teste a porta do Grafana usando localhost:
   ```
   Test-NetConnection localhost -Port 3000
   ```
   <br>*Por quê:* localhost é a mesma máquina. Dentro do servidor, localhost e localhost chegam no mesmo lugar.

**O que você deve ver:** True na 8090 e na 3000, False na 9999.

**Travei aqui (erros comuns)**

- Escrever o IP com vírgula ou espaço: são 4 números separados por ponto.
- Achar que False quer dizer que o servidor caiu: quer dizer só que ninguém atende naquela porta.

**Desafio** (conferido pelo terminal do console)

Teste se a porta do Prometheus está aberta no servidor.

<details><summary>Solução</summary>

`Test-NetConnection localhost -Port 9090`

O Prometheus atende na 9090; True quer dizer que há programa ouvindo.

</details>

**Exercício**

No endereço localhost:3000, o que é o 3000?

- A porta: qual programa, dentro daquela máquina, vai atender (aqui, o Grafana).
- A velocidade da rede.
- O número de usuários conectados.

<details><summary>Resposta comentada</summary>

- ✅ **A porta: qual programa, dentro daquela máquina, vai atender (aqui, o Grafana).** Isso. O IP é o prédio; a porta é o apartamento.
- ❌ **A velocidade da rede.** Velocidade não aparece no endereço.
- ❌ **O número de usuários conectados.** Não: é fixo e indica o programa, não quem está usando.

</details>

**O que aprendemos**

- IP é o endereço da máquina na rede.
- Porta é o “apartamento” de cada programa: 8090 Hub, 3000 Grafana, 9090 Prometheus.
- Test-NetConnection diz se alguém atende numa porta.

---

### 3. HTTP: pedido, resposta e os códigos 200, 401, 404 e 500

*Fundamentos · 15 min · terminal*

**Objetivo:** Fazer pedidos ao Balcão pelo terminal e ler o código de cada resposta.

**Explicação**

Apps e sites conversam por HTTP: o cliente faz um pedido (GET /health) e o servidor devolve uma resposta com um código de 3 dígitos. 2xx deu certo (200 OK). 4xx o pedido tinha um problema: 401 sem login, 404 o endereço não existe. 5xx o servidor errou (500). Incidente é quando os 5xx aparecem: o erro é nosso, não do cliente.

**Faça como eu fiz**

1. Pergunte ao Balcão se ele está bem (o -i mostra o código e os cabeçalhos):
   ```
   curl.exe -i http://localhost:30502/health
   ```
   <br>*Por quê:* A primeira linha da resposta tem o código: HTTP/1.1 200 OK. O resto é o corpo, em JSON.
2. Peça a lista de clientes sem estar logado:
   ```
   curl.exe -i http://localhost:30502/api/customers
   ```
   <br>*Por quê:* 401: o app recusou porque o pedido não trouxe login. É o app funcionando certo.
3. Peça um endereço que não existe:
   ```
   curl.exe -i http://localhost:30502/nao-existe
   ```
   <br>*Por quê:* 404: o endereço não existe. De novo, problema do pedido, não do servidor.
4. Só o código, sem o resto:
   ```
   curl.exe -s -o nul -w "%{http_code}" http://localhost:30502/health
   ```
   <br>*Por quê:* -s silencia, -o nul joga o corpo fora, -w escreve só o código. É assim que scripts conferem se algo está no ar.

**O que você deve ver:** 200, depois 401, depois 404, e no fim só o número 200.

**Travei aqui (erros comuns)**

- Escrever curl sem .exe no PowerShell: chama outro comando, com outras opções.
- Achar que 401 e 404 são incidente: são respostas corretas para pedidos errados.

**Desafio** (conferido pelo terminal do console)

Mostre só o código HTTP da lista de clientes (/api/customers), sem o corpo.

<details><summary>Solução</summary>

`curl.exe -s -o nul -w "%{http_code}" http://localhost:30502/api/customers`

Sem login a resposta é 401: o -w escreve só o código.

</details>

**Exercício**

O app respondeu 500 para vários clientes. De quem é o problema?

- Do servidor: 5xx quer dizer que o erro é nosso.
- Dos clientes, que pediram errado.
- De ninguém: 500 quer dizer “tudo certo”.

<details><summary>Resposta comentada</summary>

- ✅ **Do servidor: 5xx quer dizer que o erro é nosso.** Isso. É exatamente o que vira incidente.
- ❌ **Dos clientes, que pediram errado.** Pedido errado daria 4xx (401, 404).
- ❌ **De ninguém: 500 quer dizer “tudo certo”.** Tudo certo é 2xx, como o 200.

</details>

**O que aprendemos**

- HTTP é pedido e resposta, com um código de 3 dígitos.
- 2xx deu certo, 4xx o pedido tinha problema, 5xx o servidor errou.
- curl.exe -i mostra o código; -w "%{http_code}" mostra só ele.

---

### 4. A linha de comando sem medo

*Fundamentos · 10 min · terminal*

**Objetivo:** Ler um comando (programa, parâmetros e valores) e usar os atalhos que poupam digitação.

**Explicação**

Um comando tem três partes: o programa (Get-Date), os parâmetros (-Format) e os valores ("HH:mm"). O terminal mostra o prompt (PS C:\...>) quando está pronto para o próximo. Tab completa nomes, as setas trazem comandos anteriores e Ctrl+C para o que está rodando. Errar um comando não quebra nada: no máximo aparece uma mensagem vermelha explicando.

**Faça como eu fiz**

1. Um comando simples:
   ```
   Get-Date
   ```
   <br>*Por quê:* Só o programa, sem parâmetros: mostra data e hora do servidor.
2. O mesmo, com um parâmetro e um valor:
   ```
   Get-Date -Format "HH:mm"
   ```
   <br>*Por quê:* -Format é o parâmetro; "HH:mm" é o valor dele. Aspas porque o valor tem símbolos.
3. Digite Get-Ser e aperte Tab duas ou três vezes.
   <br>*Por quê:* O Tab completa e alterna entre as opções que começam assim. Poupa digitação e evita erro de nome.
4. Um comando que não para sozinho; pare com Ctrl+C:
   ```
   ping -t localhost
   ```
   <br>*Por quê:* -t faz o ping repetir para sempre. Ctrl+C interrompe qualquer comando travado ou longo.
5. Aperte a seta para cima duas vezes: o comando de antes volta. Mude e rode de novo.
   <br>*Por quê:* As setas navegam no histórico. É o jeito mais rápido de repetir com uma pequena mudança.

**O que você deve ver:** A data, depois só a hora, o Tab completando, o ping parando no Ctrl+C e o histórico nas setas.

**Travei aqui (erros comuns)**

- Esquecer o espaço entre o comando e o parâmetro: Get-Date-Format vira um nome que não existe.
- Fechar o terminal para parar um comando: Ctrl+C basta.

**Desafio** (conferido pelo terminal do console)

Mostre só a data de hoje no formato dia/mês/ano.

<details><summary>Solução</summary>

`Get-Date -Format "dd/MM/yyyy"`

MM maiúsculo é mês; mm minúsculo seria minuto.

</details>

**Exercício**

No comando Get-Date -Format "HH:mm", o que é -Format?

- Um parâmetro: muda como o comando trabalha, e "HH:mm" é o valor dele.
- Outro comando, que roda depois.
- Um comentário.

<details><summary>Resposta comentada</summary>

- ✅ **Um parâmetro: muda como o comando trabalha, e "HH:mm" é o valor dele.** Isso: programa, parâmetro e valor.
- ❌ **Outro comando, que roda depois.** Comandos separados seriam ligados por ; ou |.
- ❌ **Um comentário.** Comentário no PowerShell começa com #.

</details>

**O que aprendemos**

- Comando = programa + parâmetros + valores.
- Tab completa, setas trazem o histórico, Ctrl+C para.
- Errar no terminal não quebra nada: a mensagem vermelha explica o erro.

---

### 5. Processo, serviço e contêiner

*Fundamentos · 10 min · docker*

**Objetivo:** Saber a diferença entre um programa rodando, um serviço do Windows, um contêiner e um pod.

**Explicação**

Todo programa aberto é um processo. Serviço é um processo que o Windows liga sozinho, sem ninguém logado (o SSH é um). Contêiner é um programa embalado com tudo de que precisa, que roda igual em qualquer máquina (o Grafana e o Prometheus rodam assim, no Docker). Pod é como o Kubernetes chama um ou mais contêineres que ele cuida juntos (o Balcão roda assim).

**Faça como eu fiz**

1. Os processos que mais usam memória:
   ```
   Get-Process | Sort-Object WS -Descending | Select-Object -First 5 Name, Id
   ```
   <br>*Por quê:* Cada linha é um programa rodando agora, com o número (Id) que o Windows deu a ele.
2. Um serviço: o cliente de DNS do Windows.
   ```
   Get-Service Dnscache
   ```
   <br>*Por quê:* Running e, se o servidor reiniciar, ele volta sozinho.
3. Os contêineres do Docker (as ferramentas de monitoramento):
   ```
   docker ps --format "table {{.Names}}\t{{.Status}}"
   ```
   <br>*Por quê:* Cada linha é um contêiner. Up quer dizer no ar, e há quanto tempo.
4. Os pods do Kubernetes (o Balcão):
   ```
   kubectl -n balcao get pods
   ```
   <br>*Por quê:* Pod é a unidade do Kubernetes. Se um pod morre, o Kubernetes cria outro no lugar.

**O que você deve ver:** Processos com nome e Id, o Dnscache Running, uma lista de contêineres Up e os pods do balcao Running.

**Travei aqui (erros comuns)**

- Achar que contêiner é uma máquina virtual: ele é bem mais leve e divide o sistema com os outros.
- Apagar um pod achando que some para sempre: o Kubernetes recria.

**Desafio** (conferido pelo terminal do console)

Liste os contêineres do Docker mostrando o nome e as portas.

<details><summary>Solução</summary>

`docker ps --format "table {{.Names}}\t{{.Ports}}"`

Com --format você escolhe as colunas.

</details>

**Exercício**

Você apagou um pod do balcao. O que acontece?

- O Kubernetes cria outro no lugar, porque cuida de manter o número pedido.
- O app some até alguém reinstalar.
- O servidor reinicia.

<details><summary>Resposta comentada</summary>

- ✅ **O Kubernetes cria outro no lugar, porque cuida de manter o número pedido.** Isso. É por isso que o Kubernetes é usado: ele repõe o que cai.
- ❌ **O app some até alguém reinstalar.** O Deployment guarda o que deve existir e recria.
- ❌ **O servidor reinicia.** Apagar um pod não mexe no servidor.

</details>

**O que aprendemos**

- Processo é um programa rodando; serviço é um processo que o Windows liga sozinho.
- Contêiner é um programa embalado; pod é como o Kubernetes agrupa contêineres.
- O Kubernetes repõe pods que morrem.

---

### 6. Como se descobre que algo quebrou: métrica, log e alerta

*Fundamentos · 15 min · prometheus*

**Objetivo:** Conhecer as três fontes que todo time de operação usa e onde cada uma fica neste laboratório.

**Explicação**

Métrica é um número medido de tempos em tempos (pedidos por segundo, tempo de resposta), guardado no Prometheus e desenhado no Grafana. Log é o texto que o programa escreve contando o que fez e o que deu errado, guardado no Loki. Alerta é uma regra que avisa quando uma métrica passa do limite por algum tempo. A métrica diz que algo está errado e quando; o log diz por quê.

**Faça como eu fiz**

1. Abra o Prometheus (porta 9090), aba Query, e veja quem está sendo medido:
   ```
   up
   ```
   <br>*Por quê:* Uma linha por coisa medida. 1 é “respondeu”, 0 é “não respondeu”.
2. Ainda no Prometheus, o tráfego do Balcão agora:
   ```
   sum(rate(balcao_http_requests_total[2m]))
   ```
   <br>*Por quê:* Pedidos por segundo. Perto de 1 em horário comercial.
3. Abra o Grafana (porta 3000), dashboard “Balcão Lab — do cliente ao banco”, e leia a primeira linha de painéis.
   <br>*Por quê:* Os mesmos números, em gráfico e com explicação em cada painel.
4. No Grafana, vá em Explore, escolha Loki e veja os logs do app:
   ```
   {namespace="balcao", app="balcao-api"}
   ```
   <br>*Por quê:* Cada linha é algo que a API escreveu: quem pediu, o quê, o código e quanto demorou.
5. Volte ao Prometheus e abra a página Alerts: são as regras que avisam.
   <br>*Por quê:* Verde (inactive) é tudo bem. Amarelo (pending) é “talvez”. Vermelho (firing) é “aconteceu”.

**O que você deve ver:** Os alvos com 1, um número perto de 1 req/s, os gráficos do dashboard, linhas de log chegando e as regras quase todas verdes.

**Travei aqui (erros comuns)**

- Procurar log no Prometheus: ele só guarda números. Log é no Loki (Grafana › Explore).
- Achar que alerta vermelho por um segundo é incidente: o alerta só fica vermelho depois de um tempo, de propósito.

**Desafio** (conferido pelo número no Prometheus/Loki)

No Prometheus, escreva você mesmo a consulta: quantas coisas estão sendo medidas e respondendo agora (up = 1)?

<details><summary>Solução</summary>

`count(up == 1)`

up == 1 filtra os que responderam; count conta as linhas.

</details>

**Exercício**

O tempo de resposta subiu às 14h. Onde descobrir o porquê?

- No log (Loki), olhando o que o app escreveu perto das 14h.
- Na métrica de novo, com outro gráfico.
- No alerta.

<details><summary>Resposta comentada</summary>

- ✅ **No log (Loki), olhando o que o app escreveu perto das 14h.** Isso. A métrica mostrou quando; o log mostra o porquê.
- ❌ **Na métrica de novo, com outro gráfico.** Ajuda a localizar, mas o porquê costuma estar no texto do log.
- ❌ **No alerta.** O alerta só avisa; ele não explica a causa.

</details>

**O que aprendemos**

- Métrica: números no tempo (Prometheus e Grafana).
- Log: o texto do programa (Loki, pelo Grafana › Explore).
- Alerta: regra que avisa quando um número passa do limite por um tempo.

---

