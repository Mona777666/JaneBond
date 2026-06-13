Write-Host "`n=== JaneBond rendszerellenorzes ===`n" -ForegroundColor Cyan
$allOk = $true
$projectPath = if ($PSScriptRoot) { (Resolve-Path "$PSScriptRoot\..").Path } else { "C:\Users\Lenovo\Desktop\JaneBond" }

if (Test-Path $projectPath) { Write-Host '[OK] JaneBond mappa:' $projectPath -ForegroundColor Green }
else { Write-Host '[HIBA] JaneBond mappa hianyzik' -ForegroundColor Red; $allOk = $false }

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd) { Write-Host '[OK] Python:' (python --version 2>&1) -ForegroundColor Green }
else { Write-Host '[TEENDO] Python telepites: https://python.org' -ForegroundColor Red; $allOk = $false }

Write-Host '[OK] Mod: beepitett szimulator (Ollama nem kell)' -ForegroundColor Green

$shortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "JaneBond inditasa.lnk"
if (Test-Path $shortcut) { Write-Host '[OK] Asztali parancsikon letezik' -ForegroundColor Green }
else { Write-Host '[FIGYELEM] Futtasd: scripts\create-shortcut.ps1' -ForegroundColor Yellow }

Write-Host ""
if ($allOk) { Write-Host 'Keszen allsz! Inditas: JaneBond inditasa parancsikon' -ForegroundColor Green }
else { Write-Host 'Van teendo a fenti lista alapjan.' -ForegroundColor Yellow }
Write-Host ""