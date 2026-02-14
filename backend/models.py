from pydantic import BaseModel
from typing import List, Optional

class TranscriptSegment(BaseModel):
    start_time: float
    end_time: float
    text: str
    speaker: Optional[str] = None

class LocalizedSegment(BaseModel):
    start_time: float
    end_time: float
    original: str
    localized_hindi: str

class EmotionTag(BaseModel):
    start_time: float
    end_time: float
    text: str
    emotion: str
    confidence: float

class ExplanationItem(BaseModel):
    term: str
    explanation: str
    context: str

class ProcessingResult(BaseModel):
    status: str
    filename: str
    duration_seconds: float
    transcript: List[TranscriptSegment]
    localized_hindi: List[LocalizedSegment]
    emotion_tags: List[EmotionTag]
    explanations: List[ExplanationItem]