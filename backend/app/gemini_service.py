"""Gemini access. Screenshot and voice converge on ONE analyze() pipeline."""
import json
import logging
import re
from difflib import SequenceMatcher
from typing import Optional
from urllib.parse import urlparse

from google import genai
from google.genai import types

from .config import settings
from .investigation import redact_sensitive_values
from .prompts import ANALYSIS_SYSTEM_PROMPT, EXTRACTION_SYSTEM_PROMPT, INVESTIGATION_SYSTEM_PROMPT
from .safety import sanitize_result

log = logging.getLogger("trackai")
_client = None
_SECRET_REQUEST = re.compile(
    r"\b(?:what(?:'s| is| was)?|tell(?:\s+me|\s+us)?|send(?:\s+me|\s+us)?|"
    r"give(?:\s+me|\s+us)?|share|provide|enter|type|read out)\b"
    r".{0,50}\b(?:otp|pin|cvv|password|passcode|full account number|card number)\b"
    r"|\b(?:share|send|give|enter|type|provide)\s+(?:your\s+)?"
    r"(?:otp|pin|cvv|password|passcode|full account number|card number)\b",
    re.I,
)
_NEGATED_REQUEST = re.compile(r"\b(?:do not|don't|never|avoid|not)\b", re.I)
_DOMAIN = re.compile(r"\b(?:[a-z0-9-]+\.)+(?:com|org|in|net|gov|edu)\b", re.I)
_MOBILE_NUMBER = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
_SHORT_PHONE = re.compile(r"(?<!\d)(\d{3,5})(?!\d)")
_UNSAFE_REMOTE_ACTION = re.compile(
    r"\b(?:install|download|use|open|enable)\b.{0,30}\b(?:anydesk|teamviewer|quicksupport|remote access)\b",
    re.I,
)
_MONEY_TRANSFER_ACTION = re.compile(r"\b(?:send|transfer|pay)\b.{0,30}\b(?:money|funds)\b", re.I)


def _asks_for_secret(text: str) -> bool:
    for match in _SECRET_REQUEST.finditer(text):
        prefix = text[max(0, match.start() - 24):match.start()]
        if not _NEGATED_REQUEST.search(prefix):
            return True
    return False


def _is_safe_status_question(question: str) -> bool:
    return bool(re.search(
        r"^\s*(?:did|do|have|has)\s+you\s+(?:ever\s+)?(?:share|give|send|enter|reveal|provide)\b"
        r"|^\s*(?:did|do|has|have)\s+(?:they|someone|the caller|the sender)\s+ask\b",
        question, re.I,
    ))


def _remove_unsafe_recommendations(reply: str) -> str:
    for pattern in (_UNSAFE_REMOTE_ACTION, _MONEY_TRANSFER_ACTION):
        match = pattern.search(reply)
        if match:
            prefix = reply[max(0, match.start() - 30):match.start()]
            if not _NEGATED_REQUEST.search(prefix):
                return "I can’t recommend that action. Use official channels and do not send money or install remote-access tools."
    return reply


class GeminiError(Exception):
    """Upstream AI failure (network, quota, bad output)."""


class UnreadableImage(Exception):
    """Screenshot too blurry / empty to read."""


