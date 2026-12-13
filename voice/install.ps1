# yourweather.live voice server installer for Windows PCs with an NVIDIA graphics card (Chatterbox Turbo for Gus and June)
# Run in PowerShell:  irm https://www.yourweather.live/voice/install.ps1 | iex
$ErrorActionPreference = "Stop"
$Dir = Join-Path $HOME "yourweather-voice"; $Base = "https://www.yourweather.live/voice"
Write-Host ""; Write-Host "=== yourweather.live voice server setup ===" -ForegroundColor Cyan; Write-Host "Installing into $Dir"; Write-Host ""
New-Item -ItemType Directory -Force -Path $Dir | Out-Null; Set-Location $Dir
$env:Path = (Join-Path $HOME ".local\bin") + ";" + $env:Path
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host "Getting uv (Python installer)..."
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = (Join-Path $HOME ".local\bin") + ";" + $env:Path
}
$t = [int][double]::Parse((Get-Date -UFormat %s))
foreach ($f in "server.py","gus_ref.wav","june_ref.wav","start.bat") { Invoke-WebRequest "$Base/$f`?$t" -OutFile $f -UseBasicParsing }
Write-Host "Setting up Python 3.11..."
uv venv -p 3.11 --allow-existing .venv
Write-Host "Installing Chatterbox with graphics card support (a few minutes, about 4 GB)..."
uv pip install --python .venv\Scripts\python.exe --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cu124 "torch==2.6.0+cu124" "torchaudio==2.6.0+cu124" chatterbox-tts fastapi "uvicorn[standard]" "setuptools<81"
Write-Host ""; Write-Host "=== Installed. Starting the voice server. Leave this window open while streaming. ===" -ForegroundColor Green
Write-Host "Then open http://127.0.0.1:8004/studio/ in Chrome on this PC."
Write-Host "(Next time, double-click start.bat in $Dir to start it.)"; Write-Host ""
& .venv\Scripts\python.exe server.py
