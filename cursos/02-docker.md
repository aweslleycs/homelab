# Curso 2: Docker na prática: do contêiner à sua imagem no Kubernetes

Imagem e contêiner, logs e exec, Dockerfile, volumes, rede, Compose e a ponte para o Kubernetes.

**Meta:** Empacotar um programa numa imagem sua, rodar, guardar dados, ligar contêineres e entregar a imagem ao Kubernetes.

[← todos os cursos](README.md) · 7 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Imagem e contêiner: o primeiro contêiner no ar](#1-imagem-e-contêiner-o-primeiro-contêiner-no-ar)
2. [Cuidar do contêiner: logs, exec, parar e apagar](#2-cuidar-do-contêiner-logs-exec-parar-e-apagar)
3. [Dockerfile: a sua primeira imagem](#3-dockerfile-a-sua-primeira-imagem)
#### Nível 2 · Operação

4. [Volumes: o dado que não morre com o contêiner](#4-volumes-o-dado-que-não-morre-com-o-contêiner)
5. [Rede: contêineres que se acham pelo nome](#5-rede-contêineres-que-se-acham-pelo-nome)
6. [Docker Compose: o app inteiro num comando](#6-docker-compose-o-app-inteiro-num-comando)
7. [A ponte: a sua imagem rodando no Kubernetes](#7-a-ponte-a-sua-imagem-rodando-no-kubernetes)

---

### 1. Imagem e contêiner: o primeiro contêiner no ar

*Fundamentos · 10 min · docker*

**Objetivo:** Entender a diferença entre imagem e contêiner e subir um site pronto (nginx) numa porta do servidor.

**Explicação**

Imagem é a receita congelada: o programa e tudo de que ele precisa, pronto para copiar. Contêiner é a receita em execução: um programa rodando a partir da imagem. Da mesma imagem saem quantos contêineres você quiser, como vários bolos da mesma receita. As imagens prontas ficam num depósito público, o Docker Hub, e o docker run baixa sozinho na primeira vez. O nginx é um servidor de sites: ótimo para treinar, porque responde no navegador.

**Faça como eu fiz**

1. Rode um contêiner que só fala “oi” e se apaga sozinho (--rm):
   ```
   docker run --rm alpine echo oi
   ```
   <br>*Por quê:* O Docker baixou a imagem alpine (um Linux mínimo), criou um contêiner, rodou o echo e apagou o contêiner. Tudo em segundos.
2. Veja as imagens que já estão no servidor:
   ```
   docker images
   ```
   <br>*Por quê:* Cada linha é uma receita guardada. O alpine acabou de chegar; as outras são das ferramentas do homelab.
3. Agora um contêiner que fica ligado: o nginx, em segundo plano (-d), com nome (--name) e a porta 18080 do servidor ligada à porta 80 dele (-p):
   ```
   docker run -d --name web1 -p 18080:80 nginx:alpine
   ```
   <br>*Por quê:* -p 18080:80 quer dizer “quem bater na porta 18080 do servidor cai na porta 80 do contêiner”. Sem -p, o site roda mas ninguém de fora alcança.
4. Peça a página do site:
   ```
   curl.exe -s http://localhost:18080
   ```
   <br>*Por quê:* Volta o HTML “Welcome to nginx!”. Abra também http://localhost:18080 no navegador do seu PC.
5. Veja o contêiner rodando:
   ```
   docker ps --filter name=web1
   ```
   <br>*Por quê:* STATUS Up mostra há quanto tempo ele está no ar; PORTS mostra a ligação 18080->80.

**O que você deve ver:** “oi” no primeiro comando, a lista de imagens, o HTML do nginx no curl e a linha do web1 com Up e 0.0.0.0:18080->80/tcp.

**Travei aqui (erros comuns)**

- Esquecer o -d: o terminal fica preso mostrando o log do nginx. Ctrl+C para (e o contêiner para junto).
- Inverter o -p (80:18080): o primeiro número é sempre a porta do servidor, o segundo a do contêiner.
- Usar um nome que já existe: o Docker recusa (“Conflict”). Escolha outro nome ou apague o antigo.

**Desafio** (conferido pelo terminal do console)

Suba outro nginx em segundo plano, com o nome web2, atendendo na porta 18081 do servidor.

<details><summary>Solução</summary>

`docker run -d --name web2 -p 18081:80 nginx:alpine`

Mesma imagem, outro contêiner: o nome e a porta do servidor têm que ser diferentes do web1.

</details>

**Exercício**

Você rodou docker run três vezes com a mesma imagem nginx:alpine. O que existe agora?

- Uma imagem e três contêineres.
- Três imagens e três contêineres.
- Uma imagem e um contêiner, que reiniciou três vezes.

<details><summary>Resposta comentada</summary>

- ✅ **Uma imagem e três contêineres.** Isso. A imagem é a receita; cada docker run cria um contêiner novo a partir dela.
- ❌ **Três imagens e três contêineres.** A imagem foi baixada uma vez só e é reaproveitada.
- ❌ **Uma imagem e um contêiner, que reiniciou três vezes.** Cada docker run cria um contêiner novo, com nome e vida próprios.

</details>

**O que aprendemos**

- Imagem é a receita congelada; contêiner é a receita rodando.
- docker run -d --name x -p servidor:contêiner imagem sobe em segundo plano com porta.
- docker ps lista os contêineres rodando; docker images, as imagens guardadas.

---

### 2. Cuidar do contêiner: logs, exec, parar e apagar

*Fundamentos · 10 min · docker*

**Objetivo:** Ler o log de um contêiner, entrar nele para olhar dentro e controlar o ciclo de vida (parar, ligar, apagar).

**Explicação**

Um contêiner tem vida: é criado, roda, pode ser parado, ligado de novo e apagado. Tudo o que o programa escreve na tela vira o log do contêiner (docker logs). O docker exec roda um comando lá dentro, como abrir uma janela para dentro da caixa. Parar (stop) guarda o contêiner desligado; apagar (rm) joga fora. O que estava só dentro do contêiner some junto, e é por isso que existem volumes (aula 4).

**Faça como eu fiz**

1. Gere uma visita e veja o log do web1:
   ```
   curl.exe -s -o nul http://localhost:18080; docker logs web1
   ```
   <br>*Por quê:* A última linha é a sua visita: o IP de quem pediu, o GET / e o código 200. É o mesmo tipo de log que o Loki guarda.
2. Só as 3 últimas linhas:
   ```
   docker logs --tail 3 web1
   ```
   <br>*Por quê:* --tail corta o começo. Em contêiner antigo o log é enorme; quase sempre você quer só o fim.
3. Entre no contêiner e liste a pasta do site:
   ```
   docker exec web1 ls /usr/share/nginx/html
   ```
   <br>*Por quê:* O comando rodou dentro do contêiner, que tem o próprio sistema de arquivos. O index.html está ali.
4. Pare, confira e ligue de novo:
   ```
   docker stop web1; docker ps -a --filter name=web1; docker start web1
   ```
   <br>*Por quê:* Parado ele aparece como Exited no ps -a (o -a mostra também os parados). O start liga o mesmo contêiner de volta.
5. Apague (o -f para e apaga de uma vez):
   ```
   docker rm -f web1
   ```
   <br>*Por quê:* Agora ele sumiu de vez. A imagem nginx:alpine continua guardada: dá para criar outro a qualquer hora.

**O que você deve ver:** Linhas de log com GET / 200, a lista com index.html, o web1 como Exited e depois Up, e por fim o nome web1 impresso pelo rm.

**Travei aqui (erros comuns)**

- Procurar o contêiner parado com docker ps: sem -a, só aparecem os que estão rodando.
- Achar que docker rm apaga a imagem: apaga só o contêiner. Imagem se apaga com docker rmi.
- Rodar docker exec num contêiner parado: ele precisa estar rodando.

**Desafio** (conferido pelo terminal do console)

Mostre só as 5 últimas linhas do log do contêiner web2.

<details><summary>Solução</summary>

`docker logs --tail 5 web2`

--tail N mostra só o fim do log; é o primeiro passo de qualquer investigação.

</details>

**Exercício**

O contêiner do site está dando erro. Qual o primeiro comando para entender o que houve?

- docker logs --tail 50 site: o fim do que o programa escreveu.
- docker rm -f site: apagar e criar de novo.
- docker images: ver se a imagem existe.

<details><summary>Resposta comentada</summary>

- ✅ **docker logs --tail 50 site: o fim do que o programa escreveu.** Isso. O log costuma dizer o erro com todas as letras.
- ❌ **docker rm -f site: apagar e criar de novo.** Apagar antes de olhar joga fora a pista. Primeiro o log.
- ❌ **docker images: ver se a imagem existe.** Se o contêiner rodou, a imagem existe. O que ele fez está no log.

</details>

**O que aprendemos**

- docker logs mostra tudo o que o programa escreveu; --tail corta o começo.
- docker exec roda um comando dentro de um contêiner que está rodando.
- stop desliga, start liga de novo, rm apaga o contêiner (a imagem fica).

---

### 3. Dockerfile: a sua primeira imagem

*Fundamentos · 15 min · docker*

**Objetivo:** Escrever um Dockerfile, construir uma imagem sua com docker build e rodar um contêiner a partir dela.

**Explicação**

O Dockerfile é a receita escrita, linha por linha. FROM diz de qual imagem você parte (aqui, o nginx). COPY põe os seus arquivos dentro. O docker build lê a receita e gera a imagem; a tag (-t nome:versão) é a etiqueta para achá-la depois. É assim que todo app vira contêiner, inclusive o Balcão: alguém escreveu um Dockerfile para ele.

**Faça como eu fiz**

1. Crie a pasta do curso e entre nela:
   ```
   mkdir C:\estudo-docker\site -Force; cd C:\estudo-docker\site
   ```
   <br>*Por quê:* Todo o curso acontece nessa pasta. O -Force não reclama se ela já existir.
2. Crie a página do seu site:
   ```
   '<h1>Meu primeiro site no Docker</h1>' | Set-Content index.html -Encoding utf8
   ```
   <br>*Por quê:* Um HTML de uma linha. O Set-Content grava o texto no arquivo.
3. Escreva o Dockerfile (o `n é uma quebra de linha no PowerShell):
   ```
   "FROM nginx:alpine`nCOPY index.html /usr/share/nginx/html/index.html" | Set-Content Dockerfile
   ```
   <br>*Por quê:* Duas linhas: parta do nginx e troque a página padrão pela sua.
4. Leia a receita que você escreveu:
   ```
   Get-Content Dockerfile
   ```
   <br>*Por quê:* Agora as duas linhas aparecem separadas, como num editor.
5. Construa a imagem com o nome meu-site e a versão 1 (o ponto final é “use esta pasta”):
   ```
   docker build -t meu-site:1 .
   ```
   <br>*Por quê:* O Docker segue cada linha da receita e termina com “naming to docker.io/library/meu-site:1”.
6. Rode e confira:
   ```
   docker run -d --name site -p 18082:80 meu-site:1; curl.exe -s http://localhost:18082
   ```
   <br>*Por quê:* Volta o seu <h1>. A imagem é sua: dá para rodar em qualquer máquina com Docker.

**O que você deve ver:** O build terminando sem erro, meu-site com a tag 1 em docker images e o seu <h1> no curl (e no navegador, em :18082).

**Travei aqui (erros comuns)**

- Esquecer o ponto no fim do docker build: ele precisa saber em qual pasta está a receita.
- Rodar o build fora da pasta site: “failed to read dockerfile”.
- Mudar o index.html e esperar que o contêiner mude sozinho: a imagem é congelada. Precisa de novo build (ou de volume, na aula 4).

**Desafio** (conferido pelo terminal do console)

Mude o index.html e construa a versão 2 da sua imagem (meu-site:2).

<details><summary>Solução</summary>

`docker build -t meu-site:2 .`

Versão nova, tag nova: a 1 continua guardada e dá para voltar a ela.

</details>

**Exercício**

Você mudou o index.html e rodou de novo o contêiner antigo, mas a página não mudou. Por quê?

- A imagem é congelada: precisa de um novo docker build para a mudança entrar.
- O navegador guardou a página antiga.
- O nginx só lê arquivos ao ligar o servidor.

<details><summary>Resposta comentada</summary>

- ✅ **A imagem é congelada: precisa de um novo docker build para a mudança entrar.** Isso. O COPY acontece no build; o contêiner só repete o que a imagem tem.
- ❌ **O navegador guardou a página antiga.** Pode acontecer, mas o curl também mostraria a versão antiga: o problema é a imagem.
- ❌ **O nginx só lê arquivos ao ligar o servidor.** O arquivo novo nem está dentro do contêiner: ficou na pasta do servidor.

</details>

**O que aprendemos**

- Dockerfile é a receita: FROM (de onde parte) e COPY (o que entra).
- docker build -t nome:versão . constrói a imagem a partir da pasta atual.
- Mudou o código, precisa de novo build e, de preferência, de uma versão nova na tag.

---

### 4. Volumes: o dado que não morre com o contêiner

*Operação · 15 min · docker*

**Objetivo:** Guardar dados fora do contêiner, com volume e com pasta do servidor, para que sobrevivam quando o contêiner é apagado.

**Explicação**

O contêiner é descartável: apagou, o que estava só dentro dele sumiu. Banco de dados não pode ser assim. Volume é uma gaveta do Docker, fora do contêiner, que você pendura num caminho lá dentro (-v nome:/caminho). Existe também a pasta do servidor pendurada direto (-v C:\pasta:/caminho): você muda o arquivo no servidor e o contêiner vê na hora, sem build. O mongodb-0 do laboratório usa a mesma ideia, com o disco que o Kubernetes dá a ele.

**Faça como eu fiz**

1. Crie um volume:
   ```
   docker volume create dados
   ```
   <br>*Por quê:* Uma gaveta vazia, com nome. docker volume ls lista todas.
2. Um contêiner escreve um bilhete na gaveta e é apagado logo depois (--rm):
   ```
   docker run --rm -v dados:/dados alpine sh -c "echo guardado > /dados/nota.txt"
   ```
   <br>*Por quê:* O contêiner morreu. O bilhete ficou no volume.
3. Outro contêiner, novinho, lê a mesma gaveta:
   ```
   docker run --rm -v dados:/dados alpine cat /dados/nota.txt
   ```
   <br>*Por quê:* Aparece “guardado”: o dado sobreviveu a um contêiner que nem existe mais.
4. Agora pendure a pasta do seu site num nginx:
   ```
   docker run -d --name site-vivo -p 18083:80 -v C:\estudo-docker\site:/usr/share/nginx/html nginx:alpine
   ```
   <br>*Por quê:* O nginx agora serve direto a pasta do servidor, em vez da página de dentro da imagem.
5. Mude a página e peça de novo, sem build:
   ```
   '<h1>Mudei sem build</h1>' | Set-Content index.html -Encoding utf8; curl.exe -s http://localhost:18083
   ```
   <br>*Por quê:* O texto novo aparece na hora. É assim que se desenvolve: muda o arquivo, recarrega.

**O que você deve ver:** “guardado” lido por um contêiner novo, e o “Mudei sem build” saindo na porta 18083.

**Travei aqui (erros comuns)**

- Esquecer o -v no segundo contêiner: ele nasce com a pasta /dados vazia.
- Achar que docker rm apaga o volume: não apaga. Volume se apaga com docker volume rm (ou docker compose down -v).
- Pendurar a pasta errada: o nginx mostra 403 ou 404 porque não achou index.html.

**Desafio** (conferido pelo terminal do console)

Com um contêiner novo e descartável, liste o que tem dentro do volume dados.

<details><summary>Solução</summary>

`docker run --rm -v dados:/dados alpine ls /dados`

O volume é pendurado em qualquer contêiner novo; o nota.txt continua lá.

</details>

**Exercício**

Por que o banco de dados num contêiner precisa de volume?

- Porque, sem volume, apagar ou recriar o contêiner apaga os dados junto.
- Porque o volume deixa o banco mais rápido.
- Porque sem volume o banco não liga.

<details><summary>Resposta comentada</summary>

- ✅ **Porque, sem volume, apagar ou recriar o contêiner apaga os dados junto.** Isso. O volume vive fora do contêiner e sobrevive a ele.
- ❌ **Porque o volume deixa o banco mais rápido.** Velocidade não é o motivo: o motivo é não perder dado.
- ❌ **Porque sem volume o banco não liga.** Liga sim, e funciona, até o dia em que o contêiner for recriado.

</details>

**O que aprendemos**

- Contêiner é descartável; o que está só dentro dele morre junto.
- Volume (-v nome:/caminho) é uma gaveta do Docker que sobrevive ao contêiner.
- Pasta do servidor (-v C:\pasta:/caminho) deixa mudar arquivo sem build.

---

### 5. Rede: contêineres que se acham pelo nome

*Operação · 15 min · docker*

**Objetivo:** Criar uma rede do Docker e fazer um contêiner falar com outro pelo nome, sem saber IP.

**Explicação**

Cada contêiner ganha um IP interno que muda toda vez que ele é recriado. Por isso ninguém usa IP: numa rede criada por você, o Docker funciona como lista telefônica e o nome do contêiner vira o endereço. O Redis é um banco de dados em memória, pequeno e rápido, ótimo para testar conversa entre contêineres. No laboratório é igual: a API acha o banco pelo nome (o coredns do Kubernetes faz o papel da lista).

**Faça como eu fiz**

1. Crie uma rede:
   ```
   docker network create estudo
   ```
   <br>*Por quê:* Uma rede isolada só para os contêineres que você puser nela.
2. Suba um Redis nessa rede, com o nome banco:
   ```
   docker run -d --name banco --network estudo redis:alpine
   ```
   <br>*Por quê:* Sem -p: ninguém de fora precisa falar com ele, só os vizinhos de rede.
3. De outro contêiner, na mesma rede, chame o banco pelo nome:
   ```
   docker run --rm --network estudo redis:alpine redis-cli -h banco ping
   ```
   <br>*Por quê:* Volta PONG: o nome “banco” virou endereço dentro da rede.
4. Agora fora da rede:
   ```
   docker run --rm redis:alpine redis-cli -h banco ping
   ```
   <br>*Por quê:* Erro de nome não encontrado: fora da rede “estudo”, banco não existe.
5. Veja quem está na rede:
   ```
   docker network inspect estudo --format "{{range .Containers}}{{.Name}} {{.IPv4Address}}{{end}}"
   ```
   <br>*Por quê:* O banco e o IP interno dele. Você nunca precisou digitar esse IP.

**O que você deve ver:** PONG dentro da rede, erro de nome fora dela e o banco listado na rede estudo.

**Travei aqui (erros comuns)**

- Esquecer o --network no contêiner que pergunta: ele cai na rede padrão e não acha o nome.
- Pôr -p em tudo “por garantia”: só precisa de -p quem recebe visita de fora do Docker.
- Usar o IP do contêiner num arquivo de configuração: muda na próxima vez que ele for recriado.

**Desafio** (conferido pelo terminal do console)

Pelo redis-cli, guarde no banco a chave curso com o valor docker (de um contêiner na rede estudo).

<details><summary>Solução</summary>

`docker run --rm --network estudo redis:alpine redis-cli -h banco set curso docker`

Mesmo caminho do ping: rede estudo e o nome banco como endereço. O Redis responde OK.

</details>

**Exercício**

Na rede estudo, a API precisa falar com o Redis. O que ela usa como endereço?

- O nome do contêiner (banco), que o Docker resolve dentro da rede.
- O IP interno que aparece no docker network inspect.
- localhost, porque estão na mesma máquina.

<details><summary>Resposta comentada</summary>

- ✅ **O nome do contêiner (banco), que o Docker resolve dentro da rede.** Isso. Nome fica; IP muda a cada recriação.
- ❌ **O IP interno que aparece no docker network inspect.** Funciona hoje e quebra quando o contêiner for recriado.
- ❌ **localhost, porque estão na mesma máquina.** Dentro de um contêiner, localhost é o próprio contêiner, não o vizinho.

</details>

**O que aprendemos**

- docker network create cria uma rede em que o nome do contêiner vira endereço.
- Quem fala só com vizinhos não precisa de -p.
- Dentro de um contêiner, localhost é ele mesmo.

---

### 6. Docker Compose: o app inteiro num comando

*Operação · 15 min · docker*

**Objetivo:** Descrever um app de dois contêineres (site e banco) num arquivo compose.yaml e subir, olhar e derrubar tudo junto.

**Explicação**

Na mão, um app com site, banco, volume e rede vira uma fila de comandos longos. O Compose junta tudo num arquivo (compose.yaml): quais serviços, de qual imagem, quais portas e volumes. docker compose up -d sobe tudo, já numa rede própria em que cada serviço se acha pelo nome; docker compose down derruba. O homelab inteiro (Grafana, Prometheus, Loki...) sobe assim. É o mesmo raciocínio do Kubernetes: você descreve como quer e a ferramenta faz.

**Faça como eu fiz**

1. Crie a pasta do app e entre nela:
   ```
   mkdir C:\estudo-docker\app -Force; cd C:\estudo-docker\app
   ```
   <br>*Por quê:* Cada app com Compose fica na sua pasta; o nome da pasta vira o nome do projeto.
2. Escreva o compose.yaml (de novo, `n é quebra de linha):
   ```
   "services:`n  site:`n    build: ../site`n    ports: ['18084:80']`n  banco:`n    image: redis:alpine`n    volumes: ['dados:/data']`nvolumes:`n  dados: {}" | Set-Content compose.yaml
   ```
   <br>*Por quê:* Dois serviços: site (construído do seu Dockerfile da aula 3) e banco (Redis com volume).
3. Leia o arquivo como ele ficou:
   ```
   Get-Content compose.yaml
   ```
   <br>*Por quê:* O recuo (dois espaços) é a gramática do YAML: diz o que pertence a quê.
4. Suba o app inteiro:
   ```
   docker compose up -d --build
   ```
   <br>*Por quê:* Ele constrói o site, baixa o Redis, cria rede e volume e liga os dois. Um comando.
5. Veja os serviços e teste o site e o banco:
   ```
   docker compose ps; curl.exe -s http://localhost:18084; docker compose exec banco redis-cli ping
   ```
   <br>*Por quê:* Os dois Up, o seu <h1> na 18084 e PONG do banco.
6. Derrube tudo:
   ```
   docker compose down
   ```
   <br>*Por quê:* Contêineres e rede somem. O volume dados fica (para apagar junto: down -v).

**O que você deve ver:** Os dois serviços Up no compose ps, o seu site na 18084, PONG do banco e, no fim, tudo removido pelo down.

**Travei aqui (erros comuns)**

- Usar Tab no YAML: só espaços. Tab dá erro de leitura.
- Rodar docker compose fora da pasta do compose.yaml: “no configuration file provided”.
- Esperar que down apague os dados: sem -v, o volume continua.

**Desafio** (conferido pelo terminal do console)

Na pasta do app, derrube o Compose apagando também o volume de dados.

<details><summary>Solução</summary>

`docker compose down -v`

O -v leva os volumes junto. Sem ele, os dados ficam para a próxima subida.

</details>

**Exercício**

Qual a vantagem do Compose sobre vários docker run?

- O app inteiro fica descrito num arquivo e sobe ou desce com um comando, igual toda vez.
- Os contêineres ficam mais leves.
- O Compose dispensa imagens.

<details><summary>Resposta comentada</summary>

- ✅ **O app inteiro fica descrito num arquivo e sobe ou desce com um comando, igual toda vez.** Isso. O arquivo vira a documentação e a receita do app.
- ❌ **Os contêineres ficam mais leves.** São os mesmos contêineres; o Compose só organiza.
- ❌ **O Compose dispensa imagens.** Ele usa imagens, e pode construir as suas (build).

</details>

**O que aprendemos**

- compose.yaml descreve serviços, portas, volumes e redes.
- docker compose up -d sobe; ps mostra; exec entra; down derruba (-v apaga volumes).
- Os serviços de um Compose se acham pelo nome, como na rede da aula 5.

---

### 7. A ponte: a sua imagem rodando no Kubernetes

*Operação · 20 min · kubernetes*

**Objetivo:** Pegar a imagem meu-site que você construiu e colocá-la para rodar no Kubernetes, com réplicas, porta e autocura.

**Explicação**

O Docker roda um contêiner e para por aí. O Kubernetes recebe a mesma imagem e passa a cuidar dela: quantas cópias, porta fixa, religar o que cair, trocar de versão sem parar. Aqui o Kubernetes enxerga as imagens do Docker do servidor, então a sua meu-site:1 já está disponível. Deployment é a ordem “quero N cópias desta imagem”; Service é o endereço fixo para chegar nelas (NodePort abre uma porta alta no servidor, como a 30502 do Balcão).

**Faça como eu fiz**

1. Crie uma pasta (namespace) só sua, separada do laboratório:
   ```
   kubectl create namespace estudo
   ```
   <br>*Por quê:* Assim nada do que você fizer encosta no Balcão Lab.
2. Peça ao Kubernetes um Deployment com a sua imagem:
   ```
   kubectl -n estudo create deployment meu-site --image=meu-site:1
   ```
   <br>*Por quê:* É a ordem “quero o meu-site rodando”. Ele cria o pod sozinho.
3. Abra uma porta para chegar nele e descubra qual saiu:
   ```
   kubectl -n estudo expose deployment meu-site --type=NodePort --port=80; kubectl -n estudo get svc meu-site
   ```
   <br>*Por quê:* Na coluna PORT(S) aparece algo como 80:31234/TCP. O número depois dos dois-pontos é a porta no servidor.
4. Peça o site por essa porta (troque 31234 pelo número que apareceu):
   ```
   curl.exe -s http://localhost:31234
   ```
   <br>*Por quê:* O seu <h1>, agora servido pelo Kubernetes.
5. Peça 3 cópias e veja-as nascer:
   ```
   kubectl -n estudo scale deployment meu-site --replicas=3; kubectl -n estudo get pods
   ```
   <br>*Por quê:* Três pods meu-site. O Service divide as visitas entre eles.
6. Apague um pod (troque pelo nome de um da lista) e olhe de novo:
   ```
   kubectl -n estudo delete pod meu-site-xxxxx; kubectl -n estudo get pods
   ```
   <br>*Por quê:* Continuam 3: um deles tem poucos segundos de vida. Foi o Kubernetes repondo o que você derrubou.

**O que você deve ver:** Um pod meu-site Running, o seu <h1> na NodePort, três pods depois do scale e de novo três depois de apagar um.

**Travei aqui (erros comuns)**

- Usar a tag latest (ou nenhuma): o Kubernetes tenta baixar da internet e dá ErrImagePull. Use sempre uma versão (meu-site:1).
- Esquecer o -n estudo: os comandos vão para o namespace default e você não acha nada.
- Achar que delete pod diminui as cópias: para isso é scale. Apagar pod só faz o Kubernetes repor.

**Desafio** (conferido pelo terminal do console)

Troque o meu-site do Kubernetes para a versão 2 da sua imagem, sem apagar nada.

<details><summary>Solução</summary>

`kubectl -n estudo set image deployment/meu-site meu-site=meu-site:2`

O set image dispara um rollout: os pods são trocados um a um, sem tirar o site do ar.

</details>

**Exercício**

Você apagou um pod do meu-site, que tinha 3 réplicas. O que acontece?

- O Kubernetes cria outro, porque o Deployment pede 3 cópias.
- Ficam 2 cópias até você criar outra na mão.
- O Deployment inteiro é apagado.

<details><summary>Resposta comentada</summary>

- ✅ **O Kubernetes cria outro, porque o Deployment pede 3 cópias.** Isso. É a diferença para o Docker: alguém cuida do número pedido.
- ❌ **Ficam 2 cópias até você criar outra na mão.** Isso aconteceria no Docker puro. O Deployment repõe sozinho.
- ❌ **O Deployment inteiro é apagado.** Apagar um pod não mexe na ordem (o Deployment).

</details>

**O que aprendemos**

- O Kubernetes roda a mesma imagem do Docker e passa a cuidar dela.
- Deployment: quantas cópias e de qual imagem. Service NodePort: a porta para chegar nelas.
- Use sempre uma versão na imagem (meu-site:1), nunca latest, para imagem local.

---

