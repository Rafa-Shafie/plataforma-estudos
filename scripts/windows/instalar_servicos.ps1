# Instala (ou reinstala) a Plataforma de Estudos como serviços do Windows (ADR 0041).
# Precisa de administrador: use o instalar.cmd, que pede a permissão sozinho.
# Pode ser rodado de novo sem problema. Com -Remover, desfaz os serviços e a tarefa.
param(
    [string]$Pasta = "C:\Estudos",
    [switch]$Remover
)

$ErrorActionPreference = "Stop"
$nomes = "estudos-api", "estudos-tunel"
$tarefa = "Estudos - copia diaria"
# WinSW 2.12.0 (github.com/winsw/winsw). O programa não é assinado: só roda se for este arquivo.
$hashDoWinsw = "B5066B7BBDFBA1293E5D15CDA3CAAEA88FBEAB35BD5B38C41C913D492AADFC4F"

$app = Join-Path $Pasta "app"
$config = Join-Path $Pasta "config"
$tunel = Join-Path $config "tunel"
$logs = Join-Path $Pasta "logs"
$servicos = Join-Path $Pasta "servicos"
$winsw = Join-Path $servicos "WinSW.NET461.exe"

$ehAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $ehAdmin) { throw "Rode como administrador (use o instalar.cmd)." }

function Invoke-Programa([string]$programa, [string[]]$argumentos) {
    & $programa @argumentos | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$programa $($argumentos -join ' ') falhou ($LASTEXITCODE)." }
}

function Remove-ServicoDeEstudos([string]$nome) {
    if (-not (Get-Service -Name $nome -ErrorAction SilentlyContinue)) { return }
    Stop-Service -Name $nome -Force -ErrorAction SilentlyContinue
    Invoke-Programa "sc.exe" @("delete", $nome)
    # O Windows só apaga de fato quando ninguém mais está olhando para o serviço.
    $limite = (Get-Date).AddSeconds(30)
    while (Get-Service -Name $nome -ErrorAction SilentlyContinue) {
        if ((Get-Date) -gt $limite) { throw "O serviço $nome não saiu. Feche a tela 'Serviços' e rode de novo." }
        Start-Sleep -Seconds 1
    }
}

# A conta própria de um serviço, pelo número (SID): nomes de conta mudam com o idioma.
function Get-ContaDoServico([string]$nome) {
    $saida = (& sc.exe showsid $nome) -join " "
    if ($saida -notmatch 'S-1-5-80-[0-9-]+') { throw "Não achei a conta do serviço $nome." }
    return "*" + $Matches[0]
}

