# Formação SRE na prática

Do terminal ao pós-mortem, operando o Balcão de verdade no laboratório: medir, ler logs, cuidar do Kubernetes, alertar, automatizar com Terraform e resolver incidentes reais.

9 cursos, 97 aulas e 10 incidentes. Cada aula tem 6 atividades: explicação, faça como eu fiz,
desafio (o mesmo problema com outro alvo, sem o comando), para saber mais, exercício e o que aprendemos.

**Onde estudar:** no console, em http://localhost:8090/homelab/ (depois de subir o homelab). Lá o desafio é conferido de verdade,
o exercício conta ponto, os incidentes quebram o laboratório e o curso completo gera certificado.
Estas páginas são a mesma matéria para ler no GitHub.

| # | Curso | Aulas | Do que trata |
|---|---|---|---|
| 1 | [Comece do zero: servidor, rede, HTTP e terminal](01-zero.md) | 6 | o básico para quem nunca mexeu com servidor: o laboratório, IP e porta, HTTP, linha de comando, contêiner, métrica e log |
| 2 | [Docker na prática: do contêiner à sua imagem no Kubernetes](02-docker.md) | 7 | imagem e contêiner, logs e exec, Dockerfile, volumes, rede, Compose e a ponte para o Kubernetes |
| 3 | [Kubernetes](03-kubernetes.md) | 13 | kubectl, pods, probes, recursos, rollout e RBAC |
| 4 | [Terminal: PowerShell e cmd](04-terminal.md) | 14 | o terminal do servidor: pastas, arquivos, pipe, rede, APIs, logs, scripts e agendamento |
| 5 | [Métricas com Prometheus e Grafana](05-observabilidade.md) | 14 | PromQL, painéis, histogramas, SLO |
| 6 | [Logs com Loki](06-logs.md) | 8 | LogQL, Alloy e investigação pelo log: o porquê que a métrica não conta |
| 7 | [Monitoramento e alertas](07-monitoramento.md) | 12 | Zabbix, regras do Prometheus, Grafana e Alertmanager |
| 8 | [Terraform](08-terraform.md) | 11 | infraestrutura como código no próprio homelab: Docker e Kubernetes, sem nuvem e sem custo |
| 9 | [Resposta a incidentes](09-incidentes.md) | 12 | triagem, diagnóstico, runbook, pós-mortem |

Mais: [Incidentes de treino](incidentes.md) · [Preparatório para certificações](certificacoes.md)

As aulas são geradas por `fonte/curriculo.py` (com `fonte/aulas_*.py`). Mudou uma aula? Rode `python cursos/fonte/curriculo.py`
e depois `python cursos/exportar.py`.
