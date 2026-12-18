"""yourweather.live voice server: Chatterbox Turbo on this Mac, for Gus and June.

- Open http://127.0.0.1:8004/studio/ (in OBS or a browser on this Mac) and the studio uses these voices.
- Every line it makes is saved in cache/, so repeated jokes and banter play instantly.
- The studio sends its fixed lines to /warm; they are recorded in the background whenever the server is idle.
- If this server is off, the studio falls back to its built-in voices.
"""
import os, io, time, shutil, threading, hashlib, json, mimetypes, collections, urllib.request
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
import torch, soundfile as sf
from fastapi import FastAPI, Request
from fastapi.responses import Response, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import perth
if getattr(perth, "PerthImplicitWatermarker", None) is None:  # its helper needs pkg_resources; fall back so the server still runs
    perth.PerthImplicitWatermarker = perth.DummyWatermarker
from chatterbox.tts_turbo import ChatterboxTurboTTS

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://www.yourweather.live"
# NVIDIA graphics card (Windows/Linux PC) when there is one; on a Mac the processor benchmarked ~4x faster than its graphics chip.
DEVICE = os.environ.get("YW_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
torch.set_num_threads(os.cpu_count() or 8)
CLIPS = os.path.join(HERE, "clips"); os.makedirs(CLIPS, exist_ok=True)
# YW_CACHE puts the saved lines on another drive (e.g. a big external one) when this one is short on space
# If that drive stops working, lines are saved beside this file instead (while this drive has room to spare).
LOCAL_CACHE = os.path.join(HERE, "cache")
CACHES = []
for d in (os.environ.get("YW_CACHE"), LOCAL_CACHE):
    if d and d not in CACHES:
        try:
            os.makedirs(d, exist_ok=True); CACHES.append(d)
        except OSError as e:
            print(f"WARNING: can't use {d} for saved lines ({e}).", flush=True)
ROOM = 5 * 1024**3         # leave at least this much free when falling back to the local folder
RETRY_SAVING = 60          # seconds to wait before trying to save again after every folder failed
SERVER_VERSION = "2026-12-18 2"
VOICE_VERSION = "v2"  # bump when the reference voices change, so old recordings aren't reused

print(f"Loading Chatterbox Turbo on {DEVICE} (first run downloads the model)...", flush=True)
model = ChatterboxTurboTTS.from_pretrained(device=DEVICE)

VOICES = {"A": "gus_ref.wav", "B": "june_ref.wav"}
CONDS = {}
for who, f in VOICES.items():
    model.prepare_conditionals(os.path.join(HERE, f))
    CONDS[who] = model.conds
lock = threading.Lock()
last_live = [0.0]          # time of the last live (/tts) request, so warm-up stays out of the way
warm_q = collections.deque()
warm_seen = set()
save_after = [0.0]         # when saving failed everywhere, the time to try again
stats = {"made": 0, "hits": 0, "warmed": 0, "gen_s": 0.0, "audio_s": 0.0}

def key(who, text):
    return hashlib.sha1(f"{VOICE_VERSION}|{who}|{text}".encode()).hexdigest()

settled = set()
def sounds_right(text, secs):
    """Now and then a take rambles on, or stops short. Either one is far too long or too short for its words."""
    n = len(text)
    return n * .028 < secs < 2.2 + n * .15

def load_saved(who, text):
    """A saved line's WAV bytes, or None. Skips files that are damaged or can't be read (they get made again)."""
    name = key(who, text) + ".wav"
    for d in CACHES:
        try:
            with open(os.path.join(d, name), "rb") as f:
                data = f.read()
            if len(data) > 1000 and data[:4] == b"RIFF" and int.from_bytes(data[4:8], "little") + 8 == len(data) and any(data[44:]) and (name in settled or sounds_right(text, (len(data) - 44) / 2 / model.sr)):
                return data
        except OSError:
            pass
    return None

def is_saved(who, text):
    """Quick check (no reading) for the warm-up list."""
    name = key(who, text) + ".wav"
    for d in CACHES:
        try:
            if os.path.getsize(os.path.join(d, name)) > 1000:
                return True
        except OSError:
            pass
    return False

def save_line(who, text, data):
    if time.time() < save_after[0]:
        return
    name, why = key(who, text) + ".wav", "no folder to save in"
    for i, d in enumerate(CACHES):
        p = os.path.join(d, name)
        try:
            if i and shutil.disk_usage(d).free < ROOM:
                why = f"{why}; {d} is nearly full"; continue
            with open(p + ".tmp", "wb") as f:
                f.write(data)
            os.replace(p + ".tmp", p)
            return
        except OSError as e:
            why = str(e)
            try: os.remove(p + ".tmp")
            except OSError: pass
    save_after[0] = time.time() + RETRY_SAVING
    print(f"WARNING: can't save lines to disk ({why}). Still talking. Trying again in {RETRY_SAVING} seconds.", flush=True)

def synth(text, who="A"):
    with lock:
        model.conds = CONDS.get(who, CONDS["A"])
        t0 = time.time()
        wav = model.generate(text)
        return wav.squeeze(0).numpy(), time.time() - t0

def make(text, who):
    """Return WAV bytes for a line, from the cache or freshly made (and then cached)."""
    saved = load_saved(who, text)
    if saved:
        stats["hits"] += 1
        return saved, True, 0.0
    gen, best = 0.0, None
    for _ in range(3):
        audio, g = synth(text, who); gen += g; secs = len(audio) / model.sr
        if sounds_right(text, secs): break
        print(f"{who}: that take was {secs:.1f}s, so here's another  | {text[:70]}", flush=True); fit = abs(secs - len(text) / 14)
        if best is None or fit < best[0]: best = (fit, audio)
    else: audio = best[1]; settled.add(key(who, text) + ".wav")        # three tries is enough: keep the best of them
    buf = io.BytesIO()
    sf.write(buf, audio, model.sr, format="WAV", subtype="PCM_16")
    data = buf.getvalue()
    save_line(who, text, data)
    secs = len(audio) / model.sr
    stats["made"] += 1; stats["gen_s"] += gen; stats["audio_s"] += secs
    print(f"{who}: {secs:.1f}s of audio in {gen:.1f}s  | {text[:70]}", flush=True)
    return data, False, gen

HOLD = os.environ.get("TPN_HOLD", "")
def held():
    """The TPN Control Center keeps this file fresh while the stream needs the graphics card. Until it stops, only lines that are being said now are made."""
    try: return bool(HOLD) and time.time() - os.path.getmtime(HOLD) < 30
    except OSError: return False

def warm_worker():
    while True:
        if not warm_q or time.time() < save_after[0] or time.time() - last_live[0] < 3 or held():
            time.sleep(0.5); continue
        who, text = warm_q.popleft()
        if is_saved(who, text):
            continue
        try:
            make(text, who); stats["warmed"] += 1
        except Exception as e:
            print("warm-up skipped a line:", e, flush=True)

synth("Ready.", "A")  # warm up the model
threading.Thread(target=warm_worker, daemon=True).start()

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["X-Gen-Seconds", "X-Cache"])

