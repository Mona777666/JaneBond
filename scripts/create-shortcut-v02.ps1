$WshShell = New-Object -ComObject WScript.Shell
$Desktop = [Environment]::GetFolderPath("Desktop")
$Shortcut = $WshShell.CreateShortcut("$Desktop\JaneBond v02 inditasa.lnk")
$Shortcut.TargetPath = Join-Path $PSScriptRoot "start-janebond-v02.bat"
$Shortcut.WorkingDirectory = Split-Path $PSScriptRoot -Parent
$Shortcut.Description = "JaneBond v02 Telekom Sales Szimulator"
$Shortcut.Save()
Write-Host "Parancsikon letrehozva: $Desktop\JaneBond v02 inditasa.lnk"
