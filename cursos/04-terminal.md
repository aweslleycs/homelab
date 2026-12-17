# Curso 4: Terminal: PowerShell e cmd

O terminal do servidor: pastas, arquivos, pipe, rede, APIs, logs, scripts e agendamento.

**Meta:** Fazer tudo pelo terminal com segurança: achar, filtrar, diagnosticar, automatizar com script e desfazer o que mudou.

[← todos os cursos](README.md) · 14 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Onde estou e o que tem aqui](#1-onde-estou-e-o-que-tem-aqui)
2. [Ler um arquivo de configuração sem abrir editor](#2-ler-um-arquivo-de-configuração-sem-abrir-editor)
3. [O mesmo no cmd](#3-o-mesmo-no-cmd)
4. [Ajuda sem sair do terminal](#4-ajuda-sem-sair-do-terminal)
#### Nível 2 · Operação

5. [Objetos no pipe: quem está usando a máquina](#5-objetos-no-pipe-quem-está-usando-a-máquina)
6. [Serviços do Windows](#6-serviços-do-windows)
7. [Variáveis e o resultado de um comando](#7-variáveis-e-o-resultado-de-um-comando)
#### Nível 3 · Diagnóstico

8. [Rede pelo terminal: quem ouve em qual porta](#8-rede-pelo-terminal-quem-ouve-em-qual-porta)
9. [Chamar uma API do terminal](#9-chamar-uma-api-do-terminal)
10. [Achar o erro no log sem abrir o arquivo](#10-achar-o-erro-no-log-sem-abrir-o-arquivo)
#### Nível 4 · Avançado

11. [Seu primeiro script de checagem (.ps1)](#11-seu-primeiro-script-de-checagem-ps1)
12. [Quando dá erro: try, catch e o que fazer](#12-quando-dá-erro-try-catch-e-o-que-fazer)
#### Nível 5 · Especialista

13. [Agendar a checagem (e desfazer)](#13-agendar-a-checagem-e-desfazer)
14. [Terminal produtivo: histórico, atalhos e perfil](#14-terminal-produtivo-histórico-atalhos-e-perfil)

---

### 1. Onde estou e o que tem aqui

*Fundamentos · 10 min · terminal*

**Objetivo:** Andar pelas pastas do servidor sem abrir o Explorer.

**Explicação**

O PowerShell trabalha sempre "dentro" de uma pasta (a pasta atual). Os comandos dele têm nome Verbo-Substantivo: Get-Location (ler onde estou), Set-Location (ir para outra pasta), Get-ChildItem (listar o que tem). Para facilitar, existem apelidos: pwd, cd, ls e dir fazem a mesma coisa.

**Faça como eu fiz**

1. Abra o terminal do Atlas (›_ no menu, à esquerda) e veja onde você está:
   ```
   Get-Location
   ```
   <br>*Por quê:* O terminal abre em C:\homelab-sre, a pasta raiz do homelab. Tudo o que roda aqui (Prometheus, Grafana, o laboratório do Balcão) foi descrito em arquivos dessa pasta.
2. Liste o que tem na pasta:
   ```
   Get-ChildItem
   ```
   <br>*Por quê:* Mode mostra se é pasta (d----) ou arquivo (-a---). Length é o tamanho em bytes. Repare em docker-compose.yml: é a receita dos containers do monitoramento.
3. Entre na pasta do Prometheus e liste:
   ```
   cd prometheus; Get-ChildItem
   ```
   <br>*Por quê:* cd é apelido de Set-Location. Caminho sem C:\ na frente é relativo à pasta atual.
4. Volte uma pasta:
   ```
   cd ..
   ```
   <br>*Por quê:* .. é sempre a pasta de cima. cd ~ leva para a sua pasta de usuário (C:\Users\voce).
5. Procure os .yml do Prometheus e do Loki de uma vez:
   ```
   Get-ChildItem prometheus, loki -Recurse -Filter *.yml | Select-Object FullName, Length
   ```
   <br>*Por quê:* -Recurse entra nas subpastas; -Filter é aplicado pelo próprio Windows, então é rápido. Select-Object escolhe só as colunas que interessam.

**O que você deve ver:** Os caminhos completos de prometheus.yml, rules.yml e do config do Loki, com o tamanho de cada um.

**Travei aqui (erros comuns)**

- Escrever cd.. colado: no PowerShell funciona, mas no Linux não. Use cd .. com espaço e acostume a mão.
- Esquecer em que pasta está e rodar um comando com caminho relativo. Na dúvida, Get-Location.

**Desafio** (conferido pelo terminal do console)

Liste só as pastas (não os arquivos) da pasta atual.

<details><summary>Solução</summary>

`Get-ChildItem -Directory`

-Directory filtra só pastas; -File só arquivos.

</details>

**Exercício**

Qual comando mostra em que pasta você está no PowerShell?

- Get-Location (ou o apelido pwd).
- Get-ChildItem.
- Set-Location.

<details><summary>Resposta comentada</summary>

- ✅ **Get-Location (ou o apelido pwd).** Isso. O terminal sempre trabalha "dentro" de uma pasta.
- ❌ **Get-ChildItem.** Esse lista o que tem na pasta, não diz qual é.
- ❌ **Set-Location.** Esse muda de pasta (cd).

</details>

<details><summary>Resposta da prática</summary>

Get-Location mostra o caminho; Get-ChildItem -Recurse -Filter *.yml acha os arquivos de configuração.

</details>

**O que aprendemos**

- Comandos do PowerShell são Verbo-Substantivo.
- Get-Location, Set-Location e Get-ChildItem = pwd, cd e ls.
- -Recurse e -Filter procuram em subpastas.

**Para ir além:** Tab completa nomes de pasta e de arquivo: digite cd prom e aperte Tab. Apertar de novo mostra a próxima opção.

---

### 2. Ler um arquivo de configuração sem abrir editor

*Fundamentos · 10 min · terminal*

**Objetivo:** Ler e procurar dentro de arquivos pelo terminal: o jeito mais rápido de conferir uma configuração.

**Explicação**

Get-Content lê um arquivo linha a linha (apelidos: cat, type). Cada linha vira um item, então dá para contar, filtrar e pegar só o começo ou o fim. Select-String é o "grep" do PowerShell: procura um texto ou expressão regular e diz o arquivo e o número da linha.

**Faça como eu fiz**

1. As 20 primeiras linhas do compose do monitoramento:
   ```
   Get-Content docker-compose.yml -TotalCount 20
   ```
   <br>*Por quê:* -TotalCount 20 lê só o começo; em arquivo grande, não carrega tudo.
2. Quantas linhas tem o arquivo de regras de alerta:
   ```
   (Get-Content prometheus\rules.yml).Count
   ```
   <br>*Por quê:* Os parênteses rodam o comando primeiro; .Count conta os itens (as linhas).
3. Todas as regras de alerta, com o número da linha:
   ```
   Select-String -Path prometheus\rules.yml -Pattern "alert:"
   ```
   <br>*Por quê:* Cada regra do Prometheus começa com "- alert:". Select-String devolve arquivo:linha:texto.
4. A mesma busca com 2 linhas de contexto depois:
   ```
   Select-String -Path prometheus\rules.yml -Pattern "alert:" -Context 0,2 | Select-Object -First 3
   ```
   <br>*Por quê:* -Context 0,2 mostra 0 linhas antes e 2 depois: dá para ver a expressão (expr) de cada alerta.

**O que você deve ver:** A lista das regras (CPU alta, Balcão lento, alvo fora…), cada uma com a linha onde está no arquivo.

**Travei aqui (erros comuns)**

- Abrir .env ou a pasta secrets com Get-Content em tela compartilhada ou gravando: lá tem senha. Confira o nome do arquivo antes do Enter.
- Esquecer as aspas num padrão com espaço ou com |: o PowerShell entende como outro comando.

**Desafio** (conferido pelo terminal do console)

Mostre as 10 últimas linhas do rules.yml.

<details><summary>Solução</summary>

`Get-Content prometheus\rules.yml -Tail 10`

-Tail pega o fim; -TotalCount, o começo.

</details>

**Exercício**

Como achar em que linha do rules.yml está cada "alert:"?

- Select-String -Path prometheus\rules.yml -Pattern "alert:"
- Get-Content prometheus\rules.yml -TotalCount 20
- (Get-Content prometheus\rules.yml).Count

<details><summary>Resposta comentada</summary>

- ✅ **Select-String -Path prometheus\rules.yml -Pattern "alert:"** Isso. Select-String é o grep do PowerShell e mostra o número da linha.
- ❌ **Get-Content prometheus\rules.yml -TotalCount 20** Mostra só as 20 primeiras linhas, sem procurar nada.
- ❌ **(Get-Content prometheus\rules.yml).Count** Conta as linhas do arquivo inteiro.

</details>

<details><summary>Resposta da prática</summary>

Select-String -Path prometheus\rules.yml -Pattern "alert:" lista todas as regras com o número da linha.

</details>

**O que aprendemos**

- Get-Content lê linha a linha (cat, type).
- -TotalCount e -Tail pegam o começo e o fim.
- Select-String procura texto ou regex, com -Context para ver em volta.

**Para ir além:** Get-Content arquivo -Tail 20 -Wait é o tail -f do Windows: fica mostrando o que entra no fim do arquivo. Ctrl+C sai.

---

### 3. O mesmo no cmd

*Fundamentos · 10 min · terminal*

**Objetivo:** Reconhecer o cmd (o prompt antigo do Windows) e saber os equivalentes do dia a dia.

**Explicação**

O cmd é o shell antigo do Windows, ainda muito usado em scripts .bat e em tutoriais. Ele trabalha só com texto, não com objetos. Muitos comandos têm o mesmo nome (dir, cd, type), mas as opções usam barra (/s, /b) em vez de hífen. Troque para cmd no botão do topo do terminal.

**Faça como eu fiz**

1. No terminal do Atlas, clique em "cmd" (no topo do painel) e liste a pasta:
   ```
   dir /b
   ```
   <br>*Por quê:* O cmd abre na mesma pasta. dir /b mostra só os nomes, sem data e tamanho.
2. Leia o arquivo de regras, uma página por vez:
   ```
   type prometheus\rules.yml | more
   ```
   <br>*Por quê:* type mostra o arquivo inteiro; | more pausa a cada página (Espaço avança, q sai).
3. Procure texto com o findstr:
   ```
   findstr /n /i "alert:" prometheus\rules.yml
   ```
   <br>*Por quê:* /n mostra o número da linha, /i ignora maiúsculas. É o "grep" do cmd.
4. Variáveis de ambiente no cmd:
   ```
   echo %USERNAME% %CD%
   ```
   <br>*Por quê:* No cmd a variável fica entre %; no PowerShell é $env:NOME.
5. Volte para o PowerShell (botão no topo) e compare:
   ```
   echo $env:USERNAME (Get-Location).Path
   ```
   <br>*Por quê:* O mesmo resultado, com a sintaxe do PowerShell.

**O que você deve ver:** O mesmo conteúdo nos dois shells, com sintaxes diferentes: /opção no cmd, -Parâmetro no PowerShell.

**Travei aqui (erros comuns)**

- Usar | findstr dentro do PowerShell num resultado que é objeto: às vezes funciona (vira texto), às vezes corta colunas. No PowerShell prefira Where-Object ou Select-String.
- Copiar um comando do cmd com %VAR% para o PowerShell: lá não expande.

**Desafio** (conferido pelo terminal do console)

No cmd, liste de forma recursiva só os arquivos .yml da pasta prometheus.

<details><summary>Solução</summary>

`dir /s /b prometheus\*.yml`

/s entra nas subpastas; /b mostra só os caminhos.

</details>

**Exercício**

No cmd, como se passam opções para os comandos?

- Com barra: dir /b, findstr /n.
- Com hífen, igual ao PowerShell.
- Com ponto e vírgula.

<details><summary>Resposta comentada</summary>

- ✅ **Com barra: dir /b, findstr /n.** Isso. No PowerShell é com hífen: -Recurse, -Filter.
- ❌ **Com hífen, igual ao PowerShell.** O cmd usa barra. Alguns programas aceitam os dois, mas o padrão é /.
- ❌ **Com ponto e vírgula.** Ponto e vírgula separa comandos no PowerShell.

</details>

<details><summary>Resposta da prática</summary>

dir /b, type e findstr /n /i são os equivalentes de Get-ChildItem -Name, Get-Content e Select-String.

</details>

**O que aprendemos**

- O cmd é o shell antigo e trabalha só com texto.
- Opções com barra (/s, /b); variáveis com %NOME%.
- No PowerShell: opções com hífen e variáveis com $env:NOME.

**Para ir além:** help no cmd lista todos os comandos internos; qualquer comando com /? mostra a ajuda dele (ex.: findstr /?).

---

### 4. Ajuda sem sair do terminal

*Fundamentos · 10 min · terminal*

**Objetivo:** Descobrir comandos e parâmetros sozinho, sem depender de busca na internet.

**Explicação**

O PowerShell se descreve: Get-Command procura comandos pelo nome (aceita *), Get-Help mostra como usar (com -Examples, só os exemplos) e Get-Member revela o que tem dentro do objeto que um comando devolve. Com esses três você aprende qualquer cmdlet novo.

**Faça como eu fiz**

1. Todos os comandos que mexem com serviços:
   ```
   Get-Command *-Service
   ```
   <br>*Por quê:* * é curinga: qualquer coisa antes de "-Service".
2. De onde vêm o kubectl e o docker:
   ```
   Get-Command kubectl, docker
   ```
   <br>*Por quê:* Get-Command também acha programas .exe e diz o caminho. É o "which" do Windows (no cmd: where kubectl).
3. Exemplos de uso do Get-Process:
   ```
   Get-Help Get-Process -Examples
   ```
   <br>*Por quê:* Sem a ajuda baixada ela vem resumida; Update-Help baixa a completa (precisa de admin).
4. O que um processo tem por dentro:
   ```
   Get-Process -Id $PID | Get-Member -MemberType Property | Select-Object -First 15
   ```
   <br>*Por quê:* Get-Member lista propriedades (dados) e métodos (ações). WS, CPU, Id e StartTime são as mais usadas.

**O que você deve ver:** A lista de cmdlets de serviço (Get-, Start-, Stop-, Restart-Service…), o caminho do kubectl.exe do Docker Desktop e as propriedades de um processo.

**Travei aqui (erros comuns)**

- Achar que o resultado é texto. É objeto: o que aparece na tela é só um resumo. Get-Member mostra tudo o que dá para usar.

**Desafio** (conferido pelo terminal do console)

Descubra os comandos do PowerShell que têm TCP no nome.

<details><summary>Solução</summary>

`Get-Command *TCP*`

O * aceita qualquer coisa antes e depois.

</details>

**Exercício**

Você não sabe usar um cmdlet novo. Qual comando mostra exemplos prontos?

- Get-Help <comando> -Examples
- Get-Command <comando>
- Get-Member

<details><summary>Resposta comentada</summary>

- ✅ **Get-Help <comando> -Examples** Isso. Get-Help ensina; -Examples vai direto aos exemplos.
- ❌ **Get-Command <comando>** Get-Command acha comandos, mas não explica como usar.
- ❌ **Get-Member** Get-Member mostra o que tem dentro de um objeto, não exemplos de uso.

</details>

<details><summary>Resposta da prática</summary>

Get-Command acha, Get-Help ensina, Get-Member mostra o que o objeto tem.

</details>

**O que aprendemos**

- Get-Command acha comandos (aceita *).
- Get-Help ensina a usar; -Examples mostra exemplos.
- Get-Member revela propriedades e métodos de um objeto.

**Para ir além:** Em qualquer comando, digite um hífen e aperte Ctrl+Espaço: o PowerShell lista os parâmetros possíveis.

---

### 5. Objetos no pipe: quem está usando a máquina

*Operação · 15 min · terminal*

**Objetivo:** Usar o pipe do PowerShell para ordenar, filtrar e escolher colunas.

**Explicação**

O | (pipe) passa o resultado de um comando para o próximo. No PowerShell passam objetos inteiros, não texto: por isso dá para ordenar por memória (WS), filtrar por nome e escolher colunas sem recortar texto. Os três que você vai usar sempre: Where-Object (filtrar), Sort-Object (ordenar) e Select-Object (escolher).

**Faça como eu fiz**

1. Os 5 processos que mais usam memória:
   ```
   Get-Process | Sort-Object WS -Descending | Select-Object -First 5 Name, Id, WS
   ```
   <br>*Por quê:* WS (Working Set) é a memória em uso agora, em bytes. -Descending põe o maior primeiro.
2. A mesma lista, com a memória em MB:
   ```
   Get-Process | Sort-Object WS -Descending | Select-Object -First 5 Name, @{n="MB"; e={[int]($_.WS/1MB)}}
   ```
   <br>*Por quê:* @{n=...; e={...}} cria uma coluna calculada: n é o nome, e é a conta, e $_ é o processo da vez.
3. Só os processos do Docker e do WSL:
   ```
   Get-Process | Where-Object { $_.Name -like "*docker*" -or $_.Name -like "vmmem*" } | Select-Object Name, @{n="MB"; e={[int]($_.WS/1MB)}}
   ```
   <br>*Por quê:* Where-Object deixa passar só quem bate com a condição. -like aceita curinga.
4. Quanto de memória todos juntos usam, em GB:
   ```
   (Get-Process | Measure-Object WS -Sum).Sum / 1GB
   ```
   <br>*Por quê:* Measure-Object soma (ou faz média, máximo) uma propriedade.

**O que você deve ver:** O vmmem (a máquina virtual do WSL, onde rodam os containers) no topo da lista, e o total em GB perto do que o console mostra em Memória.

**Travei aqui (erros comuns)**

- Cortar com -First antes de ordenar: a ordem no pipe importa. Ordene primeiro, depois corte.
- Comparar com > e <: no PowerShell isso é redirecionamento para arquivo. Use -gt e -lt.

**Desafio** (conferido pelo terminal do console)

Os 5 processos que mais usaram CPU.

<details><summary>Solução</summary>

`Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 Name, CPU`

Mesmo pipe da aula, ordenando por outra propriedade.

</details>

**Exercício**

No PowerShell, o que passa pelo pipe (|)?

- Objetos inteiros, por isso dá para ordenar por WS e escolher colunas sem recortar texto.
- Só texto, como no cmd.
- Nada: o pipe só funciona no Linux.

<details><summary>Resposta comentada</summary>

- ✅ **Objetos inteiros, por isso dá para ordenar por WS e escolher colunas sem recortar texto.** Isso. É a grande diferença para o cmd e o bash, que passam texto.
- ❌ **Só texto, como no cmd.** No PowerShell são objetos com propriedades.
- ❌ **Nada: o pipe só funciona no Linux.** O pipe existe no PowerShell, e ainda mais poderoso.

</details>

<details><summary>Resposta da prática</summary>

Get-Process | Sort-Object WS -Descending | Select-Object -First 5 mostra quem mais come memória.

</details>

**O que aprendemos**

- Where-Object filtra, Sort-Object ordena, Select-Object escolhe.
- @{n="MB"; e={...}} cria uma coluna calculada.
- Measure-Object -Sum soma uma propriedade.

**Para ir além:** Group-Object agrupa: Get-Process | Group-Object Name | Sort-Object Count -Descending | Select-Object -First 5 mostra os programas com mais processos abertos.

---

### 6. Serviços do Windows

*Operação · 10 min · terminal*

**Objetivo:** Ver, filtrar e entender os serviços que mantêm o servidor de pé.

**Explicação**

Serviço é um programa que o Windows liga sozinho, sem ninguém logado na tela (o "daemon" do Linux). Cada um tem Status (Running, Stopped) e StartType (Automatic, Manual, Disabled). O Docker Desktop depende do serviço com.docker.service; o cliente de DNS do Windows (traduz nomes em IPs) é o Dnscache.

**Faça como eu fiz**

1. Quantos serviços estão rodando:
   ```
   Get-Service | Where-Object Status -eq Running | Measure-Object
   ```
   <br>*Por quê:* Where-Object filtra; Measure-Object conta.
2. Os serviços que importam para o homelab:
   ```
   Get-Service com.docker*, Dnscache, WSLService -ErrorAction SilentlyContinue | Select-Object Name, Status, StartType
   ```
   <br>*Por quê:* Dá para pedir vários nomes de uma vez, com curinga.
3. Tudo sobre o serviço do SSH:
   ```
   Get-Service Dnscache | Format-List *
   ```
   <br>*Por quê:* Format-List * mostra todas as propriedades: de quais serviços ele depende e quem depende dele.
4. O mesmo pelo cmd (troque o shell no topo):
   ```
   sc query Dnscache
   ```
   <br>*Por quê:* sc query é o jeito antigo; aparece muito em tutoriais e scripts .bat.

**O que você deve ver:** Dnscache e com.docker.service com Status Running e StartType Automatic: se o servidor reiniciar, eles voltam sozinhos.

**Travei aqui (erros comuns)**

- Rodar Restart-Service num PowerShell sem administrador: dá acesso negado.
- Achar que Stopped é problema: muitos serviços são Manual e só ligam quando alguém precisa.

**Desafio** (conferido pelo terminal do console)

Liste os serviços que deveriam ligar sozinhos (Automatic) mas estão parados.

<details><summary>Solução</summary>

`Get-Service | Where-Object { $_.StartType -eq "Automatic" -and $_.Status -eq "Stopped" }`

É a lista que merece investigação depois de um reinício.

</details>

**Exercício**

Um serviço com StartType Automatic e Status Stopped. O que isso quer dizer?

- Deveria ligar sozinho com o Windows, mas agora está parado: algo o derrubou ou ele falhou.
- Está tudo normal, ele liga quando precisar.
- O serviço foi desinstalado.

<details><summary>Resposta comentada</summary>

- ✅ **Deveria ligar sozinho com o Windows, mas agora está parado: algo o derrubou ou ele falhou.** Isso. É um sinal para investigar.
- ❌ **Está tudo normal, ele liga quando precisar.** Esse seria o comportamento de Manual.
- ❌ **O serviço foi desinstalado.** Desinstalado não apareceria na lista.

</details>

<details><summary>Resposta da prática</summary>

Get-Service | Where-Object Status -eq Running | Measure-Object conta os serviços no ar.

</details>

**O que aprendemos**

- Serviço é um programa que o Windows liga sem ninguém logado.
- Status (Running, Stopped) e StartType (Automatic, Manual, Disabled).
- Dnscache e com.docker.service mantêm o homelab de pé.

**Para ir além:** Get-CimInstance Win32_Service -Filter "Name='Dnscache'" | Select-Object Name, PathName, StartName mostra o executável e com qual usuário o serviço roda.

---

### 7. Variáveis e o resultado de um comando

*Operação · 10 min · terminal*

**Objetivo:** Guardar resultados em variáveis e reaproveitar, em vez de rodar tudo de novo.

**Explicação**

No PowerShell, toda variável começa com $. Ela guarda qualquer coisa: texto, número ou o resultado inteiro de um comando (uma lista). Variáveis de ambiente do Windows ficam em $env:NOME. $LASTEXITCODE guarda se o último programa externo (kubectl, docker) deu certo: 0 é sucesso.

**Faça como eu fiz**

1. Guarde os pods do namespace balcao:
   ```
   $pods = kubectl -n balcao get pods -o name
   ```
   <br>*Por quê:* -o name devolve só tipo/nome, uma linha por pod: bom para script.
2. Quantos são e qual o primeiro:
   ```
   $pods.Count; $pods[0]
   ```
   <br>*Por quê:* $pods é uma lista; .Count conta e [0] pega o primeiro.
3. O kubectl deu certo?
   ```
   $LASTEXITCODE
   ```
   <br>*Por quê:* 0 = sucesso. Qualquer outro número = erro. Scripts usam isso para decidir o próximo passo.
4. Agora force um erro e veja o código mudar:
   ```
   kubectl -n balcao get pod nao-existe; $LASTEXITCODE
   ```
   <br>*Por quê:* Pod que não existe: o kubectl escreve o erro e sai com 1.
5. Onde o Windows procura programas:
   ```
   $env:Path -split ";" | Select-String docker
   ```
   <br>*Por quê:* Path é a lista de pastas, separadas por ;. -split quebra a lista em linhas.

**O que você deve ver:** A contagem de pods do balcao, $LASTEXITCODE 0 no primeiro e 1 no segundo, e a pasta do Docker no Path.

**Travei aqui (erros comuns)**

- Escrever pods = ... sem o $: o PowerShell tenta rodar um comando chamado "pods".
- Confiar em $? para programas externos: prefira $LASTEXITCODE.

**Desafio** (conferido pelo terminal do console)

Guarde numa variável os deployments do balcao e mostre quantos são.

<details><summary>Solução</summary>

`$deps = kubectl -n balcao get deploy -o name; $deps.Count`

A variável guarda a lista; .Count conta.

</details>

**Exercício**

Depois de rodar um kubectl, $LASTEXITCODE vale 1. O que isso indica?

- Que o último programa externo falhou (0 é sucesso).
- Que retornou 1 resultado.
- Que o terminal tem 1 variável.

<details><summary>Resposta comentada</summary>

- ✅ **Que o último programa externo falhou (0 é sucesso).** Isso. É assim que um script sabe se o comando deu certo.
- ❌ **Que retornou 1 resultado.** Não é contagem: é o código de saída do programa.
- ❌ **Que o terminal tem 1 variável.** Não tem relação com variáveis.

</details>

<details><summary>Resposta da prática</summary>

$LASTEXITCODE diz se o último kubectl/docker deu certo (0) ou não.

</details>

**O que aprendemos**

- Variáveis começam com $ e guardam qualquer coisa, até listas.
- $env:NOME lê variáveis de ambiente.
- $LASTEXITCODE: 0 deu certo; outro número, falhou.

**Para ir além:** Get-Variable lista todas as variáveis da sessão. Remove-Variable pods apaga uma.

---

### 8. Rede pelo terminal: quem ouve em qual porta

*Diagnóstico · 15 min · terminal*

**Objetivo:** Diagnosticar "não conecta": a porta está aberta? Quem é o dono? Responde?

**Explicação**

Todo serviço de rede escuta numa porta: Prometheus 9090, Grafana 3000, Hub 8090. Quando algo "não abre", há três perguntas: o processo está ouvindo (Listen)? A porta aceita conexão? Responde certo? O PowerShell responde as três sem instalar nada.

**Faça como eu fiz**

1. As portas em escuta, com o processo dono:
   ```
   Get-NetTCPConnection -State Listen | Sort-Object LocalPort | Select-Object LocalAddress, LocalPort, OwningProcess -First 25
   ```
   <br>*Por quê:* State Listen = esperando conexão. OwningProcess é o PID; com ele você acha o programa.
2. Quem é o dono da porta 8090 (o Hub):
   ```
   Get-Process -Id (Get-NetTCPConnection -LocalPort 8090 -State Listen)[0].OwningProcess
   ```
   <br>*Por quê:* Get-Process -Id pega o processo pelo PID. No Docker Desktop, o dono é o com.docker.backend: ele repassa a porta para o container.
3. A porta do Prometheus aceita conexão?
   ```
   Test-NetConnection localhost -Port 9090
   ```
   <br>*Por quê:* É o telnet do PowerShell. TcpTestSucceeded True = a porta aceitou.
4. O mesmo no cmd:
   ```
   netstat -ano | findstr :9090
   ```
   <br>*Por quê:* netstat -ano lista conexões com o PID; findstr filtra a porta.

**O que você deve ver:** Muitas portas do com.docker.backend (cada container publicado) e TcpTestSucceeded: True no 9090.

**Travei aqui (erros comuns)**

- Ver a porta em Listen só em 127.0.0.1 e estranhar que outra máquina não alcança: 127.0.0.1 só aceita conexão da própria máquina; 0.0.0.0 aceita de todas.
- Concluir que "o serviço está bom" só porque a porta responde: porta aberta não quer dizer resposta certa. O próximo exercício testa o HTTP.

**Desafio** (conferido pelo terminal do console)

Teste se a porta 3000 (Grafana) aceita conexão.

<details><summary>Solução</summary>

`Test-NetConnection localhost -Port 3000`

TcpTestSucceeded: True = alguém atende.

</details>

**Exercício**

O Grafana "não abre". Qual a primeira pergunta a responder no servidor?

- Tem algum processo ouvindo (Listen) na porta 3000?
- Qual a versão do Windows?
- Quantos dashboards existem?

<details><summary>Resposta comentada</summary>

- ✅ **Tem algum processo ouvindo (Listen) na porta 3000?** Isso. Se ninguém ouve, o problema é o serviço; se ouve, siga para conexão e resposta.
- ❌ **Qual a versão do Windows?** Raramente é a causa e não ajuda a localizar o problema.
- ❌ **Quantos dashboards existem?** Não diz nada sobre a página abrir.

</details>

<details><summary>Resposta da prática</summary>

Get-NetTCPConnection -State Listen + Get-Process -Id acha quem ouve em cada porta.

</details>

**O que aprendemos**

- Três perguntas: está ouvindo? aceita conexão? responde certo?
- Get-NetTCPConnection -State Listen mostra portas e donos.
- Test-NetConnection testa uma porta; netstat -ano é o equivalente no cmd.

**Para ir além:** Test-NetConnection 192.168.0.1 -TraceRoute mostra o caminho até o roteador; Resolve-DnsName google.com testa o DNS.

---

### 9. Chamar uma API do terminal

*Diagnóstico · 15 min · terminal*

**Objetivo:** Consultar o Prometheus pela API, direto do terminal, e transformar a resposta em tabela.

**Explicação**

Quase tudo no homelab tem API HTTP que responde JSON. Invoke-RestMethod chama a API e já converte o JSON em objeto, então dá para navegar com ponto (.data.result). Atenção: no PowerShell 5.1, "curl" é apelido do Invoke-WebRequest; para o curl de verdade, escreva curl.exe.

**Faça como eu fiz**

1. O Prometheus está pronto?
   ```
   curl.exe -s http://localhost:9090/-/ready
   ```
   <br>*Por quê:* curl.exe é o curl real. -s tira a barra de progresso. /-/ready é a checagem de saúde do Prometheus.
2. Pergunte quais alvos estão no ar (a métrica up):
   ```
   $r = Invoke-RestMethod "http://localhost:9090/api/v1/query?query=up"
   ```
   <br>*Por quê:* Invoke-RestMethod faz a chamada e transforma o JSON em objeto. A consulta é a mesma da aba Query.
3. Vire uma tabela legível:
   ```
   $r.data.result | Select-Object @{n="job"; e={$_.metric.job}}, @{n="alvo"; e={$_.metric.instance}}, @{n="up"; e={$_.value[1]}} | Sort-Object job
   ```
   <br>*Por quê:* Cada item de .data.result tem .metric (os rótulos) e .value (hora e valor). Colunas calculadas tiram só o que interessa.
4. Só quem está fora:
   ```
   $r.data.result | Where-Object { $_.value[1] -eq "0" } | ForEach-Object { $_.metric.job }
   ```
   <br>*Por quê:* Filtra pelo valor. Se não aparecer nada, todos os alvos estão no ar.

**O que você deve ver:** "Prometheus Server is Ready." e uma tabela com cada job, seu alvo e up = 1.

**Travei aqui (erros comuns)**

- Usar curl -s no PowerShell 5.1: dá erro de parâmetro, porque curl ali é o Invoke-WebRequest.
- Esquecer as aspas na URL com ? e &: o & no PowerShell tem outro significado.

**Desafio** (conferido pelo terminal do console)

Pergunte à API do Prometheus quais alertas existem agora.

<details><summary>Solução</summary>

`(Invoke-RestMethod http://localhost:9090/api/v1/alerts).data.alerts`

/api/v1/alerts lista os pending e firing.

</details>

**Exercício**

No PowerShell 5.1, por que escrever curl.exe e não só curl?

- Porque curl é apelido do Invoke-WebRequest; curl.exe chama o curl de verdade.
- Porque o curl não existe no Windows.
- Tanto faz, os dois são iguais.

<details><summary>Resposta comentada</summary>

- ✅ **Porque curl é apelido do Invoke-WebRequest; curl.exe chama o curl de verdade.** Isso. As opções são diferentes e o apelido confunde.
- ❌ **Porque o curl não existe no Windows.** Existe desde o Windows 10, como curl.exe.
- ❌ **Tanto faz, os dois são iguais.** Não são: o apelido aceita outras opções e devolve outro tipo de resultado.

</details>

<details><summary>Resposta da prática</summary>

Invoke-RestMethod devolve objeto; .data.result tem um item por série, com .metric e .value.

</details>

**O que aprendemos**

- Invoke-RestMethod chama a API e converte o JSON em objeto.
- Navega-se com ponto: $r.data.result.
- No PowerShell 5.1, curl é apelido; use curl.exe.

**Para ir além:** $r | ConvertTo-Json -Depth 5 mostra o objeto inteiro como JSON de novo: útil para entender a estrutura antes de escolher os campos.

---

### 10. Achar o erro no log sem abrir o arquivo

*Diagnóstico · 15 min · terminal*

**Objetivo:** Filtrar logs de pod e de contêiner pelo terminal, como num incidente de verdade.

**Explicação**

Num incidente você não lê o log inteiro: você filtra. kubectl logs e docker logs escrevem parte na saída normal e parte na saída de erro (canal 2); 2>&1 junta as duas para o filtro pegar tudo. Select-String aceita expressão regular: "ERR|500" pega qualquer uma das duas.

**Faça como eu fiz**

1. As últimas 200 linhas da API do Balcão, só com erro:
   ```
   kubectl -n balcao logs -l app=balcao-api --tail=200 2>&1 | Select-String -Pattern "ERR\]|Exception|Status: 5"
   ```
   <br>*Por quê:* --tail 200 corta antes de filtrar, então é rápido. ERR é como o log da API marca erro ([12:00:00 ERR]).
2. Quantas requisições deram 500 na última hora, pela borda:
   ```
   (kubectl -n balcao logs deploy/balcao-borda --since=1h 2>&1 | Select-String "status=500").Count
   ```
   <br>*Por quê:* --since 1h filtra pelo tempo; .Count conta as linhas que sobraram.
3. O mesmo para um contêiner Docker, o Prometheus:
   ```
   docker logs homelab-cockpit-prometheus-1 --tail 100 2>&1 | Select-String -Pattern "level=error|level=warn"
   ```
   <br>*Por quê:* docker logs funciona igual para o que roda fora do Kubernetes.
4. Acompanhe ao vivo (Ctrl+C para sair):
   ```
   kubectl -n balcao logs -f --tail=5 deploy/balcao-borda
   ```
   <br>*Por quê:* -f segue o log enquanto ele é escrito: as linhas da carga simulada chegam a cada segundo.

**O que você deve ver:** Poucas ou nenhuma linha de erro com o Balcão saudável; num incidente de erro 500, as linhas aparecem com o horário e a rota.

**Travei aqui (erros comuns)**

- Esquecer o 2>&1 e achar que "não tem erro": parte dos programas escreve erro só no canal 2.
- Rodar logs sem --tail num pod antigo: despeja horas de log na tela.

**Desafio** (conferido pelo terminal do console)

Filtre as linhas de aviso ou erro nas últimas 200 do contêiner do Grafana.

<details><summary>Solução</summary>

`docker logs homelab-cockpit-grafana-1 --tail 200 2>&1 | Select-String "level=(warn|error)"`

Mesmo filtro da aula, outro contêiner.

</details>

**Exercício**

Para que serve o 2>&1 antes do Select-String?

- Junta a saída de erro com a normal, para o filtro pegar as duas.
- Pega só as 2 primeiras linhas.
- Roda o comando duas vezes.

<details><summary>Resposta comentada</summary>

- ✅ **Junta a saída de erro com a normal, para o filtro pegar as duas.** Isso. Muitos programas escrevem log no canal de erro.
- ❌ **Pega só as 2 primeiras linhas.** Isso seria -First 2 ou -TotalCount 2.
- ❌ **Roda o comando duas vezes.** Não repete nada; só redireciona um canal.

</details>

<details><summary>Resposta da prática</summary>

kubectl -n balcao logs <pod> --tail=N 2>&1 | Select-String -Pattern "ERR" é o filtro de log de todo dia.

</details>

**O que aprendemos**

- Num incidente você filtra o log, não lê inteiro.
- 2>&1 junta erro e saída normal.
- Select-String com regex ("ERR|500") pega vários padrões.

**Para ir além:** No Loki (Grafana › Explore) o mesmo filtro vale para todos os pods de uma vez: {namespace="balcao"} |= "Exception".

---

### 11. Seu primeiro script de checagem (.ps1)

*Avançado · 20 min · terminal*

**Objetivo:** Juntar comandos num script que confere a saúde do homelab de uma vez.

**Explicação**

Um script .ps1 é só uma lista de comandos num arquivo. O Windows bloqueia scripts por padrão (ExecutionPolicy); -ExecutionPolicy Bypass libera só para aquela execução, sem mudar a regra da máquina. Um bom script de checagem termina com exit 0 (tudo certo) ou exit 1 (algo errado): é assim que agendadores e CI sabem o resultado.

**Faça como eu fiz**

1. Crie a pasta dos seus scripts e entre nela:
   ```
   New-Item -ItemType Directory -Force lab\meus | Out-Null; cd lab\meus
   ```
   <br>*Por quê:* -Force não reclama se a pasta já existe; Out-Null esconde a saída.
2. Baixe o modelo de script do próprio Hub para a pasta:
   ```
   Invoke-WebRequest http://localhost:8090/homelab/checa-modelo.ps1 -UseBasicParsing -OutFile checa.ps1
   ```
   <br>*Por quê:* É um script curto, comentado linha por linha. Invoke-WebRequest -OutFile grava a resposta no arquivo.
3. Leia o script antes de rodar (sempre):
   ```
   Get-Content .\checa.ps1
   ```
   <br>*Por quê:* Três testes: alvos do Prometheus, pods do balcao e containers parados. Cada falha soma 1; o script sai com esse número.
4. Rode o script:
   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File .\checa.ps1; "saiu com: $LASTEXITCODE"
   ```
   <br>*Por quê:* -NoProfile sobe mais rápido. Bypass vale só para esta execução.
5. Mude uma coisa: abra no Bloco de Notas e acrescente um teste seu (ex.: Test-NetConnection na porta 3000 do Grafana).
   ```
   notepad .\checa.ps1
   ```
   <br>*Por quê:* Editar e rodar de novo é como se aprende script: um teste por vez.

**O que você deve ver:** Três linhas de status e "saiu com: 0". Rode de novo durante um incidente de treino e veja o código mudar.

**Travei aqui (erros comuns)**

- Rodar script baixado sem ler: é assim que se instala coisa ruim. Get-Content antes, sempre.
- Mudar a ExecutionPolicy da máquina para Unrestricted só para rodar um script: prefira -ExecutionPolicy Bypass por execução.

**Desafio** (desafio)

Acrescente ao seu checa.ps1 um teste do Balcão (/health na 30502) que faz o script sair com 1 se falhar.

<details><summary>Solução</summary>

```
try { $c = (Invoke-WebRequest http://localhost:30502/health -UseBasicParsing -TimeoutSec 5).StatusCode } catch { $c = 0 }; if ($c -ne 200) { "Balcão fora"; $erro = $true }
```

Um teste novo segue o padrão: mede, compara, marca erro.

</details>

**Exercício**

Por que o script de checagem termina com exit 0 ou exit 1?

- Para o agendador ou o CI saberem se deu certo sem ler o texto.
- Para fechar a janela mais rápido.
- Porque o PowerShell exige.

<details><summary>Resposta comentada</summary>

- ✅ **Para o agendador ou o CI saberem se deu certo sem ler o texto.** Isso. O código de saída é a resposta para máquinas.
- ❌ **Para fechar a janela mais rápido.** Fecha de qualquer jeito; o código é o que importa.
- ❌ **Porque o PowerShell exige.** Não exige; é uma boa prática.

</details>

<details><summary>Resposta da prática</summary>

Um .ps1 com exit 0/1 vira uma checagem que qualquer agendador entende.

</details>

**O que aprendemos**

- Script .ps1 é uma lista de comandos num arquivo.
- -ExecutionPolicy Bypass libera só aquela execução.
- Leia um script antes de rodar, sempre.

**Para ir além:** O VS Code com a extensão PowerShell mostra erros enquanto você digita e deixa rodar linha por linha (F8).

---

### 12. Quando dá erro: try, catch e o que fazer

*Avançado · 15 min · terminal*

**Objetivo:** Fazer o script reagir a erro em vez de seguir em frente quebrado.

**Explicação**

O PowerShell tem dois tipos de erro: o que para tudo (terminating) e o que só avisa e continua (non-terminating, o mais comum). try/catch só pega o primeiro tipo; -ErrorAction Stop transforma o aviso em erro que para, para o catch pegar. Programas externos (kubectl, docker) não disparam catch: confira $LASTEXITCODE.

**Faça como eu fiz**

1. Um erro que só avisa e segue:
   ```
   Get-Item C:\nao-existe; "continuou mesmo assim"
   ```
   <br>*Por quê:* O texto vermelho aparece, mas o próximo comando roda mesmo assim.
2. Agora pegando o erro:
   ```
   try { Get-Item C:\nao-existe -ErrorAction Stop; "achou" } catch { "não achei: $($_.Exception.Message)" }
   ```
   <br>*Por quê:* -ErrorAction Stop faz o erro parar o bloco; o catch recebe o erro em $_.
3. Erro de rede com tempo máximo:
   ```
   try { Invoke-RestMethod http://localhost:9999 -TimeoutSec 3 } catch { "serviço fora: $($_.Exception.Message)" }
   ```
   <br>*Por quê:* -TimeoutSec evita que o script fique preso esperando um serviço que caiu.
4. Programa externo: confira o código de saída:
   ```
   kubectl -n balcao get deploy nao-existe 2>$null; if ($LASTEXITCODE -ne 0) { "kubectl falhou com $LASTEXITCODE" }
   ```
   <br>*Por quê:* O catch não pega erro do kubectl. $LASTEXITCODE sim. 2>$null esconde a mensagem dele.

**O que você deve ver:** O primeiro segue depois do erro; os outros três caem no tratamento com uma mensagem clara.

**Travei aqui (erros comuns)**

- Envolver kubectl num try/catch e achar que está protegido: não está.
- Pôr $ErrorActionPreference = "Stop" no topo do script e esquecer: aí qualquer aviso derruba tudo. É útil, mas saiba que está lá.

**Desafio** (conferido pelo terminal do console)

Escreva um try/catch que avisa se o Grafana (porta 3000) não responder em 3 segundos.

<details><summary>Solução</summary>

```
try { Invoke-RestMethod http://localhost:3000/api/health -TimeoutSec 3 | Out-Null; "ok" } catch { "Grafana fora: $($_.Exception.Message)" }
```

Erro de rede é terminating: o catch pega.

</details>

**Exercício**

Por que o catch não pegou o erro do Get-Item?

- Porque era um erro que só avisa; precisa de -ErrorAction Stop para virar erro que para.
- Porque try/catch não existe no PowerShell.
- Porque faltou aspas no caminho.

<details><summary>Resposta comentada</summary>

- ✅ **Porque era um erro que só avisa; precisa de -ErrorAction Stop para virar erro que para.** Isso. try/catch só pega erros terminating.
- ❌ **Porque try/catch não existe no PowerShell.** Existe; só pega o tipo certo de erro.
- ❌ **Porque faltou aspas no caminho.** O caminho estava certo; o tipo do erro é o que importa.

</details>

<details><summary>Resposta da prática</summary>

try/catch + -ErrorAction Stop para cmdlets; $LASTEXITCODE para programas externos.

</details>

**O que aprendemos**

- Erros que param (terminating) e que só avisam (non-terminating).
- -ErrorAction Stop transforma aviso em erro para o catch.
- Programa externo: confira $LASTEXITCODE.

**Para ir além:** finally { } roda sempre, com erro ou sem: é onde se desfaz o que o script mudou (como o -Desfazer do treino.ps1).

---

### 13. Agendar a checagem (e desfazer)

*Especialista · 20 min · terminal*

**Objetivo:** Fazer o Windows rodar seu script sozinho, de 15 em 15 minutos, guardando o resultado.

**Explicação**

O Agendador de Tarefas é o cron do Windows. Uma tarefa tem três partes: a ação (o que roda), o gatilho (quando) e as configurações (o que fazer se falhar). Aqui você agenda o checa.ps1 do exercício anterior e grava o resultado num log. No fim, apaga a tarefa: o servidor volta como estava.

**Faça como eu fiz**

1. O que vai rodar:
   ```
   $acao = New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -ExecutionPolicy Bypass -Command & C:\homelab-sre\lab\meus\checa.ps1 *>> C:\homelab-sre\lab\meus\checa.log"
   ```
   <br>*Por quê:* O próprio PowerShell rodando o seu script; *>> manda toda a saída para o fim do checa.log.
2. Quando: daqui a 1 minuto e depois de 15 em 15:
   ```
   $quando = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
   ```
   <br>*Por quê:* -Once -At + -RepetitionInterval = repete a partir desse horário.
3. Registre a tarefa:
   ```
   Register-ScheduledTask -TaskName "MeuChecaHomelab" -Action $acao -Trigger $quando
   ```
   <br>*Por quê:* Fica em Agendador de Tarefas › Biblioteca. Sem -User, roda só com você logado e não pede senha.
4. Rode agora e veja o resultado:
   ```
   Start-ScheduledTask MeuChecaHomelab; Start-Sleep 8; Get-ScheduledTaskInfo MeuChecaHomelab | Select-Object LastRunTime, LastTaskResult; Get-Content C:\homelab-sre\lab\meus\checa.log -Tail 3
   ```
   <br>*Por quê:* LastTaskResult 0 = o script saiu com exit 0.
5. Desfaça: apague a tarefa:
   ```
   Unregister-ScheduledTask MeuChecaHomelab -Confirm:$false
   ```
   <br>*Por quê:* Sempre deixe o servidor como achou. -Confirm:$false não pergunta.

**O que você deve ver:** LastTaskResult 0 e as linhas de status no checa.log. Depois do último passo, Get-ScheduledTask MeuChecaHomelab dá erro (não existe mais).

**Travei aqui (erros comuns)**

- Usar caminho relativo na tarefa: o Agendador não roda na sua pasta. Use sempre o caminho completo.
- Esquecer de apagar tarefas de teste: elas ficam rodando para sempre, gastando máquina e enchendo log.

**Desafio** (conferido pelo terminal do console)

Liste as tarefas agendadas cujo nome começa com “Meu”.

<details><summary>Solução</summary>

`Get-ScheduledTask Meu*`

O * funciona no nome da tarefa.

</details>

**Exercício**

Quais as três partes de uma tarefa agendada?

- Ação (o que roda), gatilho (quando) e configurações (o que fazer se falhar).
- Usuário, senha e pasta.
- Início, meio e fim.

<details><summary>Resposta comentada</summary>

- ✅ **Ação (o que roda), gatilho (quando) e configurações (o que fazer se falhar).** Isso. New-ScheduledTaskAction, New-ScheduledTaskTrigger e Register-ScheduledTask.
- ❌ **Usuário, senha e pasta.** São detalhes de execução, não as partes da tarefa.
- ❌ **Início, meio e fim.** Não são termos do Agendador de Tarefas.

</details>

<details><summary>Resposta da prática</summary>

Ação + gatilho + Register-ScheduledTask; Get-ScheduledTaskInfo mostra o resultado; Unregister desfaz.

</details>

**O que aprendemos**

- O Agendador de Tarefas é o cron do Windows.
- LastTaskResult 0 quer dizer que rodou certo.
- Unregister-ScheduledTask desfaz: o servidor volta como estava.

**Para ir além:** Em produção, o resultado iria para o Prometheus (um arquivo .prom lido pelo windows_exporter) e um alerta avisaria; aí ninguém precisa ler log.

---

### 14. Terminal produtivo: histórico, atalhos e perfil

*Especialista · 15 min · terminal*

**Objetivo:** Trabalhar rápido no terminal: achar comandos antigos, criar atalhos e guardar tudo no perfil.

**Explicação**

O PSReadLine (a parte do PowerShell que cuida da linha que você digita) guarda o histórico de todas as sessões. Ctrl+R busca nele. Funções curtas viram atalhos (kw em vez de kubectl -n balcao). O arquivo $PROFILE roda toda vez que um PowerShell abre: o que você puser lá vale sempre.

**Faça como eu fiz**

1. O histórico desta sessão:
   ```
   Get-History | Select-Object -Last 10
   ```
   <br>*Por quê:* Get-History (apelido h) mostra o que você rodou aqui. O PSReadLine guarda também o das sessões anteriores.
2. Busque um comando antigo: aperte Ctrl+R e digite "logs".
   <br>*Por quê:* Ctrl+R de novo vai para o anterior; Enter roda; Esc desiste. É o atalho que mais economiza tempo.
3. Crie um atalho para o namespace do homelab:
   ```
   function kw { kubectl -n balcao @args }; kw get pods
   ```
   <br>*Por quê:* @args repassa tudo o que você digitar depois. kw get pods = kubectl -n balcao get pods.
4. Onde fica o seu perfil:
   ```
   $PROFILE; Test-Path $PROFILE
   ```
   <br>*Por quê:* O arquivo pode ainda não existir; Test-Path diz.
5. Guarde o atalho no perfil (vale em todo terminal novo):
   ```
   New-Item -ItemType Directory -Force (Split-Path $PROFILE) | Out-Null; Add-Content $PROFILE "function kw { kubectl -n balcao @args }"
   ```
   <br>*Por quê:* Cria a pasta do perfil se faltar e acrescenta a função no fim (Add-Content não apaga o que já tem). Depois clique em "reconectar" e teste kw get pods.

**O que você deve ver:** kw get pods funcionando também depois de reconectar o terminal.

**Travei aqui (erros comuns)**

- Criar o perfil com New-Item -ItemType File -Force: se ele já existir, vira um arquivo vazio. Para acrescentar, use Add-Content.
- Pôr comandos lentos no perfil: todo terminal novo fica lento para abrir.

**Desafio** (conferido pelo terminal do console)

Crie a função kb que mostra os últimos logs da borda.

<details><summary>Solução</summary>

`function kb { kubectl -n balcao logs deploy/balcao-borda --tail=20 @args }`

@args repassa o que você escrever depois (ex.: kb -f).

</details>

**Exercício**

Onde guardar um atalho (função) para ele valer em todo terminal novo?

- No arquivo $PROFILE, que roda toda vez que um PowerShell abre.
- No histórico (Get-History).
- Numa variável $atalho.

<details><summary>Resposta comentada</summary>

- ✅ **No arquivo $PROFILE, que roda toda vez que um PowerShell abre.** Isso. O que estiver lá vale sempre.
- ❌ **No histórico (Get-History).** O histórico só lembra comandos; não recria funções.
- ❌ **Numa variável $atalho.** Variáveis somem quando o terminal fecha.

</details>

<details><summary>Resposta da prática</summary>

Ctrl+R busca no histórico; funções no $PROFILE viram atalhos permanentes.

</details>

**O que aprendemos**

- O PSReadLine guarda o histórico; Ctrl+R busca nele.
- Funções curtas viram atalhos (kw = kubectl -n balcao).
- $PROFILE roda a cada terminal novo.

**Para ir além:** Set-PSReadLineOption -PredictionSource History mostra em cinza a sugestão do histórico enquanto você digita (precisa do PSReadLine 2.1+; Get-Module PSReadLine mostra a versão).

---

