# Treino do Atlas: dispara (e desfaz) as falhas de Docker e Kubernetes dos incidentes de treino.
# Quem roda é você:  powershell -File C:\homelab-sre\lab\treino.ps1 -Caso <código>
# Desfazer tudo (se desistir ou o prazo acabar):  ... treino.ps1 -Desfazer
# Os códigos vêm do Atlas; o script não diz o que quebrou, para não estragar a investigação.
param([string]$Caso = '', [switch]$Desfazer)
$ErrorActionPreference = 'Continue'
$ns = 'balcao'; $dep = 'mongo-exporter'

function Restaura {
  docker start erp-erp-redis-exporter-1 erp-erp-pg-exporter-1 *> $null
  $img = kubectl -n $ns get deploy $dep -o jsonpath='{.spec.template.spec.containers[0].image}'
  $args0 = kubectl -n $ns get deploy $dep -o jsonpath='{.spec.template.spec.containers[0].args}'
  if ($img -like '*treino*' -or $args0 -like '*treino*') { kubectl -n $ns rollout undo deploy/$dep *> $null }
  $rep = kubectl -n $ns get deploy $dep -o jsonpath='{.spec.replicas}'
  if ($rep -eq '0') { kubectl -n $ns scale deploy/$dep --replicas=1 *> $null }
  Write-Host 'Tudo de volta ao normal.'
}

if ($Desfazer) { Restaura; exit 0 }

switch ($Caso) {
  'r2' { docker stop erp-erp-redis-exporter-1 *> $null }
  'z5' { kubectl -n $ns scale deploy/$dep --replicas=0 *> $null }
  'i6' { kubectl -n $ns set image deploy/$dep exporter=percona/mongodb_exporter:0.40-treino-nao-existe *> $null }
  'c8' {
    $a = kubectl -n $ns get deploy $dep -o jsonpath='{.spec.template.spec.containers[0].args}'
    if ($a) { kubectl -n $ns patch deploy $dep --type=json -p '[{\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/args/-\",\"value\":\"--treino.flag-que-nao-existe\"}]' *> $null }
    else { kubectl -n $ns patch deploy $dep --type=json -p '[{\"op\":\"add\",\"path\":\"/spec/template/spec/containers/0/args\",\"value\":[\"--treino.flag-que-nao-existe\"]}]' *> $null }
  }
  default { Write-Host 'Código desconhecido. Use o código que o Atlas mostrou.'; exit 1 }
}
Write-Host 'Incidente no ar. Volte para o Atlas e boa investigação.'
