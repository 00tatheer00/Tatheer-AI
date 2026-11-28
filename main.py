from dotenv import load_dotenv
load_dotenv()

from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
import llm, rag, whatsapp

app = FastAPI(title="Tatheer AI")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(whatsapp.router)   # WhatsApp (baad mein) — abhi koi asar nahi


class ChatIn(BaseModel):
    message: str
    history: list[dict] = []


@app.on_event("startup")
def startup():
    print("Documents (data/ folder) ke hisse:", rag.build_index())


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/api/chat")
def chat(body: ChatIn):
    def gen():
        try:
            yield from llm.stream(body.history, body.message, rag.search(body.message))
        except Exception as e:
            if "429" in str(e):
                yield "\n\n⚠️ Free limit abhi poori ho gayi hai ya server busy hai. Thori dair baad dobara koshish karein."
            else:
                yield f"\n\n⚠️ Error: {e}"
    # In headers se server/CDN jawab ko rok kar ek saath nahi bhejta (streaming)
    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8",
                             headers={"Cache-Control": "no-cache, no-transform",
                                      "X-Accel-Buffering": "no"})


@app.get("/sw.js")
def service_worker():
    # Phone pe "Install app" ke liye service worker root se serve hona chahiye
    return FileResponse(Path(__file__).parent / "static" / "sw.js",
                        media_type="application/javascript")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(Path(__file__).parent / "static" / "manifest.webmanifest",
                        media_type="application/manifest+json")
