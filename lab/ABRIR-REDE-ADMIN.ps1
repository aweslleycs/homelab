# Abre o homelab para a rede local e habilita SSH (somente chave).
# EXECUTAR COMO ADMINISTRADOR. Idempotente: pode rodar de novo.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File C:\homelab-sre\lab\ABRIR-REDE-ADMIN.ps1 -ChavePublica "ssh-ed25519 AAAA... usuario@outra-maquina"
#
# A chave publica vem da OUTRA maquina:  ssh-keygen -t ed25519   e depois  type $env:USERPROFILE\.ssh\id_ed25519.pub
param(
  [Parameter(Mandatory=$true)][string]$ChavePublica
)
$ErrorActionPreference = 'Stop'
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Write-Host "ERRO: abra o PowerShell como Administrador." -ForegroundColor Red; exit 1
}
if ($ChavePublica -notmatch '^(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp\d+) AAAA') {
  Write-Host "ERRO: -ChavePublica deve ser a chave PUBLICA (comeca com ssh-ed25519 AAAA...). Nunca envie a chave privada." -ForegroundColor Red; exit 1
}

Write-Host "`n[1/4] Perfil de rede" -ForegroundColor Cyan
Get-NetConnectionProfile | ForEach-Object { "{0}: {1}" -f $_.Name, $_.NetworkCategory }

Write-Host "`n[2/4] Firewall: portas do homelab (somente sub-rede local, perfil Privado)" -ForegroundColor Cyan
$portas = 3000,8080,9090,9000,9443,8088,8090,12345,30502,30900,30901
Get-NetFirewallRule -DisplayName 'Homelab (rede local)' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName 'Homelab (rede local)' -Direction Inbound -Protocol TCP -LocalPort $portas `
  -RemoteAddress LocalSubnet -Action Allow -Profile Private | Out-Null
"Liberadas: " + ($portas -join ', ')

Write-Host "`n[3/4] OpenSSH Server" -ForegroundColor Cyan
$cap = Get-WindowsCapability -Online -Name 'OpenSSH.Server*' | Select-Object -First 1
if ($cap.State -ne 'Installed') { Write-Host "Instalando o recurso do Windows (pode demorar)..."; Add-WindowsCapability -Online -Name $cap.Name | Out-Null }
Set-Service sshd -StartupType Automatic
# somente chave: desliga senha
$cfg = 'C:\ProgramData\ssh\sshd_config'
if (-not (Test-Path $cfg)) { Start-Service sshd; Stop-Service sshd }
$txt = Get-Content $cfg -Raw
foreach ($par in @(@('PasswordAuthentication','no'),@('PubkeyAuthentication','yes'))) {
  $re = "(?m)^\s*#?\s*$($par[0])\s+.*$"
  if ($txt -match $re) { $txt = [regex]::Replace($txt,$re,"$($par[0]) $($par[1])") } else { $txt += "`r`n$($par[0]) $($par[1])" }
}
Set-Content $cfg $txt -Encoding ascii
# chave autorizada (usuarios administradores usam este arquivo)
$ak = 'C:\ProgramData\ssh\administrators_authorized_keys'
if (-not (Test-Path $ak)) { New-Item $ak -ItemType File | Out-Null }
if (-not ((Get-Content $ak -ErrorAction SilentlyContinue) -contains $ChavePublica)) { Add-Content $ak $ChavePublica -Encoding ascii }
icacls $ak /inheritance:r /grant "SYSTEM:(F)" /grant "BUILTIN\Administrators:(F)" | Out-Null
# regra de firewall do SSH restrita a rede local
Get-NetFirewallRule -DisplayName 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
Get-NetFirewallRule -DisplayName 'Homelab SSH (rede local)' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName 'Homelab SSH (rede local)' -Direction Inbound -Protocol TCP -LocalPort 22 `
  -RemoteAddress LocalSubnet -Action Allow -Profile Private | Out-Null
Restart-Service sshd

# shell padrao do SSH = Windows PowerShell (em vez do cmd)
New-ItemProperty -Path 'HKLM:\SOFTWARE\OpenSSH' -Name DefaultShell -Value 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -PropertyType String -Force | Out-Null

# tarefas agendadas que rodam na SESSAO GRAFICA do usuario (apps de janela nao iniciam direto por SSH)
$usuario = $env:USERNAME
$raiz = 'C:\homelab-sre'
$tarefas = @(
  @{ n='Homelab-ReiniciarDocker'; c="powershell -NoProfile -ExecutionPolicy Bypass -File $raiz\lab\reiniciar-docker.ps1" },
  @{ n='Homelab-IniciarWTC';      c='powershell -NoProfile -ExecutionPolicy Bypass -File C:\Balcão-Connect-NEXT-PORTATIL-2026-10-24\INICIAR-NEXT.ps1 -Rede Wifi' }
)
foreach ($t in $tarefas) {
  schtasks /create /tn $t.n /tr $t.c /sc once /st 00:00 /ru $usuario /it /rl HIGHEST /f | Out-Null
  "Tarefa criada: $($t.n)   (executar:  schtasks /run /tn $($t.n))"
}
(Get-Service sshd | Select-Object Name,Status,StartType | Format-Table -AutoSize | Out-String).Trim()

Write-Host "`n[4/4] Resumo" -ForegroundColor Cyan
$ip = (Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Wi-Fi*' | Select-Object -First 1).IPAddress
@"
IP do servidor : $ip
Hub            : http://${ip}:8090
Grafana        : http://${ip}:3000      Zabbix: http://${ip}:8080
Prometheus     : http://${ip}:9090      Portainer: http://${ip}:9000
ERP            : http://${ip}:8088      MinIO K8s (console): http://${ip}:30901
SSH            : ssh $env:USERNAME@$ip     (somente chave; senha desativada)

Da outra maquina, para usar o kubectl do servidor sem expor a porta 6443:
  ssh -L 6443:127.0.0.1:6443 $env:USERNAME@$ip
"@
Write-Host "`nPronto." -ForegroundColor Green
