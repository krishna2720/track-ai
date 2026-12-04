"""Request / response contracts shared with the frontend."""
from typing import Literal, Optional
from pydantic import BaseModel, Field


class QA(BaseModel):
    question: str = Field(max_length=300)
    answer: str = Field(max_length=300)


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=3, max_length=4000)
    source: Literal["voice", "screenshot"]      # only changes a label in the prompt
    history: list[QA] = Field(default_factory=list, max_length=2)


class AnalyzeResponse(BaseModel):
    type: Literal["followup", "final"]
    question: Optional[str] = None
    classification: Optional[Literal["SCAM", "LOOKS SAFE", "NOT SURE"]] = None
    confidence: Optional[int] = None
    reason: Optional[str] = None
    actions: list[str] = Field(default_factory=list)
    followups_used: int = 0
