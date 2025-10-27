from celery import Celery
from app.utils.answer_key_processor import AnswerKeyProcessor
from app.models.mongodb import AnswerKeyCollection, DatasetCollection
from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND
import logging

logger = logging.getLogger(__name__)

celery_app = Celery('answer_key_processing')
celery_app.conf.broker_url = CELERY_BROKER_URL
celery_app.conf.result_backend = CELERY_RESULT_BACKEND

def _build_answer_key_context(expected_questions: dict) -> str:
    """
    Build a comprehensive context string from all questions and answers in the answer key
    """
    context_parts = []
    for q_num, q_data in expected_questions.items():
        question_text = q_data.get('question_text', '')
        answer_text = q_data.get('answer_text', '')
        if question_text or answer_text:
            context_parts.append(f"Q{q_num}: {question_text} Answer: {answer_text}")

    # Join all questions and answers into a single context string
    full_context = " | ".join(context_parts)

    # Limit context length to avoid token limits (keep under 2000 characters)
    if len(full_context) > 2000:
        full_context = full_context[:2000] + "..."

    return full_context

def _calculate_quality_rating(evaluation_result, ocr_confidence):
    """
    Calculate quality rating for training data based on evaluation confidence and OCR accuracy
    """
    # Simple heuristic: higher confidence in evaluation and OCR = higher quality
    evaluation_confidence = evaluation_result.get("semantic_similarity", 0)
    ocr_factor = ocr_confidence / 10  # Normalize to 0-1 scale
    quality = ((evaluation_confidence + ocr_factor) / 2)
    return min(max(quality, 0.0), 1.0)  # Clamp to 0-1 range

@celery_app.task
def process_answer_key(pdf_path: str, answer_key_id: str) -> dict:
    """
    Celery task to process an answer key PDF and extract questions/answers
    """
    try:
        # Initialize processor
        answer_key_processor = AnswerKeyProcessor()

        logger.info(f"Starting processing of answer key: {answer_key_id}")

        # Process the answer key PDF
        questions = answer_key_processor.process_answer_key(pdf_path)

        # Validate extracted questions
        validation = answer_key_processor.validate_answer_key(questions)

        if not validation["is_valid"]:
            logger.error(f"Answer key validation failed: {validation['errors']}")
            raise ValueError(f"Invalid answer key: {validation['errors']}")

        logger.info(f"Successfully extracted {len(questions)} questions from answer key")

        # Update database with processed questions
        answer_key_db = AnswerKeyCollection()
        answer_key_db.update_answer_key_status(answer_key_id, "processed", questions)

        logger.info(f"Answer key processing completed: {answer_key_id}")

        return {
            "answer_key_id": answer_key_id,
            "status": "processed",
            "questions_extracted": len(questions),
            "validation": validation,
            "questions": questions
        }

    except Exception as e:
        logger.error(f"Error processing answer key {answer_key_id}: {str(e)}")

        # Update database with failure
        try:
            answer_key_db = AnswerKeyCollection()
            answer_key_db.update_answer_key_status(answer_key_id, "failed")
        except:
            pass  # Ignore errors in updating status

        raise e

