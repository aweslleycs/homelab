# Sobe o Balcão no Kubernetes (namespace balcao). Pode rodar de novo: só atualiza.
# Senhas: geradas aqui uma vez, ficam no Secret balcao-lab (nunca impressas).
# Precisa do namespace, do MongoDB e do MinIO de k8s\balcao (o subir.ps1 aplica antes).
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Novo([int]$n) { -join (1..$n | ForEach-Object { 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'[(Get-Random -Maximum 56)] }) }

Write-Host '== imagens do Balcão'
$ErrorActionPreference = 'Continue'
docker build -q -t balcao-api:lab-1 api
if ($LASTEXITCODE -ne 0) { throw 'falhou a imagem da API' }
docker build -q -t balcao-ferramentas:lab-1 ferramentas
if ($LASTEXITCODE -ne 0) { throw 'falhou a imagem das ferramentas' }
docker pull -q ghcr.io/shopify/toxiproxy:2.12.0 | Out-Null

Write-Host '== segredo'
kubectl get secret balcao-lab -n balcao 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
  $a = @('create', 'secret', 'generic', 'balcao-lab', '-n', 'balcao', "--from-literal=JWT=$(Novo 64)", "--from-literal=REG_KEY=$(Novo 24)",
    "--from-literal=OP_SENHA=Op-$(Novo 12)", "--from-literal=MK_SENHA=Mk-$(Novo 12)", "--from-literal=CLI_SENHA=Cli-$(Novo 12)")
  kubectl @a | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'falhou o segredo' }
  Write-Host 'segredo criado'
} else { Write-Host 'segredo já existe' }

Write-Host '== aplicar'
kubectl apply -f k8s\40-balcao.yaml
kubectl rollout status deploy/mongo-proxy -n balcao --timeout=180s
kubectl rollout status deploy/balcao-api -n balcao --timeout=240s
kubectl rollout status deploy/balcao-borda -n balcao --timeout=120s
kubectl wait --for=condition=complete job/balcao-semente -n balcao --timeout=300s
kubectl logs job/balcao-semente -n balcao --tail=3
kubectl get pods -n balcao -l parte=balcao-lab
