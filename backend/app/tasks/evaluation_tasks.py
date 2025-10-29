from celery import Celery
from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND
from app.utils.pdf_processor import PDFProcessor
from app.dl_models.ocr_model import OCRModel as OCRProcessor
from app.utils.semantic_evaluator import SemanticEvaluator
from app.models.mongodb import StudentAnswerCollection, ExamMetadataCollection, ExamPaperCollection, AnswerValidation
# Import tasks from other modules to make them available to this worker
from app.tasks.answer_key_processing import process_answer_key, process_answer_script
import os
import tempfile
from typing import Dict, Any
import logging
import uuid

logger = logging.getLogger(__name__)

celery_app = Celery('exam_correction')
celery_app.conf.broker_url = CELERY_BROKER_URL
celery_app.conf.result_backend = CELERY_RESULT_BACKEND

@celery_app.task
def process_exam_paper(pdf_path: str, exam_paper_id: str, questions_: Dict[str, Any]) -> Dict[str, Any]:
    """
    Celery task to process an entire exam paper with proper validation
    """
    try:
        # Initialize processors
        pdf_processor = PDFProcessor()
        ocr_processor = OCRProcessor()
        semantic_evaluator = SemanticEvaluator(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL", "qwen/qwen-2-7b-vision")
        )
        
        # Get database collections
        exam_paper_db = ExamPaperCollection()
        student_answer_db = StudentAnswerCollection()
        exam_metadata_db = ExamMetadataCollection()
        answer_validation = AnswerValidation()
        
        # Generate unique student ID (in production, this would come from metadata)
        student_id = f"student_{uuid.uuid4().hex[:8]}"
        
        # Convert PDF to images
        images = pdf_processor.pdf_to_images(pdf_path)
        
        # Save exam metadata
        exam_metadata_db.save_exam_metadata(exam_paper_id, {
            "exam_title": f"Exam {exam_paper_id}",
            "total_questions": len(questions_),
            "questions": list(questions_.values())
        })
        
        # Process each page and extract answer regions
        all_extracted_answers = []
        
        for page_idx, page_image in enumerate(images):
            # Preprocess page
            preprocessed_page = pdf_processor.preprocess_image(page_image)
            
            # Extract answer regions (this handles unordered questions)
            answer_regions = pdf_processor.extract_answer_regions(preprocessed_page)
            
            for region_idx, region in enumerate(answer_regions):
                # Extract text using OCR
                ocr_result = ocr_processor.extract_text_with_confidence(region["image"])
                
                all_extracted_answers.append({
                    "extracted_text": ocr_result['text'],
                    "confidence": ocr_result.get('confidence', 0.0),
                    "question_identifier": f"Question_{page_idx}_{region_idx}",  # Will be matched later
                    "position": region["position"],
                    "page_index": page_idx,
                    "region_index": region_idx
                })
        
        # Validate OCR confidence
        ocr_valid, ocr_errors, ocr_warnings = answer_validation.validate_ocr_confidence(all_extracted_answers)
        
        if not ocr_valid:
            logger.warning(f"OCR validation failed with errors: {ocr_errors}")
        
        # Match answers to expected questions
        matched_answers = answer_validation.question_matcher.match_answers_to_questions(
            all_extracted_answers, questions_
        )

        # Evaluate each matched answer
        total_score = 0
        processed_questions = 0

        for question_num, answer_info in matched_answers.items():
            if str(question_num) not in questions_:
                continue  # Skip if question doesn't exist in expected questions

            question_data = questions_[str(question_num)]
            
            # Evaluate the answer
            evaluation_result = semantic_evaluator.evaluate_answer(
                student_answer=answer_info['extracted_text'],
                model_answer=question_data.get('model_answer', ''),
                question=question_data.get('question', ''),
                max_score=question_data.get('max_score', 10)
            )
            
            # Prepare answer data for MongoDB
            answer_data = {
                "question_text": question_data.get('question', ''),
                "student_answer": answer_info['extracted_text'],
                "extracted_text": answer_info['extracted_text'],
                "extracted_text_confidence": answer_info.get('confidence', 0.0),
                "model_answer": question_data.get('model_answer', ''),
                "ai_evaluation": evaluation_result,
                "teacher_override": {},
                "final_score": evaluation_result['final_score'],
                "max_score": question_data.get('max_score', 10)
            }
            
            # Save to MongoDB
            student_answer_db.save_student_answer(
                exam_paper_id=exam_paper_id,
                student_id=student_id,
                question_number=question_num,
                answer_data=answer_data
            )
            
            total_score += evaluation_result['final_score']
            processed_questions += 1
        
        # Perform comprehensive validation
        validation_results = answer_validation.validate_answer_sheet(
            exam_paper_id,
            all_extracted_answers,
            questions_
        )
        
        # Update exam paper status and total score
        exam_paper_db.update_exam_status(
            exam_paper_id=exam_paper_id,
            status="completed",
            total_questions=processed_questions,
            total_score=total_score,
            validation_results=validation_results
        )
        
        # Save validation results
        student_answer_db.save_validation_results(
            exam_paper_id=exam_paper_id,
            student_id=student_id,
            validation_results=validation_results
        )
        
        return {
            'status': 'completed',
            'student_id': student_id,
            'total_score': total_score,
            'processed_questions': processed_questions,
            'exam_paper_id': exam_paper_id,
            'validation_results': validation_results
        }
        
    except Exception as e:
        logger.error(f"Error processing exam paper {exam_paper_id}: {str(e)}")
        # Update exam paper status to failed
        try:
            exam_paper_db = ExamPaperCollection()
            exam_paper_db.update_exam_status(
                exam_paper_id=exam_paper_id,
                status="failed"
            )
        except:
            pass  # Ignore error in updating status
        
        return {
            'status': 'failed',
            'error': str(e),
            'exam_paper_id': exam_paper_id
        }
