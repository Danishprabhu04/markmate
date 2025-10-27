from typing import Dict, List, Any, Optional
import re
import logging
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
            for page_idx, page_image in enumerate(images):
                # Preprocess page
                preprocessed_page = self.pdf_processor.preprocess_image(page_image)

                # Extract text regions that likely contain questions and answers
                text_regions = self._extract_question_answer_regions(preprocessed_page)

                for region_idx, region in enumerate(text_regions):
                    # Extract text using OCR
                    ocr_result = self.ocr_model.extract_text_with_confidence(region["image"])

                    extracted_content.append({
                        "text": ocr_result["text"],
                        "confidence": ocr_result.get("confidence", 0.0),
                        "page_index": page_idx,
                        "region_index": region_idx,
                        "bbox": region["bbox"]
                    })

            # Group and parse questions and answers
            questions = self._parse_questions_and_answers(extracted_content)

            return questions

        except Exception as e:
            logger.error(f"Error processing answer key: {str(e)}")
            raise

    def _extract_question_answer_regions(self, page_image):
        """
        Identify regions that likely contain questions and answers
        """
        import cv2
        import numpy as np

        # Convert to numpy array for processing
        img_array = np.array(page_image)

        # Convert to grayscale
        if len(img_array.shape) == 3:
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = img_array

        # Apply threshold to get binary image
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        # Find contours
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        regions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)

            # Filter for regions that could contain questions or answers
            # Questions are typically longer horizontal sections
            # Answers are often after questions or in structured formats
            if w > 100 and h > 20 and w/h > 2:  # Wider than tall, likely text blocks
                cropped = page_image.crop((x, y, x+w, y+h))
                regions.append({
                    "image": cropped,
                    "bbox": (x, y, x+w, y+h),
                    "area": w * h,
                    "aspect_ratio": w/h
                })

        # Sort by position (top to bottom, left to right)
        regions.sort(key=lambda r: (r["bbox"][1], r["bbox"][0]))

        return regions

    def _parse_questions_and_answers(self, extracted_regions: List[Dict]) -> List[Dict]:
        """
        Parse extracted text regions to identify questions and their corresponding answers
        """
        questions = []
        current_question = None
        accumulated_text = ""

        # Pattern to detect question numbers
        question_pattern = re.compile(r'(?:question|q\.?|ques\.?)\s*(\d+)[:.]?\s*(.*)', re.IGNORECASE)

        for region in extracted_regions:
            text = region["text"].strip()

            if not text:
                continue

            # Check if this region contains a new question number
            match = question_pattern.search(text)
            if match:
                # Save previous question if it exists
                if current_question and accumulated_text:
                    questions.append(current_question)
                    accumulated_text = ""

                # Start new question
                question_num = int(match.group(1))
                question_text = match.group(2).strip()

                current_question = {
                    "question_number": question_num,
                    "question_text": question_text,
                    "answer_text": "",
                    "max_score": 10.0,  # Default, can be modified later
                    "confidence": region.get("confidence", 0.0)
                }
            else:
                # If we have a current question, check if this might be the answer
                if current_question:
                    # Try to determine if this is an answer part
                    # Answers often follow specific patterns or are after question text
                    if self._is_likely_answer(text, accumulated_text):
                        current_question["answer_text"] = text
                    else:
                        # Accumulate as part of question or answer
                        if not current_question["answer_text"]:
                            current_question["question_text"] += " " + text
                        else:
                            current_question["answer_text"] += " " + text
                        accumulated_text = accumulated_text + " " + text if accumulated_text else text

        # Add final question
        if current_question:
            questions.append(current_question)

        # Post-process questions to ensure they have answers
        processed_questions = []
        for question in questions:
            # Use AI to extract or determine the answer if not clearly identified
            enhanced_question = self._enhance_question_answer(question)
            processed_questions.append(enhanced_question)

        return processed_questions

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
