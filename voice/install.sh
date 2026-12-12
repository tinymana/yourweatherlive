#!/bin/bash
# yourweather.live voice server installer (Chatterbox Turbo for Gus and June)
set -e
DIR="$HOME/yourweather-voice"; BASE="https://www.yourweather.live/voice"
echo ""; echo "=== yourweather.live voice server setup ==="; echo "Installing into $DIR"; echo ""
mkdir -p "$DIR"; cd "$DIR"
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then echo "Getting uv (Python installer)..."; curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; fi
for f in server.py gus_ref.wav june_ref.wav start.command; do curl -fsSL "$BASE/$f?$(date +%s)" -o "$f"; done
chmod +x start.command
echo "Setting up Python 3.11..."; uv venv -p 3.11 --allow-existing .venv
echo "Installing Chatterbox (a few minutes, about 2 GB)..."
uv pip install --python .venv/bin/python chatterbox-tts fastapi "uvicorn[standard]" "setuptools<81"
echo ""; echo "=== Installed. Starting the voice server. Leave this window open while streaming. ==="
echo "(Next time, double-click start.command in $DIR to start it.)"; echo ""
exec .venv/bin/python server.py