# Servidor e túnel que tenham sido ligados à mão ocupam o lugar dos serviços.
function Stop-ProcessoAvulso {
    Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='cloudflared.exe'" |
        Where-Object { $_.CommandLine -match 'scripts[\\/]servir\.py' -or $_.CommandLine -match 'tunnel run estudos' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

New-Item -ItemType Directory -Force $logs, $servicos | Out-Null
Start-Transcript -Path (Join-Path $logs "instalacao.log") -Force | Out-Null
try {
    # Quem usa a plataforma é o dono da pasta de configuração.
    $usuario = (Get-Acl $config).Owner
    $sid = (New-Object Security.Principal.NTAccount($usuario)).Translate(
        [Security.Principal.SecurityIdentifier]).Value
    Write-Output "Usuário: $usuario"

    # Antes de mexer em qualquer coisa: arquivo errado não pode derrubar o que funciona.
    if (-not $Remover -and (Get-FileHash $winsw -Algorithm SHA256).Hash -ne $hashDoWinsw) {
        throw "O arquivo $winsw não é o WinSW 2.12.0 esperado. Nada foi instalado."
    }

    foreach ($nome in $nomes) { Remove-ServicoDeEstudos $nome }
    if ($Remover) {
        Unregister-ScheduledTask -TaskName $tarefa -Confirm:$false -ErrorAction SilentlyContinue
        Write-Output "Serviços e tarefa removidos. Os dados e a configuração ficaram."
        return
    }

    Write-Output "1/6 Credenciais do túnel"
    if (-not (Test-Path (Join-Path $tunel "config.yml"))) {
        $origem = Join-Path $env:USERPROFILE ".cloudflared"
        New-Item -ItemType Directory -Force $tunel | Out-Null
        $texto = [IO.File]::ReadAllText((Join-Path $origem "config.yml"))
        if ($texto -notmatch '(?m)^credentials-file:\s*(.+?)\s*$') { throw "config.yml sem credentials-file." }
        $credencial = $Matches[1]
        $nova = Join-Path $tunel (Split-Path $credencial -Leaf)
        Copy-Item $credencial $nova -Force
        $texto = $texto -replace '(?m)^credentials-file:.*$', "credentials-file: $nova"
        [IO.File]::WriteAllText((Join-Path $tunel "config.yml"), $texto)
    }

    Write-Output "2/6 Serviços"
    Stop-ProcessoAvulso
    foreach ($nome in $nomes) {
        Copy-Item $winsw (Join-Path $servicos "$nome.exe") -Force
        Copy-Item (Join-Path $app "scripts\windows\servicos\$nome.xml") (Join-Path $servicos "$nome.xml") -Force
        Invoke-Programa (Join-Path $servicos "$nome.exe") @("install")
        # Conta própria de cada serviço, sem senha e sem privilégio.
        Invoke-Programa "sc.exe" @("config", $nome, "obj=", "NT SERVICE\$nome", "start=", "delayed-auto")
    }

    Write-Output "3/6 Permissões das pastas"
    # Fora da herança do C:\: só administradores, sistema, o usuário e, para ler, os serviços.
    Invoke-Programa "icacls.exe" @($Pasta, "/inheritance:r", "/grant:r",
        "*S-1-5-32-544:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F", "*${sid}:(OI)(CI)M", "/Q")
    $api = Get-ContaDoServico "estudos-api"
    $tun = Get-ContaDoServico "estudos-tunel"
    Invoke-Programa "icacls.exe" @($app, "/grant", "${api}:(OI)(CI)RX", "/Q")
    Invoke-Programa "icacls.exe" @((Join-Path $Pasta "python"), "/grant", "${api}:(OI)(CI)RX", "/Q")
    Invoke-Programa "icacls.exe" @($servicos, "/grant", "${api}:(OI)(CI)RX", "${tun}:(OI)(CI)RX", "/Q")
    Invoke-Programa "icacls.exe" @($logs, "/grant", "${api}:(OI)(CI)M", "${tun}:(OI)(CI)M", "/Q")
    # Na configuração, cada serviço lê só o que é dele.
    Invoke-Programa "icacls.exe" @($config, "/grant", "${api}:(RX)", "${tun}:(RX)", "/Q")
    Invoke-Programa "icacls.exe" @((Join-Path $config "ambiente.env"), "/grant", "${api}:R", "/Q")
    Invoke-Programa "icacls.exe" @($tunel, "/grant", "${tun}:(OI)(CI)RX", "/Q")

    # O usuário pode parar e iniciar os serviços, para atualizar sem ser administrador.
    foreach ($nome in $nomes) {
        $sddl = ((& sc.exe sdshow $nome) -join "").Trim()
        if ($sddl -notmatch [regex]::Escape($sid)) {
            $novo = $sddl -replace '^D:([A-Z]*)', "D:`$1(A;;CCLCSWRPWPDTLOCRRC;;;$sid)"
            Invoke-Programa "sc.exe" @("sdset", $nome, $novo)
        }
    }

    Write-Output "4/6 Cópia diária, sinal de vida e lembrete (rodam mesmo sem ninguém logado)"
    & (Join-Path $app "scripts\windows\agendar_copia.ps1") -Pasta $Pasta -SemLogin -Usuario $usuario
    & (Join-Path $app "scripts\windows\agendar_aviso.ps1") -Pasta $Pasta -SemLogin -Usuario $usuario
    & (Join-Path $app "scripts\windows\agendar_lembrete.ps1") -Pasta $Pasta -SemLogin -Usuario $usuario

    Write-Output "5/6 Energia: não suspender sozinho; na tomada, nem ao fechar a tampa"
    Invoke-Programa "powercfg.exe" @("/change", "standby-timeout-ac", "0")
    Invoke-Programa "powercfg.exe" @("/change", "hibernate-timeout-ac", "0")
    Invoke-Programa "powercfg.exe" @("/setacvalueindex", "SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION", "0")
    # Na bateria também (ADR 0068): com o carregador falhando, o Windows dormia e não voltava.
    Invoke-Programa "powercfg.exe" @("/setdcvalueindex", "SCHEME_CURRENT", "SUB_SLEEP", "STANDBYIDLE", "0")
    Invoke-Programa "powercfg.exe" @("/setdcvalueindex", "SCHEME_CURRENT", "SUB_NONE", "CONNECTIVITYINSTANDBY", "1")
    Invoke-Programa "powercfg.exe" @("/setactive", "SCHEME_CURRENT")

    Write-Output "6/6 Ligando e conferindo"
    foreach ($nome in $nomes) { Start-Service -Name $nome }
    $enderecos = @{
        "servidor" = "http://127.0.0.1:8000/api/saude"
        "túnel"    = "http://127.0.0.1:20241/ready"
    }
    $limite = (Get-Date).AddSeconds(90)
    foreach ($item in $enderecos.GetEnumerator()) {
        while ($true) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri $item.Value -TimeoutSec 5 | Out-Null
                Write-Output "   $($item.Key): no ar"
                break
            } catch {
                if ((Get-Date) -gt $limite) { throw "O $($item.Key) não respondeu em $($item.Value)." }
                Start-Sleep -Seconds 3
            }
        }
    }
    Write-Output ""
    Write-Output "PRONTO: a plataforma agora liga sozinha com o Windows."
} catch {
    Write-Output ""
    Write-Output "FALHOU: $($_.Exception.Message)"
    Write-Output "O registro completo está em $logs\instalacao.log"
    exit 1
} finally {
    Stop-Transcript | Out-Null
}
