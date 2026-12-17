# Laboratório de logs (Loki + Alloy)

- **Loki** (contêiner `homelab-cockpit-loki-1`) guarda os logs por 7 dias. Config: `C:\homelab-sre\loki\loki.yaml`.
- **Alloy** (contêiner `homelab-cockpit-alloy-1`) coleta e manda para o Loki. Config: `C:\homelab-sre\alloy\config.alloy`.
  - Contêineres Docker: pelo `logs-proxy` (Docker só leitura).
  - Pods do Kubernetes (balcao, tf-lab, kube-system): pela API, com a conta `monitoring/alloy` (só lê pods e logs).
  - Interface do Alloy (o caminho de cada linha, componente por componente): http://localhost:12345
- **Onde consultar:** Grafana (http://localhost:3000) > Explore > fonte **Loki** > modo **Code**.

## Rótulos (o que vai entre chaves)
- `job`: `docker` ou `kubernetes`
- `container`: nome do contêiner (`erp-erp-web-1`, `erp-erp-api-1`, `ruido-mongodb`...) ou do contêiner do pod (`mongodb`, `exporter`)
- `project` e `service`: projeto e serviço do docker compose
- `namespace`, `pod` e `app`: só no Kubernetes

## LogQL em 5 linhas
```
{container="erp-erp-web-1"}                                   # escolher o fluxo (sempre começa assim)
{container="erp-erp-web-1"} |= "POST" != "/health"            # filtrar texto (|= contém, != não contém, |~ regex)
{container="erp-erp-api-1"} | logfmt | level="error"          # quebrar a linha em campos e filtrar por campo
sum by (motivo) (count_over_time({container="erp-erp-api-1"} | logfmt | level="error" [5m]))   # virar número
quantile_over_time(0.95, {container="erp-erp-web-1"} | pattern `<_> "<_>" <_> <_> rt=<rt> <_>` | unwrap rt [5m])
```

## Editar o Alloy sem reiniciar
1. Edite `config.alloy` (no servidor, `notepad C:\homelab-sre\alloy\config.alloy`).
2. `curl.exe -X POST http://localhost:12345/-/reload`: tem que responder `config reloaded`. Se errar a sintaxe, ele recusa e continua com a config antiga.
3. Gabarito do exercício de ruído: `gabarito\l5-trecho.alloy`.
