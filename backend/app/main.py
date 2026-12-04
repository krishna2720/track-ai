"""Track AI API. Two endpoints, one pipeline."""
import logging
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .gemini_service import GeminiError, UnreadableImage, analyze, extract_from_image
from .schemas import AnalyzeRequest, AnalyzeResponse

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Track AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins,
                   allow_methods=["GET", "POST"], allow_headers=["*"])

ALLOWED_IMAGES = {"image/jpeg", "image/png", "image/webp"}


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
        return await analyze(req.text, req.source, [h.model_dump() for h in req.history])
    except GeminiError:
        raise _err(502, "ai_unavailable", "We could not check this right now. Please try again in a moment.")


# Optional single-server deploy: serve the built frontend if present.
_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
