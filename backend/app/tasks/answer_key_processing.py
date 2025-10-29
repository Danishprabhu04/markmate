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

def match_student_text_to_answer_key_questions(student_text_chunks: list, answer_key_questions: dict, semantic_evaluator) -> dict:
    """
    Use AI to intelligently match student extracted text to answer key questions.
    This is the CRITICAL function that understands which student text corresponds to which question.

    Args:
        student_text_chunks: List of text chunks extracted from student PDF
        answer_key_questions: Dict of question_number -> question data from answer key
        semantic_evaluator: AI evaluation model instance

    Returns:
        Dict mapping question_number to student answer info
    """
    matched_answers = {}
    all_student_text = " ".join([chunk["text"] for chunk in student_text_chunks])

    # Debug: Show what we extracted
    logger.info(f"Combined student text: {all_student_text[:200]}...")

    # For each question in the answer key, extract the corresponding student answer
    for question_num, question_data in answer_key_questions.items():
        question_text = question_data.get('question_text', '')
        logger.info(f"Matching question {question_num}: {question_text[:50]}...")

        # Use AI to extract this specific question's answer from the student text
        student_answer = extract_student_answer_for_question(
            all_student_text, question_num, question_text, semantic_evaluator
        )

        if student_answer and student_answer.strip():
            matched_answers[int(question_num)] = {
                'extracted_text': student_answer.strip(),
                'confidence': 0.8,  # Placeholder - could be enhanced
                'matched_by': 'ai_extraction'
            }
            logger.info(f"Matched: Question {question_num} -> '{student_answer[:50]}...'")
        else:
            matched_answers[int(question_num)] = {
                'extracted_text': '',  # No answer provided
                'confidence': 0.0,
                'matched_by': 'not_found'
            }
            logger.info(f"No answer found for question {question_num}")

    return matched_answers

