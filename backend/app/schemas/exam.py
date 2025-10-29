from pydantic import BaseModel
from typing import Optional

class UploadAndProcessRequest(BaseModel):
    """Combined upload and process request"""
    title: Optional[str] = "Untitled Exam"
    subject: Optional[str] = None
    student_id: Optional[str] = None
    student_name: Optional[str] = None

class OverrideData(BaseModel):
    score: float
    feedback: Optional[str] = None
