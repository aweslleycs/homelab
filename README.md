# Homelab

Laboratório de observabilidade, Kubernetes e resposta a incidentes para rodar no seu computador, com cursos do zero ao avançado.

Ele sobe um app de atendimento fictício (o **Balcão**) no Kubernetes com usuários simulados usando o app o dia inteiro, e em volta dele a pilha de monitoramento que se usa em empresa: Prometheus, Grafana, Loki, Alloy, Zabbix e Portainer. Os cursos usam esse ambiente como sala de aula: cada aula tem comando para rodar, desafio conferido de verdade e exercício. Os incidentes de treino quebram o app de verdade e você conserta.

É o mesmo laboratório que eu uso para estudar, limpo de senhas e de qualquer coisa da minha rede.

| | |
|---|---|
| **Cursos** | 9 cursos, 97 aulas, 10 incidentes de treino, preparatório para 9 certificações ([ver os cursos](cursos/README.md)) |
| **Ferramentas** | Docker, Kubernetes, Prometheus, Grafana, Loki, Alloy, Zabbix, Terraform, PowerShell |
| **Custo** | zero: tudo local, sem nuvem e sem conta em lugar nenhum |

## O que sobe

| Serviço | Endereço | Para quê |
|---|---|---|
| Console e cursos | http://localhost:8090/homelab/ | painel ao vivo, aulas, incidentes, progresso e certificado |
| Página inicial | http://localhost:8090 | atalhos para tudo |
| Grafana 13 | http://localhost:3000 | dashboards prontos (Balcão, Kubernetes, Windows, Docker) |
| Prometheus 3 | http://localhost:9090 | métricas e 18 regras de alerta |
| Loki + Alloy | via Grafana › Explore · Alloy em :12345 | logs dos contêineres e dos pods |
| Balcão | http://localhost:30502/scalar/ | o app dos treinos, no Kubernetes |
| MinIO | http://localhost:30901 | armazenamento S3 no cluster (aula de state remoto do Terraform) |
| Zabbix 8 *(opcional)* | http://localhost:8080 | monitoramento por agente e templates |
| Portainer *(opcional)* | http://localhost:9000 | contêineres pela interface |
| ERP *(opcional)* | http://localhost:8088 | segundo app de exemplo (FastAPI + Postgres + Redis) com botões de falha |

Caminho de um pedido no Balcão, que é o que os incidentes quebram:

```
carga (2 operadoras e 16 clientes simulados)
  └─> balcao-borda  (proxy, mede tudo: balcao_http_requests_total, NodePort 30502)
        └─> balcao-api  (2 réplicas, Python)
              └─> mongo-proxy  (Toxiproxy: é por aqui que o treino deixa o banco lento ou fora)
                    └─> mongodb-0  (StatefulSet com volume)
```

## Requisitos

