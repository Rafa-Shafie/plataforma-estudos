# Cria (ou recria) a tarefa agendada do lembrete de revisão (ADR 0055).
# De hora em hora; o servidor manda o aviso só na hora escolhida, uma vez por dia.
#
# Sem -SemLogin não precisa de administrador, e a tarefa só roda com o usuário conectado.
# Com -SemLogin (usado pelo instalador, como administrador) roda mesmo antes do login.
# Para desfazer:
#   Unregister-ScheduledTask -TaskName "Estudos - lembrete de revisao" -Confirm:$false
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_lembrete.ps1
param(
    [string]$Pasta = "C:\Estudos",
    [switch]$SemLogin,
    [string]$Usuario = "$env:USERDOMAIN\$env:USERNAME"
)

$ErrorActionPreference = "Stop"
$app = Join-Path $Pasta "app"
$python = Join-Path $app ".venv\Scripts\pythonw.exe"
$registro = Join-Path $Pasta "logs\lembrete.log"

foreach ($caminho in $python, (Join-Path $app "scripts\lembrar.py")) {
    if (-not (Test-Path $caminho)) { throw "Não encontrei $caminho" }
}

$acao = New-ScheduledTaskAction -Execute $python -WorkingDirectory $app `
    -Argument "-X utf8 scripts\lembrar.py --log `"$registro`""
# Na hora cheia, para o aviso sair no horário escolhido.
$quando = New-ScheduledTaskTrigger -Once -At (Get-Date).Date `
    -RepetitionInterval (New-TimeSpan -Hours 1)
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 3) `
    -MultipleInstances IgnoreNew

$tarefa = @{
    TaskName    = "Estudos - lembrete de revisao"
    Action      = $acao
    Trigger     = $quando
    Settings    = $opcoes
    Description = "Pede ao Sabiá que avise no celular, na hora escolhida, se houver card"
    Force       = $true
}
if ($SemLogin) {
    # S4U: roda como o usuário, sem guardar a senha dele e sem privilégio elevado.
    $tarefa.Principal = New-ScheduledTaskPrincipal -UserId $Usuario -LogonType S4U -RunLevel Limited
}
Register-ScheduledTask @tarefa | Out-Null
Write-Output "Tarefa 'Estudos - lembrete de revisao' agendada de hora em hora."
