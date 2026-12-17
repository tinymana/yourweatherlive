# Gets the newest voices and server for Weather, then restarts it.
# Run in PowerShell:  irm https://www.yourweather.live/voice/update.ps1 | iex
$ErrorActionPreference = "Stop"
$Dir = if ($env:YW_DIR) { $env:YW_DIR } else { Join-Path $HOME "yourweather-voice" }
if (-not (Test-Path (Join-Path $Dir ".venv\Scripts\python.exe"))) { throw "Weather is not in $Dir. Nothing was changed. Tell Claude." }
$stamp = Get-Date -Format "yyyyMMddHHmmss"
$files = "server.py","gus_ref.wav","june_ref.wav"
# download everything first, so a dropped connection can't leave Weather half updated
foreach ($f in $files) { Invoke-WebRequest "https://www.yourweather.live/voice/${f}?$stamp" -OutFile (Join-Path $Dir "$f.new") -UseBasicParsing }
foreach ($f in $files) { Move-Item -Force (Join-Path $Dir "$f.new") (Join-Path $Dir $f) }
# close the copy that is running now (only the program listening on Weather's own port)
Get-NetTCPConnection -LocalPort 8004 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { Stop-Process -Id $_ -Force }
Start-Sleep -Seconds 3
$b = Join-Path ([Environment]::GetFolderPath("Desktop")) "Start Weather.bat"
if (-not (Test-Path $b)) { $b = Join-Path $Dir "start.bat" }
Start-Process $b
Write-Host ""; Write-Host "Done: new Gus and June are in, and Weather is restarting in its own window." -ForegroundColor Green
