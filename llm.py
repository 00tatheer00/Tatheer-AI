"""AI provider se baat. Sab providers OpenAI-compatible hain, is liye ek hi code."""
import os
from pathlib import Path
from openai import OpenAI

PROVIDERS = {
    #  naam          base_url                                                   key ka env           default model(s), comma se kai
    "openrouter": ("https://openrouter.ai/api/v1",                            "OPENROUTER_API_KEY",
                   "baidu/ernie-5.5-flash-preview:free,openrouter/free"),
    "grok":       ("https://api.x.ai/v1",                                     "XAI_API_KEY",        "grok-4"),
    "groq":       ("https://api.groq.com/openai/v1",                          "GROQ_API_KEY",       "llama-3.3-70b-versatile"),
    "gemini":     ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY",
                   "gemini-3.5-flash-lite,gemini-3.1-flash-lite"),  # 2.5-flash band ho chuka (404)
    "deepseek":   ("https://api.deepseek.com",                                "DEEPSEEK_API_KEY",   "deepseek-chat"),
}

# Kis tarteeb se try karna hai. Jis provider ki key .env / Vercel mein nahi, woh khud skip.
DEFAULT_ORDER = "openrouter,grok,groq,gemini,deepseek"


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


def _chain():
    """[(provider, client, model), ...] — sirf woh providers jin ki key maujood hai."""
    order = os.getenv("PROVIDERS") or os.getenv("PROVIDER", "") + "," + DEFAULT_ORDER
    chain, seen = [], set()
    for name in [n.strip().lower() for n in order.split(",") if n.strip()]:
        if name in seen or name not in PROVIDERS:
            continue
        seen.add(name)
        base_url, key_env, default_models = PROVIDERS[name]
        key = os.getenv(key_env)
        if not key:
            continue
        # Model: GROK_MODEL / OPENROUTER_MODEL waghera; purana MODEL= pehle provider ke liye
        models = os.getenv(f"{name.upper()}_MODEL") or (os.getenv("MODEL") if not chain else None) or default_models
        client = OpenAI(api_key=key, base_url=base_url, timeout=40, max_retries=0)
        chain += [(name, client, m.strip()) for m in models.split(",") if m.strip()]
    if not chain:
        raise RuntimeError("Koi API key set nahi (OPENROUTER_API_KEY, XAI_API_KEY ...)")
    return chain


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
    Pehla model fail/busy ho to agla try hota hai: OpenRouter free -> Grok -> Groq -> Gemini ..."""
    chain = _chain()
    msgs = _messages(history, user_msg, context)
    for i, (provider, client, model) in enumerate(chain):
        started = False
        try:
            for chunk in client.chat.completions.create(model=model, stream=True, temperature=0.6, messages=msgs):
                if chunk.choices and chunk.choices[0].delta.content:
                    started = True
                    yield chunk.choices[0].delta.content
            return
        except Exception as e:
            print(f"[llm] {provider}/{model} fail: {str(e)[:150]}")
            if started or i == len(chain) - 1:
                raise  # jawab shuru ho chuka tha, ya koi aur model nahi bacha


def ask(history, user_msg, context=None) -> str:
    """Poora jawab ek saath (WhatsApp ke liye)."""
    return "".join(stream(history, user_msg, context))
