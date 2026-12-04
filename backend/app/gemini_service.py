"""Gemini access. Screenshot and voice converge on ONE analyze() pipeline."""
import json
import logging
import re

from google import genai
from google.genai import types

from .config import settings
from .prompts import ANALYSIS_SYSTEM_PROMPT, EXTRACTION_SYSTEM_PROMPT
from .safety import sanitize_result

log = logging.getLogger("trackai")
_client = None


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
