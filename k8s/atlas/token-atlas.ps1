# Grava o token da conta "atlas" (namespace balcao) para a atlas-api. Não imprime o token.
$d = Join-Path $PSScriptRoot '..\..\hub\atlas-api\k8s'
New-Item -ItemType Directory -Force $d | Out-Null
$t = kubectl -n balcao get secret atlas-token -o jsonpath='{.data.token}'
$c = kubectl -n balcao get secret atlas-token -o jsonpath='{.data.ca\.crt}'
if (-not $t) { Write-Host 'token do atlas ainda não existe (aplique k8s\atlas\rbac.yaml e espere alguns segundos)'; exit 1 }
[IO.File]::WriteAllBytes((Join-Path $d 'token'), [Convert]::FromBase64String($t))
[IO.File]::WriteAllBytes((Join-Path $d 'ca.crt'), [Convert]::FromBase64String($c))
"atlas: token $((Get-Item (Join-Path $d 'token')).Length) bytes"