@celery_app.task
def process_answer_script(pdf_path: str, script_id: str, answer_key_id: str, processed_by: str) -> dict:
    """
    Celery task to process an answer script PDF and evaluate against answer key
    """
    try:
        from app.utils.pdf_processor import PDFProcessor
        from app.utils.semantic_evaluator import SemanticEvaluator
        from app.models.mongodb import AnswerScriptCollection, AnswerKeyCollection, DatasetCollection
        from datetime import datetime

        logger.info(f"Starting processing of answer script: {script_id} against key: {answer_key_id}")

        # Get answer key data
        answer_key_db = AnswerKeyCollection()
        answer_key = answer_key_db.get_answer_key(answer_key_id)
        if not answer_key or answer_key.get("status") != "processed":
            raise ValueError("Answer key not properly processed")

        expected_questions = {
            str(q["question_number"]): q for q in answer_key.get("questions", [])
        }

        # Initialize processors
        pdf_processor = PDFProcessor()
        ocr_model = __import__('app.dl_models.ocr_model', fromlist=['OCRModel']).OCRModel()
        semantic_evaluator = SemanticEvaluator(
            api_key=__import__('os').os.getenv("OPENROUTER_API_KEY"),
            model=__import__('os').os.getenv("OPENROUTER_MODEL", "qwen/qwen-2-7b-vision")
        )

        # Convert PDF to images
        images = pdf_processor.pdf_to_images(pdf_path)

        extracted_answers = []
        dataset_entries = []

        # Process each page
        for page_idx, page_image in enumerate(images):
            # Preprocess page
            preprocessed_page = pdf_processor.preprocess_image(page_image)

            # Extract answer regions
            answer_regions = pdf_processor.extract_answer_regions(preprocessed_page)

            for region_idx, region in enumerate(answer_regions):
                # Extract text using OCR
                ocr_result = ocr_model.extract_text_with_confidence(region["image"])

                extracted_answers.append({
                    "extracted_text": ocr_result["text"],
                    "confidence": ocr_result.get("confidence", 0.0),
                    "question_identifier": f"Page_{page_idx}_Region_{region_idx}",
                    "position": region["position"]
                })

        logger.info(f"Extracted {len(extracted_answers)} answer regions from script")

        # Match answers to questions using content similarity
        from app.models.mongodb import QuestionMatcher
        question_matcher = QuestionMatcher()
        matched_answers = question_matcher.match_answers_to_questions(extracted_answers, expected_questions)

        # Build full answer key context for enhanced evaluation
        answer_key_context = _build_answer_key_context(expected_questions)

        # Evaluate each matched answer
        evaluated_results = []
        total_score = 0

        for question_num, answer_info in matched_answers.items():
            if str(question_num) not in expected_questions:
                continue

            question_data = expected_questions[str(question_num)]

            # Evaluate the answer with full answer key context for enhanced evaluation
            evaluation_result = semantic_evaluator.evaluate_answer(
                student_answer=answer_info['extracted_text'],
                model_answer=question_data.get('answer_text', ''),
                question=question_data.get('question_text', ''),
                max_score=float(question_data.get('max_score', 10.0)),
                answer_key_context=answer_key_context
            )

            result_entry = {
                "question_number": question_num,
                "student_answer": answer_info['extracted_text'],
                "extracted_text_confidence": answer_info.get('confidence', 0.0),
                "model_answer": question_data.get('answer_text', ''),
                "question_text": question_data.get('question_text', ''),
                "ai_evaluation": evaluation_result,
                "final_score": evaluation_result.get("final_score", 0),
                "max_score": float(question_data.get('max_score', 10.0)),
                "teacher_override": {},
                "matched_by": answer_info.get('matched_by', 'unknown'),
                "processing_date": datetime.utcnow()
            }

            evaluated_results.append(result_entry)
            total_score += evaluation_result.get("final_score", 0)

            # Add to training dataset
            dataset_entries.append({
                "exam_title": answer_key.get("metadata", {}).get("title", "Unknown Exam"),
                "question_text": question_data.get('question_text', ''),
                "model_answer": question_data.get('answer_text', ''),
                "student_answer": answer_info['extracted_text'],
                "ocr_confidence": answer_info.get('confidence', 0.0),
                "ai_evaluation": evaluation_result,
                "final_score": evaluation_result.get("final_score", 0),
                "processing_date": datetime.utcnow(),
                "data_type": "evaluation",  # This is evaluation data
                "quality_rating": _calculate_quality_rating(evaluation_result, answer_info.get('confidence', 0.0)),
                "source": "processed_script"
            })

        # Save results to database
        answer_script_db = AnswerScriptCollection()
        evaluation_summary = {
            "total_questions": len(evaluated_results),
            "total_score": total_score,
            "average_score_per_question": total_score / len(evaluated_results) if evaluated_results else 0,
            "evaluation_date": datetime.utcnow(),
            "processed_by": processed_by
        }

        answer_script_db.update_answer_script_status(
            script_id,
            "processed",
            evaluated_results,
            evaluation_summary
        )

        # Add evaluation data to training dataset
        dataset_db = DatasetCollection()
        for entry in dataset_entries:
            dataset_db.add_entry(entry)

        logger.info(f"Answer script processing completed: {script_id} with {len(evaluated_results)} evaluations")

        return {
            "script_id": script_id,
            "status": "processed",
            "questions_evaluated": len(evaluated_results),
            "total_score": total_score,
            "results": evaluated_results,
            "dataset_entries_added": len(dataset_entries)
        }

    except Exception as e:
        logger.error(f"Error processing answer script {script_id}: {str(e)}")

        # Update database with failure
        try:
            answer_script_db = AnswerScriptCollection()
            answer_script_db.update_answer_script_status(script_id, "failed")
        except:
            pass

        raise e

    def _build_answer_key_context(self, expected_questions: dict) -> str:
        """
        Build a comprehensive context string from all questions and answers in the answer key
        """
        context_parts = []
        for q_num, q_data in expected_questions.items():
            question_text = q_data.get('question_text', '')
            answer_text = q_data.get('answer_text', '')
            if question_text or answer_text:
                context_parts.append(f"Q{q_num}: {question_text} Answer: {answer_text}")

        # Join all questions and answers into a single context string
        full_context = " | ".join(context_parts)

        # Limit context length to avoid token limits (keep under 2000 characters)
        if len(full_context) > 2000:
            full_context = full_context[:2000] + "..."

        return full_context

    def _calculate_quality_rating(self, evaluation_result, ocr_confidence):
        """
        Calculate quality rating for training data based on evaluation confidence and OCR accuracy
        """
        # Simple heuristic: higher confidence in evaluation and OCR = higher quality
        evaluation_confidence = evaluation_result.get("semantic_similarity", 0)
        ocr_factor = ocr_confidence / 10  # Normalize to 0-1 scale
        quality = ((evaluation_confidence + ocr_factor) / 2)
        return min(max(quality, 0.0), 1.0)  # Clamp to 0-1 range
