# Lance sysmon.py maintenant et à chaque ouverture de session (raccourci dans le dossier Démarrage).
# Utilisation : clic droit > Exécuter avec PowerShell, ou : powershell -ExecutionPolicy Bypass -File installer-demarrage.ps1
$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "sysmon.py"
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command py -ErrorAction Stop).Source; $py = & $py -c "import sys; print(sys.executable)" }
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
if (-not (Test-Path $pyw)) { throw "pythonw.exe introuvable à côté de $py" }

& (Join-Path (Split-Path $py) "python.exe") -m pip install --user -r (Join-Path $PSScriptRoot "requirements.txt")

$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "Maison - mesures systeme.lnk"
$sh = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$sh.TargetPath = $pyw
$sh.Arguments = "`"$script`""
$sh.WorkingDirectory = $PSScriptRoot
$sh.Save()

Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*sysmon.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Process $pyw -ArgumentList "`"$script`"" -WorkingDirectory $PSScriptRoot
Start-Sleep 3
try { Invoke-RestMethod http://127.0.0.1:8766/stats | Out-Null; Write-Host "OK : sysmon tourne et démarrera avec Windows." -ForegroundColor Green }
catch { Write-Host "sysmon ne répond pas : lance « python sysmon.py » dans ce dossier pour voir l'erreur." -ForegroundColor Yellow }
