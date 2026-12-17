# Sobe o homelab inteiro no Windows (Docker Desktop com Kubernetes ligado). Pode rodar de novo: só atualiza.
#
#   powershell -ExecutionPolicy Bypass -File .\subir.ps1                 # pilha principal + Kubernetes + Balcão + console
#   powershell -ExecutionPolicy Bypass -File .\subir.ps1 -Tudo           # + Zabbix, Portainer, ERP e o terminal do console
#   opções avulsas: -Zabbix -Portainer -Erp -Terminal -SemKubernetes
#
# O que faz, em ordem:
#   1. confere o Docker (e o Kubernetes, se não pedir -SemKubernetes);
#   2. cria o .env com senhas aleatórias e o login do console (hub\.htpasswd);
#   3. Kubernetes: namespaces, MongoDB, MinIO, kube-state-metrics, contas de serviço e tokens, e o Balcão (app dos treinos);
#   4. sobe as pilhas: principal (raiz), ERP (opcional) e Hub (console + atlas-api);
#   5. mostra os endereços.
param([switch]$Tudo, [switch]$Zabbix, [switch]$Portainer, [switch]$Erp, [switch]$Terminal, [switch]$SemKubernetes)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if ($Tudo) { $Zabbix = $true; $Portainer = $true; $Erp = $true; $Terminal = $true }

function Passo($t) { Write-Host ''; Write-Host "== $t" -ForegroundColor Cyan }
function Novo([int]$n) { -join (1..$n | ForEach-Object { 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'[(Get-Random -Maximum 56)] }) }
function Le-Env { $h = @{}; Get-Content .env | Where-Object { $_ -match '^\s*([A-Z_]+)=(.*)$' } | ForEach-Object { $h[$Matches[1]] = $Matches[2].Trim() }; $h }
function Roda([string]$oque) { if ($LASTEXITCODE -ne 0) { throw "falhou: $oque" } }

# ---------------- 1. Docker e Kubernetes ----------------
Passo 'Docker'
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Write-Host 'Docker não encontrado. Instale o Docker Desktop (WSL2), reinicie e rode de novo: https://www.docker.com/products/docker-desktop/' -ForegroundColor Yellow
  exit 1
}
$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host 'O Docker não está rodando. Abra o Docker Desktop, espere ficar "running" e rode de novo.' -ForegroundColor Yellow; exit 1 }
Write-Host "Docker ok ($(docker info --format '{{.ServerVersion}}' 2>$null))"

$k8s = -not $SemKubernetes
if ($k8s) {
  $ctx = kubectl config current-context 2>$null
  kubectl get nodes 2>$null | Out-Null
  if ($LASTEXITCODE -ne 0 -or $ctx -ne 'docker-desktop') {
    Write-Host "Kubernetes do Docker Desktop não respondeu (contexto atual: $ctx)." -ForegroundColor Yellow
    Write-Host 'Ligue em Docker Desktop › Settings › Kubernetes › Enable Kubernetes, espere ficar verde e rode de novo.'
    Write-Host 'Ou rode com -SemKubernetes para subir só métricas, logs e painéis (os cursos de Kubernetes e os incidentes precisam dele).'
    exit 1
  }
  Write-Host 'Kubernetes ok (docker-desktop)'
}
$ErrorActionPreference = 'Stop'

# ---------------- 2. senhas e login ----------------
Passo 'Senhas (.env)'
if (-not (Test-Path .env)) {
  @(
    '# Gerado pelo subir.ps1. Não vai para o git.'
    "HUB_USUARIO=aluno"
    "HUB_SENHA=$(Novo 16)"
    "GRAFANA_PASSWORD=$(Novo 20)"
    "DB_PASSWORD=$(Novo 20)"
    "ZBX_API_PASSWORD=$(Novo 20)"
    "MINIO_SENHA=$(Novo 20)"
    "TERM_CHAVE=$(Novo 43)"
    "TZ=America/Sao_Paulo"
  ) | Set-Content -Encoding ascii .env
  Write-Host '.env criado com senhas aleatórias'
} else { Write-Host '.env já existe (mantido)' }
$envs = Le-Env

if (-not (Test-Path hub\.htpasswd) -or ((Get-Item hub\.htpasswd).Length -eq 0)) {
  $ErrorActionPreference = 'Continue'
  $linha = docker run --rm httpd:2.4-alpine htpasswd -nbB $envs.HUB_USUARIO $envs.HUB_SENHA 2>$null
  $ErrorActionPreference = 'Stop'
  if (-not $linha) { throw 'não consegui gerar o hub\.htpasswd' }
  [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'hub\.htpasswd'), ($linha | Where-Object { $_ }) -join "`n")
  Write-Host 'login do console criado (hub\.htpasswd)'
}
if (-not (Test-Path hub\atlas-api\.env)) { Copy-Item hub\atlas-api\.env.example hub\atlas-api\.env }
foreach ($d in 'hub\atlas-api\k8s', 'hub\atlas-api\dados', 'alloy\k8s', 'prometheus\secrets') { New-Item -ItemType Directory -Force $d | Out-Null }
if (-not (Test-Path prometheus\secrets\k8s-token)) { New-Item -ItemType File prometheus\secrets\k8s-token | Out-Null }

