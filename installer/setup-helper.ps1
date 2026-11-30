<#
.SYNOPSIS
  Smart-Screen installer helper (run hidden + elevated by the Inno Setup installer / uninstaller).
.DESCRIPTION
  -Mode Stop       stop a running Smart-Screen (exe or the old Python version) and optionally UsbMonitor.exe
  -Mode Install    config migration, old UsbMonitor autostart off, PawnIO, scheduled task "Smart-Screen"
  -Mode Uninstall  stop the app and delete the scheduled task
  -Mode Start      start the app after an automatic update (setup /UPDATE=1): wait until the old task
                   instance has ended, run the task, fall back to starting the exe directly
  -DryRun (alias -WhatIf) prints what would be done and changes nothing.
  Exit code 0 = ok (warnings are fine), 1 = hard failure (e.g. the scheduled task could not be created).
  Log: %LOCALAPPDATA%\Smart-Screen\setup.log (Install, Start), %TEMP%\smartscreen-setup-<mode>.log (others).
#>
[CmdletBinding()]
param(
    [ValidateSet("Install", "Stop", "Uninstall", "Start")][string]$Mode = "Install",
    [string]$InstallDir = "",
    [string]$ExePath = "",
    [string]$PawnIOSetup = "",
    [switch]$StartWithWindows,   # add the "at logon" trigger (without it the task has no trigger: shortcuts still start the app without UAC)
    [switch]$DisableUsbMonitor,  # turn off the old UsbMonitor autostart (tasks, Run entries, Startup shortcuts)
    [switch]$InstallPawnIO,      # install the PawnIO driver if the service is missing
    [switch]$KillUsbMonitor,     # close UsbMonitor.exe (it keeps the screen's COM port busy)
    [Alias("WhatIf")][switch]$DryRun
)
$ErrorActionPreference = "Stop"
$TaskName = "Smart-Screen"
$LockPort = 47815
$DataDir = Join-Path $env:LOCALAPPDATA "Smart-Screen"

if (-not $InstallDir -and $ExePath) { $InstallDir = Split-Path -Parent $ExePath }
if (-not $InstallDir) { $InstallDir = Join-Path $env:ProgramFiles "Smart-Screen" }
if (-not $ExePath) { $ExePath = Join-Path $InstallDir "Smart-Screen.exe" }
$InstallDir = $InstallDir.TrimEnd("\")

$LogFile = if ($DryRun) { $null }
           elseif ($Mode -eq "Install" -or $Mode -eq "Start") { Join-Path $DataDir "setup.log" }
           else { Join-Path $env:TEMP "smartscreen-setup-$($Mode.ToLower()).log" }

function Log($t, $level = "INFO") {
    $line = "{0} [{1}] {2}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $level, $t
    if ($DryRun) { $line = "[dry-run] $t" }
    Write-Host $line
    if ($LogFile) { try { Add-Content -Path $LogFile -Value $line -Encoding UTF8 } catch { } }
}
function Warn($t) { Log $t "WARN" }

# ------------------------------------------------------------------ stop the running app
function Test-LockBusy {
    # The app listens on 127.0.0.1:47815 (single-instance lock + "quit" command); the old Python app uses the same port.
    $c = New-Object Net.Sockets.TcpClient
    try { $c.Connect("127.0.0.1", $LockPort); $c.Close(); return $true } catch { return $false }
}
function Stop-SmartScreen {
    if (Test-LockBusy) {
        if ($DryRun) { Log "would send 'quit' to 127.0.0.1:$LockPort and wait until it exits (a Smart-Screen is running now)"; return }
        try {
            $c = New-Object Net.Sockets.TcpClient("127.0.0.1", $LockPort)
            $b = [Text.Encoding]::ASCII.GetBytes("quit"); $s = $c.GetStream(); $s.Write($b, 0, $b.Length); $c.Close()
        } catch { }
        $t0 = Get-Date
        while ((Test-LockBusy) -and ((Get-Date) - $t0).TotalSeconds -lt 15) { Start-Sleep -Milliseconds 300 }
        if (Test-LockBusy) { Warn "Smart-Screen did not quit within 15 s" } else { Log "Smart-Screen stopped" }
    } else {
        Log "Smart-Screen is not running (port $LockPort is free)"
    }
    # Last resort: an exe from the install folder that is still alive would lock the files being replaced.
    $left = @(Get-Process -Name "Smart-Screen" -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like "$InstallDir\*" })
    if ($left.Count) {
        if ($DryRun) { Log "would kill $($left.Count) leftover Smart-Screen.exe process(es) from $InstallDir"; return }
        $left | Stop-Process -Force -ErrorAction SilentlyContinue
        Warn "Killed $($left.Count) leftover Smart-Screen.exe process(es)"
    }
}
function Stop-UsbMonitor {
    $old = @(Get-Process -Name "UsbMonitor" -ErrorAction SilentlyContinue)
    if (-not $old.Count) { Log "UsbMonitor.exe is not running"; return }
    if ($DryRun) { Log "would close UsbMonitor.exe ($($old.Count) process(es), it keeps the screen's COM port busy)"; return }
    $old | Stop-Process -Force -ErrorAction SilentlyContinue
    Log "Closed UsbMonitor.exe (it keeps the screen's COM port busy)"
}

