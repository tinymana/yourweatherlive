"""yourweather.live voice server: Chatterbox Turbo on this Mac, for Gus and June.
Runs at http://127.0.0.1:8004. The studio page sends each line here and plays the WAV it gets back.
If this server is off, the studio falls back to its built-in voices."""
import os, io, time, threading
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
import torch, soundfile as sf
from fastapi import FastAPI, Request
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import perth
if getattr(perth, "PerthImplicitWatermarker", None) is None:  # its helper needs pkg_resources; fall back so the server still runs
    perth.PerthImplicitWatermarker = perth.DummyWatermarker
from chatterbox.tts_turbo import ChatterboxTurboTTS

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE = os.environ.get("YW_DEVICE") or ("mps" if torch.backends.mps.is_available() else "cpu")
torch.set_num_threads(os.cpu_count() or 8)
CLIPS = os.path.join(HERE, "clips"); os.makedirs(CLIPS, exist_ok=True)
print(f"Loading Chatterbox Turbo on {DEVICE} (first run downloads the model)...", flush=True)
model = ChatterboxTurboTTS.from_pretrained(device=DEVICE)

VOICES = {"A": "gus_ref.wav", "B": "june_ref.wav"}
CONDS = {}
def load_voices():
    for who, f in VOICES.items():
        model.prepare_conditionals(os.path.join(HERE, f))
        CONDS[who] = model.conds
load_voices()
lock = threading.Lock()

def synth(text, who="A", temperature=0.8):
    with lock:
        model.conds = CONDS.get(who, CONDS["A"])
        t0 = time.time()
        wav = model.generate(text, temperature=temperature)
        return wav.squeeze(0).numpy(), time.time() - t0

synth("Ready.", "A")  # warm up
print("Voice server ready at http://127.0.0.1:8004", flush=True)

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Gen-Seconds", "X-Audio-Seconds"])

@app.middleware("http")
async def local_network(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["Access-Control-Allow-Private-Network"] = "true"
    return resp

@app.get("/health")
def health():
    return {"ok": True, "engine": "chatterbox-turbo", "device": DEVICE, "voices": list(VOICES)}

@app.post("/device")
async def set_device(request: Request):
    """Move the model between the graphics chip (mps) and the processor (cpu) to compare speed."""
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
async def tts(request: Request):
    body = await request.json()
    text = (body.get("text") or "").strip()[:600]
    if not text:
        return JSONResponse({"error": "no text"}, status_code=400)
    audio, gen = synth(text, body.get("who", "A"), float(body.get("temperature", 0.8)))
    buf = io.BytesIO()
    sf.write(buf, audio, model.sr, format="WAV", subtype="PCM_16")
    secs = len(audio) / model.sr
    if body.get("save"):
        name = body.get("name") or f"{int(time.time())}_{body.get('who','A')}"
        sf.write(os.path.join(CLIPS, f"{name}.wav"), audio, model.sr)
    print(f"{body.get('who','A')}: {secs:.1f}s of audio in {gen:.1f}s  | {text[:70]}", flush=True)
    return Response(buf.getvalue(), media_type="audio/wav", headers={"X-Gen-Seconds": f"{gen:.2f}", "X-Audio-Seconds": f"{secs:.2f}"})

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8004, log_level="warning")
