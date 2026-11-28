"""Step 3: WhatsApp Cloud API (Meta) webhook."""
import os
import httpx
from fastapi import APIRouter, Request, BackgroundTasks, HTTPException
from fastapi.responses import PlainTextResponse
import llm, rag

router = APIRouter()
_memory: dict[str, list[dict]] = {}  # har phone number ki chat history (RAM mein)


@router.get("/webhook")
def verify(request: Request):
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == os.getenv("WA_VERIFY_TOKEN"):
        return PlainTextResponse(p.get("hub.challenge"))
    raise HTTPException(403)


@router.post("/webhook")
async def incoming(request: Request, bg: BackgroundTasks):
    data = await request.json()
    try:
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
    except (KeyError, IndexError):
        return {"ok": True}  # status update waghera — ignore
    if msg.get("type") == "text":
        bg.add_task(_reply, msg["from"], msg["text"]["body"])
    return {"ok": True}  # Meta ko foran 200 chahiye, jawab background mein


def _reply(phone: str, text: str):
    history = _memory.setdefault(phone, [])
    try:
        answer = llm.ask(history, text, rag.search(text))
    except Exception as e:
        print("LLM error:", e)
        answer = "Maazrat, abhi masla aa raha hai. Thori dair baad koshish karein."
    history += [{"role": "user", "content": text}, {"role": "assistant", "content": answer}]
    del history[:-20]
    httpx.post(
        f"https://graph.facebook.com/v21.0/{os.getenv('WA_PHONE_NUMBER_ID')}/messages",
        headers={"Authorization": f"Bearer {os.getenv('WA_TOKEN')}"},
        json={"messaging_product": "whatsapp", "to": phone, "type": "text",
              "text": {"body": answer[:4000]}},
        timeout=20,
    )
