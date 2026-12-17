# Para o homelab sem apagar nada (dados do Grafana, Prometheus, Loki e Zabbix ficam nos volumes).
#   powershell -ExecutionPolicy Bypass -File .\parar.ps1              # para os contêineres
#   powershell -ExecutionPolicy Bypass -File .\parar.ps1 -Kubernetes  # e também apaga o Balcão do cluster (namespace balcao)
# Para religar: subir.ps1. Para aliviar a máquina sem parar tudo: desligue o Kubernetes no Docker Desktop.
param([switch]$Kubernetes)
Set-Location $PSScriptRoot
docker compose --env-file .env -f hub\docker-compose.yml stop
if (Test-Path erp\docker-compose.yml) { docker compose -f erp\docker-compose.yml stop }
docker compose --profile zabbix --profile portainer stop
if ($Kubernetes) { kubectl delete namespace balcao tf-lab monitoring --ignore-not-found }
Write-Host 'Parado. Nada foi apagado dos volumes.'
