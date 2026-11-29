"""Awaz -> text (Gemini). Browser 16kHz mono WAV bhejta hai, Gemini sun kar likhta hai.
Tests: gemini-3.1-flash-lite Urdu bilkul sahi likhta hai (~1s). gemini-3.5-transcribe Urdu ko
Hindi script mein likhta hai, is liye use nahi karte."""
import base64
import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from openai import OpenAI

router = APIRouter()
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODELS = "gemini-3.1-flash-lite,gemini-3.5-flash-lite,gemini-flash-lite-latest"
MAX_BYTES = 3_000_000  # ~90 second 16kHz audio

PROMPT = """Is audio ko bilkul waisa hi likho jaisa bola gaya hai (transcription).
- Bolne wala Urdu, Pashto, English ya in ka mix bol sakta hai.
- Urdu ko Urdu script (اردو) mein, Pashto ko Pashto script (پښتو) mein, aur English lafzon ko English (Latin) mein likho.
- KABHI Hindi/Devanagari script use mat karo.
- Aam naam aur lafz jo aa sakte hain: Tatheer, Tatheer AI, Peshawar, Khyber Pakhtunkhwa, MERN stack, React,
  Next.js, Node.js, Laravel, PHP, website, ERP, khata, SMIT, AKTI, University of Peshawar.
- Sirf likha hua text do — koi tarjuma, jawab, quotes ya wazahat nahi.
- Agar koi baat sunai na de to bilkul khali jawab do."""


class AudioIn(BaseModel):
    audio: str          # base64 WAV
    format: str = "wav"


def available() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


@router.post("/api/transcribe")
def transcribe(body: AudioIn):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(503, "Awaz ke liye GEMINI_API_KEY set nahi")
    if len(body.audio) * 3 // 4 > MAX_BYTES:
        raise HTTPException(413, "Recording bohot lambi hai (90 second tak)")
    try:
        base64.b64decode(body.audio[:100] + "==", validate=False)
    except Exception:
        raise HTTPException(400, "Ghalat audio")
    client = OpenAI(api_key=key, base_url=GEMINI_URL, timeout=30, max_retries=0)
    models = [m.strip() for m in (os.getenv("VOICE_MODEL") or DEFAULT_MODELS).split(",") if m.strip()]
    last = None
    for m in models:
        try:
            r = client.chat.completions.create(model=m, temperature=0, messages=[{"role": "user", "content": [
                {"type": "text", "text": PROMPT},
                {"type": "input_audio", "input_audio": {"data": body.audio, "format": body.format}}]}])
            text = (r.choices[0].message.content or "").strip().strip('"“”')
            return {"text": text, "model": m}
        except Exception as e:
            last = e
            print(f"[voice] {m} fail: {str(e)[:150]}")
    raise HTTPException(502, f"Awaz samajh nahi aayi, dobara koshish karein ({str(last)[:80]})")
