"""Request / response contracts shared with the frontend."""
from typing import Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=3, max_length=4000)
    source: Literal["voice", "screenshot"]


class FollowUpAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)
    followupNumber: int = Field(ge=1, le=2)

    @field_validator("answer")
    @classmethod
    def answer_must_not_be_blank(cls, value: str) -> str:
        answer = value.strip()
        if not answer:
            raise ValueError("Answer cannot be blank.")
        return answer


class FollowUpResponse(BaseModel):
    type: Literal["followup"]
    conversationId: str
    followupNumber: int = Field(ge=1, le=2)
    question: str
    userLanguage: Literal["Hindi", "English", "Hinglish"] = "English"
    speechLanguage: Literal["hi-IN", "en-IN"] = "en-IN"


class OfficialResource(BaseModel):
    title: str
    url: str


class TimelineEvent(BaseModel):
    timestamp: str
    title: str
    detail: str


class FinalResponse(BaseModel):
    type: Literal["final"]
    conversationId: str
    classification: Literal["SCAM", "LOOKS SAFE", "NOT SURE"]
    confidence: int = Field(ge=0, le=100)
    reason: str
    actions: list[str] = Field(default_factory=list)
    officialResources: list[OfficialResource] = Field(default_factory=list)
    followupsUsed: int = Field(ge=0, le=2)
    timeline: list[TimelineEvent] = Field(default_factory=list)
    userLanguage: Literal["Hindi", "English", "Hinglish"] = "English"
    speechLanguage: Literal["hi-IN", "en-IN"] = "en-IN"
    spokenSummary: str = ""


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        message = value.strip()
        if not message:
            raise ValueError("Message cannot be blank.")
        return message


class ChatResponse(BaseModel):
    reply: str
    question: Optional[str] = None
    report: Optional[dict] = None
    timeline: list[TimelineEvent] = Field(default_factory=list)


AnalyzeResponse = Union[FollowUpResponse, FinalResponse]
