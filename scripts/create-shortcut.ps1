$projectRoot = (Resolve-Path "$PSScriptRoot\..").Path
$batPath = Join-Path $projectRoot "scripts\start-janebond.bat"
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "JaneBond inditasa.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $batPath
$shortcut.WorkingDirectory = $projectRoot
$shortcut.Description = "JaneBond - Telekom ertekesitesi trening"
$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
$shortcut.Save()

Write-Host ""
Write-Host "Parancsikon letrehozva:" $shortcutPath -ForegroundColor Green
Write-Host ""