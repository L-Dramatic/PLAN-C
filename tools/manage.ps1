# Windows PowerShell 5.1+ or pwsh. All state is per-user and PLAN-C only.
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('install','pause','resume','status','retry','uninstall')]
    [string]$Action,
    [string]$Base, [string]$Session, [string]$Since, [string]$Key
)
$ErrorActionPreference='Stop'
$task='PLAN-C-ChatSync-1506269539'
$state=Join-Path $env:LOCALAPPDATA 'PlanC-1506269539'
$worker=Join-Path $state 'archive.py'
$python=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$pythonw=Join-Path (Split-Path $python) 'pythonw.exe'
function Invoke-PlanCWorker {
    & $python -I -S -B -X utf8 $worker @args
    if($LASTEXITCODE -ne 0){throw 'PLAN-C worker action failed'}
}
function Stop-PlanCWorker {
    Invoke-PlanCWorker pause
    Stop-ScheduledTask -TaskName $task
    Disable-ScheduledTask -TaskName $task | Out-Null
}
if($Action -eq 'install'){
    if((Test-Path -LiteralPath $state) -or (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue)){
        throw 'Existing PLAN-C state or task. Inspect rather than replacing.'
    }
    if(!$Base -or !$Session -or !$Since -or !(Test-Path -LiteralPath $pythonw)){throw 'Missing installation parameters'}
    $user=[Security.Principal.WindowsIdentity]::GetCurrent()
    New-Item -ItemType Directory -Path $state | Out-Null
    & icacls.exe $state /inheritance:r /grant:r ("*"+$user.User.Value+":(OI)(CI)F") '*S-1-5-18:(OI)(CI)F' | Out-Null
    if($LASTEXITCODE -ne 0){throw 'ACL failed'}
    & $python -I -S -B -X utf8 (Join-Path $PSScriptRoot 'archive.py') install $Base $Session $Since
    if($LASTEXITCODE -ne 0){throw 'Binding refused'}
    $exec=New-ScheduledTaskAction -Execute $pythonw -Argument ('-I -S -B "'+$worker+'" watch') -WorkingDirectory $state
    $trigger=New-ScheduledTaskTrigger -AtLogOn -User $user.Name
    $settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    $principal=New-ScheduledTaskPrincipal -UserId $user.Name -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $task -Action $exec -Trigger $trigger -Settings $settings -Principal $principal | Out-Null
    Invoke-PlanCWorker resume
    Start-ScheduledTask -TaskName $task
    return
}
$installed=Get-ScheduledTask -TaskName $task
if($installed.Actions.Count -ne 1 -or $installed.Actions[0].Arguments -ne ('-I -S -B "'+$worker+'" watch') -or $installed.Actions[0].WorkingDirectory -ne $state){
    throw 'Unexpected task definition'
}
switch($Action){
    'status' { $installed | Select-Object TaskName,State; Invoke-PlanCWorker status }
    'pause' { Stop-PlanCWorker }
    'resume' {
        Invoke-PlanCWorker resume
        Enable-ScheduledTask -TaskName $task | Out-Null
        Start-ScheduledTask -TaskName $task
    }
    'retry' {
        if($installed.State -ne 'Disabled' -or !$Key){throw 'Pause first and specify Key'}
        Invoke-PlanCWorker retry $Key
    }
    'uninstall' {
        Stop-PlanCWorker
        Unregister-ScheduledTask -TaskName $task -Confirm:$false
        Invoke-PlanCWorker unhook
    }
}
