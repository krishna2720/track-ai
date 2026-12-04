"""Track AI API. Two endpoints, one pipeline."""
import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .gemini_service import GeminiError, UnreadableImage, analyze, extract_from_image
from .schemas import AnalyzeRequest, AnalyzeResponse, FollowUpAnswer

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Track AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins,
                   allow_methods=["GET", "POST"], allow_headers=["*"])

ALLOWED_IMAGES = {"image/jpeg", "image/png", "image/webp"}


@dataclass
class Conversation:
    original_input: str
    source: str
    current_followup_count: int = 0
    conversation_history: list[dict] = field(default_factory=list)
    current_confidence: int = 50
    awaiting_answer: bool = False
    current_question: str = ""
    last_answer_number: int = 0
    last_answer: str = ""
    last_response: Optional[dict] = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_conversations: dict[str, Conversation] = {}


def _err(status: int, code: str, message: str):
    return HTTPException(status_code=status, detail={"code": code, "message": message})


@app.get("/api/health")
async def health():
    return {"status": "ok", "model": settings.model}


@app.post("/api/extract")
async def extract(file: UploadFile = File(...)):
    """Screenshot -> text. Output is fed to /api/analyze exactly like a voice transcript."""
    if file.content_type not in ALLOWED_IMAGES:
        raise _err(415, "bad_type", "Please upload a PNG, JPG or WEBP screenshot.")
    data = await file.read()
    if len(data) > settings.max_image_bytes:
        raise _err(413, "too_large", "This image is too large. Please try a smaller screenshot.")
    try:
        return {"text": await extract_from_image(data, file.content_type)}
    except UnreadableImage:
        raise _err(422, "unreadable", "We could not read this screenshot clearly. Please upload a clearer image.")
    except GeminiError:
        raise _err(502, "ai_unavailable", "We could not check this right now. Please try again in a moment.")


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_endpoint(req: AnalyzeRequest):
    try:
        result = await analyze(req.text, req.source, [], followups_used=0)
    except GeminiError:
        raise _err(502, "ai_unavailable", "We could not check this right now. Please try again in a moment.")

    conversation_id = str(uuid4())
    conversation = Conversation(
        original_input=req.text,
        source=req.source,
        current_confidence=result.get("current_confidence", result.get("confidence", 50)),
    )
    if result["type"] == "followup":
        conversation.current_followup_count = 1
        conversation.awaiting_answer = True
        conversation.current_question = result["question"]
        response = {
            "type": "followup",
            "conversationId": conversation_id,
            "followupNumber": 1,
            "question": result["question"],
        }
    else:
        response = {
            **result,
            "conversationId": conversation_id,
            "followupsUsed": 0,
        }
    _conversations[conversation_id] = conversation
    return response


@app.post("/api/analyze/{conversation_id}/answer", response_model=AnalyzeResponse)
async def answer_followup(conversation_id: str, req: FollowUpAnswer):
    conversation = _conversations.get(conversation_id)
    if conversation is None:
        raise _err(404, "conversation_not_found", "This check has expired. Please start again.")

    async with conversation.lock:
        if (req.followupNumber == conversation.last_answer_number
                and req.answer == conversation.last_answer and conversation.last_response is not None):
            return conversation.last_response
        if not conversation.awaiting_answer:
            raise _err(409, "conversation_complete", "This check is complete. Start a new check to continue.")
        if req.followupNumber != conversation.current_followup_count:
            raise _err(409, "stale_followup", "This question has already been answered. Please continue with the latest question.")

        updated_history = [
            *conversation.conversation_history,
            {"question": conversation.current_question, "answer": req.answer},
        ]
        try:
            result = await analyze(
                conversation.original_input,
                conversation.source,
                updated_history,
                followups_used=conversation.current_followup_count,
            )
        except GeminiError:
            raise _err(502, "ai_unavailable", "We could not check this right now. Please try again in a moment.")

        conversation.conversation_history = updated_history
        conversation.current_confidence = result.get("current_confidence", result.get("confidence", 50))
        conversation.last_answer_number = req.followupNumber
        conversation.last_answer = req.answer

        if result["type"] == "followup":
            conversation.current_followup_count += 1
            conversation.awaiting_answer = True
            conversation.current_question = result["question"]
            response = {
                "type": "followup",
                "conversationId": conversation_id,
                "followupNumber": conversation.current_followup_count,
                "question": result["question"],
            }
        else:
            conversation.awaiting_answer = False
            response = {
                **result,
                "conversationId": conversation_id,
                "followupsUsed": conversation.current_followup_count,
            }
        conversation.last_response = response
        return response


# Optional single-server deploy: serve the built frontend if present.
_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
