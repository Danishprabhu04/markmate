from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.models.mongodb import (
    StudentAnswerCollection, AnnotationCollection,
    AnswerKeyCollection, AnswerScriptCollection, ExamPaperCollection,
    ExamMetadataCollection
)
from app.config import UPLOAD_FOLDER
from app.schemas.exam import OverrideData
from app.utils.auth import verify_token
# Lazy imports to prevent middleware corruption
# from app.tasks.answer_key_processing import process_answer_script
# from app.utils.answer_key_processor import AnswerKeyProcessor
import os
import uuid
import logging
from typing import List, Dict
from datetime import datetime

router = APIRouter()
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token_data = verify_token(credentials.credentials)
    if token_data is None:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token_data

# =========================================
# ANSWER KEY MANAGEMENT ENDPOINTS
# =========================================

@router.post("/answer-key/upload")
async def upload_answer_key(
    file: UploadFile = File(...),
    title: str = Form(None),
    subject: str = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload answer key PDF containing questions and correct answers
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Create upload directory if not exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Generate unique filename
    unique_filename = f"key_{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)

    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    try:
        # Use real PDF processing with existing libraries (VLM first, TrOCR fallback, Mistral analysis)
        from app.utils.answer_key_processor import AnswerKeyProcessor

        # Initialize processor with the current model stack
        answer_key_processor = AnswerKeyProcessor()

        logging.info(f"Starting real PDF processing for answer key: {unique_filename}")

        # Process the PDF using VLM → TrOCR → Mistral for question extraction
        questions = answer_key_processor.process_answer_key(file_path)

        # Validate extracted questions
        validation = answer_key_processor.validate_answer_key(questions)

        if not validation["is_valid"]:
            logging.warning(f"Answer key validation failed: {validation['errors']}")
            logging.warning(f"Validation warnings: {validation['warnings']}")
            # Continue anyway if there are warnings but validation passes, raise if critical errors
            if any("Missing question text" in error for error in validation["errors"]):
                raise HTTPException(status_code=422, detail=f"Critical validation errors: {validation['errors']}")

        logging.info(f"Real PDF extraction completed: {len(questions)} questions extracted")

        # Create answer key record with extracted questions
        answer_key_db = AnswerKeyCollection()

        answer_key_metadata = {
            "title": title or "Untitled Answer Key",
            "subject": subject or "",
            "exam_type": "answer_key",
            "difficulty_level": "unknown"
        }

        answer_key = answer_key_db.create_answer_key(
            filename=unique_filename,
            original_filename=file.filename,
            uploaded_by=current_user["username"],
            metadata=answer_key_metadata
        )
        answer_key_id = answer_key["_id"]

        # Update answer key with extracted questions
        processing_stats = {
            "pages_processed": 1,
            "questions_extracted": len(questions),
            "processing_time_seconds": 0
        }
        answer_key_db.update_answer_key_status(answer_key_id, "processed", questions, processing_stats)

        return {
            "answer_key_id": answer_key_id,
            "filename": answer_key["filename"],
            "status": "processed",
            "metadata": answer_key["metadata"],
            "questions_extracted": len(questions),
            "questions": questions  # Include extracted questions in response
        }

    except Exception as e:
        # Clean up files on error
        if os.path.exists(file_path):
            os.remove(file_path)
        logging.error(f"Error processing answer key: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process answer key: {str(e)}")

# =========================================
# STUDENT ANSWER SCRIPT ENDPOINTS
# =========================================

@router.post("/answer-script/upload")
async def upload_answer_script(
    file: UploadFile = File(...),
    answer_key_id: str = Form(...),
    student_id: str = Form(None),
    student_name: str = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload student answer script PDF
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Verify answer key exists and is processed
    answer_key_db = AnswerKeyCollection()
    answer_key = answer_key_db.get_answer_key(answer_key_id)
    if not answer_key:
        raise HTTPException(status_code=404, detail="Answer key not found")
    if answer_key["status"] != "processed":
        raise HTTPException(status_code=400, detail="Answer key must be processed first")

    # Create upload directory if not exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Generate unique filename
    unique_filename = f"script_{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)

    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    try:
        # Create answer script record
        answer_script_db = AnswerScriptCollection()
        student_info = {
            "student_id": student_id or f"student_{uuid.uuid4().hex[:8]}",
            "student_name": student_name or "Anonymous Student"
        }

        answer_script = answer_script_db.create_answer_script(
            filename=unique_filename,
            original_filename=file.filename,
            uploaded_by=current_user["username"],
            answer_key_id=answer_key_id,
            student_info=student_info
        )

        # Debug: Verify the script was created
        script_id = answer_script["_id"]
        verification = answer_script_db.get_answer_script(script_id)
        if not verification:
            logging.error(f"Script creation failed - script not found in DB after creation: {script_id}")
            raise HTTPException(status_code=500, detail="Script creation failed - database inconsistency")

        logging.info(f"Answer script uploaded successfully: ID={script_id}, answer_key_id={answer_key_id}")

        return {
            "script_id": script_id,
            "filename": answer_script["filename"],
            "answer_key_id": answer_script["answer_key_id"],
            "student_info": answer_script["student_info"],
            "status": "uploaded"
        }

    except Exception as e:
        # Clean up files on error
        if os.path.exists(file_path):
            os.remove(file_path)
        logging.error(f"Error uploading answer script: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to upload answer script: {str(e)}")

@router.post("/answer-script/process/{script_id}")
async def process_answer_script_endpoint(
    script_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Process student answer script and evaluate against answer key (handles out-of-order answers and contextual evaluation)
    """
    # Debug logging
    logging.info(f"Processing answer script, script_id: {script_id}")
    logging.info(f"script_id type: {type(script_id)}")

    # Verify script exists and is uploaded
    answer_script_db = AnswerScriptCollection()
    script = answer_script_db.get_answer_script(script_id)
    logging.info(f"Script lookup result: {script is not None}")
    if script:
        logging.info(f"Script status: {script.get('status')}")
        logging.info(f"Script answer_key_id: {script.get('answer_key_id')}")

    if not script:
        logging.error(f"Script not found: {script_id}")
        raise HTTPException(status_code=404, detail=f"Answer script not found: {script_id}")
    if script["status"] != "uploaded":
        logging.error(f"Script status not 'uploaded': {script.get('status')}")
        raise HTTPException(status_code=400, detail=f"Answer script is not in uploaded status. Current status: {script['status']}")

    # Get answer key
    answer_key_db = AnswerKeyCollection()
    answer_key = answer_key_db.get_answer_key(script["answer_key_id"])
    if not answer_key or answer_key["status"] != "processed":
        raise HTTPException(status_code=400, detail="Answer key is not properly processed")

    # Update script status to processing
    answer_script_db.update_answer_script_status(script_id, "processing")

    try:
        # Enable real Celery task processing with VLM → TrOCR → Mistral
        from app.tasks.answer_key_processing import process_answer_script

        # Get the actual file path from the script record
        file_path = os.path.join(UPLOAD_FOLDER, script["filename"])

        # Verify file exists
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail=f"Script file not found: {script['filename']}")

        # Start the Celery task with the complete pipeline
        task = process_answer_script.delay(
            pdf_path=file_path,
            script_id=script_id,
            answer_key_id=script["answer_key_id"],
            processed_by=current_user["username"]
        )

        logging.info(f"Answer script {script_id} queued for processing with VLM→TrOCR→Mistral pipeline. Task ID: {task.id}")

        return {
            "script_id": script_id,
            "task_id": task.id,
            "status": "processing_started",
            "message": "Processing started with complete pipeline: VLM primary → TrOCR fallback → Mistral evaluation",
            "pipeline": "VLM → TrOCR → Mistral"
        }

    except Exception as e:
        # Reset status on error
        answer_script_db.update_answer_script_status(script_id, "uploaded")
        logging.error(f"Error starting answer script processing: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start processing: {str(e)}")

@router.get("/answer-script/{script_id}/results")
async def get_answer_script_results_with_original_text(
    script_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get evaluation results with BOTH original extracted text AND processed answers for validation
    """
    answer_script_db = AnswerScriptCollection()
    answer_key_db = AnswerKeyCollection()
    student_answer_db = StudentAnswerCollection()

    script = answer_script_db.get_answer_script(script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Answer script not found")

    answer_key = answer_key_db.get_answer_key(script["answer_key_id"])
    if not answer_key:
        raise HTTPException(status_code=404, detail="Answer key not found")

    # Get student answers with original extracted text
    student_answers = student_answer_db.get_all_student_answers(script_id)

    return {
        "script_id": script_id,
        "exam_title": answer_key.get("metadata", {}).get("title", "Untitled"),
        "student_info": script["student_info"],
        "status": script["status"],
        "answer_key": {
            "questions": answer_key.get("questions", []),
            "filename": answer_key.get("original_filename")
        },
        "evaluation_summary": script.get("evaluation_summary", {}),
        "results": student_answers,  # Includes both original_text and processed answers
        "validation_ready": True,  # Can compare original vs processed
        "processed_at": script.get("updated_at")
    }



@router.put("/override/{script_id}/question/{question_number}")
async def override_score(
    script_id: str,
    question_number: int,
    override_data: OverrideData,
    current_user: dict = Depends(get_current_user)
):
    """
    Override AI suggested score with teacher's score
    """
    student_answer_db = StudentAnswerCollection()
    annotation_db = AnnotationCollection()

    # Get student's answers for this script
    answers = student_answer_db.get_all_student_answers(script_id)
    student_id = None
    for answer in answers:
        if answer["question_number"] == question_number:
            student_id = answer["student_id"]
            break

    if not student_id:
        raise HTTPException(status_code=404, detail="Question answer not found")

    # Update the student answer
    override_update = {
        "teacher_override": {
            "score": override_data.score,
            "feedback": override_data.feedback,
            "overridden_at": datetime.utcnow(),
            "overridden_by": current_user["username"]
        },
        "final_score": override_data.score,
        "updated_at": datetime.utcnow()
    }

    result = student_answer_db.update_student_answer(
        exam_paper_id=script_id,
        student_id=student_id,
        question_number=question_number,
        update_data=override_update
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Student answer not found")

    # Save annotation
    annotation_db.save_annotation(
        exam_paper_id=script_id,
        student_id=student_id,
        question_number=question_number,
        teacher_id=current_user["username"],
        annotation_data={
            "override_score": override_data.score,
            "feedback": override_data.feedback
        }
    )

    return {
        "script_id": script_id,
        "question_number": question_number,
        "overridden_score": override_data.score,
        "feedback": override_data.feedback
    }

# =========================================
# HELPER METHODS
# =========================================

def _extract_answer_from_context(text: str, question_number: str) -> str:
    """
    Extract answer from context around a question number using lightweight text parsing
    """
    try:
        # Look for answers after the question number
        lines = text.split('\n')
        question_found = False
        for i, line in enumerate(lines):
            line = line.strip()
            if line.startswith(f"{question_number}.") or line.startswith(f"{question_number})") or line.startswith(f"Q{question_number}."):
                question_found = True
                continue

            if question_found:
                # Look for answer patterns in next few lines
                if any(indicator in line.lower() for indicator in ['answer:', 'ans:', 'solution:', 'a)', 'b)', 'c)', 'd)']):
                    return line
                # If it doesn't start with a next question, it might be the answer
                if line and not any(line.startswith(f"{num}.") or line.startswith(f"{num})") for num in range(int(question_number)+1, 20)):
                    if len(line) > 5:  # Reasonable answer length
                        return line[:200]  # Limit answer length

        return "Answer not found"
    except Exception as e:
        return f"Error extracting answer: {str(e)}"
