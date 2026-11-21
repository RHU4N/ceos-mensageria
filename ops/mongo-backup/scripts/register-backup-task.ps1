<#
  Prepara o agendamento diario (03:00) no Agendador de Tarefas. POR PADRAO NAO REGISTRA: so mostra o que faria.
  Para registrar (apenas depois de aprovado o destino das copias e criada a passphrase): -Register
  Remover: Unregister-ScheduledTask -TaskName 'CEOS-Backup-Diario' -Confirm:$false
#>
param([switch]$Register, [string]$At = '03:00')
$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'scheduled-backup.ps1'
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`""
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew
if (-not $Register) { "SIMULACAO: tarefa 'CEOS-Backup-Diario' as $At, usuario atual, 2 reinicios (15 min), limite 1 h. Use -Register para criar."; return }
Register-ScheduledTask -TaskName 'CEOS-Backup-Diario' -Action $action -Trigger $trigger -Settings $settings -Description 'Backup cifrado diario CEOS (MongoDB)' | Out-Null
'Tarefa registrada.'
