# yourweather.live

A Tiny Mana Studios production: a 24/7 AI-run weather network and its website.

| Page | Path | What it is |
|---|---|---|
| Website | `/` (`index.html`) | City search, current conditions, hourly and 10-day forecasts, air quality, radar, US alerts, live stream embed |
| Studio | `/studio/` (`studio/index.html`) | The 1920×1080 broadcast page with anchors Barry Metric and Sunny Skye, for capture in OBS |

Both pages are plain HTML with no build step. Hosting is GitHub Pages from the `main` branch, at the custom domain in `CNAME`.

## Going live on YouTube

1. On the streaming computer, open `https://www.yourweather.live/studio/` in Chrome and click **Go Live** (Chrome needs one click before it can speak).
2. In OBS, add a **Window Capture** of that Chrome window, plus audio capture for Chrome, at 1920×1080.
3. Paste your YouTube stream key into OBS (Settings → Stream) and start streaming.
4. The website's player is already set to the YouTube channel @muppetweather (`YT_CHANNEL` in `index.html`). It shows the stream whenever the channel is live.

## Studio options

- **Voices:** Barry and Sunny use Kokoro, a free neural voice model that runs in Chrome on the streaming computer (downloaded once on first launch). If it can't load, the page falls back to the browser's built-in voices. Add `#basicvoices` to the address to force the built-in voices.
- **Units:** Fahrenheit by default. Switch on the start screen, or add `#celsius` to the address.
- **Autostart:** add `#autostart` (for example `/studio/#autostart&celsius`). Chrome still needs one click before it plays sound unless it's launched with autoplay allowed.

## Anchor models

Drop `barry.glb` and `sunny.glb` into `assets/anchors/` and they replace the built-in anchors automatically.

- Format: GLB (binary glTF), facing forward, waist-up or full body. Size doesn't matter; the studio scales them.
- Mouth: a shape key named like `jawOpen` or `mouthOpen`, or a jaw bone with "jaw" in its name. It flaps in time with the voice, Muppet-style.
- Optional: a shape key named like `blink`, a bone named `Head`, and an idle animation.
- Per-model size and position tweaks live in `MODELS` near the top of the anchor code in `studio/index.html`.

## Show segments

City forecasts with place facts, the Doppler 9000 radar (live RainViewer frames on a CARTO map), the Forecast-O-Matic 5-day chart, the Big Board hot/cold rankings, weather facts, banter and the lightning round.

## Data

- Forecasts and air quality: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, attribution in the site footer)
- Radar: [RainViewer](https://www.rainviewer.com/)
- Map tiles: © OpenStreetMap contributors, © CARTO (studio radar)
- US alerts: National Weather Service
