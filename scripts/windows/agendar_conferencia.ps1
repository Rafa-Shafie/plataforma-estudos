# Cria (ou recria) a tarefa agendada da conferência dos cards por um segundo modelo (ADR 0046).
# De hora em hora; sem card esperando, ela termina sem chamar o modelo.
#
# Não precisa de administrador. A tarefa roda como você e só com você conectado, porque usa o
# login do seu Claude Code. Para desfazer:
#   Unregister-ScheduledTask -TaskName "Estudos - conferencia dos cards"
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_conferencia.ps1
param([string]$Pasta = "C:\Estudos")

$ErrorActionPreference = "Stop"
$app = Join-Path $Pasta "app"
$python = Join-Path $app ".venv\Scripts\pythonw.exe"
$registro = Join-Path $Pasta "logs\conferencia.log"

foreach ($caminho in $python, (Join-Path $app "scripts\conferir.py")) {
    if (-not (Test-Path $caminho)) { throw "Não encontrei $caminho" }
}

$acao = New-ScheduledTaskAction -Execute $python -WorkingDirectory $app `
    -Argument "-X utf8 scripts\conferir.py --log `"$registro`""
$quando = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(20) `
    -RepetitionInterval (New-TimeSpan -Hours 1)
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 20) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName "Estudos - conferencia dos cards" -Action $acao -Trigger $quando `
    -Settings $opcoes -Force `
    -Description "Leva os cards que esperam ao Claude Opus e aplica o parecer" | Out-Null
Write-Output "Tarefa 'Estudos - conferencia dos cards' agendada de hora em hora."
