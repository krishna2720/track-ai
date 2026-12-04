# Track AI — "Understand. Verify. Protect."

A voice-first "Is this a scam?" checker for Indian senior citizens. One feature, done well.

## Overview
The user speaks about a suspicious call/message, or uploads a screenshot. Track AI classifies it as exactly one of
**SCAM**, **LOOKS SAFE** or **NOT SURE**, explains why in one sentence, says what to do next, and reads the answer aloud.

## Architecture
```
Voice  -> Web Speech API -> text ─┐
                                  ├─> POST /api/analyze -> conversation state -> Gemini + safety guard-rails
Screenshot -> POST /api/extract ──┘                         │
                                     follow-up answer -> POST /api/analyze/{id}/answer
                                     result -> Krishna AI chat / facts-only incident report
```
- **One pipeline.** Voice and screenshot both become text; `analyze()` is identical afterwards (only a `source` label differs).
- **Decision engine.** The server keeps each conversation's original input, answers, confidence, and follow-up count.
  It asks one contextual follow-up when confidence is 90% or lower, and **never allows a 3rd follow-up**.
- Conversation and investigation memory is currently process-local; a restart clears active sessions. Use one backend
  instance until a shared persistent store is configured.
- **Official guidance.** Final results include trusted government and financial-sector resources relevant to the classification.
- **Investigation dashboard.** High-confidence scams show a `tel:1930` action and official-bank guidance. Krishna AI
  uses the retained incident assessment and conversation to answer questions, while refusing to request secret values.
- **Facts-only reports.** Reports distinguish the AI assessment from user-provided details, mark missing information,
  redact volunteered OTP/PIN/password/account values, and can be copied, read aloud, shared, or printed to PDF.
- **Safety in code, not just prompts** (`backend/app/safety.py`): enforces the 3 labels, removes unsafe advice
  (remote-access apps, sending money, unknown numbers), blocks questions asking for OTP/PIN/etc., always adds 1930 for scams,
  and redacts volunteered secret values before retaining investigation context.
- Model: `gemini-3.5-flash-lite` only (set in `.env`).

## Features
Voice input with editable transcript · screenshot preview + Vision extraction · Yes/No/voice follow-ups ·
context-aware Krishna AI chat · incident timeline and report export · auto read-aloud (SpeechSynthesis) · friendly loading text · retry on speech failure · "upload a clearer image" on blurry screenshots ·
48px+ buttons, high contrast, keyboard focus, reduced-motion support, screen-reader focus management.

## Folder structure
```
backend/app/  main.py  config.py  schemas.py  prompts.py  safety.py  gemini_service.py
frontend/src/ App.jsx  api/  hooks/  components/  utils/
```

## Environment variables (`backend/.env`)
| Name | Purpose |
|---|---|
| `GEMINI_API_KEY` | Your Google AI Studio key |
| `GEMINI_MODEL` | Defaults to `gemini-3.5-flash-lite` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins |

## Installation & run
```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # then add your key
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev                                             # http://localhost:5173 (proxies /api to :8000)
```
**Single-server deploy:** `npm run build` in `frontend/`, then run only the backend; it serves `frontend/dist`.
Use Chrome or Edge for voice input (Firefox lacks speech recognition; a typing fallback is shown). HTTPS is required for the microphone in production.

## Tech stack
React 18 · Vite · TailwindCSS · FastAPI · Google Gemini (text + Vision) · Web Speech API (recognition + synthesis)

## Future improvements
Hindi and regional languages (`lang="hi-IN"`) · rate limiting · on-device speech fallback · offline scam-pattern cache · automated tests.
