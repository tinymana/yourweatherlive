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

- **Voices:** Gus Grey and June Sunny use Kokoro, a free neural voice model that runs in Chrome on the streaming computer (downloaded once on first launch). If it can't load, the page falls back to the browser's built-in voices. Add `#basicvoices` to the address to force the built-in voices.
- **Voice personality:** on the start screen, pick each anchor's voice and pitch and press Test. Choices are saved on that computer. Excited lines are delivered faster, and every line gets a small random change of pace.
- **Units:** Fahrenheit by default. Switch on the start screen, or add `#celsius` to the address.
- **Autostart:** add `#autostart` (for example `/studio/#autostart&celsius`). Chrome still needs one click before it plays sound unless it's launched with autoplay allowed.

## Studio set and anchors

The studio loads `assets/set/yourweather_set.glb`: the curved yourweather.live set with Gus and June, exported from the Blender file `YourWeather_Curved.blend`.

- The puppets were slimmed from about 1M polygons to about 225k for real-time use. The face area kept full detail, along with their bones and all ten lip-sync shapes (MBP, AI, E, O, UQW, FV, L, CDGKNST, Brow raise, Blink).
- Their seated pose is baked in. The studio turns their heads, flaps their mouths in time with the voice, and adds blinks and brow raises.
- Camera shots come from the Blender cameras (Studio, Gus, June, Set overview), plus tight head shots and a screen shot.
- The curved screen shows live forecast graphics drawn on the fly.
- If the set file can't load, the page falls back to the basic studio. Add `#oldset` to the address to force it.

To change the set, edit it in Blender, then re-export with the conversion script (`tools/convert_set.py`).

## Show segments

City forecasts with place facts, the Doppler 9000 radar (live RainViewer frames on a CARTO map), the Forecast-O-Matic 5-day chart, the Big Board hot/cold rankings, weather facts, banter and the lightning round.

## Sound effects

`assets/sfx/` holds ten effects made with ElevenLabs (about 8 credits each), loudness-matched: jingle, radar (Doppler 9000), breaking (alert), fire (Hot Takes), sparkle (Weatherscopes), vault (History Vault), sleigh (Christmas Holiday Desk), airport (Travel Desk), swoosh (SoCal Desk and city intros) and thunder (stormy cities and storm alerts). If a file is missing, the studio falls back to synthesized tones.

## Data

- Forecasts and air quality: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, attribution in the site footer)
- Radar: [RainViewer](https://www.rainviewer.com/)
- Map tiles: © OpenStreetMap contributors, © CARTO (studio radar)
- US alerts: National Weather Service


## Chatterbox voices (streaming computer)

Gus and June's expressive voices (laughs, sighs, gasps) run on the streaming computer with Chatterbox Turbo.

- **Windows PC with an NVIDIA card (recommended, fast enough for every line live):** in PowerShell, run `irm https://www.yourweather.live/voice/install.ps1 | iex`. After that, double-click `start.bat` in your `yourweather-voice` folder.
- Mac: in Terminal, run `curl -fsSL https://www.yourweather.live/voice/install.sh | bash`. After that, double-click `~/yourweather-voice/start.command`. A Mac is too slow to voice every line live, so many lines use the backup voices.
- Point OBS's browser source (or Chrome on that computer) at **http://127.0.0.1:8004/studio/**. The voice server serves the studio there, so the page can reach the voices.
- Every line is saved in `~/yourweather-voice/cache`. The show's fixed lines (banter, hot takes, jokes, reactions) are recorded in the background whenever the server is idle, which takes about 2 to 3 hours the first time.
- Live lines are made ahead of time. A line that isn't ready in time uses the backup voices, so the show never stalls.
- `http://127.0.0.1:8004/stats` shows how much is recorded.
- Add `#nocb` to the studio address to skip Chatterbox.