# ------------------------------------------------------------------ start after an automatic update
function Wait-Lock([int]$Seconds) {
    $t0 = Get-Date
    while (((Get-Date) - $t0).TotalSeconds -lt $Seconds) {
        if (Test-LockBusy) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return (Test-LockBusy)
}
function Start-AfterUpdate {
    # The updater starts the setup from inside the scheduled task's job object. The task turns "Ready" once the
    # old app has exited (MultipleInstances IgnoreNew would ignore a /Run while it is still "Running"), so wait
    # for that, start the task, and start the exe directly if the task cannot bring the app up.
    if (Test-LockBusy) { Log "Start: Smart-Screen is already running"; return }
    if ($DryRun) { Log "would wait until task '$TaskName' is not Running, start it, fall back to `"$ExePath`" --no-task"; return }
    $t0 = Get-Date
    while (((Get-Date) - $t0).TotalSeconds -lt 20) {
        $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        if (-not $task -or $task.State -ne "Running" -or (Test-LockBusy)) { break }
        Start-Sleep -Milliseconds 500
    }
    if (Test-LockBusy) { Log "Start: Smart-Screen is already running"; return }
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task -and ("$($task.State)" -eq "Ready" -or "$($task.State)" -eq "Queued")) {
        try { Start-ScheduledTask -TaskName $TaskName; Log "Start: task '$TaskName' started" }
        catch { Warn "Start: could not start task '$TaskName': $_" }
        if (Wait-Lock 30) { Log "Start: Smart-Screen is running (task)"; return }
        Warn "Start: the task did not bring Smart-Screen up within 30 s"
    } elseif ($task) { Warn "Start: task '$TaskName' is $($task.State) - starting the exe directly" }
    else { Warn "Start: task '$TaskName' does not exist - starting the exe directly" }
    $alive = @(Get-Process -Name "Smart-Screen" -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like "$InstallDir\*" })
    if ($alive.Count -and (Wait-Lock 30)) { Log "Start: Smart-Screen is running"; return }
    if (-not (Test-Path $ExePath)) { throw "Smart-Screen.exe not found: $ExePath" }
    Start-Process -FilePath $ExePath -ArgumentList "--no-task" -WorkingDirectory $InstallDir
    if (Wait-Lock 30) { Log "Start: Smart-Screen started directly ($ExePath --no-task)" }
    else { Warn "Start: Smart-Screen did not come up within 30 s" }
}

# ------------------------------------------------------------------ a) config migration
function Move-OldConfig {
    $cfg = Join-Path $DataDir "config.yaml"
    if (Test-Path $cfg) { Log "Config: $cfg already exists - kept as is"; return }
    $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if (-not $t) { Log "Config: no old '$TaskName' task - the app will create a default config on first start"; return }
    $a = @($t.Actions) | Select-Object -First 1
    if (-not $a) { Log "Config: old task has no action - nothing to migrate"; return }
    $isOld = ("$($a.Execute)" -like "*python*") -or ("$($a.Arguments)" -like "*main.py*")
    if (-not $isOld) { Log "Config: task action is not the old Python app ($($a.Execute)) - nothing to migrate"; return }
    $wd = "$($a.WorkingDirectory)".Trim('"')
    if (-not $wd -and "$($a.Arguments)" -match '"?([^"]*)main\.py') { $wd = $Matches[1].TrimEnd("\") }
    $src = if ($wd) { Join-Path $wd "config.yaml" } else { "" }
    if (-not $src -or -not (Test-Path $src)) { Warn "Config: old app folder '$wd' has no config.yaml - nothing to migrate"; return }
    if ($DryRun) { Log "would copy $src -> $cfg (old Python app config, folder $DataDir would be created)"; return }
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    Copy-Item -LiteralPath $src -Destination $cfg
    Log "Config: copied $src -> $cfg"
}

# ------------------------------------------------------------------ b) old UsbMonitor autostart
function Disable-OldAutostart {
    $oldTasks = @(Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object {
        $_.State -ne "Disabled" -and ($_.Actions | Where-Object { "$($_.Execute) $($_.Arguments)" -like "*UsbMonitor*" }) })
    $runKeys = @()
    foreach ($k in "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Run",
                   "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run") {
        if (Test-Path $k) {
            $p = Get-ItemProperty $k
            foreach ($n in $p.PSObject.Properties.Name) {
                if ($n -notlike "PS*" -and "$($p.$n)" -like "*UsbMonitor*") { $runKeys += [pscustomobject]@{ Key = $k; Name = $n; Value = $p.$n } }
            }
        }
    }
    $startup = @()
    foreach ($d in [Environment]::GetFolderPath("Startup"), [Environment]::GetFolderPath("CommonStartup")) {
        if ($d -and (Test-Path $d)) { $startup += @(Get-ChildItem -LiteralPath $d -Filter "*UsbMonitor*" -File -ErrorAction SilentlyContinue) }
    }
    if (-not ($oldTasks.Count -or $runKeys.Count -or $startup.Count)) { Log "UsbMonitor autostart: none found"; return }
    $oldTasks | ForEach-Object { Log "UsbMonitor autostart found: task $($_.TaskPath)$($_.TaskName)" }
    $runKeys  | ForEach-Object { Log "UsbMonitor autostart found: $($_.Key) | $($_.Name) = $($_.Value)" }
    $startup  | ForEach-Object { Log "UsbMonitor autostart found: Startup shortcut $($_.FullName)" }
    if (-not $DisableUsbMonitor) { Log "UsbMonitor autostart: left as is (not selected in the installer)"; return }
    $backup = Join-Path $DataDir "old-autostart-backup.txt"
    if ($DryRun) {
        $oldTasks | ForEach-Object { Log "would disable task $($_.TaskPath)$($_.TaskName)" }
        $runKeys  | ForEach-Object { Log "would back up + remove Run entry $($_.Key) | $($_.Name)  (backup: $backup)" }
        $startup  | ForEach-Object { Log "would move Startup shortcut $($_.Name) to $DataDir\old-autostart-backup\" }
        return
    }
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    Add-Content -Path $backup -Encoding UTF8 -Value "# $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - old UsbMonitor autostart turned off by the Smart-Screen installer"
    foreach ($t in $oldTasks) {
        try {
            Disable-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath | Out-Null
            Add-Content -Path $backup -Encoding UTF8 -Value "task | $($t.TaskPath)$($t.TaskName) | disabled (enable it again in Task Scheduler)"
            Log "Disabled task $($t.TaskPath)$($t.TaskName)"
        } catch { Warn "Could not disable task $($t.TaskName): $_" }
    }
    foreach ($r in $runKeys) {
        try {
            Add-Content -Path $backup -Encoding UTF8 -Value "run | $($r.Key) | $($r.Name) | $($r.Value)"
            Remove-ItemProperty -Path $r.Key -Name $r.Name
            Log "Removed Run entry $($r.Name) (saved to $backup)"
        } catch { Warn "Could not remove Run entry $($r.Name): $_" }
    }
    foreach ($f in $startup) {
        try {
            $dst = Join-Path $DataDir "old-autostart-backup"
            New-Item -ItemType Directory -Force -Path $dst | Out-Null
            Move-Item -LiteralPath $f.FullName -Destination (Join-Path $dst $f.Name) -Force
            Add-Content -Path $backup -Encoding UTF8 -Value "startup | $($f.FullName) | moved to $dst"
            Log "Moved Startup shortcut $($f.Name) to $dst"
        } catch { Warn "Could not move Startup shortcut $($f.Name): $_" }
    }
}

# ------------------------------------------------------------------ c) PawnIO
function Install-PawnIO {
    if (-not $InstallPawnIO) { Log "PawnIO: install not selected"; return }
    if (Get-Service -Name "PawnIO" -ErrorAction SilentlyContinue) { Log "PawnIO: already installed"; return }
    if (-not $PawnIOSetup) { $PawnIOSetup = Join-Path $InstallDir "PawnIO\PawnIO_setup.exe" }
    if (-not (Test-Path $PawnIOSetup)) { Warn "PawnIO: $PawnIOSetup not found - CPU temperature may be missing"; return }
    if ($DryRun) { Log "would run: $PawnIOSetup -install -silent"; return }
    $p = Start-Process -FilePath $PawnIOSetup -ArgumentList "-install", "-silent" -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode -eq 0) { Log "PawnIO: installed" } else { Warn "PawnIO setup returned $($p.ExitCode) - CPU temperature may be missing" }
}

# ------------------------------------------------------------------ d) scheduled task
function Register-SmartScreenTask {
    if (-not (Test-Path $ExePath) -and -not $DryRun) { throw "Smart-Screen.exe not found: $ExePath" }
    $user = "$env:USERDOMAIN\$env:USERNAME"
    if ($DryRun) {
        $existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        if ($existing) { Log "would replace the existing '$TaskName' task (action now: $(@($existing.Actions)[0].Execute))" }
        $trg = if ($StartWithWindows) { "at logon of $user, 10 s delay" } else { "no logon trigger (manual start only: shortcuts / schtasks /Run)" }
        Log "would register task '$TaskName': run `"$ExePath`" in `"$InstallDir`", RunLevel Highest, Interactive, $trg, no time limit, IgnoreNew, restart 3x/1 min, allowed on battery"
        return
    }
    $action = New-ScheduledTaskAction -Execute $ExePath -WorkingDirectory $InstallDir
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    $reg = @{ TaskName = $TaskName; Action = $action; Principal = $principal; Settings = $settings; Force = $true
               Description = "Smart-Screen: system monitor on the USB screen (started at logon / from the Start menu without a UAC prompt)" }
    if ($StartWithWindows) {
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
        $trigger.Delay = "PT10S"
        $reg.Trigger = $trigger
    }
    Register-ScheduledTask @reg | Out-Null
    $trg = if ($StartWithWindows) { "at logon of $user" } else { "no logon trigger (start from the Start menu)" }
    Log "Task '$TaskName' registered: $ExePath, $trg"
}

# ------------------------------------------------------------------ main
try {
    if (-not $DryRun -and $LogFile) { New-Item -ItemType Directory -Force -Path (Split-Path $LogFile) | Out-Null }
    Log "setup-helper Mode=$Mode InstallDir=$InstallDir DryRun=$([bool]$DryRun) user=$env:USERDOMAIN\$env:USERNAME"
    switch ($Mode) {
        "Stop" {
            Stop-SmartScreen
            if ($KillUsbMonitor) { Stop-UsbMonitor }
        }
        "Install" {
            Move-OldConfig
            Disable-OldAutostart
            Install-PawnIO
            Register-SmartScreenTask
        }
        "Start" {
            Start-AfterUpdate
        }
        "Uninstall" {
            Stop-SmartScreen
            if ($DryRun) { Log "would delete scheduled task '$TaskName'" }
            elseif (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
                Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
                Log "Scheduled task '$TaskName' deleted"
            } else { Log "Scheduled task '$TaskName' does not exist" }
        }
    }
    Log "done"
    exit 0
} catch {
    Log "FAILED: $_" "ERROR"
    exit 1
}
