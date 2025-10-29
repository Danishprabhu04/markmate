from typing import Dict, List, Any, Optional
import re
import logging
from PIL import Image
import numpy as np
from app.utils.pdf_processor import PDFProcessor
from app.dl_models.ocr_model import OCRModel
from app.dl_models.evaluation_model import EvaluationModel
import os

logger = logging.getLogger(__name__)

class AnswerKeyProcessor:
    """Processes answer key PDFs to extract questions and correct answers"""

    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.ocr_model = OCRModel()
        self.evaluation_model = EvaluationModel(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL", "qwen/qwen-2-7b-vision")
        )

    def process_answer_key(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Process an answer key PDF and extract questions with their answers
        """
        try:
            # Convert PDF to images
            images = self.pdf_processor.pdf_to_images(pdf_path)

            extracted_content = []

            # Process each page using VLM PRIMARY (Qwen-VL) → TrOCR FALLBACK
            for page_idx, page_image in enumerate(images):
                try:
                    # Convert PIL image to bytes for VLM processing
                    from io import BytesIO
                    img_buffer = BytesIO()
                    page_image.save(img_buffer, format='JPEG')  # Save as JPEG for better vision model performance
                    image_bytes = img_buffer.getvalue()

                    # PRIMARY: Try VLM extraction first for all text types (printed and handwritten)
                    vlm_result = self.evaluation_model.extract_text_with_vision(
                        image_bytes=image_bytes,
                        context_prompt="Extract all text from this answer key page. This contains exam questions and their correct answers. Extract every visible character, word, and line."
                    )

                    logger.info(f"Answer Key VLM extraction for page {page_idx}: confidence={vlm_result.get('confidence', 0):.2f}, method={vlm_result.get('method')}")

                    # Check VLM confidence - fallback to TrOCR if confidence too low
                    extracted_text = vlm_result.get("text", "").strip()
                    vlm_confidence = vlm_result.get("confidence", 0.0)

                    if not extracted_text or len(extracted_text) < 10 or vlm_confidence < 0.7:
                        logger.warning(f"VLM extracted insufficient text or low confidence ({vlm_confidence:.2f}) for answer key page {page_idx}, trying TrOCR fallback")
                        # Fallback to TrOCR for poor VLM results
                        preprocessed_page = self.pdf_processor.preprocess_image(page_image)
                        ocr_result = self.ocr_model.extract_text_with_confidence(preprocessed_page)
                        extracted_text = ocr_result.get("text", "").strip()
                        extraction_method = "vlm_with_tr_ocr_fallback"
                        confidence = ocr_result.get("confidence", 0.5)
                    else:
                        extraction_method = vlm_result.get("method", "vlm_vision")
                        confidence = vlm_confidence

                    if extracted_text:  # Only add non-empty text
                        extracted_content.append({
                            "text": extracted_text,
                            "confidence": confidence,
                            "page_index": page_idx,
                            "type": "answer_key_page",
                            "extraction_method": extraction_method
                        })
                        logger.info(f"Answer Key Page {page_idx}: extracted {len(extracted_text)} characters using {extraction_method}")

                except Exception as page_error:
                    logger.error(f"Failed to process answer key page {page_idx}: {str(page_error)}")
                    # Try extreme fallback with just TrOCR
                    try:
                        preprocessed_page = self.pdf_processor.preprocess_image(page_image)
                        ocr_result = self.ocr_model.extract_text_with_confidence(preprocessed_page)
                        extracted_text = ocr_result.get("text", "").strip()
                        if extracted_text:
                            extracted_content.append({
                                "text": extracted_text,
                                "confidence": 0.3,  # Lower confidence as this is a fallback
                                "page_index": page_idx,
                                "type": "answer_key_page",
                                "extraction_method": "tr_ocr_extreme_fallback"
                            })
                            logger.info(f"Answer Key Page {page_idx}: extracted using extreme fallback TrOCR")
                    except Exception as fallback_error:
                        logger.error(f"Extreme fallback also failed for answer key page {page_idx}: {str(fallback_error)}")

            # Group and parse questions and answers
            questions = self._parse_questions_and_answers(extracted_content)

            return questions

        except Exception as e:
            logger.error(f"Error processing answer key: {str(e)}")
            raise

    def _extract_question_answer_regions(self, page_image):
        """
        Identify regions that likely contain questions and answers
        Enhanced with proper image handling for OCR - processes the whole page for diagrams
        """
        # For diagrams and complex layouts, process the entire page
        regions = []

        # Always ensure we have a PIL image
        if not hasattr(page_image, 'convert'):
            logger.warning(f"Page image is not PIL: {type(page_image)}")
            # Convert to PIL if it's a numpy array
            if isinstance(page_image, np.ndarray):
                if len(page_image.shape) == 2:
                    page_image = Image.fromarray(page_image, mode='L')
                elif len(page_image.shape) == 3:
                    page_image = Image.fromarray(page_image, mode='RGB')
                else:
                    raise ValueError(f"Unsupported image shape: {page_image.shape}")
            else:
                raise ValueError(f"Unsupported page image type: {type(page_image)}")

        # Add the entire page as the primary region (handles diagrams and complex layouts)
        regions.append({
            "image": page_image,
            "bbox": (0, 0, page_image.size[0], page_image.size[1]),
            "area": page_image.size[0] * page_image.size[1],
            "aspect_ratio": page_image.size[0] / page_image.size[1] if page_image.size[1] > 0 else 1.0
        })

        logger.info(f"Returning {len(regions)} region(s), all PIL images")
        return regions

    def _parse_questions_and_answers(self, extracted_regions: List[Dict]) -> List[Dict]:
        """
        Parse extracted text regions to identify questions and their corresponding answers
        Enhanced for multi-page answer continuation handling
        """
        questions = []
        current_question = None

        # Group regions by page first
        page_regions = {}
        for region in extracted_regions:
            page_idx = region.get("page_index", 0)
            if page_idx not in page_regions:
                page_regions[page_idx] = []
            page_regions[page_idx].append(region)

        # Process each page and handle cross-page continuations
        all_question_segments = []

        for page_idx in sorted(page_regions.keys()):
            page_segments = self._process_page_questions(page_regions[page_idx], page_idx)

            # Check for continuations from previous page
            if page_idx > 0 and all_question_segments:
                page_segments = self._merge_cross_page_answers(all_question_segments[-1], page_segments, page_idx)

            all_question_segments.extend(page_segments)

        # Process all segments into final questions
        for segment in all_question_segments:
            current_question = {
                "question_number": segment["question_number"],
                "question_text": segment["question_text"],
                "answer_text": segment["answer_text"],
                "max_score": segment.get("max_score", 10.0),
                "confidence": segment.get("confidence", 0.85),
                "original_text": segment.get("original_text", ""),
                "page_spans": segment.get("page_spans", [segment.get("page_index", 0)])
            }
            questions.append(current_question)

        # Sort by question number
        questions.sort(key=lambda x: x["question_number"])

        # Post-process questions - enhance with AI and handle missing answers
        processed_questions = []
        for question in questions:
            enhanced_question = self._enhance_question_answer(question)
            processed_questions.append(enhanced_question)

        return processed_questions

    def _process_page_questions(self, page_regions: List[Dict], page_idx: int) -> List[Dict]:
        """
        Process questions and answers from a single page
        """
        question_segments = []
        current_question = None

        # Multiple patterns to detect question starts
        question_patterns = [
            re.compile(r'(?:question|q\.?|ques\.?)\s*(\d+)[:.]?\s*(.+?)(?:\n|$)', re.IGNORECASE | re.MULTILINE),
            re.compile(r'^(\d+)[:.]?\s*(.+?)(?:\n|$)', re.MULTILINE),
            re.compile(r'(\d+)\)\s*(.+?)(?:\n|$)', re.MULTILINE),
        ]

        # Combine all text first
        full_text = "\n".join([region["text"] for region in page_regions if region["text"].strip()])

        # Look for explicit question number references
        lines = full_text.split('\n')
        question_lines = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if this is a new question
            question_match = None
            for pattern in question_patterns:
                match = pattern.search(line)
                if match:
                    question_match = match
                    break

            if question_match:
                # Save previous question if it exists
                if current_question:
                    answer_text = self._extract_answer_from_lines(question_lines[1:])
                    current_question["answer_text"] = answer_text
                    current_question["page_index"] = page_idx
                    question_segments.append(current_question)

                # Start new question
                question_num = int(question_match.group(1))
                question_text = question_match.group(2).strip()

                current_question = {
                    "question_number": question_num,
                    "question_text": question_text,
                    "answer_text": "",
                    "original_text": line,
                    "page_index": page_idx,
                    "question_start_line": len(question_lines)
                }
                question_lines = [line]
            else:
                # Accumulate lines for current question
                if current_question:
                    question_lines.append(line)

        # Add final question if it exists
        if current_question:
            answer_text = self._extract_answer_from_lines(question_lines[1:])
            current_question["answer_text"] = answer_text
            current_question["page_index"] = page_idx
            question_segments.append(current_question)

        return question_segments

    def _merge_cross_page_answers(self, prev_question: Dict, current_segments: List[Dict], current_page_idx: int) -> List[Dict]:
        """
        Check if any questions on the current page are continuations of previous page questions
        """
        merged_segments = []

        for segment in current_segments:
            # Check for explicit continuation patterns
            continuation_found = False

            # Look for question number reference at the beginning of the page
            if segment["question_number"] == prev_question["question_number"]:
                # Same question number - likely continuation
                # Append the new answer text to the previous question's answer
                prev_question["answer_text"] += " " + segment["answer_text"]
                prev_question["page_spans"] = prev_question.get("page_spans", [prev_question.get("page_index", current_page_idx - 1)])
                prev_question["page_spans"].append(current_page_idx)

                continuation_found = True
                merged_segments.append(prev_question)  # Keep the merged question

                # Check if there are more segments after this one
                segment_idx = current_segments.index(segment)
                if segment_idx + 1 < len(current_segments):
                    # Add remaining segments
                    merged_segments.extend(current_segments[segment_idx + 1:])

                break
            else:
                # Check for semantic continuation (similar question text)
                if self._is_question_continuation(prev_question, segment):
                    prev_question["answer_text"] += " " + segment["answer_text"]
                    prev_question["page_spans"] = prev_question.get("page_spans", [prev_question.get("page_index", current_page_idx - 1)])
                    prev_question["page_spans"].append(current_page_idx)
                    continuation_found = True
                    merged_segments.append(prev_question)

                    # Add remaining segments
                    segment_idx = current_segments.index(segment)
                    if segment_idx + 1 < len(current_segments):
                        merged_segments.extend(current_segments[segment_idx + 1:])

                    break

            if not continuation_found:
                merged_segments.append(segment)

        # If no continuation found, add all current segments
        if not merged_segments:
            merged_segments = current_segments

        return merged_segments

    def _is_question_continuation(self, prev_question: Dict, current_segment: Dict) -> bool:
        """
        Determine if the current segment is a continuation of the previous question
        based on content similarity and context
        """
        try:
            # Import sentence transformers for semantic similarity
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer('all-MiniLM-L6-v2')

            # Compare question texts
            if prev_question.get("question_text") and current_segment.get("question_text"):
                q1_embedding = model.encode([prev_question["question_text"]])
                q2_embedding = model.encode([current_segment["question_text"]])

                # Simple dot product similarity (normalized)
                import numpy as np
                similarity = np.dot(q1_embedding[0], q2_embedding[0]) / (
                    np.linalg.norm(q1_embedding[0]) * np.linalg.norm(q2_embedding[0])
                )

                # If questions are very similar (>0.8), likely continuation
                if similarity > 0.8:
                    return True

            # Check if the current segment starts with very short answer (indicating continuation)
            answer_text = current_segment.get("answer_text", "").strip()
            if len(answer_text.split()) < 5 and not answer_text.startswith(("Question", "Q", "1.", "2.", "3.")):
                # Short text at page start often indicates continuation
                return True

        except Exception as e:
            logging.warning(f"Error in continuation detection: {str(e)}")

        return False

    def _extract_answer_from_lines(self, lines: List[str]) -> str:
        """Extract answer text from question lines"""
        answer_text = ""

        for line in lines:
            line = line.strip()

            # Check if line looks like answer content (not a question)
            if not any(keyword in line.lower() for keyword in ["question", "q.", "?"]):
                # Look for answer indicators
                has_answer_indicator = False
                try:
                    for pattern_expr in [r'(?:answer|ans)[:.]?\s*(.+)', r'^[:]\s*(.+)', r'^\s*(.+)$']:
                        pattern = re.compile(pattern_expr, re.IGNORECASE)
                        match = pattern.search(line)
                        if match:
                            answer_text += match.group(1).strip() + " "
                            has_answer_indicator = True
                            break
                except re.error as regex_err:
                    logger.warning(f"Regex error processing line '{line}': {str(regex_err)}")
                    # Fallback: just add the line as answer
                    answer_text += line + " "
                    has_answer_indicator = True

                # If no pattern match, still add as potential answer content
                if not has_answer_indicator:
                    answer_text += line + " "

        return answer_text.strip()

    def _is_likely_answer(self, text: str, context: str = "") -> bool:
        """
        Determine if a text block is likely to be an answer
        """
        # Answers often start with answer indicators
        answer_indicators = [
            "answer:", "ans:", "a:",
            "solution:", "sol:",
            "answer is", "the answer is",
            "option", "choice"
        ]

        text_lower = text.lower()

        for indicator in answer_indicators:
            if text_lower.startswith(indicator):
                return True

        # Answers are often shorter and more factual than questions
        if len(text.split()) < 20 and not any(word in text.lower() for word in ["what", "how", "why", "explain", "describe"]):
            return True

        return False

    def _enhance_question_answer(self, question: Dict) -> Dict:
        """
        Use AI to ensure question and answer are properly extracted
        """
        try:
            if not question.get("answer_text"):
                # Try to extract answer from question text using AI
                combined_text = question.get("question_text", "")

                prompt = f"""
                Extract the question and correct answer from the following exam content:

                Content: {combined_text}

                Format as JSON:
                {{
                    "question": "The extracted question",
                    "answer": "The correct answer",
                    "max_score": 10.0
                }}
                """

                response = self.evaluation_model.evaluate_answer(
                    student_answer="",  # Not needed for this
                    model_answer="",    # Not needed for this
                    question=prompt,    # Using question field for our custom prompt
                    max_score=10        # Dummy value
                )

                # Parse the AI response
                ai_response = response.get("reasoning", "")
                # Simple extraction - in production, use better JSON parsing
                if "question" in ai_response and "answer" in ai_response:
                    question["question_text"] = self._extract_from_quotes(ai_response, "question")
                    question["answer_text"] = self._extract_from_quotes(ai_response, "answer")

        except Exception as e:
            logger.warning(f"Failed to enhance question answer: {str(e)}")

        return question

    def _extract_from_quotes(self, text: str, field: str) -> str:
        """
        Extract value from double quotes after a field name
        """
        pattern = fr'"{field}"\s*:\s*"([^"]+)"'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
        return ""

    def validate_answer_key(self, questions: List[Dict]) -> Dict[str, Any]:
        """
        Validate the extracted answer key
        """
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "total_questions": len(questions),
            "questions_with_answers": 0
        }

        question_numbers = set()
        for i, question in enumerate(questions):
            # Check for duplicate question numbers
            q_num = question.get("question_number")
            if q_num in question_numbers:
                validation_results["errors"].append(f"Duplicate question number: {q_num}")
            else:
                question_numbers.add(q_num)

            # Check required fields
            if not question.get("question_text"):
                validation_results["errors"].append(f"Question {q_num}: Missing question text")

            if not question.get("answer_text"):
                validation_results["warnings"].append(f"Question {q_num}: Missing answer text")
            else:
                validation_results["questions_with_answers"] += 1

            # Validate max_score
            max_score = question.get("max_score", 10)
            if not isinstance(max_score, (int, float)) or max_score <= 0:
                validation_results["errors"].append(f"Question {q_num}: Invalid max_score")

        # Overall validation
        validation_results["is_valid"] = len(validation_results["errors"]) == 0

        return validation_results
