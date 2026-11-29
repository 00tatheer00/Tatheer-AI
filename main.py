from dotenv import load_dotenv
load_dotenv()

from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse, HTMLResponse
from pydantic import BaseModel
import llm, rag, whatsapp, voice

app = FastAPI(title="Tatheer AI")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(voice.router)
app.include_router(whatsapp.router)   # WhatsApp (baad mein) — abhi koi asar nahi


class ChatIn(BaseModel):
    message: str
    history: list[dict] = []


@app.on_event("startup")
def startup():
    print("Documents (data/ folder) ke hisse:", rag.build_index())


INDEX_HTML = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    # WhatsApp preview ko poora link chahiye (https://domain/...), is liye apna domain khud daalte hain
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    if host and not host.startswith(("localhost", "127.")):
        proto = "https"
    return INDEX_HTML.replace("{{BASE}}", f"{proto}://{host}")


@app.post("/api/chat")
def chat(body: ChatIn):
    def gen():
        try:
            yield from llm.stream(body.history, body.message, rag.search(body.message))
        except Exception as e:
            print("[chat] sab providers fail:", e)  # asli error Vercel logs mein
            if "key set nahi" in str(e):
                yield "⚠️ Server pe koi API key set nahi. Vercel → Settings → Environment Variables check karein."
            else:
                yield "\n\n⚠️ Abhi saare AI servers busy hain ya free limit poori ho gayi hai. Thori dair baad dobara koshish karein."
    # In headers se server/CDN jawab ko rok kar ek saath nahi bhejta (streaming)
    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8",
                             headers={"Cache-Control": "no-cache, no-transform",
                                      "X-Accel-Buffering": "no"})


@app.get("/api/config")
def config():
    # Browser ko batata hai ke server pe awaz (Gemini) mojood hai ya nahi
    return {"voice": voice.available()}


@app.get("/sw.js")
def service_worker():
    # Phone pe "Install app" ke liye service worker root se serve hona chahiye
    return FileResponse(Path(__file__).parent / "static" / "sw.js",
                        media_type="application/javascript")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(Path(__file__).parent / "static" / "manifest.webmanifest",
                        media_type="application/manifest+json")
