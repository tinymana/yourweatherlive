# yourweather.live voice server installer for Windows PCs with an NVIDIA graphics card (Chatterbox Turbo for Gus and June)
# Run in PowerShell:  irm https://www.yourweather.live/voice/install.ps1 | iex
$ErrorActionPreference = "Stop"
# Install somewhere else (e.g. a big external drive):  $env:YW_DIR="E:\yourweather-voice"; irm https://www.yourweather.live/voice/install.ps1 | iex
$Dir = if ($env:YW_DIR) { $env:YW_DIR } else { Join-Path $HOME "yourweather-voice" }; $Base = "https://www.yourweather.live/voice"
# keep everything big (voice model, Python, download cache) inside that folder too
$env:HF_HOME = Join-Path $Dir "models"; $env:UV_CACHE_DIR = Join-Path $Dir "uv-cache"; $env:UV_PYTHON_INSTALL_DIR = Join-Path $Dir "python"
Write-Host ""; Write-Host "=== yourweather.live voice server setup ===" -ForegroundColor Cyan; Write-Host "Installing into $Dir"; Write-Host ""
New-Item -ItemType Directory -Force -Path $Dir | Out-Null; Set-Location $Dir
$env:Path = (Join-Path $HOME ".local\bin") + ";" + $env:Path
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host "Getting uv (Python installer)..."
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = (Join-Path $HOME ".local\bin") + ";" + $env:Path
}
$t = [int][double]::Parse((Get-Date -UFormat %s))
# reuse the voice model already downloaded to C: instead of downloading 4 GB again
$oldModel = Join-Path $HOME ".cache\huggingface\hub\models--ResembleAI--chatterbox-turbo"; $newHub = Join-Path $env:HF_HOME "hub"
if ($env:YW_DIR -and (Test-Path $oldModel) -and -not (Test-Path (Join-Path $newHub "models--ResembleAI--chatterbox-turbo"))) {
  New-Item -ItemType Directory -Force -Path $newHub | Out-Null; Write-Host "Moving the voice model to $newHub (frees about 4 GB on C:)..."; Move-Item $oldModel $newHub }
foreach ($f in "server.py","gus_ref.wav","june_ref.wav") { Invoke-WebRequest "$Base/$f`?$t" -OutFile $f -UseBasicParsing }
function Step($what) { if ($LASTEXITCODE -ne 0) { Write-Host ""; Write-Host "STOPPED: $what failed (see the red text above). Send a screenshot of this window." -ForegroundColor Red; throw "install stopped" } }
Write-Host "Setting up Python 3.11..."
uv venv -p 3.11 --allow-existing .venv; Step "Setting up Python"
$py = Join-Path $Dir ".venv\Scripts\python.exe"
Write-Host "Installing PyTorch for your NVIDIA graphics card (about 3 GB)..."
uv pip install --python $py torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124; Step "Installing PyTorch"
Write-Host "Installing Chatterbox and the voice server..."
uv pip install --python $py chatterbox-tts fastapi "uvicorn[standard]" "setuptools<81"; Step "Installing Chatterbox"
& $py -c "import torch; print('Graphics card:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NOT FOUND (will run slowly on the processor)')"; Step "Checking PyTorch"
Set-Content -Path (Join-Path $Dir "start.bat") -Value ("@echo off`r`nREM Double-click to start the yourweather.live voice server. Leave the window open while streaming.`r`nset HF_HOME=" + $env:HF_HOME + "`r`ncd /d `"" + $Dir + "`"`r`n.venv\Scripts\python.exe server.py`r`npause")
Write-Host ""; Write-Host "=== Installed. Starting the voice server. Leave this window open while streaming. ===" -ForegroundColor Green
Write-Host "Then open http://127.0.0.1:8004/studio/ in Chrome on this PC."
Write-Host "(Next time, double-click start.bat in $Dir to start it.)"; Write-Host ""
& $py server.py
