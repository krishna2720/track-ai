# Track AI

> **Understand. Verify. Protect.**  
> An AI-powered cyber-safety assistant that helps people in India assess suspicious messages, calls, and payment requests.

<p align="center">
  <a href="https://track-ai-green.vercel.app/"><strong>Open the live app</strong></a>
  &nbsp;·&nbsp;
  <a href="https://track-ai-ooae.onrender.com/docs">API documentation</a>
  &nbsp;·&nbsp;
  <a href="https://track-ai-ooae.onrender.com/api/health">API health</a>
</p>

## Overview

Scam messages and calls often use urgency, impersonation, or unfamiliar payment instructions to pressure people into acting quickly. Track AI gives users a calm way to check a suspicious interaction: describe it by voice or text, or upload a screenshot.

The application analyzes the information with Google Gemini, asks up to two contextual follow-up questions when it needs more information, and returns one of three outcomes:

- **SCAM**
- **LOOKS SAFE**
- **NOT SURE**

Every result includes an explanation, practical safety actions, and official guidance. Track AI is an informational assistant—not law enforcement, a bank, or a substitute for professional advice. When money has been lost, users should call **1930** promptly.

## Live deployment

| Service | URL |
|---|---|
| Frontend | [track-ai-green.vercel.app](https://track-ai-green.vercel.app/) |
| Backend health | [track-ai-ooae.onrender.com/api/health](https://track-ai-ooae.onrender.com/api/health) |
| Interactive API docs | [track-ai-ooae.onrender.com/docs](https://track-ai-ooae.onrender.com/docs) |
| Source code | [github.com/krishna2720/voice-track](https://github.com/krishna2720/voice-track) |

The frontend and API are deployed separately. The frontend is configured to call the Render API; the backend must be available and its CORS origins must include the Vercel site.

## Screenshots

### Screenshot review

The user can review extracted message content before starting the analysis.

![Track AI screenshot review screen with a sample message](docs/screenshots/home.png)

### Looks safe result

The result screen shows the assessment, confidence, recommended actions, official guidance, investigation assistant, and timeline.

![Track AI Looks Safe result and investigation dashboard](docs/screenshots/safe.png)

## Key features

- **Voice, text, and screenshot input** — describe a call or message, type a description, or upload a PNG, JPEG, or WEBP screenshot.
- **Hindi, English, and Hinglish analysis** — original transcript text is sent to Gemini without translation; the model is instructed to understand mixed-language input.
- **Confidence-aware conversation** — asks one contextual question at a time when more information is needed, with a strict maximum of two follow-ups.
- **Professional English results** — final classifications, explanations, and recommended actions are presented in English; speech summaries and follow-up prompts can use the user’s language.
- **Official guidance and emergency actions** — results include relevant trusted resources; high-confidence scam results surface a direct `tel:1930` action.
- **Krishna AI investigation assistant** — continue discussing the incident with the assessment and session context available to the assistant.
- **Conversation timeline and incident report** — view session events and generate a facts-based report with known details, missing information, and recommended next steps.
- **Accessible, responsive interface** — keyboard focus indicators, screen-reader support, reduced-motion handling, and browser speech features.

## Technology stack

| Area | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Lucide React |
| Backend | Python, FastAPI, Pydantic |
| AI | Google Gemini through the Google GenAI SDK; default model: `gemini-3.5-flash-lite` |
| Voice | Browser Web Speech API for speech recognition and speech synthesis |
| Image analysis | Gemini vision input via the backend |
| Hosting | Vercel frontend, Render backend |
| Session state | In-memory Python objects; no database is currently configured |

## System architecture

```mermaid
flowchart TD
    U[User] --> UI[React web app]
    UI -->|Voice transcript or typed text| API[FastAPI API]
    UI -->|Screenshot upload| EXTRACT[POST /api/extract]
    EXTRACT --> VISION[Gemini screenshot extraction]
    VISION --> UI
    API --> ANALYZE[POST /api/analyze]
    ANALYZE --> GEMINI[Gemini analysis]
    GEMINI --> GUARD[Response validation and safety guardrails]
    GUARD -->|Needs more information| FOLLOWUP[One contextual follow-up]
    FOLLOWUP -->|Answer, up to 2 times| ANALYZE
    GUARD -->|Final result| RESULT[English result and official resources]
    RESULT --> CHAT[Krishna AI and incident report]
    API <--> STATE[(In-memory conversation state)]
```

### Request flow

1. The user speaks, types, or uploads a suspicious message.
2. Voice is transcribed in the browser. Screenshots are submitted to the backend for text extraction.
3. The backend sends the report and any prior follow-up answers to Gemini as structured input.
4. The response is validated and passed through deterministic safety checks.
5. If confidence is **90% or lower** and questions remain, the API returns one contextual follow-up. At most two follow-ups are allowed.
6. When the investigation is complete, the API returns a final classification, English explanation and actions, official resources, and language metadata for speech.
7. The result screen can open Krishna AI, show the conversation timeline, and create a report from information shared during that session.

## Project structure

```text
voice-track/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI routes and in-memory sessions
│   │   ├── gemini_service.py       # Gemini analysis and screenshot extraction
│   │   ├── prompts.py              # Analysis, extraction, and assistant prompts
│   │   ├── safety.py               # Deterministic output guardrails
│   │   ├── schemas.py              # Request and response models
│   │   ├── investigation.py        # Redaction and facts-based reports
│   │   └── config.py               # Environment configuration
│   ├── tests/
│   │   ├── test_investigation.py
│   │   └── test_multilingual.py
│   └── requirements.txt
├── docs/
│   └── screenshots/
│       └── home.png
├── frontend/
│   ├── src/
│   │   ├── api/                    # Frontend API client
│   │   ├── components/             # Screens and reusable UI components
│   │   ├── hooks/                  # Browser speech hooks
│   │   ├── utils/                  # Speech and image helpers
│   │   ├── App.jsx                 # Application flow
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Requirements

- Python **3.10 or later**
- Node.js **18 or later** and npm
- A Google Gemini API key
- Chrome or Edge for browser speech recognition; speech recognition support varies by browser

## Installation and local setup

### 1. Clone the repository

```powershell
git clone https://github.com/krishna2720/voice-track.git
cd voice-track
```

### 2. Configure and run the backend

From the repository root, create a virtual environment and install the backend packages:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create `backend/.env` and add your own values:

```dotenv
GEMINI_API_KEY=replace_with_your_own_key
GEMINI_MODEL=gemini-3.5-flash-lite
ALLOWED_ORIGINS=http://localhost:5173
```

Keep `.env` private; never commit a real API key. Start the API:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at `http://localhost:8000`. Interactive API documentation is at `http://localhost:8000/docs`.

### 3. Run the frontend

Open a second terminal at the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. During local development, Vite proxies `/api` requests to `http://localhost:8000`, so `VITE_API_URL` does not need to be set.

> **Microphone access:** Browsers generally require HTTPS for microphone access, except on localhost. Allow microphone permission when prompted. If speech recognition is unavailable, use the text input or another supported browser.

## Environment variables

| Variable | Where | Required | Description |
|---|---|---:|---|
| `GEMINI_API_KEY` | Backend | Yes | Google AI Studio API key. Keep it on the server; do not expose it in frontend variables. |
| `GEMINI_MODEL` | Backend | No | Gemini model name. Defaults to `gemini-3.5-flash-lite`. |
| `ALLOWED_ORIGINS` | Backend | No | Comma-separated browser origins permitted by CORS. Defaults to `http://localhost:5173`. |
| `VITE_API_URL` | Frontend build | For split deployment | Base URL of the backend, for example `https://your-service.onrender.com`. Do not append `/api`. |

For local development, the Vite proxy handles API requests. For Vercel, configure `VITE_API_URL` in the project’s environment-variable settings and redeploy after changing it.

## How it works

### Multilingual input

- The browser speech API creates the voice transcript; users can review the transcript before submitting it.
- The frontend does not translate the transcript before sending it to the backend.
- The backend serializes the original transcript and conversation history for Gemini. It does not strip user text based on prompt delimiters.
- The model is prompted to understand Hindi, English, Hinglish, and code-switching, and to return final visible result fields in English.
- Browser speech recognition uses a single locale at a time and may misrecognize code-switched speech. Gemini cannot recover words that the browser transcribed incorrectly; review the transcript before submitting.

### Confidence and follow-ups

- A final result is returned immediately when confidence is **greater than 90%**.
- At confidence **90% or lower**, the assistant asks one contextual question if a follow-up is still available.
- The maximum is two follow-up questions. After the second answer, the backend must return a final result.
- If the information remains inconclusive, the result is `NOT SURE`.

### Investigation reports

Reports are assembled by backend code from the original incident description, follow-up answers, conversation messages, assessment, and timeline. They are not a separate Gemini-generated narrative. The report marks missing details instead of inferring them and redacts volunteered secret values before including retained context.

## API documentation

When the backend is running, visit **`/docs`** for the interactive Swagger UI or **`/redoc`** for ReDoc.

### `GET /api/health`

Checks that the API is responding and reports the configured model.

```json
{
  "status": "ok",
  "model": "gemini-3.5-flash-lite"
}
```

### `POST /api/extract`

Extracts visible text from an uploaded screenshot. Send `multipart/form-data` with a `file` field. PNG, JPEG, and WEBP are accepted; the configured maximum upload size is 8 MiB.

Example response:

```json
{
  "text": "[Screenshot from SMS]\nVisible text: ..."
}
```

### `POST /api/analyze`

Begins an analysis. The request body is limited to 4,000 characters.

Request:

```json
{
  "text": "Someone claiming to be from my bank asked me to install an app.",
  "source": "voice"
}
```

`source` must be `voice` or `screenshot`.

The response is one of two types. A follow-up includes the conversation ID required to answer:

```json
{
  "type": "followup",
  "conversationId": "conversation-id",
  "followupNumber": 1,
  "question": "Did they ask you to share an OTP?",
  "userLanguage": "English",
  "speechLanguage": "en-IN"
}
```

A final response includes the classification, confidence, recommended actions, trusted resources, timeline, and read-aloud metadata:

```json
{
  "type": "final",
  "conversationId": "conversation-id",
  "classification": "SCAM",
  "confidence": 96,
  "reason": "The caller requested a risky action while claiming to represent your bank.",
  "actions": [
    "Do not install the requested app.",
    "Contact your bank using its official customer-care channel."
  ],
  "officialResources": [
    {
      "title": "National Cyber Crime Portal",
      "url": "https://cybercrime.gov.in"
    }
  ],
  "followupsUsed": 0,
  "timeline": [],
  "userLanguage": "English",
  "speechLanguage": "en-IN",
  "spokenSummary": "This looks like a scam. Do not install the requested app."
}
```

### `POST /api/analyze/{conversation_id}/answer`

Answers the current follow-up and either returns another follow-up or a final result.

Request:

```json
{
  "followupNumber": 1,
  "answer": "Yes, they asked me to install it."
}
```

The `followupNumber` must match the current question (1 or 2).

### `POST /api/conversations/{conversation_id}/chat`

Continues the investigation after a final result. The request body supports a message up to 2,000 characters.

Request:

```json
{
  "message": "What should I do now?"
}
```

The response contains `reply`, an optional `question`, the updated `timeline`, and an optional `report` when the user requests one.

### Error responses

API errors use a consistent shape:

```json
{
  "detail": {
    "code": "ai_unavailable",
    "message": "We could not check this right now. Please try again in a moment."
  }
}
```

Common cases include invalid request data (`422`), unsupported image type (`415`), oversized image (`413`), unreadable screenshot (`422`), missing/expired conversation (`404`), stale or completed conversation (`409`), and Gemini/network failures (`502`). The frontend converts network and API failures into user-facing messages.

## Data and session design

**There is no database configured in this project.** Conversations are stored in a Python dictionary in backend process memory, keyed by a generated conversation ID. A session tracks the original input, a redacted copy for investigation context, follow-up answers, confidence, final result, chat history, and timeline.

This design is suitable for the current single-instance demo, but it has important limits:

- Restarting the backend clears active conversations.
- Multiple backend instances do not share session state.
- Conversation IDs are not a substitute for authentication or authorization.
- There are no database tables, collections, indexes, or migrations to configure.

Use a shared, persistent store and appropriate access controls before scaling this design or using it for sensitive production workloads.

## Error handling and safety

- Pydantic validates request fields and length limits.
- Screenshot file types and upload size are checked before processing.
- Gemini output is validated after generation; the backend constrains classifications to the three supported labels and limits follow-ups.
- Backend guardrails reject or replace unsafe recommendations and questions, and redact volunteered OTP, PIN, password, and account/card values from retained report/chat context.
- Unknown, stale, and completed conversations return explicit API errors.
- The Gemini API key belongs only in backend environment variables.
- CORS should allow only the frontend origins you control.
- The app has no user login, authentication, rate limiting, or persistent audit store. Do not treat a conversation ID as private access control.
- Incident descriptions and screenshots are sent to Google Gemini for analysis. Do not submit real OTPs, PINs, passwords, CVVs, or full account/card numbers.

## Performance and operational notes

- Frontend assets are built as a static Vite bundle.
- API endpoints are asynchronous and use the Gemini API for analysis and image extraction.
- Screenshot uploads are limited to 8 MiB; analysis input is limited to 4,000 characters.
- The assistant asks no more than two assessment follow-ups.
- There is currently no response cache, database index, pagination, or shared session store. These are not needed for the current small, in-memory workflow; add them only with a persistence/scaling design.
- Browser speech recognition and text-to-speech support depend on the user’s browser and installed voices.

## Tests and production build

From the repository root:

```powershell
python -m unittest discover -s backend\tests
```

Build the frontend:

```powershell
cd frontend
npm run build
```

The production files are written to `frontend/dist`.

## Deployment

The current deployment uses **Vercel for the frontend** and **Render for the FastAPI backend**.

### Deploy the backend to Render

1. Create a Render **Web Service** connected to this repository.
2. Set **Root Directory** to `backend`.
3. Set **Build Command** to `pip install -r requirements.txt`.
4. Set **Start Command** to:

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```

5. Add these environment variables in Render:
   - `GEMINI_API_KEY` — your private Google AI Studio key.
   - `GEMINI_MODEL` — optional; defaults to `gemini-3.5-flash-lite`.
   - `ALLOWED_ORIGINS` — include `https://track-ai-green.vercel.app`.
6. Deploy, then confirm `https://<your-render-service>.onrender.com/api/health` returns JSON with `"status": "ok"`.

### Deploy the frontend to Vercel

1. Import the repository into Vercel.
2. Set **Root Directory** to `frontend`.
3. Use **Build Command** `npm run build` and **Output Directory** `dist`.
4. Add the build-time environment variable `VITE_API_URL` with the backend base URL, for example `https://your-render-service.onrender.com` (no `/api` suffix).
5. Deploy or redeploy after changing the environment variable.
6. Open the live app and test an analysis. Confirm the browser can reach the backend and that the backend CORS allowlist includes the exact Vercel origin.

## Roadmap

- Move conversation state to shared persistent storage for reliable multi-instance deployment.
- Add rate limiting, abuse monitoring, and an explicit retention policy.
- Improve multilingual speech recognition beyond the browser’s single-locale Web Speech API.
- Add automated API integration tests and deployment health checks.
- Add privacy-conscious observability without logging sensitive incident content.

## Author and contact

**Krishna Agarwal**  
GitHub: [@krishna2720](https://github.com/krishna2720)  
Repository: [krishna2720/voice-track](https://github.com/krishna2720/voice-track)

For questions or bug reports, please open a GitHub issue. LinkedIn and email are not listed because no public contact links are configured in this repository.

## License

No license file is currently included in this repository. Add a `LICENSE` file before granting reuse or redistribution rights.
