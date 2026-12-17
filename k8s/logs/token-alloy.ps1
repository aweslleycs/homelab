# Grava o token da conta monitoring/alloy (só lê pods e logs) para o Alloy. Não imprime o token.
$d = Join-Path $PSScriptRoot '..\..\alloy\k8s'
New-Item -ItemType Directory -Force $d | Out-Null
$t = kubectl -n monitoring get secret alloy-token -o jsonpath='{.data.token}'
$c = kubectl -n monitoring get secret alloy-token -o jsonpath='{.data.ca\.crt}'
if (-not $t) { Write-Host 'token do alloy ainda não existe (aplique k8s\logs\alloy-rbac.yaml e espere alguns segundos)'; exit 1 }
[IO.File]::WriteAllBytes((Join-Path $d 'token'), [Convert]::FromBase64String($t))
[IO.File]::WriteAllBytes((Join-Path $d 'ca.crt'), [Convert]::FromBase64String($c))
"alloy: token $((Get-Item (Join-Path $d 'token')).Length) bytes"