- **Windows 10 ou 11** com [Docker Desktop](https://www.docker.com/products/docker-desktop/) (WSL2). macOS com Docker Desktop também sobe (`subir.sh`), mas as aulas de terminal são em PowerShell.
- **Kubernetes do Docker Desktop ligado**: Settings › Kubernetes › Enable Kubernetes, tipo de cluster **kubeadm** (no tipo kind o cluster não enxerga as imagens construídas na máquina).
- **16 GB de RAM** (o Docker Desktop precisa de uns 8 GB para ele) e **20 GB de disco**.
- **Git**. Python 3 só se quiser o terminal dentro do console.

## Subir

```powershell
git clone https://github.com/aweslleycs/homelab.git C:\homelab
cd C:\homelab
powershell -ExecutionPolicy Bypass -File .\subir.ps1
```

A primeira vez leva de 10 a 20 minutos (download das imagens). O script:

1. confere o Docker e o Kubernetes;
2. cria o `.env` com senhas aleatórias e o login do console;
3. aplica o laboratório no Kubernetes (MongoDB, MinIO, kube-state-metrics, contas de serviço com permissão mínima) e grava os tokens em arquivo, sem mostrar na tela;
4. constrói e sobe o Balcão, cria os dados fictícios e liga a carga simulada;
5. sobe a pilha de monitoramento e o console.

Opções: `-Tudo` (Zabbix, Portainer, ERP e terminal no console), ou avulsas `-Zabbix`, `-Portainer`, `-Erp`, `-Terminal`, `-SemKubernetes`.

> As aulas citam a pasta `C:\homelab`. Se clonar em outro lugar, tudo funciona igual; só troque o caminho quando a aula mandar abrir um arquivo.

## Primeiro acesso

1. Abra http://localhost:8090/homelab/ e entre com o usuário `aluno` e a senha `HUB_SENHA` do arquivo `.env`.
2. A tela inicial é o **Monitoramento**: CPU e memória da máquina, serviços, o Balcão ao vivo, o Kubernetes e os alertas.
3. No menu do **Atlas** (o assistente do console), abra **Cursos** e comece por **Comece do zero**. A ordem da formação é:

| # | Curso | Aulas |
|---|---|---|
| 1 | [Comece do zero: servidor, rede, HTTP e terminal](cursos/01-zero.md) | 6 |
| 2 | [Docker na prática](cursos/02-docker.md) | 7 |
| 3 | [Kubernetes](cursos/03-kubernetes.md) | 13 |
| 4 | [Terminal: PowerShell e cmd](cursos/04-terminal.md) | 14 |
| 5 | [Métricas com Prometheus e Grafana](cursos/05-observabilidade.md) | 14 |
| 6 | [Logs com Loki](cursos/06-logs.md) | 8 |
| 7 | [Monitoramento e alertas](cursos/07-monitoramento.md) | 12 |
| 8 | [Terraform](cursos/08-terraform.md) | 11 |
| 9 | [Resposta a incidentes](cursos/09-incidentes.md) | 12 |

Cada aula tem seis atividades: explicação, "faça como eu fiz" (passos com comando e o porquê de cada um), desafio (o mesmo problema com outro alvo, sem o comando), para saber mais (documentação oficial), exercício de múltipla escolha comentado e o que aprendemos. A aula só conta como feita com desafio e exercício certos. Curso completo gera certificado em PDF. Aulas já feitas voltam em revisão espaçada (1, 3, 7, 14, 30 e 60 dias).

Os arquivos em [`cursos/`](cursos/README.md) têm a mesma matéria em Markdown, para ler aqui no GitHub.

## Incidentes de treino

Na aba **Incidentes** do console você escolhe um problema, aprova, e o Atlas quebra o laboratório de verdade por um prazo. Você investiga com métricas, logs e kubectl, escolhe a causa e conserta. O console percebe sozinho quando o problema some. Se travar, o **modo guiado** mostra um passo por vez com o estado real do cluster. Se o prazo acabar, o Atlas desfaz.

| Incidente | Nível | O que acontece |
|---|---|---|
| Clientes vendo “Erro interno” | 1 | uma versão nova da borda devolve 500 em parte dos pedidos |
| O app saiu do ar | 1 | a API fica sem réplicas |
| O app ficou lento | 2 | 700 ms de atraso entre a API e o banco |
| Tudo trava e depois dá erro | 2 | o caminho até o banco some |
| A versão nova não chega | 2 | deploy com uma imagem que não existe |
| O monitor do Mongo sumiu | 2 | o exportador de métricas é zerado |
| Ninguém foi avisado | 2 | o alerta dispara e não há para onde mandar |
| Alguém mexeu na mão | 2 | drift: mudaram na mão o que o Terraform criou |
| A API reinicia sem parar | 3 | variável de ambiente com erro de digitação na porta |
| Lento e com erro ao mesmo tempo | 3 | duas causas ao mesmo tempo |

Quem quebra é a `atlas-api`, com uma conta de serviço que só enxerga o namespace `balcao` e só altera o que os incidentes precisam (`k8s/atlas/rbac.yaml`). No Docker ela passa por um proxy que só lista, liga e para contêineres.

## Opcionais

### Zabbix

Suba com `-Zabbix` e depois:

1. Entre em http://localhost:8080 com `Admin` / `zabbix` e troque a senha.
2. Crie o usuário da API para o Grafana: *Users › Users › Create user*, nome `grafana-api`, senha = `ZBX_API_PASSWORD` do `.env`, papel *Super admin*. Depois `docker compose restart grafana`.
3. O host `homelab` (agente do compose) já reporta: em *Data collection › Hosts › Create host*, nome `homelab`, interface de agente `zabbix-agent` porta 10050, e vincule `Linux by Zabbix agent` e `Docker by Zabbix agent 2`.

O dashboard "Contêineres - Docker" (pasta Zabbix no Grafana) passa a ter dados depois disso.

### Atlas com IA

Sem chave, o Atlas funciona inteiro com textos prontos. Com uma chave da API da Anthropic em `hub/atlas-api/.env` (`ANTHROPIC_API_KEY=`), ele ganha a leitura do ambiente em linguagem simples, quiz gerado para as certificações e perguntas livres. Tem limite diário de chamadas (`ATLAS_LIMITE_DIA`). Depois de preencher: `docker compose --env-file .env -f hub\docker-compose.yml up -d atlas-api`.

### Métricas do Windows

Instale o [windows_exporter](https://github.com/prometheus-community/windows_exporter/releases) (o `.msi`, porta 9182). O Prometheus já procura por ele e o dashboard "Servidor Windows" passa a ter dados.

### Terminal dentro do console

`-Terminal` (ou `terminal\instalar.ps1`) liga um PowerShell e um cmd de verdade dentro do navegador, para fazer as aulas sem trocar de janela. Ele roda na sua conta, sem elevação, e só aceita conexão do nginx do console. É um shell completo da sua máquina protegido pelo login do console: **não abra a porta 8090 para a internet**.

### Usar de outro computador da casa

Por padrão as portas só respondem neste PC (`HL_BIND=127.0.0.1` no `.env`). Para abrir para a rede de casa, troque para `HL_BIND=0.0.0.0`, rode `docker compose up -d` de novo e depois rode `lab\ABRIR-REDE-ADMIN.ps1` como administrador: libera as portas do laboratório só para a rede local (perfil Privado) e liga o SSH com chave. Depois abra `http://<ip-da-máquina>:8090/homelab/` de qualquer aparelho da rede.

## Parar, religar e limpar

```powershell
.\parar.ps1                # para os contêineres; nada é apagado
.\parar.ps1 -Kubernetes    # e tira o Balcão do cluster
.\subir.ps1                # religa (pode rodar quantas vezes quiser)
```

Para apagar tudo, inclusive os dados: `docker compose --profile zabbix --profile portainer down -v` (e o mesmo em `hub/` e `erp/`).

## Problemas comuns

- **Máquina pesada.** O Kubernetes do Docker Desktop sozinho gasta perto de 2 núcleos. Quando não estiver estudando Kubernetes, desligue-o no Docker Desktop (o cluster volta igual). Não deixe a janela do Docker Desktop aberta: ela consulta as estatísticas de todos os contêineres sem parar.
- **Alvos vermelhos no Prometheus** (`/targets`): sem Kubernetes, sem Zabbix ou sem windows_exporter, os alvos deles ficam fora. É esperado.
- **`subir.ps1` bloqueado:** rode como está no exemplo, com `-ExecutionPolicy Bypass`.
- **Imagem do Balcão não encontrada** (`ErrImageNeverPull`/`ImagePullBackOff` logo na instalação): o Kubernetes está no modo kind. Troque para kubeadm em Settings › Kubernetes.
- **Git Bash** reescreve caminhos como `/api/...`. Use PowerShell, como nas aulas.

## Estrutura

```
subir.ps1 / subir.sh / parar.ps1   instalação
docker-compose.yml                 Prometheus, Grafana, Loki, Alloy, cAdvisor, blackbox (+ Zabbix e Portainer por perfil)
hub/                               console (html/homelab), página inicial, atlas-api e nginx
balcao/                            o app dos treinos: api/, ferramentas/ (borda, carga, semente) e k8s/
k8s/                               MongoDB, MinIO, kube-state-metrics, metrics-server e contas de serviço
prometheus/ loki/ alloy/ grafana/  configuração e dashboards provisionados
cursos/                            as aulas em Markdown e o gerador (fonte/curriculo.py)
lab/                               Terraform, Loki (LEIA-ME e gabaritos) e scripts de treino
plugins/                           onde o Grafana instala plugins (o do Zabbix vem sozinho)
erp/                               ERP de exemplo (opcional)
terminal/                          terminal do console (opcional)
docs/                              guia visual de Kubernetes para iniciantes
```

## Licença

MIT. Use, adapte e compartilhe. Os dados do Balcão são todos fictícios.
