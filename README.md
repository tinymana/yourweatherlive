# yourweather.live

A Tiny Mana Studios production: a 24/7 AI-run weather channel and its companion website.

| Page | Path | What it is |
|---|---|---|
| Website | `/` (`index.html`) | City search, current conditions, hourly and 10-day forecasts, air quality, radar, US alerts, live stream embed |
| Studio | `/studio/` (`studio/index.html`) | The 1920×1080 broadcast page with anchors Barry Metric and Sunny Skye, for capture in OBS |

Both pages are plain HTML with no build step. Hosting is GitHub Pages from the `main` branch, at the custom domain in `CNAME`.

## Going live on YouTube

1. On the streaming computer, open `https://www.yourweather.live/studio/` in Chrome and click **Go Live** (Chrome needs one click before it can speak).
2. In OBS, add a **Window Capture** of that Chrome window, plus audio capture for Chrome, at 1920×1080.
3. Paste your YouTube stream key into OBS (Settings → Stream) and start streaming.
4. In `index.html`, set `YT_CHANNEL` to the YouTube channel ID so the website shows the live player.

## Data

- Forecasts and air quality: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, attribution in the site footer)
- Radar: [RainViewer](https://www.rainviewer.com/)
- Map tiles: © OpenStreetMap contributors
- US alerts: National Weather Service
