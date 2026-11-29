# Tatheer AI — ChatGPT jaisa apna chatbot

## 1. Free OpenRouter key lein (2 minute, card nahi chahiye)
https://openrouter.ai → Google se sign in → Keys → Create Key.
Free account: rozana ~50 sawal. ($10 ka credit ek dafa daalne se free models ki limit kaafi barh jaati hai.)

## 2. Ek dafa setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
(Mac/Linux par `source .venv/bin/activate` aur `cp` use karein.)
`.env` kholein aur `OPENROUTER_API_KEY=` ke aage apni key paste karein.

## 3. Apne bare mein likhein
`about_tatheer.txt` kholein aur apni maloomat bhar dein. Bot Tatheer ke bare mein sirf isi se jawab dega.
File save karein, restart ki zaroorat nahi.

## 4. Chalayein
```
uvicorn main:app --reload
```
Browser mein http://localhost:8000 kholein.

---
### Kai AI providers (backup)
Jitni keys daalein, utne backup: OpenRouter (free) → Grok → Groq → Gemini → DeepSeek.
Ek fail/busy ho to bot khud agla try karta hai. Jis ki key khali ho woh skip.
- Grok: `XAI_API_KEY` (console.x.ai pe credits chahiye), model `GROK_MODEL=` se badlein.
- Tarteeb badalni ho to `PROVIDERS=grok,openrouter,...`

### Baad ke steps
- **Zyada documents/PDFs:** `data/` folder mein daalein (rag.py khud parh lega).
- **WhatsApp:** whatsapp.py tayyar hai, `.env` mein WA_ wali values bharni hongi.

---
## Live karna (internet pe)

### Option 1: Vercel (sab se aasaan, sota nahi)
1. Yeh folder GitHub pe naye repo mein upload karein (github.com/new → "uploading an existing file").
2. vercel.com → Add New → Project → woh repo Import karein.
3. **Environment Variables** mein add karein:
   - `PROVIDER` = `openrouter`
   - `OPENROUTER_API_KEY` = apni OpenRouter key
4. Deploy dabayein. Link mil jayega, masalan `tatheer-ai.vercel.app`.

### Option 2: Render (agar Vercel pe masla aaye)
1. Same GitHub repo. render.com → New → Blueprint → repo chunein (render.yaml khud parh lega).
2. `OPENROUTER_API_KEY` maange to apni key daalein → Apply.
3. Free plan 15 minute khali rehne pe so jaata hai; pehla message ~1 minute le sakta hai.

### Note
- `.env` file kabhi GitHub pe upload na karein (key leak ho jayegi). `.gitignore` is se bachata hai.
- Free OpenRouter: rozana ~50 sawal sab visitors ke liye mila kar.

### 🎤 Awaz (mic)
Mic dabayein, bolein, ✓ dabayein — Gemini sun kar text box mein likh deta hai (Urdu, Pashto, English, mix).
Is ke liye `GEMINI_API_KEY` zaroori hai. Key na ho to browser ki apni (kamzor) speech recognition chalti hai.
Model badalna ho to `VOICE_MODEL=` (default: gemini-3.1-flash-lite).
