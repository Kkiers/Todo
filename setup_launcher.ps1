# Create Desktop TODO desktop shortcut + startup entry (runs source code, no exe rebuild needed)
# Run: powershell -ExecutionPolicy Bypass -File setup_launcher.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MainPy = Join-Path $ProjectRoot "main.py"

if (-not (Test-Path $MainPy)) {
    Write-Host "Error: main.py not found" -ForegroundColor Red
    exit 1
}

function Find-Pythonw {
    $cmd = Get-Command pythonw -ErrorAction SilentlyContinue
    if ($cmd) {
        return @{ Exe = $cmd.Source; ArgsPrefix = @() }
    }

    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        return @{ Exe = $py.Source; ArgsPrefix = @("-3") }
    }

    foreach ($v in @("313", "312", "311", "310")) {
        $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\pythonw.exe"
        if (Test-Path $p) {
            return @{ Exe = $p; ArgsPrefix = @() }
        }
    }
    return $null
}

$launcher = Find-Pythonw
if (-not $launcher) {
    Write-Host "Error: Python not found. Install Python 3.10+ with Add to PATH." -ForegroundColor Red
    exit 1
}

$iconPath = $null
foreach ($exe in @(
        (Join-Path $ProjectRoot "dist\DesktopTODO\DesktopTODO.exe"),
        (Join-Path $ProjectRoot "DesktopTODO.exe")
    )) {
    if (Test-Path $exe) {
        $iconPath = $exe
        break
    }
}

function New-AppShortcut {
    param(
        [string]$ShortcutPath,
        [string]$Description
    )
    $wsh = New-Object -ComObject WScript.Shell
    $sc = $wsh.CreateShortcut($ShortcutPath)
    $sc.TargetPath = $launcher.Exe
    $sc.Arguments = ($launcher.ArgsPrefix + @('"' + $MainPy + '"')) -join " "
    $sc.WorkingDirectory = $ProjectRoot
    $sc.Description = $Description
    if ($iconPath) {
        $sc.IconLocation = "$iconPath,0"
    }
    $sc.Save()
}

$desktopLink = Join-Path ([Environment]::GetFolderPath("Desktop")) "Desktop TODO.lnk"
$startupLink = Join-Path ([Environment]::GetFolderPath("Startup")) "Desktop TODO.lnk"

New-AppShortcut -ShortcutPath $desktopLink -Description "Desktop TODO"
New-AppShortcut -ShortcutPath $startupLink -Description "Desktop TODO autostart"

Write-Host ""
Write-Host "Done!" -ForegroundColor Green
Write-Host "  Desktop: $desktopLink"
Write-Host "  Startup: $startupLink"
Write-Host ""
Write-Host "After code changes: close app, click desktop icon again. No exe rebuild needed." -ForegroundColor Cyan
Write-Host "To disable autostart, delete the shortcut in your Startup folder."
Write-Host ""

$open = Read-Host "Launch now? [Y/n]"
if ($open -ne "n" -and $open -ne "N") {
    $args = $launcher.ArgsPrefix + $MainPy
    Start-Process -FilePath $launcher.Exe -ArgumentList $args -WorkingDirectory $ProjectRoot -WindowStyle Hidden
}