@app.middleware("http")
async def local_network(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["Access-Control-Allow-Private-Network"] = "true"
    return resp

@app.get("/health")
def health():
    return {"ok": True, "server_version": SERVER_VERSION, "voice_version": VOICE_VERSION, "engine": "chatterbox-turbo", "device": DEVICE, "voices": list(VOICES)}

def count_saved():
    n = 0
    for d in CACHES:
        try: n += sum(f.endswith(".wav") for f in os.listdir(d))
        except OSError: pass
    return n

@app.get("/stats")
def get_stats():
    rt = stats["gen_s"] / stats["audio_s"] if stats["audio_s"] else None
    return {**stats, "warm_queue": len(warm_q), "cached_lines": count_saved(),
            "saving": time.time() >= save_after[0],
            "seconds_per_audio_second": round(rt, 2) if rt else None, "device": DEVICE}

@app.post("/device")
async def set_device(request: Request):
    """Move the model between the processor (cpu) and the graphics chip (mps) to compare speed."""
    global DEVICE
    dev = (await request.json()).get("device", "cpu")
    with lock:
        for m in (model.t3, model.s3gen, model.ve):
            m.to(dev)
        model.device = dev
        for k in list(CONDS):
            CONDS[k] = CONDS[k].to(dev)
        DEVICE = dev
    print(f"Switched to {dev}", flush=True)
    return {"ok": True, "device": DEVICE}

@app.post("/tts")
def tts(body: dict):
    text = (body.get("text") or "").strip()[:600]
    who = body.get("who", "A")
    if not text:
        return JSONResponse({"error": "no text"}, status_code=400)
    last_live[0] = time.time()
    data, hit, gen = make(text, who)
    last_live[0] = time.time()
    if body.get("save"):
        with open(os.path.join(CLIPS, f"{body.get('name') or int(time.time())}.wav"), "wb") as f:
            f.write(data)
    return Response(data, media_type="audio/wav", headers={"X-Cache": "hit" if hit else "miss", "X-Gen-Seconds": f"{gen:.2f}"})

@app.post("/warm")
def warm(body: dict):
    """Queue fixed lines to record in the background: {"items": [{"who": "A", "text": "..."}, ...]} in priority order."""
    added = 0
    for it in body.get("items", [])[:20000]:
        who, text = it.get("who", "A"), (it.get("text") or "").strip()[:600]
        k = (who, text)
        if not text or k in warm_seen or is_saved(who, text):
            continue
        warm_seen.add(k); warm_q.append(k); added += 1
    return {"queued": added, "warm_queue": len(warm_q)}

# ---- serve the studio from this Mac (same address as the voices, so browsers and OBS allow it) ----
_files = {}
def fetch_site(path):
    url = SITE + "/" + path
    fresh = path.startswith("studio") and not path.startswith("studio/assets")
    hit = _files.get(path)
    if hit and (not fresh or time.time() - hit[2] < 30):
        return hit[0], hit[1]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ywl-voice"}), timeout=300) as r:
            body, ctype = r.read(), r.headers.get("Content-Type") or mimetypes.guess_type(path)[0] or "application/octet-stream"
        _files[path] = (body, ctype, time.time())
        return body, ctype
    except Exception:
        if hit:
            return hit[0], hit[1]
        raise

@app.get("/")
def root():
    return RedirectResponse("/studio/")

@app.get("/{path:path}")
def site(path: str):
    if not path.split("/")[0] in ("studio", "assets", "voice") and path not in ("favicon.ico",):
        return JSONResponse({"error": "not found"}, status_code=404)
    try:
        body, ctype = fetch_site(path)
    except Exception as e:
        return JSONResponse({"error": f"could not load {path}: {e}"}, status_code=502)
    return Response(body, media_type=ctype, headers={"Cache-Control": "no-cache"})

if __name__ == "__main__":
    print(f"Voices {VOICE_VERSION}. Voice server ready at http://127.0.0.1:8004  (running on {DEVICE})", flush=True)
    print("Studio with these voices: http://127.0.0.1:8004/studio/", flush=True)
    uvicorn.run(app, host=os.environ.get("YW_HOST", "127.0.0.1"), port=8004, log_level="warning")
