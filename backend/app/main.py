"""Track AI API. Two endpoints, one pipeline."""
import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .gemini_service import GeminiError, UnreadableImage, analyze, extract_from_image, investigate
from .investigation import (
    build_report,
    is_report_request,
    redact_sensitive_values,
    urgent_guidance,
)
from .schemas import AnalyzeRequest, AnalyzeResponse, ChatRequest, ChatResponse, FollowUpAnswer

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Track AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins,
                   allow_methods=["GET", "POST"], allow_headers=["*"])

ALLOWED_IMAGES = {"image/jpeg", "image/png", "image/webp"}


@dataclass
class Conversation:
    original_input: str
    safe_original_input: str
    source: str
    current_followup_count: int = 0
    conversation_history: list[dict] = field(default_factory=list)
    analysis_history: list[dict] = field(default_factory=list)
    current_confidence: int = 50
    awaiting_answer: bool = False
    current_question: str = ""
    last_answer_number: int = 0
    last_answer: str = ""
    last_response: Optional[dict] = None
    final_result: Optional[dict] = None
    chat_history: list[dict] = field(default_factory=list)
    timeline: list[dict] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


_conversations: dict[str, Conversation] = {}


def _err(status: int, code: str, message: str):
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _event(title: str, detail: str) -> dict:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "title": title,
        "detail": redact_sensitive_values(detail)[:500],
    }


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
        safe_original_input=redact_sensitive_values(req.text),
        source=req.source,
        current_confidence=result.get("current_confidence", result.get("confidence", 50)),
        timeline=[_event(
            "Screenshot text received" if req.source == "screenshot" else "Voice transcript received",
            redact_sensitive_values(req.text),
        )],
    )
    if result["type"] == "followup":
        conversation.current_followup_count = 1
        conversation.awaiting_answer = True
        conversation.current_question = result["question"]
        conversation.timeline.append(_event("Krishna AI asked a follow-up", result["question"]))
        response = {
            "type": "followup",
            "conversationId": conversation_id,
            "followupNumber": 1,
            "question": result["question"],
            "userLanguage": result["userLanguage"],
            "speechLanguage": result["speechLanguage"],
        }
    else:
        conversation.final_result = result
        conversation.timeline.append(_event(
            f"Assessment completed: {result['classification']}",
            result["reason"],
        ))
        response = {
            **result,
            "conversationId": conversation_id,
            "followupsUsed": 0,
            "timeline": conversation.timeline,
        }
    _conversations[conversation_id] = conversation
    return response


@app.post("/api/analyze/{conversation_id}/answer", response_model=AnalyzeResponse)
async def answer_followup(conversation_id: str, req: FollowUpAnswer):
    conversation = _conversations.get(conversation_id)
    if conversation is None:
        raise _err(404, "conversation_not_found", "This check has expired. Please start again.")

    async with conversation.lock:
        safe_answer = redact_sensitive_values(req.answer)
        if (req.followupNumber == conversation.last_answer_number
                and safe_answer == conversation.last_answer and conversation.last_response is not None):
            return conversation.last_response
        if not conversation.awaiting_answer:
            raise _err(409, "conversation_complete", "This check is complete. Start a new check to continue.")
        if req.followupNumber != conversation.current_followup_count:
            raise _err(409, "stale_followup", "This question has already been answered. Please continue with the latest question.")

        updated_history = [
            *conversation.conversation_history,
            {"question": conversation.current_question, "answer": safe_answer},
        ]
        updated_analysis_history = [
            *conversation.analysis_history,
            {"question": conversation.current_question, "answer": req.answer},
        ]
        try:
            result = await analyze(
                conversation.original_input,
                conversation.source,
                updated_analysis_history,
                followups_used=conversation.current_followup_count,
            )
        except GeminiError:
            raise _err(502, "ai_unavailable", "We could not check this right now. Please try again in a moment.")

        conversation.conversation_history = updated_history
        conversation.analysis_history = updated_analysis_history
        conversation.current_confidence = result.get("current_confidence", result.get("confidence", 50))
        conversation.last_answer_number = req.followupNumber
        conversation.last_answer = safe_answer
        conversation.timeline.append(_event("User answered a follow-up", safe_answer))

        if result["type"] == "followup":
            conversation.current_followup_count += 1
            conversation.awaiting_answer = True
            conversation.current_question = result["question"]
            conversation.timeline.append(_event("Krishna AI asked a follow-up", result["question"]))
            response = {
                "type": "followup",
                "conversationId": conversation_id,
                "followupNumber": conversation.current_followup_count,
                "question": result["question"],
                "userLanguage": result["userLanguage"],
                "speechLanguage": result["speechLanguage"],
            }
        else:
            conversation.awaiting_answer = False
            conversation.final_result = result
            conversation.timeline.append(_event(
                f"Assessment completed: {result['classification']}",
                result["reason"],
            ))
            response = {
                **result,
                "conversationId": conversation_id,
                "followupsUsed": conversation.current_followup_count,
                "timeline": conversation.timeline,
            }
        conversation.last_response = response
        return response


@app.post("/api/conversations/{conversation_id}/chat", response_model=ChatResponse)
async def chat_with_investigator(conversation_id: str, req: ChatRequest):
    conversation = _conversations.get(conversation_id)
    if conversation is None:
        raise _err(404, "conversation_not_found", "This investigation is no longer available. Start a new check.")

    async with conversation.lock:
        if conversation.final_result is None:
            raise _err(409, "assessment_pending", "Please finish the current assessment before starting the investigation chat.")

        message = redact_sensitive_values(req.message)
        report = None
        question = None
        if is_report_request(req.message):
            report = build_report(
                conversation.safe_original_input,
                conversation.source,
                conversation.conversation_history,
                conversation.chat_history,
                conversation.final_result,
                conversation.timeline,
            )
            reply = f"I've prepared your {report['reportType'].lower()} using only details shared in this session. Missing information is marked clearly."
        else:
            context = {
                "original_input": conversation.safe_original_input,
                "source": conversation.source,
                "follow_up_answers": conversation.conversation_history,
                "assessment": {
                    "classification": conversation.final_result["classification"],
                    "confidence": conversation.final_result["confidence"],
                    "reason": conversation.final_result["reason"],
                    "recommended_actions": conversation.final_result["actions"],
                    "official_resources": conversation.final_result["officialResources"],
                },
            }
            try:
                generated = await investigate(
                    context,
                    conversation.chat_history,
                    message,
                    previous_questions=[item["question"] for item in conversation.conversation_history],
                )
            except GeminiError:
                raise _err(502, "ai_unavailable", "Krishna AI is unavailable right now. Please try again in a moment.")
            reply = generated["reply"]
            question = generated["question"]
            urgent = urgent_guidance(req.message)
            if urgent:
                reply = f"{reply}\n\n{urgent}"

        conversation.chat_history.append({"role": "user", "content": message})
        conversation.chat_history.append({
            "role": "assistant",
            "content": reply,
            "question": question,
        })
        conversation.timeline.append(_event("You", message))
        conversation.timeline.append(_event(
            "Krishna AI",
            f"{reply} {question or ''}".strip(),
        ))
        return {
            "reply": reply,
            "question": question,
            "report": report,
            "timeline": conversation.timeline,
        }


# Optional single-server deploy: serve the built frontend if present.
_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