# ---------------- 3. Kubernetes ----------------
function Token-Para($ns, $secret, $arquivo) {
  for ($i = 0; $i -lt 20; $i++) {
    $t = kubectl -n $ns get secret $secret -o jsonpath='{.data.token}' 2>$null
    if ($t) { [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot $arquivo), [Convert]::FromBase64String($t)); return }
    Start-Sleep 2
  }
  throw "o token $ns/$secret não apareceu"
}
if ($k8s) {
  Passo 'Kubernetes: base do laboratório'
  $ErrorActionPreference = 'Continue'
  kubectl apply -f k8s\balcao\00-namespace.yaml; Roda 'namespace balcao'
  kubectl apply -f k8s\atlas\tf-lab.yaml; Roda 'namespace tf-lab'
  kubectl get secret minio-credentials -n balcao 2>$null | Out-Null
  if ($LASTEXITCODE -ne 0) { kubectl create secret generic minio-credentials -n balcao --from-literal=user=minio-lab "--from-literal=password=$($envs.MINIO_SENHA)" | Out-Null; Roda 'segredo do MinIO' }
  kubectl apply -f k8s\system; Roda 'k8s\system'
  kubectl apply -f k8s\balcao; Roda 'k8s\balcao'
  kubectl apply -f k8s\atlas\rbac.yaml; Roda 'conta do Atlas'
  kubectl apply -f k8s\logs\alloy-rbac.yaml; Roda 'conta do Alloy'
  kubectl -n kube-system scale deploy/coredns --replicas=1 2>$null | Out-Null   # máquina de casa: 1 réplica basta
  $ErrorActionPreference = 'Stop'

  Passo 'Kubernetes: tokens (gravados em arquivo, nunca na tela)'
  Token-Para 'kube-system' 'prom-reader-token' 'prometheus\secrets\k8s-token'
  Token-Para 'balcao' 'atlas-token' 'hub\atlas-api\k8s\token'
  Token-Para 'monitoring' 'alloy-token' 'alloy\k8s\token'
  foreach ($p in @(@('balcao', 'atlas-token', 'hub\atlas-api\k8s\ca.crt'), @('monitoring', 'alloy-token', 'alloy\k8s\ca.crt'))) {
    $c = kubectl -n $p[0] get secret $p[1] -o jsonpath='{.data.ca\.crt}'
    [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot $p[2]), [Convert]::FromBase64String($c))
  }
  Write-Host 'tokens gravados'
  Copy-Item alloy\kubernetes.alloy.modelo alloy\kubernetes.alloy -Force   # liga a coleta de logs dos pods no Alloy

  Passo 'Kubernetes: esperando o MongoDB'
  $ErrorActionPreference = 'Continue'
  kubectl rollout status statefulset/mongodb -n balcao --timeout=300s
  $ErrorActionPreference = 'Stop'

  Passo 'Balcão (o app dos treinos)'
  & powershell -NoProfile -ExecutionPolicy Bypass -File balcao\instalar.ps1
  if ($LASTEXITCODE -ne 0) { throw 'falhou a instalação do Balcão (veja acima)' }
}

# ---------------- 4. pilhas Docker ----------------
$ErrorActionPreference = 'Continue'
Passo 'Pilha principal (Prometheus, Grafana, Loki, Alloy...)'
$perfis = @(); if ($Zabbix) { $perfis += '--profile', 'zabbix' }; if ($Portainer) { $perfis += '--profile', 'portainer' }
if (-not $k8s -and (Test-Path alloy\kubernetes.alloy)) { Remove-Item alloy\kubernetes.alloy }   # sem cluster, sem coleta de pods
docker compose @perfis up -d; Roda 'pilha principal'
docker compose restart alloy 2>$null | Out-Null   # relê a pasta do Alloy (o arquivo do Kubernetes pode ter mudado)
if ($Erp) {
  Passo 'ERP de demonstração (FastAPI + Postgres + Redis, com botões de falha)'
  docker compose -f erp\docker-compose.yml up -d --build; Roda 'ERP'
  Copy-Item prometheus\opcionais\erp.yml prometheus\extras\erp.yml -Force
  Invoke-RestMethod -Method Post http://localhost:9090/-/reload -ErrorAction SilentlyContinue | Out-Null   # Prometheus passa a coletar o ERP
}
Passo 'Hub: página inicial, console com os cursos e atlas-api'
docker compose --env-file .env -f hub\docker-compose.yml up -d --build; Roda 'Hub'
$ErrorActionPreference = 'Stop'

if ($Terminal) {
  Passo 'Terminal do console (PowerShell e cmd dentro do navegador)'
  & powershell -NoProfile -ExecutionPolicy Bypass -File terminal\instalar.ps1
}

# ---------------- 5. endereços ----------------
Passo 'Pronto'
Write-Host "Console e cursos:  http://localhost:8090/homelab/   (usuário $($envs.HUB_USUARIO), senha HUB_SENHA do .env)"
Write-Host 'Página inicial:    http://localhost:8090'
Write-Host 'Grafana:           http://localhost:3000            (admin / GRAFANA_PASSWORD do .env)'
Write-Host 'Prometheus:        http://localhost:9090'
if ($k8s) { Write-Host 'Balcão (API):      http://localhost:30502/scalar/' }
if ($Zabbix) { Write-Host 'Zabbix:            http://localhost:8080            (Admin / zabbix, troque a senha; veja o README)' }
if ($Portainer) { Write-Host 'Portainer:         http://localhost:9000            (crie o admin no primeiro acesso)' }
if ($Erp) { Write-Host 'ERP:               http://localhost:8088' }
Write-Host ''
Write-Host 'Senhas: abra o arquivo .env desta pasta. Comece pelo curso "Comece do zero" no console.'