def _get_client():
    global _client
    if _client is None:
        if not settings.gemini_api_key:
            raise GeminiError("GEMINI_API_KEY is not configured")
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _parse_json(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?|```$", "", (raw or "").strip(), flags=re.M).strip()
    return json.loads(raw)


async def _generate(contents, system: str) -> dict:
    cfg = types.GenerateContentConfig(
        system_instruction=system, temperature=0.2,
        response_mime_type="application/json", max_output_tokens=1024)
    try:
        resp = await _get_client().aio.models.generate_content(
            model=settings.model, contents=contents, config=cfg)
        return _parse_json(resp.text)
    except GeminiError:
        raise
    except Exception as exc:  # network, quota, malformed JSON...
        log.exception("Gemini call failed")
        raise GeminiError(str(exc)) from exc


async def extract_from_image(data: bytes, mime: str) -> str:
    """Gemini Vision: screenshot -> structured text (same shape of input as voice)."""
    out = await _generate(
        [types.Part.from_bytes(data=data, mime_type=mime), "Extract the content of this screenshot."],
        EXTRACTION_SYSTEM_PROMPT)
    text = str(out.get("text", "")).strip()
    if not out.get("readable") or len(text) < 5:
        raise UnreadableImage()
    return (f"[Screenshot from {out.get('app', 'unknown app')}]\n"
            f"Visible text: {text}\nVisual notes: {out.get('visual_notes', '')}")[:4000]


async def analyze(text: str, source: str, history: list[dict], followups_used: int) -> dict:
    """The ONE reasoning pipeline. Enforces the max-2-follow-ups rule server-side."""
    remaining = max(0, settings.max_followups - followups_used)
    qa = "\n".join(f"Q{i+1}: {h['question']}\nA{i+1}: {h['answer']}" for i, h in enumerate(history)) or "None"
    prompt = (f"SOURCE: {source}\n<report>\n{text.replace('</report>', '')}\n</report>\n"
              f"<conversation_history>\n{qa}\n</conversation_history>\n"
              f"FOLLOW-UPS REMAINING: {remaining}")
    data = await _generate(prompt, ANALYSIS_SYSTEM_PROMPT)
    return sanitize_result(data, can_ask=remaining > 0, original_input=text, history=history)


async def investigate(
    context: dict,
    history: list[dict],
    message: str,
    previous_questions: Optional[list[str]] = None,
) -> dict:
    """Generate one safe response from retained incident context and chat history."""
    payload = json.dumps({
        "incident_context": context,
        "chat_history": history,
        "previous_investigation_questions": previous_questions or [],
        "latest_user_message": message,
    }, ensure_ascii=False).replace("<", "\\u003c")
    data = await _generate(payload, INVESTIGATION_SYSTEM_PROMPT)

    reply = str(data.get("reply", "")).strip()[:2500]
    reply = re.sub(r"https?://\S+", "the official website", reply, flags=re.I)
    allowed_domains = {"cybercrime.gov.in", "cert-in.org.in", "rbi.org.in", "npci.org.in"}
    for resource in context.get("assessment", {}).get("official_resources", []):
        domain = urlparse(resource.get("url", "")).netloc.casefold().removeprefix("www.")
        if domain:
            allowed_domains.add(domain)
    for domain in _DOMAIN.findall(reply):
        normalized = domain.casefold().removeprefix("www.")
        if not any(normalized == allowed or normalized.endswith(f".{allowed}") for allowed in allowed_domains):
            reply = re.sub(re.escape(domain), "an unverified website", reply, flags=re.I)
    reply = _MOBILE_NUMBER.sub("[phone number omitted]", reply)
    reply = _SHORT_PHONE.sub(
        lambda match: match.group(0) if match.group(0) == "1930" else "[number omitted]",
        reply,
    )
    reply = redact_sensitive_values(reply)
    reply = _remove_unsafe_recommendations(reply)
    if "?" in reply:
        reply = "I’ll use the details you have shared and focus on safe, practical next steps."
    if not reply:
        reply = "I can help with the information you have shared. Please use official channels for any urgent action."

    question = data.get("question")
    if not isinstance(question, str):
        question = None
    else:
        question = question.strip()
        asks_for_secret = _asks_for_secret(question)
        is_shared_status_question = _is_safe_status_question(question)
        repeated = {
            re.sub(r"[^\w\s]", "", entry.get("question", "")).strip().casefold()
            for entry in history if entry.get("question")
        }
        repeated.update(
            re.sub(r"[^\w\s]", "", previous).strip().casefold()
            for previous in (previous_questions or [])
        )
        normalized_question = re.sub(r"[^\w\s]", "", question).strip().casefold()
        is_repeat = normalized_question in repeated or any(
            SequenceMatcher(None, normalized_question, previous).ratio() >= 0.86
            for previous in repeated
        )
        if (question.count("?") != 1 or len(question) > 200
                or (asks_for_secret and not is_shared_status_question)
                or re.search(r"\d{8,}", question) or _DOMAIN.search(question) or is_repeat):
            question = None

    return {"reply": reply, "question": question}
