#!/bin/bash
# Double-click to start the yourweather.live voice server. Leave the window open while streaming.
cd "$HOME/yourweather-voice" && exec .venv/bin/python server.py
