# Curso 3: Kubernetes

Kubectl, pods, probes, recursos, rollout e RBAC.

**Meta:** Operar e depurar o cluster sozinho: do kubectl get ao rollback, probes, limites e permissões.

[← todos os cursos](README.md) · 13 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Raio-x do cluster](#1-raio-x-do-cluster)
2. [Quem come memória no cluster](#2-quem-come-memória-no-cluster)
3. [Anatomia de um pod: describe e YAML](#3-anatomia-de-um-pod-describe-e-yaml)
#### Nível 2 · Operação

4. [Eventos do cluster](#4-eventos-do-cluster)
5. [Escalar e voltar um deployment](#5-escalar-e-voltar-um-deployment)
#### Nível 3 · Diagnóstico

6. [Quem reiniciou mais, e por quê](#6-quem-reiniciou-mais-e-por-quê)
7. [Probes: liveness x readiness](#7-probes-liveness-x-readiness)
8. [Requests, limits e QoS](#8-requests-limits-e-qos)
#### Nível 4 · Avançado

9. [Volumes e o MinIO](#9-volumes-e-o-minio)
10. [RBAC: o que o Atlas pode e não pode](#10-rbac-o-que-o-atlas-pode-e-não-pode)
11. [Rollout, histórico e rollback](#11-rollout-histórico-e-rollback)
#### Nível 5 · Especialista

12. [Manifesto do zero, pronto para produção](#12-manifesto-do-zero-pronto-para-produção)
13. [Depurar sem shell: kubectl debug](#13-depurar-sem-shell-kubectl-debug)

---

### 1. Raio-x do cluster

*Fundamentos · 10 min · kubernetes*

**Objetivo:** Saber o que roda no cluster: namespaces, pods e em que nó.

**Explicação**

Namespace é uma pasta lógica do cluster (balcao, tf-lab, kube-system). Pod é a menor unidade que o Kubernetes roda: um ou mais containers que sobem e morrem juntos. Quase nunca você cria pod direto: um Deployment ou StatefulSet cria e mantém os pods.

**Faça como eu fiz**

1. Abra um PowerShell (ou o terminal do Atlas, ›_).
   <br>*Por quê:* O kubectl do Docker Desktop já vem configurado para o cluster dele (contexto docker-desktop).
2. Os namespaces:
   ```
   kubectl get ns
   ```
   <br>*Por quê:* kube-system é do próprio Kubernetes; balcao, tf-lab e monitoring são do homelab.
3. Todos os pods, com o nó e o IP:
   ```
   kubectl get pods -A -o wide
   ```
   <br>*Por quê:* -A = todos os namespaces; -o wide mostra nó e IP. READY 1/1 = containers prontos / total.
4. Quem cria os pods do balcao:
   ```
   kubectl -n balcao get deploy,statefulset
   ```
   <br>*Por quê:* Deployment para apps sem estado, StatefulSet para banco (nome e disco fixos).

**O que você deve ver:** Um nó só (docker-desktop) e todos os pods Running com READY completo.

**Travei aqui (erros comuns)**

- Esquecer o -n e achar que o namespace está vazio (o padrão é default).

**Desafio** (conferido pelo terminal do console)

Liste os pods só do namespace kube-system, mostrando em que nó cada um roda.

<details><summary>Solução</summary>

`kubectl -n kube-system get pods -o wide`

kube-system é onde ficam as peças do próprio Kubernetes.

</details>

**Exercício**

Quase nunca se cria um pod direto. Quem cria e mantém os pods do balcao?

- Um Deployment (ou StatefulSet), que recria o pod se ele morrer.
- O Docker Desktop, um por container.
- O namespace balcao.

<details><summary>Resposta comentada</summary>

- ✅ **Um Deployment (ou StatefulSet), que recria o pod se ele morrer.** Isso. Pod sozinho que morre fica morto; o controlador garante o número certo.
- ❌ **O Docker Desktop, um por container.** O Docker Desktop só hospeda o cluster. Quem decide os pods é o Kubernetes.
- ❌ **O namespace balcao.** Namespace é só uma pasta lógica: agrupa, mas não cria nada.

</details>

<details><summary>Resposta da prática</summary>

sum(kube_pod_status_ready{condition="true"}) conta os pods prontos.

</details>

**O que aprendemos**

- Namespace é uma pasta lógica do cluster.
- Pod é a menor unidade que roda: um ou mais containers juntos.
- kubectl get pods -A -o wide mostra tudo, com o nó e o IP.

---

### 2. Quem come memória no cluster

*Fundamentos · 10 min · kubernetes*

**Objetivo:** Usar o metrics-server para ver consumo de CPU e memória por pod.

**Explicação**

O metrics-server coleta o uso atual de CPU e memória de cada pod a cada ~15 s. É o que o kubectl top e o autoscaler usam. CPU aparece em millicores: 1000m = 1 núcleo.

**Faça como eu fiz**

1. O nó:
   ```
   kubectl top nodes
   ```
   <br>*Por quê:* Uso total e porcentagem do que o nó tem.
2. Os pods, do que mais usa memória para o que menos:
   ```
   kubectl top pods -A --sort-by=memory
   ```
   <br>*Por quê:* --sort-by=memory ordena. Repare no Mongo e no MinIO.
3. Compare com o card Kubernetes do console do homelab.
   <br>*Por quê:* O console lê o mesmo dado pelo Prometheus (kube-state-metrics e metrics-server).

**O que você deve ver:** Uma lista com o Mongo do balcao entre os primeiros.

**Travei aqui (erros comuns)**

- Ler 250m como 250 MB: m em CPU é milicore; memória vem em Mi.

**Desafio** (conferido pelo terminal do console)

Mostre os pods do namespace balcao ordenados por CPU.

<details><summary>Solução</summary>

`kubectl -n balcao top pods --sort-by=cpu`

Mesmo comando da aula, outra ordenação e outro namespace.

</details>

**Exercício**

No kubectl top, um pod aparece com 250m de CPU. Quanto é isso?

- Um quarto de núcleo (1000m = 1 núcleo).
- 250 MB de memória.
- 250 minutos de uso.

<details><summary>Resposta comentada</summary>

- ✅ **Um quarto de núcleo (1000m = 1 núcleo).** Isso. m = millicores.
- ❌ **250 MB de memória.** Memória aparece em Mi; o m na coluna de CPU é milésimo de núcleo.
- ❌ **250 minutos de uso.** É uso atual, não tempo acumulado.

</details>

**O que aprendemos**

- O metrics-server mede CPU e memória atuais de cada pod.
- kubectl top pods -A --sort-by=memory ordena pelos maiores.
- CPU em millicores: 1000m = 1 núcleo.

---

### 3. Anatomia de um pod: describe e YAML

*Fundamentos · 15 min · kubernetes*

**Objetivo:** Ler a ficha completa de um pod e achar imagem, estado, eventos e recursos.

**Explicação**

kubectl describe é o raio-x legível: imagem, estado de cada container, probes, volumes e, no fim, os eventos (o histórico recente do que aconteceu com o pod). kubectl get -o yaml é a verdade crua que o cluster guarda.

**Faça como eu fiz**

1. Pegue o nome do pod do exportador:
   ```
   kubectl -n balcao get pods -l app=mongo-exporter
   ```
   <br>*Por quê:* -l filtra por rótulo (label). Pods de um Deployment herdam os rótulos do template.
2. A ficha completa:
   ```
   kubectl -n balcao describe pod -l app=mongo-exporter
   ```
   <br>*Por quê:* Leia de cima para baixo: Image, State, Ready, Restart Count, Limits/Requests, Liveness/Readiness e Events.
3. O YAML do Deployment:
   ```
   kubectl -n balcao get deploy mongo-exporter -o yaml
   ```
   <br>*Por quê:* spec = o que você pediu; status = o que o cluster conseguiu. Toda a lógica do Kubernetes é fazer status alcançar spec.
4. Só a imagem, com jsonpath:
   ```
   kubectl -n balcao get deploy mongo-exporter -o jsonpath="{.spec.template.spec.containers[0].image}"
   ```
   <br>*Por quê:* jsonpath extrai um campo. Útil em script.

**O que você deve ver:** Os eventos no fim do describe (pode estar vazio se nada aconteceu na última hora).

**Travei aqui (erros comuns)**

- Editar o pod direto: o Deployment recria do template e sua mudança some. Mude o Deployment.

**Desafio** (conferido pelo terminal do console)

Mostre só a imagem do StatefulSet do banco (mongodb) com jsonpath.

<details><summary>Solução</summary>

```
kubectl -n balcao get statefulset mongodb -o jsonpath="{.spec.template.spec.containers[0].image}"
```

StatefulSet tem o mesmo template de pod que o Deployment.

</details>

**Exercício**

Onde ver o que aconteceu recentemente com um pod (imagem baixada, probe falhou)?

- Na seção Events, no fim do kubectl describe pod.
- No kubectl get pod -o yaml.
- No log da aplicação.

<details><summary>Resposta comentada</summary>

- ✅ **Na seção Events, no fim do kubectl describe pod.** Isso. Os eventos são o histórico recente do pod.
- ❌ **No kubectl get pod -o yaml.** O YAML traz o estado guardado, mas não o histórico de eventos.
- ❌ **No log da aplicação.** O log é o que o app escreve; eventos são o que o cluster fez com o pod.

</details>

**O que aprendemos**

- describe é o raio-x legível: imagem, estado, probes e eventos.
- get -o yaml é a verdade crua que o cluster guarda.
- jsonpath extrai um campo só, como a imagem.

---

### 4. Eventos do cluster

*Operação · 10 min · kubernetes*

**Objetivo:** Ler os eventos recentes e separar ruído de problema.

**Explicação**

Eventos são o diário do cluster: pod agendado, imagem baixada, probe falhou, container morto por memória. Duram cerca de 1 hora. Type Warning é o que merece olhar.

**Faça como eu fiz**

1. Os 20 mais recentes:
   ```
   kubectl get events -A --sort-by=.lastTimestamp | Select-Object -Last 20
   ```
   <br>*Por quê:* Ordenados pelo último acontecimento. Select-Object -Last porque o servidor é PowerShell.
2. Só avisos:
   ```
   kubectl get events -A --field-selector type=Warning
   ```
   <br>*Por quê:* --field-selector filtra no servidor, mais leve que filtrar depois.
3. Para cada aviso, diga se é ruído ou problema.
   <br>*Por quê:* Unhealthy de probe que passou logo depois é ruído; BackOff, OOMKilled e FailedScheduling quase sempre são problema.

**O que você deve ver:** Poucos ou nenhum Warning em dia calmo; durante um incidente de cluster, vários.

**Travei aqui (erros comuns)**

- Achar que evento é log da aplicação: é o que o Kubernetes fez com o pod, não o que o app escreveu.

**Desafio** (conferido pelo terminal do console)

Liste os eventos só do namespace balcao, ordenados pelo horário.

<details><summary>Solução</summary>

`kubectl -n balcao get events --sort-by=.lastTimestamp`

-n troca o -A da aula: só o namespace que interessa.

</details>

**Exercício**

Entre os eventos, quais merecem atenção primeiro?

- Os de type Warning.
- Os mais antigos.
- Todos igualmente.

<details><summary>Resposta comentada</summary>

- ✅ **Os de type Warning.** Isso. Normal é o dia a dia (pod agendado, imagem baixada).
- ❌ **Os mais antigos.** Eventos duram cerca de 1 hora; o que importa é o tipo, não a idade.
- ❌ **Todos igualmente.** Ler todos é afogar-se em ruído. Comece pelos avisos.

</details>

**O que aprendemos**

- Eventos são o diário do cluster e duram cerca de 1 hora.
- --sort-by=.lastTimestamp ordena; --field-selector type=Warning filtra.
- Para cada aviso, pergunte: é ruído ou problema?

---

### 5. Escalar e voltar um deployment

*Operação · 15 min · kubernetes*

**Objetivo:** Mudar o número de réplicas e ver o controlador trabalhar.

**Explicação**

O Deployment guarda quantas réplicas você quer. O controlador compara com quantas existem e cria ou apaga pods até bater. É o laço de reconciliação, a ideia central do Kubernetes.

**Faça como eu fiz**

1. Peça 2 réplicas:
   ```
   kubectl -n balcao scale deploy/mongo-exporter --replicas=2
   ```
   <br>*Por quê:* Você mudou o spec. O controlador vê a diferença e cria um pod.
2. Assista ao vivo (Ctrl+C para sair):
   ```
   kubectl -n balcao get pods -l app=mongo-exporter -w
   ```
   <br>*Por quê:* -w (watch) mostra cada mudança: Pending → ContainerCreating → Running.
3. Veja no Prometheus:
   ```
   kube_deployment_status_replicas_available{namespace="balcao",deployment="mongo-exporter"}
   ```
   <br>*Por quê:* Réplicas disponíveis subindo para 2.
4. Volte para 1:
   ```
   kubectl -n balcao scale deploy/mongo-exporter --replicas=1
   ```
   <br>*Por quê:* O controlador apaga o pod mais novo. Sempre volte ao estado original no lab.

**O que você deve ver:** Dois pods Running por um tempo e depois um só.

**Travei aqui (erros comuns)**

- Apagar o pod na mão achando que diminui as réplicas: o controlador recria na hora.

**Desafio** (conferido pelo terminal do console)

Escale o mongo-exporter para 3 réplicas, assista e depois volte para 1.

<details><summary>Solução</summary>

`kubectl -n balcao scale deploy/mongo-exporter --replicas=3  (e depois --replicas=1)`

O controlador cria 2 pods para chegar em 3. Não esqueça de voltar para 1.

</details>

**Exercício**

Você pediu 2 réplicas e apagou um pod na mão. O que acontece?

- O controlador vê 1 em vez de 2 e cria outro pod.
- Fica 1 réplica até você rodar scale de novo.
- O Deployment é apagado junto.

<details><summary>Resposta comentada</summary>

- ✅ **O controlador vê 1 em vez de 2 e cria outro pod.** Isso é o laço de reconciliação: desejado × real, até bater.
- ❌ **Fica 1 réplica até você rodar scale de novo.** O Deployment guarda o desejado (2) e corrige sozinho.
- ❌ **O Deployment é apagado junto.** Apagar o pod não mexe no Deployment.

</details>

**O que aprendemos**

- O Deployment guarda quantas réplicas você quer.
- O controlador cria ou apaga pods até o real bater com o desejado.
- kubectl scale muda o desejado; -w assiste ao vivo.

---

### 6. Quem reiniciou mais, e por quê

*Diagnóstico · 15 min · kubernetes*

**Objetivo:** Achar o container que mais reinicia e ler o motivo da última morte.

**Explicação**

Reinício alto é sintoma: o processo morreu (erro, falta de memória) ou a liveness probe mandou reiniciar. O describe mostra o Last State com o Reason (Error, OOMKilled, Completed) e o código de saída: 137 = morto por sinal (memória), 1 = erro do app.

**Faça como eu fiz**

1. Ordene os pods por reinícios:
   ```
   kubectl get pods -A --sort-by='.status.containerStatuses[0].restartCount'
   ```
   <br>*Por quê:* O caminho aponta o contador do primeiro container de cada pod.
2. No último da lista, leia Last State, Reason e Exit Code:
   ```
   kubectl describe pod <pod> -n <ns>
   ```
   <br>*Por quê:* É a causa da morte anterior.
3. Leia o log da vida anterior:
   ```
   kubectl logs <pod> -n <ns> --previous
   ```
   <br>*Por quê:* --previous mostra o que o container escreveu antes de morrer. É onde está a mensagem de erro.
4. Conte os reinícios somados pelo Prometheus:
   ```
   sum(kube_pod_container_status_restarts_total)
   ```
   <br>*Por quê:* Esse contador não zera quando o pod reinicia; só quando o pod é recriado.

**O que você deve ver:** Um pod do sistema ou do balcao com alguns reinícios antigos, quase sempre de quando a máquina reiniciou.

**Travei aqui (erros comuns)**

- Olhar só o log atual: a causa está na vida anterior (--previous).

**Desafio** (conferido pelo terminal do console)

Leia o log da vida anterior de um pod do kube-system que já reiniciou.

<details><summary>Solução</summary>

`kubectl -n kube-system logs <pod> --previous`

Ache o pod com reinício em kubectl -n kube-system get pods; --previous lê a vida que morreu.

</details>

**Exercício**

O describe mostra Last State: Terminated, Reason: OOMKilled, Exit Code: 137. O que houve?

- O container passou do limite de memória e foi morto.
- O app terminou normalmente.
- A imagem não foi encontrada.

<details><summary>Resposta comentada</summary>

- ✅ **O container passou do limite de memória e foi morto.** Isso. 137 = morto por sinal; OOMKilled diz que foi por memória.
- ❌ **O app terminou normalmente.** Término normal seria Completed com código 0.
- ❌ **A imagem não foi encontrada.** Imagem errada nem deixa o container começar (ErrImagePull).

</details>

**O que aprendemos**

- Reinício alto é sintoma: o processo morreu ou a liveness mandou reiniciar.
- Last State, Reason e Exit Code dizem como foi a última morte.
- kubectl logs --previous lê o log da vida anterior.

---

### 7. Probes: liveness x readiness

*Diagnóstico · 20 min · kubernetes*

**Objetivo:** Entender como o Kubernetes decide se um container está vivo e se pode receber tráfego.

**Explicação**

Readiness pergunta "pode receber tráfego?": se falha, o pod sai do Service mas continua vivo. Liveness pergunta "está travado?": se falha, o container é reiniciado. Startup protege apps que demoram a subir. Probe mal configurada reinicia app saudável ou manda tráfego para app que não está pronto.

**Faça como eu fiz**

1. Veja as probes do Mongo do balcao:
   ```
   kubectl -n balcao describe statefulset
   ```
   <br>*Por quê:* Procure Liveness e Readiness: tipo (exec, http, tcp), delay, timeout, período e falhas permitidas.
2. Leia o detalhe em YAML:
   ```
   kubectl -n balcao get statefulset -o yaml
   ```
   <br>*Por quê:* timeoutSeconds: quanto a probe espera. No Mongo precisou ser 10: com o notebook carregado, 1 s não bastava e ele reiniciava à toa.
3. Ache nos eventos se alguma probe falhou:
   ```
   kubectl get events -A --field-selector reason=Unhealthy
   ```
   <br>*Por quê:* Unhealthy = probe falhou. Se vem seguido de Killing, foi a liveness.
4. Responda: um banco lento deve falhar a readiness ou a liveness?
   <br>*Por quê:* Readiness. Lentidão não se cura reiniciando; reiniciar um banco piora tudo.

**O que você deve ver:** Probes com timeout generoso no Mongo e, se houver, eventos Unhealthy antigos.

**Travei aqui (erros comuns)**

- Liveness que testa dependência externa (o banco): o banco cai e todos os apps reiniciam em cascata.

**Desafio** (conferido pelo terminal do console)

Mostre a readinessProbe do deployment balcao-api (com jsonpath ou describe).

<details><summary>Solução</summary>

```
kubectl -n balcao get deploy balcao-api -o jsonpath="{.spec.template.spec.containers[0].readinessProbe}"
```

A API tem readiness em /health: se o banco some, o pod sai do Service sem reiniciar.

</details>

**Exercício**

O banco ficou lento por um minuto. Qual probe deveria falhar?

- A readiness: o pod sai do Service até voltar, sem ser reiniciado.
- A liveness, para reiniciar logo.
- Nenhuma: probe só olha se a porta abre.

<details><summary>Resposta comentada</summary>

- ✅ **A readiness: o pod sai do Service até voltar, sem ser reiniciado.** Isso. Reiniciar um banco lento só piora; tirar do tráfego dá tempo.
- ❌ **A liveness, para reiniciar logo.** Reiniciar por lentidão vira um ciclo de reinícios. Liveness é para processo travado.
- ❌ **Nenhuma: probe só olha se a porta abre.** Probe pode ser HTTP, comando ou TCP, e checa o que você configurar.

</details>

<details><summary>Resposta da prática</summary>

Readiness: tira o pod do tráfego sem matar. Liveness só para travamento de verdade.

</details>

**O que aprendemos**

- Readiness: "pode receber tráfego?" Se falha, sai do Service.
- Liveness: "está travado?" Se falha, reinicia o container.
- Probe mal configurada reinicia app saudável ou manda tráfego para app que não está pronto.

---

### 8. Requests, limits e QoS

*Diagnóstico · 15 min · kubernetes*

**Objetivo:** Ler quanto cada pod reserva e quanto pode usar, e o que acontece quando passa.

**Explicação**

Request é a reserva: o agendador só põe o pod num nó com aquela folga. Limit é o teto: passou da memória, o container é morto (OOMKilled); passou da CPU, ele é freado (throttling). A combinação dá a classe de QoS: Guaranteed, Burstable ou BestEffort (o primeiro a ser despejado).

**Faça como eu fiz**

1. Quanto o nó tem reservado:
   ```
   kubectl describe node docker-desktop
   ```
   <br>*Por quê:* Allocated resources mostra a soma dos requests e limits contra a capacidade.
2. Requests e limits de cada pod do balcao:
   ```
   kubectl -n balcao get pods -o custom-columns=POD:.metadata.name,REQ_MEM:.spec.containers[*].resources.requests.memory,LIM_MEM:.spec.containers[*].resources.limits.memory,QOS:.status.qosClass
   ```
   <br>*Por quê:* custom-columns monta uma tabela com os campos que você escolher.
3. Pelo Prometheus, o teto de memória somado do balcao:
   ```
   sum(kube_pod_container_resource_limits{namespace="balcao",resource="memory"}) / 1e6
   ```
   <br>*Por quê:* kube-state-metrics expõe os limits de cada container.
4. Veja o LimitRange e a cota do tf-lab:
   ```
   kubectl -n tf-lab describe quota,limitrange
   ```
   <br>*Por quê:* Cota limita o namespace inteiro; LimitRange põe padrão em container sem limite.

**O que você deve ver:** Pods Burstable no balcao e a cota do tf-lab com 4 pods e 256 Mi.

**Travei aqui (erros comuns)**

- Limit de CPU muito baixo e o app ficar lento sem nenhum erro (é o throttling).

**Desafio** (conferido pelo terminal do console)

Descubra a classe de QoS do pod mongodb-0.

<details><summary>Solução</summary>

`kubectl -n balcao get pod mongodb-0 -o jsonpath="{.status.qosClass}"`

A QoS sai da combinação de requests e limits.

</details>

**Exercício**

Um container passou do limit de CPU. O que acontece?

- Ele é freado (throttling) e fica mais lento, mas não morre.
- Ele é morto e reinicia.
- O nó inteiro desliga.

<details><summary>Resposta comentada</summary>

- ✅ **Ele é freado (throttling) e fica mais lento, mas não morre.** Isso. CPU dá para frear; memória não, por isso memória mata e CPU freia.
- ❌ **Ele é morto e reinicia.** Isso acontece com memória (OOMKilled).
- ❌ **O nó inteiro desliga.** O limite protege justamente o nó: só aquele container é contido.

</details>

**O que aprendemos**

- Request é reserva (usado para agendar); limit é teto.
- Passou da memória: OOMKilled. Passou da CPU: throttling.
- QoS: Guaranteed, Burstable, BestEffort (o primeiro a sair se faltar recurso).

---

### 9. Volumes e o MinIO

*Avançado · 20 min · kubernetes*

**Objetivo:** Entender PVC, PV e StorageClass: onde os dados moram quando o pod morre.

**Explicação**

Pod é descartável; dado não. O PVC é o pedido de disco ("quero 1 Gi"); o PV é o disco de verdade; a StorageClass é quem cria o PV sob demanda. No Docker Desktop a StorageClass hostpath cria uma pasta dentro da VM do Docker.

**Faça como eu fiz**

1. Os pedidos de disco:
   ```
   kubectl get pvc -A
   ```
   <br>*Por quê:* STATUS Bound = o pedido foi atendido por um PV.
2. Detalhe do pedido do MinIO:
   ```
   kubectl describe pvc -n balcao <nome>
   ```
   <br>*Por quê:* Volume = o PV ligado; StorageClass = quem criou.
3. Os discos e quem os cria:
   ```
   kubectl get pv; kubectl get storageclass
   ```
   <br>*Por quê:* Reclaim Policy Delete = apagar o PVC apaga o dado. Retain = o dado fica.
4. Explique em uma frase onde os dados do MinIO ficam no disco.
   <br>*Por quê:* Numa pasta hostpath dentro da VM do Docker Desktop, não no C: do Windows direto.

**O que você deve ver:** PVCs Bound no balcao, StorageClass hostpath (padrão).

**Travei aqui (erros comuns)**

- Apagar o PVC para "limpar" e perder o dado (Reclaim Policy Delete).

**Desafio** (conferido pelo terminal do console)

Liste os pedidos de disco (PVC) só do namespace balcao.

<details><summary>Solução</summary>

`kubectl -n balcao get pvc`

A coluna CAPACITY mostra o tamanho; STATUS Bound quer dizer que tem disco ligado.

</details>

**Exercício**

O pod do MinIO foi recriado. Os arquivos somem?

- Não: ficam no volume (PV) pedido pelo PVC, que sobrevive ao pod.
- Sim, tudo que estava no pod se perde.
- Só se a StorageClass for apagada.

<details><summary>Resposta comentada</summary>

- ✅ **Não: ficam no volume (PV) pedido pelo PVC, que sobrevive ao pod.** Isso. Pod é descartável; o dado mora no volume.
- ❌ **Sim, tudo que estava no pod se perde.** Só o que estivesse fora de volume se perderia. O MinIO grava no PVC.
- ❌ **Só se a StorageClass for apagada.** A StorageClass cria discos novos; apagá-la não apaga os que já existem.

</details>

**O que aprendemos**

- PVC é o pedido de disco; PV é o disco; StorageClass cria o PV sob demanda.
- kubectl get pvc -A mostra os pedidos e se estão Bound.
- No Docker Desktop, a classe hostpath cria uma pasta dentro da VM.

---

### 10. RBAC: o que o Atlas pode e não pode

*Avançado · 15 min · kubernetes*

**Objetivo:** Ler e testar permissões no Kubernetes com Role, RoleBinding e kubectl auth can-i.

**Explicação**

RBAC dá a cada identidade (usuário ou ServiceAccount) só o que ela precisa. Role lista verbos (get, list, patch, delete) sobre recursos num namespace; RoleBinding liga a Role a alguém. O Atlas tem a conta atlas no balcao: lê pods e logs e só altera o deployment mongo-exporter.

**Faça como eu fiz**

1. A Role do Atlas:
   ```
   kubectl -n balcao get role atlas-treino -o yaml
   ```
   <br>*Por quê:* Leia rules: apiGroups, resources, resourceNames e verbs.
2. O Atlas pode apagar pod?
   ```
   kubectl auth can-i delete pods -n balcao --as=system:serviceaccount:balcao:atlas
   ```
   <br>*Por quê:* --as finge ser outra identidade. Deve responder no.
3. Pode escalar o mongo-exporter?
   ```
   kubectl auth can-i patch deployment/mongo-exporter -n balcao --as=system:serviceaccount:balcao:atlas
   ```
   <br>*Por quê:* resourceNames restringe a um objeto só. Deve responder yes.
4. E em outro namespace?
   ```
   kubectl auth can-i get pods -n kube-system --as=system:serviceaccount:balcao:atlas
   ```
   <br>*Por quê:* Role vale só no namespace dela. Deve responder no.
5. Liste tudo o que ele pode no balcao:
   ```
   kubectl auth can-i --list -n balcao --as=system:serviceaccount:balcao:atlas
   ```
   <br>*Por quê:* Útil para auditoria.

**O que você deve ver:** no, yes, no, e uma lista curta de permissões.

**Travei aqui (erros comuns)**

- Dar ClusterRole cluster-admin para "funcionar logo": é a porta aberta clássica.

**Desafio** (conferido pelo terminal do console)

Pergunte se a conta atlas pode ler logs de pods no namespace balcao.

<details><summary>Solução</summary>

`kubectl auth can-i get pods/log -n balcao --as=system:serviceaccount:balcao:atlas`

Logs são um sub-recurso (pods/log). A resposta é yes: o Atlas precisa ler logs.

</details>

**Exercício**

Como saber, sem testar de verdade, se a conta atlas pode apagar pods?

- kubectl auth can-i delete pods -n balcao --as=system:serviceaccount:balcao:atlas
- Tentar apagar um pod com a conta e ver se dá erro.
- Ler o log do atlas-api.

<details><summary>Resposta comentada</summary>

- ✅ **kubectl auth can-i delete pods -n balcao --as=system:serviceaccount:balcao:atlas** Isso. can-i pergunta ao cluster sem executar nada.
- ❌ **Tentar apagar um pod com a conta e ver se dá erro.** Funciona, mas se puder, você apagou um pod de verdade.
- ❌ **Ler o log do atlas-api.** O log mostra o que ele fez, não o que ele pode fazer.

</details>

**O que aprendemos**

- Role lista verbos sobre recursos; RoleBinding liga a Role a alguém.
- auth can-i responde yes/no sem executar.
- Menor privilégio: cada conta só com o que precisa.

---

### 11. Rollout, histórico e rollback

*Avançado · 15 min · kubernetes*

**Objetivo:** Atualizar um Deployment sem derrubar nada e voltar uma revisão quando der errado.

**Explicação**

Rolling update troca os pods aos poucos: sobe um novo, espera ficar pronto, derruba um antigo. Cada mudança no template vira uma revisão (um ReplicaSet). rollout undo volta para a anterior em segundos. É o botão de pânico mais usado em produção.

**Faça como eu fiz**

1. Force uma revisão nova sem mudar a imagem:
   ```
   kubectl -n balcao rollout restart deploy/mongo-exporter
   ```
   <br>*Por quê:* restart muda uma anotação no template: o Kubernetes recria os pods com rolling update.
2. Acompanhe até terminar:
   ```
   kubectl -n balcao rollout status deploy/mongo-exporter
   ```
   <br>*Por quê:* rollout status espera o rollout acabar ou falhar. Ótimo em pipeline.
3. Veja o histórico e os ReplicaSets:
   ```
   kubectl -n balcao rollout history deploy/mongo-exporter; kubectl -n balcao get rs
   ```
   <br>*Por quê:* Cada revisão é um ReplicaSet; os antigos ficam com 0 réplicas para permitir o undo.
4. Volte para a revisão anterior:
   ```
   kubectl -n balcao rollout undo deploy/mongo-exporter
   ```
   <br>*Por quê:* undo sem --to-revision volta uma. Com --to-revision=N, vai direto para a N.

**O que você deve ver:** Um pod novo substituindo o antigo sem o alvo do Prometheus cair.

**Travei aqui (erros comuns)**

- Fazer kubectl edit e não anotar o motivo: use kubectl annotate deploy/x kubernetes.io/change-cause="motivo" para o histórico ficar legível.

**Desafio** (conferido pelo terminal do console)

Veja o histórico de revisões do deployment balcao-api (sem mudar nada).

<details><summary>Solução</summary>

`kubectl -n balcao rollout history deploy/balcao-api`

Cada revisão é um ReplicaSet; é para uma delas que o undo volta.

</details>

**Exercício**

A versão nova está dando erro. Qual o jeito mais rápido de voltar?

- kubectl rollout undo, que volta para a revisão anterior.
- Apagar o Deployment e criar de novo.
- Reiniciar o nó.

<details><summary>Resposta comentada</summary>

- ✅ **kubectl rollout undo, que volta para a revisão anterior.** Isso. É o botão de pânico mais usado: volta em segundos.
- ❌ **Apagar o Deployment e criar de novo.** Derruba tudo e demora mais. O undo troca aos poucos sem parar.
- ❌ **Reiniciar o nó.** Reiniciar o nó derruba o cluster inteiro e a versão ruim continua lá.

</details>

**O que aprendemos**

- Rolling update troca os pods aos poucos, sem derrubar o serviço.
- Cada mudança no template é uma revisão (um ReplicaSet).
- rollout history mostra as revisões; rollout undo volta.

---

### 12. Manifesto do zero, pronto para produção

*Especialista · 25 min · kubernetes*

**Objetivo:** Escrever um Deployment + Service com probes, recursos e segurança, e validar no servidor antes de aplicar.

**Explicação**

Um manifesto "pronto para produção" tem: réplicas, rótulos coerentes, requests e limits, readiness e liveness, securityContext sem root e um Service. --dry-run=server manda o manifesto para a API validar (inclusive cota e LimitRange) sem criar nada.

**Faça como eu fiz**

1. No servidor, crie C:\homelab-sre\lab\k8s-treino\web.yaml com um Deployment nginx:alpine de 1 réplica no namespace tf-lab.
   <br>*Por quê:* Use labels app: treino-web no metadata, no selector e no template: o selector precisa casar com os rótulos do template.
2. Acrescente resources (requests 16Mi/10m, limits 48Mi/100m), readinessProbe e livenessProbe httpGet na porta 80.
   <br>*Por quê:* A cota do tf-lab é pequena (4 pods, 256 Mi): sem limits o pod é recusado.
3. Acrescente um Service ClusterIP na porta 80 e valide:
   ```
   kubectl apply -f web.yaml --dry-run=server
   ```
   <br>*Por quê:* O servidor confere tudo, inclusive a cota, e responde "created (server dry run)".
4. Aplique, teste e apague:
   ```
   kubectl apply -f web.yaml; kubectl -n tf-lab port-forward svc/treino-web 8099:80; kubectl delete -f web.yaml
   ```
   <br>*Por quê:* port-forward abre um túnel da sua máquina até o Service. Apague no fim: o lab tem pouca memória.

**O que você deve ver:** "created (server dry run)" e depois o nginx respondendo em http://localhost:8099 no servidor.

**Travei aqui (erros comuns)**

- selector diferente dos labels do template: a API recusa.
- Esquecer limits e bater na cota.

**Desafio** (conferido pelo terminal do console)

Escreva outro manifesto, agora com httpd:alpine, e valide no servidor sem criar nada.

<details><summary>Solução</summary>

`kubectl apply -f httpd.yaml --dry-run=server`

O dry-run no servidor aplica as regras reais (cota, LimitRange) sem criar.

</details>

**Exercício**

O que o --dry-run=server faz?

- Manda o manifesto para a API validar (inclusive cota e LimitRange) sem criar nada.
- Cria o recurso num servidor de teste.
- Só confere a indentação do YAML no seu PC.

<details><summary>Resposta comentada</summary>

- ✅ **Manda o manifesto para a API validar (inclusive cota e LimitRange) sem criar nada.** Isso. É o ensaio geral com as regras reais do cluster.
- ❌ **Cria o recurso num servidor de teste.** Nada é criado em lugar nenhum.
- ❌ **Só confere a indentação do YAML no seu PC.** Isso seria o --dry-run=client, mais fraco. O server valida com o cluster.

</details>

<details><summary>Resposta da prática</summary>

Deployment com selector.matchLabels = template.metadata.labels = {app: treino-web}, resources, probes httpGet / porta 80, e Service com o mesmo selector.

</details>

**O que aprendemos**

- Manifesto pronto: réplicas, requests/limits, probes, securityContext e Service.
- --dry-run=server valida com as regras do cluster sem criar.
- port-forward testa um Service sem expor porta.

---

### 13. Depurar sem shell: kubectl debug

*Especialista · 20 min · kubernetes*

**Objetivo:** Investigar um container que não tem shell nem ferramentas, sem mudar a imagem.

**Explicação**

Imagens de produção costumam ser mínimas (distroless): sem sh, sem curl. O kubectl debug injeta um container efêmero com ferramentas no mesmo pod, compartilhando a rede e (com --target) os processos do container alvo.

**Faça como eu fiz**

1. Tente entrar no exportador:
   ```
   kubectl -n balcao exec -it deploy/mongo-exporter -- sh
   ```
   <br>*Por quê:* Provavelmente falha: a imagem não tem shell.
2. Pegue o nome do pod e injete um container de depuração:
   ```
   kubectl -n balcao debug -it <pod> --image=busybox:1.36 --target=exporter
   ```
   <br>*Por quê:* --target compartilha os processos com o container alvo (no mongo-exporter ele se chama exporter).
3. Dentro, veja os processos e teste a porta das métricas:
   ```
   ps; wget -qO- localhost:9216/metrics | head
   ```
   <br>*Por quê:* ps mostra o processo do exportador; wget confere se as métricas respondem de dentro do pod.
4. Saia com exit. O container efêmero fica registrado no pod até ele ser recriado.
   <br>*Por quê:* Containers efêmeros não podem ser removidos; um rollout restart limpa.

**O que você deve ver:** A lista de processos do exportador e as primeiras linhas de métrica.

**Travei aqui (erros comuns)**

- Usar exec com imagem distroless e concluir que "não dá para ver nada".

**Desafio** (conferido pelo terminal do console)

Injete um container de depuração no pod da borda (balcao-borda) e veja os processos dele.

<details><summary>Solução</summary>

`kubectl -n balcao debug -it <pod-da-borda> --image=busybox:1.36 --target=borda`

Com --target você vê os processos do container alvo (ps).

</details>

**Exercício**

A imagem do exportador não tem sh. Como investigar dentro do pod?

- kubectl debug com uma imagem de ferramentas (busybox) e --target no container alvo.
- Mudar a imagem de produção para uma com shell.
- kubectl exec com --force.

<details><summary>Resposta comentada</summary>

- ✅ **kubectl debug com uma imagem de ferramentas (busybox) e --target no container alvo.** Isso. Entra um container efêmero que vê a rede e os processos do alvo.
- ❌ **Mudar a imagem de produção para uma com shell.** Mudar a imagem só para depurar altera o que roda e exige rollout.
- ❌ **kubectl exec com --force.** Não existe esse atalho: sem sh na imagem, exec não tem o que rodar.

</details>

**O que aprendemos**

- Imagens mínimas (distroless) não têm shell nem ferramentas.
- kubectl debug injeta um container efêmero no mesmo pod.
- --target compartilha os processos do container alvo.

---

## Projeto final: incidentes desta área

Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.

- **Clientes vendo “Erro interno”** (nível 1, até 12 min) · [ver em incidentes.md](incidentes.md#clientes-vendo-erro-interno)
- **O app saiu do ar** (nível 1, até 10 min) · [ver em incidentes.md](incidentes.md#o-app-saiu-do-ar)
- **O app ficou lento** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-app-ficou-lento)
- **Tudo trava e depois dá erro** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#tudo-trava-e-depois-dá-erro)
- **A versão nova não chega** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#a-versão-nova-não-chega)
- **O monitor do Mongo sumiu** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-monitor-do-mongo-sumiu)
- **Alguém mexeu na mão** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#alguém-mexeu-na-mão)
- **A API reinicia sem parar** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#a-api-reinicia-sem-parar)
- **Lento e com erro ao mesmo tempo** (nível 3, até 20 min) · [ver em incidentes.md](incidentes.md#lento-e-com-erro-ao-mesmo-tempo)
