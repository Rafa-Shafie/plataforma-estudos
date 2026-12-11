# Cria (ou recria) a tarefa agendada do sinal de vida do notebook (ADR 0041, item 6).
# A cada 5 minutos ela confere o servidor e o túnel e avisa o healthchecks.io. Se o sinal
# parar de chegar, ele manda o e-mail.
#
# Sem -SemLogin não precisa de administrador, e a tarefa só roda com o usuário conectado.
# Com -SemLogin (usado pelo instalador, como administrador) roda mesmo antes do login.
# Para desfazer:
#   Unregister-ScheduledTask -TaskName "Estudos - sinal de vida" -Confirm:$false
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_aviso.ps1
param(
    [string]$Pasta = "C:\Estudos",
    [switch]$SemLogin,
    [string]$Usuario = "$env:USERDOMAIN\$env:USERNAME"
)

$ErrorActionPreference = "Stop"
$app = Join-Path $Pasta "app"
$python = Join-Path $app ".venv\Scripts\pythonw.exe"
$ambiente = Join-Path $Pasta "config\ambiente.env"
$registro = Join-Path $Pasta "logs\aviso.log"

foreach ($caminho in $python, $ambiente, (Join-Path $app "scripts\avisar.py")) {
    if (-not (Test-Path $caminho)) { throw "Não encontrei $caminho" }
}

$acao = New-ScheduledTaskAction -Execute $python -WorkingDirectory $app `
    -Argument "-X utf8 scripts\avisar.py --ambiente `"$ambiente`" --log `"$registro`""
$quando = New-ScheduledTaskTrigger -Once -At (Get-Date).Date `
    -RepetitionInterval (New-TimeSpan -Minutes 5)
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 2) `
    -MultipleInstances IgnoreNew

$tarefa = @{
    TaskName    = "Estudos - sinal de vida"
    Action      = $acao
    Trigger     = $quando
    Settings    = $opcoes
    Description = "Avisa o healthchecks.io que o servidor e o túnel do Sabiá estão de pé"
    Force       = $true
}
if ($SemLogin) {
    # S4U: roda como o usuário, sem guardar a senha dele e sem privilégio elevado.
    $tarefa.Principal = New-ScheduledTaskPrincipal -UserId $Usuario -LogonType S4U -RunLevel Limited
}
Register-ScheduledTask @tarefa | Out-Null
Write-Output "Tarefa 'Estudos - sinal de vida' agendada a cada 5 minutos."
