from pydantic import BaseModel
from typing import Dict, List, Optional
from datetime import datetime

class QuestionData(BaseModel):
    model_config = {'protected_namespaces': ()}

    question: str
    model_answer: str
    max_score: float

# Legacy schema for backward compatibility
class ExamUpload(BaseModel):
    questions: Dict[str, QuestionData]

# New schemas for dual PDF processing
class AnswerKeyUpload(BaseModel):
    """Upload answer key PDF containing questions and model answers"""
    title: str
    subject: Optional[str] = None
    exam_type: Optional[str] = None
    difficulty_level: Optional[str] = None

class AnswerScriptUpload(BaseModel):
    """Upload answer script PDF containing student answers"""
    answer_key_id: str  # Reference to the uploaded answer key
    student_id: Optional[str] = None
    student_name: Optional[str] = None

class ProcessingRequest(BaseModel):
    """Request to start processing answer script against answer key"""
    answer_script_id: str

class DatasetEntry(BaseModel):
    """Entry in the training dataset"""
    model_config = {'protected_namespaces': ()}

    exam_title: str
    question_text: str
    model_answer: str
    student_answer: str
    ocr_confidence: float
    ai_evaluation: Dict
    teacher_override: Optional[Dict] = None
    final_score: float
    processing_date: datetime
    quality_rating: float  # 0-1, based on validation accuracy

class FineTuningHistory(BaseModel):
    """Track fine-tuning sessions"""
    model_config = {'protected_namespaces': ()}

    model_type: str  # "ocr" or "evaluation"
    dataset_size: int
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str  # "running", "completed", "failed"
    metrics_before: Dict
    metrics_after: Optional[Dict] = None
    error_message: Optional[str] = None

class OverrideData(BaseModel):
    score: float
    feedback: Optional[str] = None

class ValidationResponse(BaseModel):
    is_valid: bool
    message: str
    errors: List[str] = []
    warnings: List[str] = []
    details: Optional[Dict] = None
