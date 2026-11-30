<#
.SYNOPSIS
  Build dist\Smart-Screen\Smart-Screen.exe with PyInstaller.
.DESCRIPTION
  VERSION = "1.<Build div 10>" (the version goes up by itself every 10 builds; build 1 -> v1.0).
  -Build 0 (default) = dev build. core\version.py is rewritten for the build and always restored.
  -Installer additionally runs Inno Setup (ISCC) -> dist\Smart-Screen-Setup-v<ver>-build<N>.exe + dist\Smart-Screen-Setup.exe
.EXAMPLE
  .\build.ps1 -Build 1 -Installer
#>
param([int]$Build = 0, [switch]$Installer)

$ErrorActionPreference = "Stop"
$App = $PSScriptRoot
$Py = Join-Path $App ".venv\Scripts\python.exe"
$VerFile = Join-Path $App "core\version.py"
$Spec = Join-Path $App "smartscreen.spec"
$Out = Join-Path $App "dist\Smart-Screen"

if ($Build -lt 0) { Write-Error "Build number must be >= 0"; exit 2 }
if (-not (Test-Path $Py)) {
    # no .venv (CI): use the python on PATH, which must have requirements.txt + pyinstaller installed
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd) { $Py = $cmd.Source } else { Write-Error "Python not found: neither $Py nor python.exe on PATH"; exit 2 }
}

$Version = "1.$([math]::Floor($Build / 10))"
$Label = if ($Build -gt 0) { "v$Version build $Build" } else { "v$Version dev" }
Write-Host "Building Smart-Screen $Label"

$origBytes = [System.IO.File]::ReadAllBytes($VerFile)
$orig = [System.Text.Encoding]::UTF8.GetString($origBytes)
$code = 1
try {
    $new = [regex]::Replace($orig, '(?m)^VERSION\s*=\s*"[^"]*"', "VERSION = `"$Version`"")
    $new = [regex]::Replace($new, '(?m)^BUILD\s*=\s*\d+', "BUILD = $Build")
    [System.IO.File]::WriteAllText($VerFile, $new, (New-Object System.Text.UTF8Encoding($false)))

    Push-Location $App
    try {
        $ErrorActionPreference = "Continue"  # PyInstaller logs to stderr; judge by exit code only
        & $Py -m PyInstaller --clean --noconfirm --log-level WARN $Spec
        $code = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
    } finally {
        Pop-Location
    }
    if ($code -ne 0) { throw "PyInstaller failed (exit $code)" }

    $exe = Join-Path $Out "Smart-Screen.exe"
    if (-not (Test-Path $exe)) { $code = 1; throw "Output not found: $exe" }
    $bytes = (Get-ChildItem $Out -Recurse -File | Measure-Object Length -Sum).Sum
    $files = (Get-ChildItem $Out -Recurse -File).Count
    Write-Host ("OK  Smart-Screen {0}  ->  {1}" -f $Label, $exe)
    Write-Host ("    size {0:N1} MB in {1} files (exe {2:N1} MB)" -f ($bytes / 1MB), $files, ((Get-Item $exe).Length / 1MB))
    $code = 0

    if ($Installer) {
        $iscc = @("$env:ProgramFiles\Inno Setup 7\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
                  "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
                Where-Object { Test-Path $_ } | Select-Object -First 1
        if (-not $iscc) { $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue; if ($cmd) { $iscc = $cmd.Source } }
        if (-not $iscc) { $code = 1; throw "Inno Setup (ISCC.exe) not found. Install Inno Setup 6 or 7 (https://jrsoftware.org/isdl.php)." }
        $iss = Join-Path $App "installer\smartscreen.iss"
        Write-Host "Running $iscc"
        $ErrorActionPreference = "Continue"
        & $iscc /Qp "/DAppVersion=$Version" "/DAppBuild=$Build" $iss
        $code = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($code -ne 0) { throw "ISCC failed (exit $code)" }
        $setup = Join-Path $App "dist\Smart-Screen-Setup-v$Version-build$Build.exe"
        if (-not (Test-Path $setup)) { $code = 1; throw "Installer not found: $setup" }
        $fixed = Join-Path $App "dist\Smart-Screen-Setup.exe"
        Copy-Item -LiteralPath $setup -Destination $fixed -Force
        Write-Host ("OK  installer {0}  ({1:N1} MB)" -f $setup, ((Get-Item $setup).Length / 1MB))
        Write-Host ("    fixed-name copy {0}  ({1:N1} MB)" -f $fixed, ((Get-Item $fixed).Length / 1MB))
        $code = 0
    }
} catch {
    Write-Host "BUILD FAILED: $_" -ForegroundColor Red
    if ($code -eq 0) { $code = 1 }
} finally {
    [System.IO.File]::WriteAllBytes($VerFile, $origBytes)
    Write-Host "core\version.py restored"
}
exit $code
