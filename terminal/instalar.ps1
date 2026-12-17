# Terminal do console: abre PowerShell e cmd de verdade dentro do navegador (aba ›_ do Atlas).
# Roda na sua conta, sem elevação, na porta 8097 (só o nginx do Hub fala com ele, com a chave TERM_CHAVE do .env).
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\terminal\instalar.ps1
# Precisa de Python 3.10+ no PATH. Desfazer: Unregister-ScheduledTask HomelabTerminal -Confirm:$false
# Cuidado: é um shell completo da sua máquina, protegido só pelo login do console. Não exponha a porta 8090 para fora de casa.
$ErrorActionPreference = 'Stop'
$d = $PSScriptRoot
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { Write-Host 'Python não encontrado. Instale o Python 3 (python.org, marque "Add to PATH") e rode de novo.' -ForegroundColor Yellow; exit 1 }
$pyw = Join-Path (Split-Path $py) 'pythonw.exe'
if (-not (Test-Path $pyw)) { $pyw = $py }
$ErrorActionPreference = 'Continue'
& $py -m pip install --user --quiet pywinpty websockets
if ($LASTEXITCODE -ne 0) { Write-Host 'falhou o pip install pywinpty websockets'; exit 1 }
$ErrorActionPreference = 'Stop'
$a = New-ScheduledTaskAction -Execute $pyw -Argument "`"$d\terminal.py`"" -WorkingDirectory $d
$t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$s = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'HomelabTerminal' -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*terminal.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-ScheduledTask 'HomelabTerminal'
Start-Sleep 3
$ok = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*terminal.py*' }
if ($ok) { Write-Host "terminal no ar (porta 8097). Abra o console e clique em ›_" } else { Write-Host "o terminal NÃO subiu: rode  python $d\terminal.py  para ver o erro" }
