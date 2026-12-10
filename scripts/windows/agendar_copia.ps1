# Cria (ou recria) a tarefa agendada da cópia diária (ADR 0041).
# Não precisa de administrador: a tarefa roda com o usuário conectado. Se o notebook estiver
# desligado ao meio-dia, ela roda assim que puder.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_copia.ps1
param(
    [string]$Pasta = "C:\Estudos",
    [string]$Hora = "12:00"
)

$ErrorActionPreference = "Stop"
$app = Join-Path $Pasta "app"
$python = Join-Path $app ".venv\Scripts\pythonw.exe"
$ambiente = Join-Path $Pasta "config\ambiente.env"
$registro = Join-Path $Pasta "logs\copia.log"

foreach ($caminho in $python, $ambiente) {
    if (-not (Test-Path $caminho)) { throw "Não encontrei $caminho" }
}

$acao = New-ScheduledTaskAction -Execute $python -WorkingDirectory $app `
    -Argument "-X utf8 scripts\copiar.py fazer --ambiente `"$ambiente`" --log `"$registro`""
$quando = New-ScheduledTaskTrigger -Daily -At $Hora
$opcoes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 15) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)

Register-ScheduledTask -TaskName "Estudos - copia diaria" -Action $acao -Trigger $quando `
    -Settings $opcoes -Description "Copia o banco da Plataforma de Estudos para o R2" -Force | Out-Null
Write-Output "Tarefa 'Estudos - copia diaria' agendada para $Hora."
