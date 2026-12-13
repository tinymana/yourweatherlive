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
function Step($what) { if ($LASTEXITCODE -ne 0) { Write-Host ""; Write-Host "STOPPED: $what failed (see the red text above). Send a screenshot of this window." -ForegroundColor Red; throw "install stopped" } }
Write-Host "Setting up Python 3.11..."
uv venv -p 3.11 --allow-existing .venv; Step "Setting up Python"
$py = Join-Path $Dir ".venv\Scripts\python.exe"
Write-Host "Installing PyTorch for your NVIDIA graphics card (about 3 GB)..."
uv pip install --python $py torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124; Step "Installing PyTorch"
Write-Host "Installing Chatterbox and the voice server..."
uv pip install --python $py chatterbox-tts fastapi "uvicorn[standard]" "setuptools<81"; Step "Installing Chatterbox"
& $py -c "import torch; print('Graphics card:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NOT FOUND (will run slowly on the processor)')"; Step "Checking PyTorch"
Write-Host ""; Write-Host "=== Installed. Starting the voice server. Leave this window open while streaming. ===" -ForegroundColor Green
Write-Host "Then open http://127.0.0.1:8004/studio/ in Chrome on this PC."
Write-Host "(Next time, double-click start.bat in $Dir to start it.)"; Write-Host ""
& $py server.py
