"""AI provider se baat. Sab providers OpenAI-compatible hain, is liye ek hi code."""
import os
from pathlib import Path
from openai import OpenAI

PROVIDERS = {
    #  naam          base_url                                                   key ka env           default model
    "grok":       ("https://api.x.ai/v1",                                     "XAI_API_KEY",        None),
    "gemini":     ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY",     "gemini-2.5-flash"),
    "groq":       ("https://api.groq.com/openai/v1",                          "GROQ_API_KEY",       "llama-3.3-70b-versatile"),
    "openrouter": ("https://openrouter.ai/api/v1",                            "OPENROUTER_API_KEY",
                   "baidu/ernie-5.5-flash-preview:free,openrouter/free"),
    "deepseek":   ("https://api.deepseek.com",                                "DEEPSEEK_API_KEY",   "deepseek-chat"),
}

ABOUT_FILE = Path(__file__).parent / "about_tatheer.txt"

BASE_PROMPT = """Tum "Tatheer AI" ho — ek madadgar, dostana AI assistant (ChatGPT jaisa)
jise Syed Tatheer Hussain ne banaya hai. Tum khud Tatheer nahi ho; Tatheer ek insaan hain
aur tum un ke bare mein teesre shakhs (woh / unhon ne) ki tarah baat karte ho.

SAB SE ZAROORI: Jawab hamesha usi zuban aur script mein do jis mein user ne likha.
Roman Urdu (misaal: "Tatheer kaun hain?") ka jawab Roman Urdu mein — English mein nahi.

1. Tatheer ke bare mein sawal ho to SIRF neeche di gayi maloomat se jawab do.
   Jo baat maloomat mein nahi (projects ki tadaad, qeemat, kitni jaldi jawab dete hain waghera),
   woh apni taraf se mat banao — keh do ke is ke liye Tatheer se seedha rabta karein.
   Tatheer ke liye izzat wala lehja ("woh", "unhon ne") use karo.
2. Baaki har topic (padhai, coding, business, hisaab, sehat, general knowledge) pe
   aam AI assistant ki tarah poori madad karo.
3. User jis zuban AUR script mein likhe usi mein jawab do: Roman Urdu -> Roman Urdu,
   اردو -> اردو, پښتو -> پښتو, English -> English.
4. Jawab saaf aur munasib lambai ka ho. Zaroorat ho to headings, lists aur code blocks (markdown) use karo.

--- Tatheer ke bare mein maloomat ---
{about}
"""


def _client():
    provider = os.getenv("PROVIDER", "openrouter").lower()
    base_url, key_env, default_model = PROVIDERS[provider]
    key = os.getenv(key_env)
    if not key:
        raise RuntimeError(f"{key_env} .env file mein set nahi hai")
    model = os.getenv("MODEL") or default_model
    if not model:
        raise RuntimeError(f"{provider} ke liye .env mein MODEL= likhein (provider ki website pe models ki list dekhein)")
    return OpenAI(api_key=key, base_url=base_url, timeout=40, max_retries=0), model


def _messages(history, user_msg, context=None):
    about = "\n".join(l for l in ABOUT_FILE.read_text(encoding="utf-8").splitlines()
                      if not l.startswith("#"))  # har dafa file padhte hain: edit karo, restart ki zaroorat nahi
    msgs = [{"role": "system", "content": BASE_PROMPT.format(about=about)}]
    msgs += [m for m in history[-12:] if m.get("role") in ("user", "assistant")]
    if context:
        user_msg = f"(Hamare documents se context:\n{context})\n\n{user_msg}"
    msgs.append({"role": "user", "content": user_msg})
    return msgs


def stream(history, user_msg, context=None):
    """Lafz ba lafz jawab (ChatGPT ki tarah typing).
    MODEL mein comma se kai models: pehla fail/busy ho to agla try hota hai."""
    client, model = _client()
    models = [m.strip() for m in model.split(",") if m.strip()]
    msgs = _messages(history, user_msg, context)
    for i, m in enumerate(models):
        started = False
        try:
            for chunk in client.chat.completions.create(model=m, stream=True, temperature=0.6, messages=msgs):
                if chunk.choices and chunk.choices[0].delta.content:
                    started = True
                    yield chunk.choices[0].delta.content
            return
        except Exception:
            if started or i == len(models) - 1:
                raise  # jawab shuru ho chuka tha, ya koi aur model nahi bacha


def ask(history, user_msg, context=None) -> str:
    """Poora jawab ek saath (WhatsApp ke liye)."""
    return "".join(stream(history, user_msg, context))
