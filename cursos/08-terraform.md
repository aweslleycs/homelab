# Curso 8: Terraform

Infraestrutura como código no próprio homelab: Docker e Kubernetes, sem nuvem e sem custo.

**Meta:** Declarar, mudar e adotar infraestrutura sem medo: plan, state, módulos, import, testes e state remoto.

[← todos os cursos](README.md) · 11 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Primeiro apply: um site declarado](#1-primeiro-apply-um-site-declarado)
2. [Variáveis, validação e outputs](#2-variáveis-validação-e-outputs)
3. [O que o Terraform lembra: o state](#3-o-que-o-terraform-lembra-o-state)
#### Nível 2 · Operação

4. [Antes de aplicar: fmt, validate e plan salvo](#4-antes-de-aplicar-fmt-validate-e-plan-salvo)
5. [O mesmo site no Kubernetes](#5-o-mesmo-site-no-kubernetes)
#### Nível 3 · Diagnóstico

6. [count e for_each sem dor](#6-count-e-for_each-sem-dor)
7. [Módulo reutilizável, sem recriar nada](#7-módulo-reutilizável-sem-recriar-nada)
8. [Adotar o que foi criado na mão (import)](#8-adotar-o-que-foi-criado-na-mão-import)
#### Nível 4 · Avançado

9. [Ambientes: workspaces ou pastas](#9-ambientes-workspaces-ou-pastas)
#### Nível 5 · Especialista

10. [Testes nativos: terraform test](#10-testes-nativos-terraform-test)
11. [State remoto com trava (backend S3 no MinIO)](#11-state-remoto-com-trava-backend-s3-no-minio)

---

### 1. Primeiro apply: um site declarado

*Fundamentos · 15 min · terraform*

**Objetivo:** Criar um site em contêiner sem docker run: você declara o que quer e o Terraform cria.

**Explicação**

Terraform é declarativo: você escreve o estado final ("quero um contêiner nginx na porta 8095"), não os passos. init baixa os providers (o plugin que sabe falar com Docker); plan compara o código com a realidade e mostra o que faria; apply executa. Nunca pule o plan.

**Faça como eu fiz**

1. No terminal: cd C:\homelab-sre\lab\terraform\site
2. Abra o main.tf e complete os dois TODO (a imagem e o contêiner).
   <br>*Por quê:* resource "tipo" "nome": o tipo vem do provider; o nome é seu, para referenciar depois.
3. Baixe o provider:
   ```
   terraform init
   ```
   <br>*Por quê:* Cria a pasta .terraform e o arquivo de trava de versões.
4. Veja o plano:
   ```
   terraform plan
   ```
   <br>*Por quê:* "2 to add" = vai criar a imagem e o contêiner. Nada mudou ainda.
5. Aplique (responda yes) e abra http://localhost:8095
   ```
   terraform apply
   ```
   <br>*Por quê:* O apply mostra o plano de novo e pede confirmação.

**O que você deve ver:** Apply complete! Resources: 2 added, e o site no ar.

**Travei aqui (erros comuns)**

- Rodar o apply em outra pasta (o Terraform lê só os .tf da pasta atual).

**Desafio** (conferido pelo terminal do console)

Veja o que o Terraform destruiria, sem destruir nada.

<details><summary>Solução</summary>

`terraform plan -destroy`

plan -destroy mostra o plano de destruição; nada acontece sem apply.

</details>

**Exercício**

Qual a ordem segura no Terraform?

- init → plan → apply (sempre ler o plan antes).
- apply → plan → init.
- init → apply, o plan é opcional.

<details><summary>Resposta comentada</summary>

- ✅ **init → plan → apply (sempre ler o plan antes).** Isso. O plan mostra o que vai mudar; pular ele é aplicar no escuro.
- ❌ **apply → plan → init.** Sem init não há provider; sem plan você não sabe o que vai acontecer.
- ❌ **init → apply, o plan é opcional.** O apply até mostra um plano, mas o hábito de rodar e ler o plan é o que evita surpresa.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\terraform\gabarito\t1-site

</details>

**O que aprendemos**

- Terraform é declarativo: você descreve o estado final.
- init baixa os providers; plan compara; apply executa.
- Nunca pule o plan.

---

### 2. Variáveis, validação e outputs

*Fundamentos · 15 min · terraform*

**Objetivo:** Tirar os valores fixos do código: variáveis com padrão e validação, e um output com o endereço.

**Explicação**

Variável é a entrada do código; output é a saída. validation barra valor errado antes de tocar em qualquer coisa. Mudar como o código está escrito sem mudar o resultado dá "No changes": é assim que você refatora com segurança.

**Faça como eu fiz**

1. Crie variables.tf com as variáveis nome (padrão "tf-web") e porta (padrão 8095, com validation aceitando só 8095 e 8096).
   <br>*Por quê:* validation { condition = contains([8095, 8096], var.porta) error_message = "…" }
2. No main.tf, troque os valores fixos por var.nome e var.porta. Crie outputs.tf com output "url".
3. Confira:
   ```
   terraform plan
   ```
   <br>*Por quê:* O certo é "No changes": você mudou a escrita, não a infraestrutura.
4. Simule outra porta, sem aplicar:
   ```
   terraform plan -var porta=8096
   ```
   <br>*Por quê:* "must be replaced": trocar a porta recria o contêiner. Bom saber antes.
5. Teste a validação e leia o output:
   ```
   terraform plan -var porta=9999; terraform output url
   ```
   <br>*Por quê:* A validação barra 9999 sem tocar em nada.

**O que você deve ver:** No changes, depois "must be replaced", depois o erro da validação.

**Travei aqui (erros comuns)**

- Aplicar o plan com porta 8096 sem querer e derrubar o site por alguns segundos.

**Desafio** (conferido pelo terminal do console)

Leia todos os outputs em formato JSON.

<details><summary>Solução</summary>

`terraform output -json`

JSON é como scripts e pipelines leem os outputs.

</details>

**Exercício**

Você trocou valores fixos por variáveis e o plan diz "No changes". Isso é bom?

- Sim: o código mudou de forma, mas o resultado é o mesmo. É refatorar com segurança.
- Não: o Terraform ignorou as variáveis.
- Não: precisa rodar apply para ver.

<details><summary>Resposta comentada</summary>

- ✅ **Sim: o código mudou de forma, mas o resultado é o mesmo. É refatorar com segurança.** Isso. "No changes" prova que você não alterou nada na realidade.
- ❌ **Não: o Terraform ignorou as variáveis.** Ele usou, e como os padrões são os valores antigos, o resultado é igual.
- ❌ **Não: precisa rodar apply para ver.** O plan já diz que nada mudaria; o apply não faria nada.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\terraform\gabarito\t2-variaveis

</details>

**O que aprendemos**

- Variável é entrada; output é saída.
- validation barra valor errado antes de tocar em algo.
- plan -var testa outro valor sem aplicar.

---

### 3. O que o Terraform lembra: o state

*Fundamentos · 10 min · terraform*

**Objetivo:** Entender o state: a memória do Terraform sobre o que ele criou, e o que acontece quando a realidade muda por fora.

**Explicação**

O state (terraform.tfstate) liga cada recurso do código a um objeto real (o id do contêiner). Sem ele, o Terraform não sabe o que é dele. O plan compara três coisas: código, state e realidade.

**Faça como eu fiz**

1. O que ele lembra:
   ```
   terraform state list
   ```
2. O detalhe de um recurso:
   ```
   terraform state show docker_container.web
   ```
   <br>*Por quê:* id, nome, portas: tudo que ele leu da realidade no último apply.
3. Mude a realidade por fora e pergunte ao Terraform:
   ```
   docker stop tf-web; terraform plan
   ```
   <br>*Por quê:* O contêiner "must be replaced" porque deveria estar rodando (must_run).
4. Reconcilie:
   ```
   terraform apply
   ```
   <br>*Por quê:* O código manda. Confira :8095 de novo.

**O que você deve ver:** O plan detectando o contêiner parado e o apply devolvendo o site.

**Travei aqui (erros comuns)**

- Editar o terraform.tfstate na mão.
- Apagar o state "para começar do zero" com os recursos ainda existindo.

**Desafio** (conferido pelo terminal do console)

Mostre o que o state guarda sobre a imagem (não o contêiner).

<details><summary>Solução</summary>

`terraform state show docker_image.nginx`

state list mostra os nomes; show detalha um.

</details>

**Exercício**

Alguém parou o contêiner tf-web na mão. O que o terraform plan mostra?

- Que a realidade difere do código e propõe trazer de volta.
- Nada: o Terraform não percebe mudanças feitas por fora.
- Um erro, e o state fica corrompido.

<details><summary>Resposta comentada</summary>

- ✅ **Que a realidade difere do código e propõe trazer de volta.** Isso. O plan compara código, state e realidade.
- ❌ **Nada: o Terraform não percebe mudanças feitas por fora.** Percebe: ele consulta a realidade a cada plan (refresh).
- ❌ **Um erro, e o state fica corrompido.** Mudança por fora é normal; o state continua apontando para o recurso.

</details>

<details><summary>Resposta da prática</summary>

Regra de ouro: o state é a memória. Nunca edite na mão; use os comandos terraform state.

</details>

**O que aprendemos**

- O state liga cada recurso do código a um objeto real.
- state list e state show mostram o que ele lembra.
- plan compara código, state e realidade; apply reconcilia.

---

### 4. Antes de aplicar: fmt, validate e plan salvo

*Operação · 15 min · terraform*

**Objetivo:** Ter a rotina de segurança que todo pipeline de Terraform usa.

**Explicação**

fmt padroniza a escrita (diff limpo no git); validate confere a sintaxe e as referências sem tocar na realidade; plan -out salva o plano num arquivo, e apply desse arquivo aplica exatamente o que foi revisado, nada a mais.

**Faça como eu fiz**

1. Na pasta site (C:\homelab-sre\lab\terraform\site), formate:
   ```
   terraform fmt -check; terraform fmt
   ```
   <br>*Por quê:* -check só diz se está fora do padrão (útil no CI); sem ele, corrige.
2. Valide:
   ```
   terraform validate
   ```
   <br>*Por quê:* Pega variável inexistente, tipo errado, bloco mal fechado.
3. Salve o plano e leia em texto:
   ```
   terraform plan -out plano.tfplan; terraform show plano.tfplan
   ```
   <br>*Por quê:* O arquivo é binário; show mostra legível.
4. Aplique exatamente o plano salvo:
   ```
   terraform apply plano.tfplan
   ```
   <br>*Por quê:* Não pergunta de novo: a revisão foi no plan. Se a realidade mudou desde então, o Terraform recusa o plano velho.

**O que você deve ver:** fmt sem diferenças, "Success! The configuration is valid." e o apply do plano salvo.

**Travei aqui (erros comuns)**

- Fazer plan, esperar uma hora e dar apply sem -out: o que aplica pode não ser o que você revisou.

**Desafio** (conferido pelo terminal do console)

Salve um plano e mostre-o em JSON.

<details><summary>Solução</summary>

`terraform plan -out p.tfplan; terraform show -json p.tfplan`

JSON do plano é o que ferramentas de revisão leem.

</details>

**Exercício**

Por que salvar o plano (plan -out) e aplicar o arquivo?

- Para aplicar exatamente o que foi revisado, nada a mais.
- Porque o apply sem arquivo não funciona.
- Para o plan rodar mais rápido.

<details><summary>Resposta comentada</summary>

- ✅ **Para aplicar exatamente o que foi revisado, nada a mais.** Isso. Entre o plan e o apply a realidade pode mudar; o arquivo trava o que foi aprovado.
- ❌ **Porque o apply sem arquivo não funciona.** Funciona, mas recalcula o plano na hora.
- ❌ **Para o plan rodar mais rápido.** Velocidade não é o motivo; o motivo é segurança.

</details>

**O que aprendemos**

- fmt padroniza a escrita; validate confere sem tocar em nada.
- plan -out salva o plano; show mostra em texto.
- apply plano.tfplan aplica só o que foi revisado.

---

### 5. O mesmo site no Kubernetes

*Operação · 20 min · terraform*

**Objetivo:** Usar o provider do Kubernetes: um data source lê o namespace tf-lab e você cria o Deployment e o Service.

**Explicação**

Resource cria e gerencia; data source só lê algo que já existe. O namespace tf-lab é do homelab, não seu: por isso você o lê com data, e o Terraform nunca vai tentar apagá-lo.

**Faça como eu fiz**

1. cd C:\homelab-sre\lab\terraform\k8s e complete os dois TODO do main.tf.
2. Prepare e veja o plano:
   ```
   terraform init; terraform plan
   ```
   <br>*Por quê:* Repare: o data source é lido, não criado.
3. Aplique e confira no cluster:
   ```
   terraform apply; kubectl -n tf-lab get deploy,pods,svc
   ```
4. Abra http://localhost:30095
   <br>*Por quê:* NodePort 30095 expõe o Service na porta do nó.

**O que você deve ver:** O Deployment com 1 réplica pronta e o site respondendo em :30095.

**Travei aqui (erros comuns)**

- Criar o namespace como resource: o Terraform passaria a ser "dono" e apagaria no destroy.

**Desafio** (conferido pelo terminal do console)

Mostre só o Service do tf-lab com a porta NodePort.

<details><summary>Solução</summary>

`kubectl -n tf-lab get svc`

A coluna PORT(S) mostra 80:30095/TCP.

</details>

**Exercício**

Por que o namespace tf-lab é lido com data e não criado com resource?

- Porque ele não é seu: data só lê, e o Terraform nunca vai tentar apagá-lo.
- Porque resource não funciona com Kubernetes.
- Porque data é mais rápido.

<details><summary>Resposta comentada</summary>

- ✅ **Porque ele não é seu: data só lê, e o Terraform nunca vai tentar apagá-lo.** Isso. resource é dono; data é só consulta.
- ❌ **Porque resource não funciona com Kubernetes.** Funciona; você cria o Deployment e o Service com resource.
- ❌ **Porque data é mais rápido.** O motivo é posse, não velocidade.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\terraform\gabarito\t4-k8s

</details>

**O que aprendemos**

- resource cria e gerencia; data source só lê.
- O provider do Kubernetes cria Deployment e Service.
- Não gerencie com Terraform o que não é seu.

---

### 6. count e for_each sem dor

*Diagnóstico · 20 min · terraform*

**Objetivo:** Criar vários recursos parecidos e entender por que for_each é mais seguro que count.

**Explicação**

count cria N cópias numeradas (web[0], web[1]). Tirar o item do meio renumera tudo e o Terraform recria o que não devia. for_each usa chaves (web["azul"], web["verde"]): tirar uma chave mexe só nela.

**Faça como eu fiz**

1. Numa pasta nova (C:\homelab-sre\lab\terraform\multi), crie 2 contêineres nginx com count = 2, portas 8097 e 8098.
   <br>*Por quê:* Use count.index para variar nome e porta.
2. Aplique, depois mude para count = 1 e rode o plan.
   <br>*Por quê:* Destrói o [1]. Até aqui, tudo bem.
3. Agora refaça com for_each:
   ```
   locals { sites = { azul = 8097, verde = 8098 } }
resource "docker_container" "web" {
  for_each = local.sites
  name     = "tf-${each.key}"
  image    = docker_image.nginx.image_id
  ports { internal = 80 external = each.value }
}
   ```
   <br>*Por quê:* each.key é a chave; each.value, o valor.
4. Tire "azul" do mapa e rode o plan.
   <br>*Por quê:* Só o tf-azul é destruído; o verde nem aparece no plano.
5. No fim:
   ```
   terraform destroy
   ```
   <br>*Por quê:* O lab tem pouca memória.

**O que você deve ver:** Com for_each, o plano mexendo só na chave removida.

**Travei aqui (erros comuns)**

- Usar count com lista de nomes: tirar o primeiro da lista recria todos.

**Desafio** (desafio)

Com for_each, acrescente um terceiro site “roxo” na 8099 e veja o plano mexer só nele.

<details><summary>Solução</summary>

`locals { sites = { azul = 8097, verde = 8098, roxo = 8099 } } e terraform plan: 1 to add.`

Chave nova = só um recurso novo.

</details>

**Exercício**

Com count = 3, você tira o item do meio. O que pode acontecer?

- Os índices mudam e o Terraform recria recursos que não deveria.
- Só o item do meio é apagado.
- Nada, o count ignora a ordem.

<details><summary>Resposta comentada</summary>

- ✅ **Os índices mudam e o Terraform recria recursos que não deveria.** Isso. Com for_each, cada recurso tem uma chave fixa e só a removida muda.
- ❌ **Só o item do meio é apagado.** Isso é o que acontece com for_each, não com count.
- ❌ **Nada, o count ignora a ordem.** O count é justamente baseado na posição.

</details>

**O que aprendemos**

- count cria cópias numeradas (web[0], web[1]).
- for_each usa chaves (web["azul"]).
- Para listas que mudam, for_each é mais seguro.

---

### 7. Módulo reutilizável, sem recriar nada

*Diagnóstico · 20 min · terraform*

**Objetivo:** Transformar o site num módulo e reaproveitar, com blocos moved para o Terraform não destruir o que já existe.

**Explicação**

Módulo é uma pasta de .tf com entradas (variables) e saídas (outputs), chamada como uma função. Mover recurso para dentro de módulo muda o endereço dele no state; sem o bloco moved, o Terraform acha que é outro recurso e recria.

**Faça como eu fiz**

1. Na pasta site, crie modules\site\ com main.tf, variables.tf e outputs.tf e mova os recursos para lá.
2. No main.tf da raiz, chame o módulo passando nome e porta:
   ```
   module "site" {
  source = "./modules/site"
  nome   = var.nome
  porta  = var.porta
}
   ```
3. Adicione os blocos moved:
   ```
   moved {
  from = docker_container.web
  to   = module.site.docker_container.web
}
   ```
   <br>*Por quê:* Diz ao Terraform: é o mesmo recurso, só mudou de endereço.
4. Confira:
   ```
   terraform init; terraform plan
   ```
   <br>*Por quê:* O certo é "has moved" e "0 to destroy". Se aparecer destroy, falta um moved.
5. Chame o módulo de novo como site2 na porta 8096, aplique, abra :8096 e depois apague o site2 do código e aplique.

**O que você deve ver:** "has moved" com 0 to destroy; depois o segundo site subindo e saindo.

**Travei aqui (erros comuns)**

- Esquecer o moved da imagem e ela ser recriada.

**Desafio** (desafio)

Acrescente ao módulo um output “porta” e leia-o pela raiz.

<details><summary>Solução</summary>

```
No módulo: output "porta" { value = var.porta }. Na raiz: output "porta" { value = module.site.porta }.
```

Saída do módulo só aparece se a raiz repassar.

</details>

**Exercício**

Você moveu um recurso para dentro de um módulo. Sem o bloco moved, o que o plan faz?

- Quer destruir o antigo e criar um novo, porque o endereço mudou.
- Nada, o Terraform percebe sozinho.
- Dá erro de sintaxe.

<details><summary>Resposta comentada</summary>

- ✅ **Quer destruir o antigo e criar um novo, porque o endereço mudou.** Isso. O moved diz que é o mesmo recurso com endereço novo.
- ❌ **Nada, o Terraform percebe sozinho.** Ele só percebe com o bloco moved (ou com state mv).
- ❌ **Dá erro de sintaxe.** A sintaxe está certa; o problema é o plano de destruir e recriar.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\terraform\gabarito\t5-modulo

</details>

**O que aprendemos**

- Módulo é uma pasta de .tf com entradas e saídas.
- Mover para um módulo muda o endereço no state.
- O bloco moved evita destruir o que já existe.

---

### 8. Adotar o que foi criado na mão (import)

*Diagnóstico · 15 min · terraform*

**Objetivo:** Trazer para o Terraform um contêiner que alguém criou na mão, sem destruir nada.

**Explicação**

Import liga um objeto real a um endereço do state, sem mexer nele. Com -generate-config-out o Terraform escreve o código a partir da realidade. Regra: importar nunca pode destruir; se o plan quer recriar, o código ainda não descreve a realidade.

**Faça como eu fiz**

1. Crie o "intruso" e pegue o id:
   ```
   docker run -d --name tf-importado -m 32m --memory-swap 32m nginx:alpine; docker inspect -f "{{.Id}}" tf-importado
   ```
2. Numa pasta nova (com o terraform {} e o provider docker), escreva o bloco import:
   ```
   import {
  to = docker_container.importado
  id = "<o ID>"
}
   ```
3. Gere o código:
   ```
   terraform plan -generate-config-out=gerado.tf
   ```
4. Rode o plan de novo: "must be replaced" por causa do env. No gerado.tf, acrescente no recurso:
   ```
   lifecycle { ignore_changes = [env] }
   ```
   <br>*Por quê:* O plan certo diz "1 to import, 0 to destroy".
5. Aplique e veja "1 imported". No fim, destroy.
   ```
   terraform apply; terraform destroy
   ```

**O que você deve ver:** 1 to import, 0 to destroy.

**Travei aqui (erros comuns)**

- Aplicar com "must be replaced": o contêiner que você queria adotar é destruído.

**Desafio** (desafio)

Importe outro contêiner criado na mão, agora com outro nome e porta, sem destruir.

<details><summary>Solução</summary>

```
docker run -d --name tf-outro -p 8094:80 nginx:alpine; bloco import; plan -generate-config-out; ajustar até 0 to destroy.
```

A regra não muda: importar nunca destrói.

</details>

**Exercício**

Ao importar um contêiner criado na mão, o plan diz "must be replaced". O que fazer?

- Ajustar o código até ele descrever a realidade (ou ignorar o campo que difere).
- Aplicar mesmo assim, é normal.
- Apagar o state e começar de novo.

<details><summary>Resposta comentada</summary>

- ✅ **Ajustar o código até ele descrever a realidade (ou ignorar o campo que difere).** Isso. Importar nunca pode destruir; se quer recriar, o código ainda não bate.
- ❌ **Aplicar mesmo assim, é normal.** Aplicaria destruindo o contêiner que você queria adotar.
- ❌ **Apagar o state e começar de novo.** Perde o vínculo e não resolve a diferença.

</details>

<details><summary>Resposta da prática</summary>

Gabarito em C:\homelab-sre\lab\terraform\gabarito\t6-import

</details>

**O que aprendemos**

- import liga um objeto real a um endereço, sem mexer nele.
- -generate-config-out escreve o código a partir da realidade.
- lifecycle { ignore_changes } aceita diferenças conhecidas.

---

### 9. Ambientes: workspaces ou pastas

*Avançado · 20 min · terraform*

**Objetivo:** Ter teste e produção com o mesmo código, e saber quando usar workspaces e quando usar pastas.

**Explicação**

Workspace = mais de um state para o mesmo código (terraform.workspace diz qual). Serve para cópias quase iguais. Pastas separadas (envs/teste, envs/prod) chamando o mesmo módulo são mais explícitas e é o que a maioria das empresas usa para produção.

**Faça como eu fiz**

1. Na pasta site, crie um workspace de teste:
   ```
   terraform workspace new teste; terraform workspace list
   ```
   <br>*Por quê:* Cada workspace tem seu próprio state em terraform.tfstate.d.
2. Use o workspace no código: nome = "tf-web-${terraform.workspace}" e porta 8096 quando não for default.
   <br>*Por quê:* Assim os dois ambientes não brigam pelo mesmo nome e porta.
3. Aplique no teste e volte para o default:
   ```
   terraform apply; terraform workspace select default; terraform plan
   ```
   <br>*Por quê:* O default nem percebe: states separados.
4. Destrua o teste e apague o workspace:
   ```
   terraform workspace select teste; terraform destroy; terraform workspace select default; terraform workspace delete teste
   ```
5. Escreva em 2 linhas quando você usaria pastas em vez de workspaces.
   <br>*Por quê:* Quando teste e produção diferem em mais que nome e tamanho, ou têm credenciais diferentes.

**O que você deve ver:** Dois sites (8095 e 8096) vindos do mesmo código, e depois só o default.

**Travei aqui (erros comuns)**

- Esquecer em qual workspace está e destruir o errado: rode terraform workspace show antes.

**Desafio** (conferido pelo terminal do console)

Mostre em qual workspace você está agora.

<details><summary>Solução</summary>

`terraform workspace show`

Antes de qualquer apply, saber o workspace evita aplicar no lugar errado.

</details>

**Exercício**

Para produção, a maioria das empresas prefere workspaces ou pastas separadas?

- Pastas separadas (envs/teste, envs/prod) chamando o mesmo módulo, por serem mais explícitas.
- Workspaces, sempre.
- Um arquivo só com if para cada ambiente.

<details><summary>Resposta comentada</summary>

- ✅ **Pastas separadas (envs/teste, envs/prod) chamando o mesmo módulo, por serem mais explícitas.** Isso. Workspaces servem para cópias quase iguais e é fácil esquecer em qual você está.
- ❌ **Workspaces, sempre.** Funcionam, mas o risco de aplicar no ambiente errado é maior.
- ❌ **Um arquivo só com if para cada ambiente.** Fica difícil de ler e de revisar.

</details>

**O que aprendemos**

- Workspace = vários states para o mesmo código.
- terraform.workspace diz em qual você está.
- Pastas por ambiente são o padrão em produção.

---

### 10. Testes nativos: terraform test

*Especialista · 25 min · terraform*

**Objetivo:** Escrever testes automáticos para o seu módulo com o framework nativo do Terraform.

**Explicação**

terraform test roda arquivos .tftest.hcl: cada run faz um plan ou apply com variáveis e confere asserts. Com command = plan, testa sem criar nada. É como provar que o módulo recusa entrada errada e gera o que promete.

**Faça como eu fiz**

1. Na pasta do módulo (site\modules\site), crie tests\site.tftest.hcl.
2. Um teste que só planeja e confere o nome:
   ```
   run "nome_e_porta" {
  command = plan
  variables {
    nome  = "teste-web"
    porta = 8096
  }
  assert {
    condition     = docker_container.web.name == "teste-web"
    error_message = "o nome do contêiner não veio da variável"
  }
}
   ```
   <br>*Por quê:* assert falha se a condição for falsa e mostra a mensagem.
3. Um teste que espera erro de validação:
   ```
   run "porta_invalida" {
  command = plan
  variables { porta = 9999 }
  expect_failures = [var.porta]
}
   ```
   <br>*Por quê:* expect_failures diz que a validação da variável deve barrar.
4. Rode na pasta do módulo:
   ```
   terraform init; terraform test
   ```

**O que você deve ver:** 2 passed, 0 failed.

**Travei aqui (erros comuns)**

- Usar command = apply sem precisar: cria e destrói de verdade, mais lento.

**Desafio** (conferido pelo terminal do console)

Rode os testes do módulo mostrando cada run.

<details><summary>Solução</summary>

`terraform test -verbose`

-verbose mostra o plano de cada run.

</details>

**Exercício**

O que o expect_failures = [var.porta] testa?

- Que a validação da variável porta recusa o valor errado.
- Que o apply falha por falta de permissão.
- Que a porta está ocupada.

<details><summary>Resposta comentada</summary>

- ✅ **Que a validação da variável porta recusa o valor errado.** Isso. O teste passa quando o erro esperado acontece.
- ❌ **Que o apply falha por falta de permissão.** Aqui o teste é da validação da variável, não de permissão.
- ❌ **Que a porta está ocupada.** Com command = plan nada é criado; não há porta em uso.

</details>

**O que aprendemos**

- terraform test roda arquivos .tftest.hcl.
- command = plan testa sem criar nada.
- assert confere resultado; expect_failures confere erro esperado.

---

### 11. State remoto com trava (backend S3 no MinIO)

*Especialista · 30 min · terraform*

**Objetivo:** Tirar o state do disco local e guardar num bucket compartilhado, com trava contra dois applies ao mesmo tempo.

**Explicação**

State local só funciona para uma pessoa. Em time, o state fica num backend remoto (S3, GCS, Azure) com trava: se dois rodam apply juntos, o segundo espera. O MinIO do cluster fala a API do S3, então dá para treinar o backend s3 sem nuvem.

**Faça como eu fiz**

1. Ache a porta da API S3 do MinIO e crie um bucket tfstate pelo console (:30901).
   ```
   kubectl -n balcao get svc
   ```
   <br>*Por quê:* O console é a porta 30901; a API costuma ser outra. Veja no Service.
2. Na pasta site, acrescente o backend:
   ```
   terraform {
  backend "s3" {
    bucket                      = "tfstate"
    key                         = "site/terraform.tfstate"
    region                      = "us-east-1"
    endpoints                   = { s3 = "http://localhost:<porta-da-api>" }
    use_path_style              = true
    skip_credentials_validation = true
    skip_requesting_account_id  = true
    skip_region_validation      = true
    use_lockfile                = true
  }
}
   ```
   <br>*Por quê:* use_path_style e skip_* são necessários fora da AWS. use_lockfile trava pelo próprio bucket (Terraform 1.10+).
3. Passe as credenciais por variável de ambiente, nunca no código:
   ```
   $env:AWS_ACCESS_KEY_ID="..."; $env:AWS_SECRET_ACCESS_KEY="..."
   ```
   <br>*Por quê:* No PowerShell do servidor. As credenciais do MinIO estão no Secret dele.
4. Migre o state:
   ```
   terraform init -migrate-state
   ```
   <br>*Por quê:* -migrate-state copia o state local para o bucket.
5. Confira o arquivo no bucket e rode um plan. Depois, para voltar: tire o bloco backend e rode terraform init -migrate-state de novo.

**O que você deve ver:** O arquivo site/terraform.tfstate no bucket e "No changes" no plan.

**Travei aqui (erros comuns)**

- Pôr access key no .tf e subir para o git.
- Esquecer o use_path_style: o cliente tenta tfstate.localhost e falha.

**Desafio** (desafio)

Mude a key do backend para site/v2/terraform.tfstate e migre o state.

<details><summary>Solução</summary>

`Troque key e rode terraform init -migrate-state; confirme o arquivo novo no bucket.`

init -migrate-state copia o state para o novo lugar.

</details>

**Exercício**

Por que usar state remoto com trava em time?

- Para todos usarem o mesmo state e dois applies ao mesmo tempo não se atropelarem.
- Para o Terraform rodar na nuvem.
- Para criptografar o código.

<details><summary>Resposta comentada</summary>

- ✅ **Para todos usarem o mesmo state e dois applies ao mesmo tempo não se atropelarem.** Isso. Com use_lockfile o segundo espera o primeiro.
- ❌ **Para o Terraform rodar na nuvem.** Ele continua rodando no seu terminal; só o state muda de lugar.
- ❌ **Para criptografar o código.** O código continua no git; o que vai para o bucket é o state.

</details>

**O que aprendemos**

- State local só serve para uma pessoa.
- Backend remoto (S3, GCS, Azure) com trava é o padrão em time.
- O MinIO fala a API S3, então dá para treinar sem nuvem.

---

## Projeto final: incidentes desta área

Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.

- **Alguém mexeu na mão** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#alguém-mexeu-na-mão)
