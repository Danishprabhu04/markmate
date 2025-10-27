from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.models.mongodb import (
    ExamPaperCollection, StudentAnswerCollection, ExamMetadataCollection,
    AnnotationCollection, AnswerValidation, AnswerKeyCollection,
    AnswerScriptCollection, DatasetCollection
)
from app.tasks.evaluation_tasks import process_exam_paper
from app.tasks.answer_key_processing import process_answer_script
from app.config import UPLOAD_FOLDER
from app.schemas.exam import (
    ExamUpload, OverrideData, ValidationResponse, AnswerKeyUpload,
    AnswerScriptUpload, ProcessingRequest
)
from app.utils.auth import verify_token
from app.utils.answer_key_processor import AnswerKeyProcessor
from app.utils.fine_tuning_service import FineTuningService
from app.tasks.answer_key_processing import process_answer_key
import os
import uuid
from typing import Dict, Any, List
from datetime import datetime
from bson import ObjectId

router = APIRouter()
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token_data = verify_token(credentials.credentials)
    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token_data

@router.post("/upload")
async def upload_exam_paper(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload exam paper PDF for processing
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Create upload directory if it doesn't exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Create database record
    exam_paper_db = ExamPaperCollection()
    exam_paper = exam_paper_db.create_exam_paper(
        filename=unique_filename,
        original_filename=file.filename,
        uploaded_by=current_user["username"]
    )
    
    return {
        "exam_paper_id": exam_paper["_id"],
        "filename": exam_paper["filename"],
        "status": exam_paper["status"]
    }

@router.post("/process/{exam_paper_id}")
async def start_processing(
    exam_paper_id: str,
    exam_data: ExamUpload,
    current_user: dict = Depends(get_current_user)
):
    """
    Start processing an uploaded exam paper
    """
    exam_paper_db = ExamPaperCollection()
    exam_paper = exam_paper_db.get_exam_paper(exam_paper_id)
    
    if not exam_paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")
    
    if exam_paper["status"] != "uploaded":
        raise HTTPException(status_code=400, detail="Exam paper is not in uploaded status")
    
    # Validate questions data
    metadata_db = ExamMetadataCollection()
    is_valid, errors = metadata_db.validate_questions(list(exam_data.questions.values()))
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid questions: {errors}")
    
    # Update status
    exam_paper_db.update_exam_status(exam_paper_id, "processing")
    
    # Start background task
    file_path = os.path.join(UPLOAD_FOLDER, exam_paper["filename"])
    task = process_exam_paper.delay(file_path, exam_paper_id, exam_data.questions)
    
    return {
        "exam_paper_id": exam_paper_id,
        "task_id": task.id,
        "status": "processing started"
    }

@router.get("/results/{exam_paper_id}/student/{student_id}")
async def get_student_results(
    exam_paper_id: str,
    student_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get processing results for a specific student in an exam
    """
    student_answer_db = StudentAnswerCollection()
    exam_metadata_db = ExamMetadataCollection()
    
    # Get student answers
    student_answers = student_answer_db.get_student_answers(exam_paper_id, student_id)
    
    if not student_answers:
        raise HTTPException(status_code=404, detail="Student answers not found")
    
    # Get exam metadata
    exam_metadata = exam_metadata_db.get_exam_metadata(exam_paper_id)
    
    return {
        "exam_paper_id": exam_paper_id,
        "student_id": student_id,
        "exam_metadata": exam_metadata,
        "answers": student_answers
    }

@router.get("/results/{exam_paper_id}/all-students")
async def get_all_student_results(
    exam_paper_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get processing results for all students in an exam
    """
    student_answer_db = StudentAnswerCollection()
    
    # Get all student answers for this exam
    all_answers = student_answer_db.get_all_student_answers(exam_paper_id)
    
    # Group by student
    students_results = {}
    for answer in all_answers:
        student_id = answer['student_id']
        if student_id not in students_results:
            students_results[student_id] = []
        students_results[student_id].append(answer)
    
    return {
        "exam_paper_id": exam_paper_id,
        "total_students": len(students_results),
        "students_results": students_results
    }

@router.put("/override/{exam_paper_id}/student/{student_id}/question/{question_number}")
async def override_score(
    exam_paper_id: str,
    student_id: str,
    question_number: int,
    override_data: OverrideData,
    current_user: dict = Depends(get_current_user)
):
    """
    Override AI suggested score with teacher's score
    """
    student_answer_db = StudentAnswerCollection()
    annotation_db = AnnotationCollection()
    
    # Update the student answer in MongoDB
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
        exam_paper_id=exam_paper_id,
        student_id=student_id,
        question_number=question_number,
        update_data=override_update
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Student answer not found")
    
    # Save annotation
    annotation_db.save_annotation(
        exam_paper_id=exam_paper_id,
        student_id=student_id,
        question_number=question_number,
        teacher_id=current_user["username"],
        annotation_data={
            "override_score": override_data.score,
            "feedback": override_data.feedback
        }
    )
    
    return {
        "question_number": question_number,
        "overridden_score": override_data.score,
        "feedback": override_data.feedback
    }

@router.get("/validate/{exam_paper_id}")
async def validate_exam(
    exam_paper_id: str,
    current_user: dict = Depends(get_current_user)
) -> ValidationResponse:
    """
    Validate exam data and return validation results
    """
    student_answer_db = StudentAnswerCollection()
    
    # Get validation results
    validation_result = student_answer_db.get_validation_results(exam_paper_id, "all")  # This would need to be adjusted
    
    if not validation_result:
        return ValidationResponse(
            is_valid=False,
            message="No validation results found for this exam",
            errors=["No validation results found"]
        )
    
    return ValidationResponse(
        is_valid=validation_result.get("is_valid", False),
        message="Validation completed successfully",
        errors=validation_result.get("errors", []),
        warnings=validation_result.get("warnings", []),
        details=validation_result
    )

@router.get("/detailed-validation/{exam_paper_id}")
async def get_detailed_validation(
    exam_paper_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get detailed validation results for an exam paper
    """
    student_answer_db = StudentAnswerCollection()
    exam_metadata_db = ExamMetadataCollection()
    
    # Get exam metadata
    exam_metadata = exam_metadata_db.get_exam_metadata(exam_paper_id)
    if not exam_metadata:
        raise HTTPException(status_code=404, detail="Exam metadata not found")
    
    # Get all student answers
    all_answers = student_answer_db.get_all_student_answers(exam_paper_id)
    
    if not all_answers:
        raise HTTPException(status_code=404, detail="No answers found for this exam")
    
    # Perform detailed validation
    validation = AnswerValidation()
    expected_questions = {str(q.get("question_number", i+1)): q for i, q in enumerate(exam_metadata.get("questions", []))}
    
    # Group answers by student
    students_answers = {}
    for answer in all_answers:
        student_id = answer['student_id']
        if student_id not in students_answers:
            students_answers[student_id] = []
        students_answers[student_id].append(answer)
    
    detailed_results = {
        "exam_paper_id": exam_paper_id,
        "total_students": len(students_answers),
        "total_questions": len(expected_questions),
        "students_validation": {}
    }
    
    # Validate each student's answers
    for student_id, answers in students_answers.items():
        student_validation = validation.validate_answer_sheet(
            exam_paper_id,
            [
                {
                    "extracted_text": answer["student_answer"],
                    "confidence": answer["extracted_text_confidence"],
                    "question_identifier": f"Question {answer['question_number']}"
                }
                for answer in answers
            ],
            expected_questions
        )
        detailed_results["students_validation"][student_id] = student_validation
    
    return detailed_results

@router.get("/validation-summary/{exam_paper_id}")
async def get_validation_summary(
    exam_paper_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get validation summary for an exam paper
    """
    student_answer_db = StudentAnswerCollection()
    exam_metadata_db = ExamMetadataCollection()
    
    # Get exam metadata
    exam_metadata = exam_metadata_db.get_exam_metadata(exam_paper_id)
    if not exam_metadata:
        raise HTTPException(status_code=404, detail="Exam metadata not found")
    
    # Get all student answers
    all_answers = student_answer_db.get_all_student_answers(exam_paper_id)
    
    if not all_answers:
        return {
            "exam_paper_id": exam_paper_id,
            "validation_summary": {
                "total_students": 0,
                "total_questions": len(exam_metadata.get("questions", [])),
                "overall_pass_rate": 0,
                "average_score": 0,
                "min_score": 0,
                "max_score": 0,
                "validation_issues": []
            }
        }
    
    # Calculate summary statistics
    student_scores = {}
    for answer in all_answers:
        student_id = answer['student_id']
        if student_id not in student_scores:
            student_scores[student_id] = 0
        student_scores[student_id] += answer['final_score']
    
    scores_list = list(student_scores.values())
    if scores_list:
        avg_score = sum(scores_list) / len(scores_list)
        min_score = min(scores_list)
        max_score = max(scores_list)
        pass_rate = sum(1 for score in scores_list if score >= 0.5 * answer.get('max_score', 10)) / len(scores_list) * 100
    else:
        avg_score = min_score = max_score = pass_rate = 0
    
    return {
        "exam_paper_id": exam_paper_id,
        "validation_summary": {
            "total_students": len(student_scores),
            "total_questions": len(exam_metadata.get("questions", [])),
            "overall_pass_rate": pass_rate,
            "average_score": avg_score,
            "min_score": min_score,
            "max_score": max_score,
            "validation_issues": []
        }
    }

@router.get("/stats/{exam_paper_id}")
async def get_exam_statistics(
    exam_paper_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get exam statistics including average scores, question difficulty, etc.
    """
    student_answer_db = StudentAnswerCollection()
    
    # Get all answers for this exam
    all_answers = student_answer_db.get_all_student_answers(exam_paper_id)
    
    if not all_answers:
        return {"message": "No answers found for this exam"}
    
    # Calculate statistics
    total_students = len(set(answer['student_id'] for answer in all_answers))
    question_stats = {}
    
    for answer in all_answers:
        q_num = answer['question_number']
        if q_num not in question_stats:
            question_stats[q_num] = {
                'total_attempts': 0,
                'total_score': 0,
                'max_score': answer['max_score'],
                'average_score': 0,
                'difficulty_percentage': 0
            }
        
        question_stats[q_num]['total_attempts'] += 1
        question_stats[q_num]['total_score'] += answer['final_score']
    
    # Calculate averages
    for q_num in question_stats:
        stats = question_stats[q_num]
        if stats['total_attempts'] > 0:
            stats['average_score'] = stats['total_score'] / stats['total_attempts']
            stats['difficulty_percentage'] = (stats['average_score'] / stats['max_score']) * 100
    
    # Calculate overall exam statistics
    total_scores = {}
    for answer in all_answers:
        student_id = answer['student_id']
        if student_id not in total_scores:
            total_scores[student_id] = 0
        total_scores[student_id] += answer['final_score']
    
    overall_average = sum(total_scores.values()) / len(total_scores) if total_scores else 0
    
    return {
        "exam_paper_id": exam_paper_id,
        "total_students": total_students,
        "total_questions": len(question_stats),
        "overall_average_score": overall_average,
        "question_statistics": question_stats
    }

# =========================================
# NEW: Answer Key Management Endpoints
# =========================================

@router.post("/answer-key/upload")
async def upload_answer_key(
    file: UploadFile = File(...),
    metadata: AnswerKeyUpload = ...,
    current_user: dict = Depends(get_current_user)
):
    """
    Upload answer key PDF containing questions and correct answers
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Create upload directory if it doesn't exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Generate unique filename
    unique_filename = f"key_{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)

    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    # Create database record
    answer_key_db = AnswerKeyCollection()
    answer_key_metadata = {
        "title": metadata.title,
        "subject": metadata.subject,
        "exam_type": metadata.exam_type,
        "difficulty_level": metadata.difficulty_level
    }
    answer_key = answer_key_db.create_answer_key(
        filename=unique_filename,
        original_filename=file.filename,
        uploaded_by=current_user["username"],
        metadata=answer_key_metadata
    )

    return {
        "answer_key_id": answer_key["_id"],
        "filename": answer_key["filename"],
        "status": answer_key["status"],
        "metadata": answer_key["metadata"]
    }

@router.post("/answer-key/process/{answer_key_id}")
async def process_answer_key(
    answer_key_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Process uploaded answer key PDF to extract questions and answers
    """
    answer_key_db = AnswerKeyCollection()
    answer_key = answer_key_db.get_answer_key(answer_key_id)

    if not answer_key:
        raise HTTPException(status_code=404, detail="Answer key not found")

    if answer_key["status"] != "uploaded":
        raise HTTPException(status_code=400, detail="Answer key is not in uploaded status")

    # Update status to processing
    answer_key_db.update_answer_key_status(answer_key_id, "processing")

    # Start background processing
    file_path = os.path.join(UPLOAD_FOLDER, answer_key["filename"])
    task = process_answer_key.delay(file_path, answer_key_id)

    return {
        "answer_key_id": answer_key_id,
        "task_id": task.id,
        "status": "processing started"
    }

@router.get("/answer-key/{answer_key_id}")
async def get_answer_key_details(
    answer_key_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get answer key details and extracted questions
    """
    answer_key_db = AnswerKeyCollection()
    answer_key = answer_key_db.get_answer_key(answer_key_id)

    if not answer_key:
        raise HTTPException(status_code=404, detail="Answer key not found")

    return answer_key

# =========================================
# NEW: Answer Script Management Endpoints
# =========================================

@router.post("/answer-script/upload")
async def upload_answer_script(
    file: UploadFile = File(...),
    script_data: AnswerScriptUpload = ...,
    current_user: dict = Depends(get_current_user)
):
    """
    Upload answer script PDF for evaluation against answer key
    """
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Verify answer key exists and is processed
    answer_key_db = AnswerKeyCollection()
    answer_key = answer_key_db.get_answer_key(script_data.answer_key_id)
    if not answer_key:
        raise HTTPException(status_code=404, detail="Answer key not found")
    if answer_key["status"] != "processed":
        raise HTTPException(status_code=400, detail="Answer key must be processed first")

    # Create upload directory if it doesn't exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Generate unique filename
    unique_filename = f"script_{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)

    # Save file
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    # Create database record
    answer_script_db = AnswerScriptCollection()
    student_info = {}
    if script_data.student_id:
        student_info["student_id"] = script_data.student_id
    if script_data.student_name:
        student_info["student_name"] = script_data.student_name

    answer_script = answer_script_db.create_answer_script(
        filename=unique_filename,
        original_filename=file.filename,
        uploaded_by=current_user["username"],
        answer_key_id=script_data.answer_key_id,
        student_info=student_info
    )

    return {
        "script_id": answer_script["_id"],
        "filename": answer_script["filename"],
        "answer_key_id": answer_script["answer_key_id"],
        "status": answer_script["status"],
        "student_info": answer_script["student_info"]
    }

@router.post("/answer-script/process")
async def process_answer_script(
    request: ProcessingRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Start processing an answer script against its answer key
    """
    answer_script_db = AnswerScriptCollection()
    answer_key_db = AnswerKeyCollection()

    # Get script details
    script = answer_script_db.get_answer_script(request.answer_script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Answer script not found")

    # Verify answer key is ready
    answer_key = answer_key_db.get_answer_key(script["answer_key_id"])
    if not answer_key or answer_key["status"] != "processed":
        raise HTTPException(status_code=400, detail="Answer key is not properly processed")

    if script["status"] != "uploaded":
        raise HTTPException(status_code=400, detail="Answer script is not in uploaded status")

    # Update status to processing
    answer_script_db.update_answer_script_status(request.answer_script_id, "processing")

    # Start background processing
    script_path = os.path.join(UPLOAD_FOLDER, script["filename"])
    task = process_answer_script.delay(script_path, request.answer_script_id, script["answer_key_id"], current_user["username"])

    return {
        "script_id": request.answer_script_id,
        "task_id": task.id,
        "status": "processing started"
    }

@router.get("/answer-script/{script_id}")
async def get_answer_script_results(
    script_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get processing results for an answer script
    """
    answer_script_db = AnswerScriptCollection()
    script = answer_script_db.get_answer_script(script_id)

    if not script:
        raise HTTPException(status_code=404, detail="Answer script not found")

    return script

# =========================================
# NEW: Continuous Learning Endpoints
# =========================================

@router.post("/fine-tuning/train-ocr")
async def start_ocr_fine_tuning(
    epochs: int = 3,
    current_user: dict = Depends(get_current_user)
):
    """
    Start fine-tuning the OCR model with accumulated training data
    """
    try:
        fine_tuning_service = FineTuningService()

        # Collect training data
        training_data = fine_tuning_service.collect_training_data()

        if len(training_data["ocr_data"]) == 0:
            raise HTTPException(status_code=400, detail="No OCR training data available")

        # Start fine-tuning
        task_id = fine_tuning_service.fine_tune_ocr_model(training_data["ocr_data"], epochs)

        return {
            "task_id": task_id,
            "training_samples": len(training_data["ocr_data"]),
            "epochs": epochs,
            "status": "fine-tuning started"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start fine-tuning: {str(e)}")

@router.post("/fine-tuning/train-evaluation")
async def start_evaluation_enhancement(
    current_user: dict = Depends(get_current_user)
):
    """
    Enhance the evaluation model with teacher feedback patterns
    """
    try:
        fine_tuning_service = FineTuningService()

        # Collect training data
        training_data = fine_tuning_service.collect_training_data()

        if len(training_data["evaluation_data"]) == 0:
            raise HTTPException(status_code=400, detail="No evaluation training data available")

        # Start enhancement
        task_id = fine_tuning_service.enhance_evaluation_model(training_data["evaluation_data"])

        return {
            "task_id": task_id,
            "training_samples": len(training_data["evaluation_data"]),
            "status": "evaluation enhancement started"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start enhancement: {str(e)}")

@router.get("/fine-tuning/status/{task_id}")
async def get_fine_tuning_status(
    task_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Check the status of a fine-tuning task
    """
    fine_tuning_service = FineTuningService()
    status = fine_tuning_service.get_fine_tuning_status(task_id)

    if "error" in status:
        raise HTTPException(status_code=500, detail=status["error"])

    return status

@router.get("/fine-tuning/history")
async def get_fine_tuning_history(
    current_user: dict = Depends(get_current_user)
):
    """
    Get history of fine-tuning sessions
    """
    fine_tuning_db = FineTuningCollection()
    history = fine_tuning_db.get_recent_sessions()
    return {"fine_tuning_sessions": history}

@router.get("/dataset/stats")
async def get_dataset_statistics(
    current_user: dict = Depends(get_current_user)
):
    """
    Get statistics about the training dataset
    """
    dataset_db = DatasetCollection()
    stats = dataset_db.get_dataset_stats()
    return {"dataset_statistics": stats}