def extract_student_answer_for_question(full_student_text: str, question_number: int, question_text: str, semantic_evaluator) -> str:
    """
    Use AI to extract the specific answer for a question from the student's text.
    This is the intelligent mapping that the project needs.
    """
    try:
        # Create a specific prompt for extracting this question's answer
        extraction_prompt = f"""
        You are an expert exam evaluator. Analyze the following student answer sheet text and extract the answer specifically for Question {question_number}.

        Question {question_number} text: "{question_text}"

        Student answer sheet (full text):
        ----
        {full_student_text}
        ----

        Instructions:
        1. Find the student's answer specific to Question {question_number}
        2. Look for answer patterns like "Q{question_number}", "{question_number}:" , "{question_number}." or direct answers
        3. If the answer is clearly marked for this question, extract it
        4. If no clear answer is found for this question, return empty string
        5. Return ONLY the student's answer text, no explanations

        Extracted answer for Question {question_number}:
        """

        # Use the semantic evaluator to extract the answer
        # We'll use the evaluate_answer method with a trick - pass our custom prompt
        extraction_result = semantic_evaluator.evaluate_answer(
            student_answer="",  # Not used in this context
            model_answer="",    # Not used in this context
            question=extraction_prompt,  # Our custom prompt
            max_score=10  # Dummy value
        )

        # The AI response should contain the extracted answer
        ai_response = extraction_result.get("reasoning", "")

        # Clean up the response to just get the answer
        if ai_response:
            # Remove common prefixes the AI might add
            cleaned_answer = ai_response.replace(f"Question {question_number}:", "").strip()
            cleaned_answer = cleaned_answer.replace(f"Q{question_number}:", "").strip()
            cleaned_answer = cleaned_answer.replace(f"{question_number}.", "").strip()
            cleaned_answer = cleaned_answer.strip('"').strip()

            if cleaned_answer and len(cleaned_answer.split()) > 0:  # Check it's not just punctuation
                return cleaned_answer

        return ""

    except Exception as e:
        logger.error(f"Error extracting answer for question {question_number}: {str(e)}")
        return ""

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

        # Initialize processors with proper imports
        pdf_processor = PDFProcessor()
        from app.dl_models.ocr_model import OCRModel
        ocr_model = OCRModel()
        import os
        # Initialize semantic evaluator with error handling
        try:
            semantic_evaluator = SemanticEvaluator(
                api_key=os.getenv("OPENROUTER_API_KEY", ""),
                model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3-haiku")
            )
        except Exception as e:
            logger.warning(f"AI model initialization failed: {str(e)}, using simple text matching")
            # Create a simple fallback evaluator
            class SimpleEvaluator:
                def evaluate_answer(self, student_answer, model_answer, question, max_score, **kwargs):
                    """Simple text-based evaluation without AI"""
                    return {
                        "final_score": min(max_score, max_score * 0.5),  # Give 50% by default
                        "semantic_similarity": 0.5,
                        "reasoning": "AI evaluation not available - using default scoring",
                        "confidence": 0.5
                    }
            semantic_evaluator = SimpleEvaluator()

        # Convert student PDF to images and extract all text using BOTH TrOCR and VLM (Vision Language Model)
        images = pdf_processor.pdf_to_images(pdf_path)

        student_text_chunks = []

        # Process each page using VLM (Vision Language Model) for superior handwritten extraction
        for page_idx, page_image in enumerate(images):
            try:
                # Convert PIL image to bytes for VLM processing
                from io import BytesIO
                img_buffer = BytesIO()
                page_image.save(img_buffer, format='JPEG')  # Save as JPEG for better vision model performance
                image_bytes = img_buffer.getvalue()

                # Primary: Try VLM extraction first for all text types (printed and handwritten)
                vlm_result = semantic_evaluator.extract_text_with_vision(
                    image_bytes=image_bytes,
                    context_prompt="Extract all text from this page. This contains student exam answers that may be handwritten or typed. Extract every visible character, word, and line."
                )

                logger.info(f"VLM extraction for page {page_idx}: confidence={vlm_result.get('confidence', 0):.2f}, method={vlm_result.get('method')}")

                # Check VLM confidence - fallback to TrOCR if confidence too low
                extracted_text = vlm_result.get("text", "").strip()
                vlm_confidence = vlm_result.get("confidence", 0.0)

                if not extracted_text or len(extracted_text) < 5 or vlm_confidence < 0.6:
                    logger.warning(f"VLM extracted insufficient text or low confidence ({vlm_confidence:.2f}) for page {page_idx}, trying TrOCR fallback")
                    # Fallback to TrOCR for poor VLM results
                    preprocessed_page = pdf_processor.preprocess_image(page_image)
                    ocr_result = ocr_model.extract_text_with_confidence(preprocessed_page)
                    extracted_text = ocr_result.get("text", "").strip()
                    extraction_method = "vlm_with_tr_ocr_fallback"
                    confidence = ocr_result.get("confidence", 0.5)
                else:
                    extraction_method = vlm_result.get("method", "vlm_vision")
                    confidence = vlm_confidence

                if extracted_text:  # Only add non-empty text
                    student_text_chunks.append({
                        "text": extracted_text,
                        "confidence": confidence,
                        "page_index": page_idx,
                        "type": "student_answer_page",
                        "extraction_method": extraction_method
                    })
                    logger.info(f"Page {page_idx}: extracted {len(extracted_text)} characters using {extraction_method}")

            except Exception as page_error:
                logger.error(f"Failed to process page {page_idx}: {str(page_error)}")
                # Try extreme fallback with just TrOCR
                try:
                    preprocessed_page = pdf_processor.preprocess_image(page_image)
                    ocr_result = ocr_model.extract_text_with_confidence(preprocessed_page)
                    extracted_text = ocr_result.get("text", "").strip()
                    if extracted_text:
                        student_text_chunks.append({
                            "text": extracted_text,
                            "confidence": 0.3,  # Lower confidence as this is a fallback
                            "page_index": page_idx,
                            "type": "student_answer_page",
                            "extraction_method": "tr_ocr_extreme_fallback"
                        })
                        logger.info(f"Page {page_idx}: extracted using extreme fallback TrOCR")
                except Exception as fallback_error:
                    logger.error(f"Extreme fallback also failed for page {page_idx}: {str(fallback_error)}")

        logger.info(f"Total extracted {len(student_text_chunks)} pages of student text from script")
        total_characters = sum(len(chunk["text"]) for chunk in student_text_chunks)
        logger.info(f"Total extracted text: {total_characters} characters")

        # Initialize dataset entries list for training data
        dataset_entries = []

        # CRITICAL: Match student text to answer key questions using AI
        # Instead of trying to match "questions to answers", we use AI to identify
        # which parts of student text correspond to which questions from the answer key
        matched_answers = match_student_text_to_answer_key_questions(
            student_text_chunks, expected_questions, semantic_evaluator
        )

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
