# checa.ps1 - checagem rapida do homelab (modelo do exercicio w11 do Atlas)
# Cada teste que falha soma 1 em $falhas. O script sai com esse numero:
# 0 = tudo certo; 1 ou mais = algo errado. Agendadores e CI leem esse codigo.

$falhas = 0

# 1. Prometheus: algum alvo fora? (a metrica up vale 0 quando o alvo nao responde)
try {
  $fora = (Invoke-RestMethod "http://localhost:9090/api/v1/query?query=up==0" -TimeoutSec 5).data.result
  if ($fora) { "ALVO FORA: " + ($fora.metric.job -join ", "); $falhas++ } else { "alvos: todos no ar" }
} catch { "PROMETHEUS NAO RESPONDEU: $($_.Exception.Message)"; $falhas++ }

# 2. Kubernetes: algum pod do balcao fora de Running?
$pp = kubectl -n balcao get pods --no-headers 2>$null | Where-Object { $_ -notmatch "Running|Completed" }
if ($LASTEXITCODE -ne 0) { "KUBECTL FALHOU (codigo $LASTEXITCODE)"; $falhas++ }
elseif ($pp) { "POD COM PROBLEMA: $pp"; $falhas++ } else { "pods: todos Running" }

# 3. Docker: algum container parado? (so avisa, nao conta como falha)
$c = docker ps --filter "status=exited" --format "{{.Names}}"
if ($c) { "aviso, container parado: $($c -join ', ')" } else { "containers: nenhum parado" }

"$(Get-Date -Format 'dd/MM HH:mm') - falhas: $falhas"
exit $falhas
