from pydantic import BaseModel
from typing import Dict, List, Optional
from datetime import datetime

class QuestionData(BaseModel):
    model_config = {'protected_namespaces': ()}

    question: str
    model_answer: str
    max_score: float

class ExamUpload(BaseModel):
    questions: Dict[str, QuestionData]

class OverrideData(BaseModel):
    score: float
    feedback: Optional[str] = None

class ValidationResponse(BaseModel):
    is_valid: bool
    message: str
    errors: List[str] = []
    warnings: List[str] = []
    details: Optional[Dict] = None
