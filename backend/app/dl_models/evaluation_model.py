import openai
import os
from typing import Dict, List
import json
import logging
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

logger = logging.getLogger(__name__)

class EvaluationModel:
    """Model for semantic evaluation of answers using vision models and sentence transformers"""

    def __init__(self, api_key: str, model: str = ""):
        self.api_key = api_key
        # Use TrOCR for lightweight local extraction
        self.model = model or "qwen/qwen-2-7b-vision"

        # Configure global OpenAI settings (old library pattern)
        openai.api_key = api_key
        openai.base_url = "https://openrouter.ai/api/v1"

        # Override proxy settings to prevent conflicts
        # Since this is the old API, we handle proxies differently
        os.environ.pop('https_proxy', None)
        os.environ.pop('HTTPS_PROXY', None)
        os.environ.pop('http_proxy', None)
        os.environ.pop('HTTP_PROXY', None)

        # Load sentence transformer for semantic similarity
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')

    def evaluate_answer(self, student_answer: str, model_answer: str, question: str, max_score: float,
                       answer_key_context: str = None) -> Dict:
        """
        Evaluate student answer against model answer using vision-capable models
        """
        try:
            # Create evaluation prompt
            prompt = self._create_evaluation_prompt(
                question, student_answer, model_answer, max_score, answer_key_context
            )

            # Use Mistral for precise evaluation and marking
            text_model = "mistralai/mistral-7b-instruct"

            # Call OpenRouter API using global API
            response = openai.ChatCompletion.create(
                model=text_model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )

            evaluation_text = response.choices[0].message.content
            evaluation_result = self._parse_evaluation_response(evaluation_text)

            # Calculate additional metrics
            semantic_similarity = self._calculate_semantic_similarity(student_answer, model_answer)
            keyword_match_score = self._calculate_keyword_match(student_answer, model_answer)

            # Calculate contextual similarity if context provided
            contextual_similarity = 0.0
            if answer_key_context:
                contextual_similarity = self._calculate_contextual_similarity(student_answer, answer_key_context)

            # Combine scores
            final_score = self._combine_scores(
                evaluation_result.get('ai_suggested_score', 0),
                semantic_similarity,
                keyword_match_score,
                contextual_similarity,
                max_score
            )

            evaluation_result.update({
                'semantic_similarity': semantic_similarity,
                'keyword_match_score': keyword_match_score,
                'contextual_similarity': contextual_similarity,
                'final_score': final_score,
                'max_score': max_score
            })

            return evaluation_result

        except Exception as e:
            logger.error(f"Semantic evaluation failed: {str(e)}")
            return {
                "ai_suggested_score": 0,
                "reasoning": f"Evaluation failed: {str(e)}",
                "semantic_similarity": 0,
                "keyword_match_score": 0,
                "contextual_similarity": 0,
                "final_score": 0,
                "max_score": max_score
            }

    def _create_evaluation_prompt(self, question: str, student_answer: str, model_answer: str, max_score: float, answer_key_context: str = None) -> str:
        """Create evaluation prompt for Mistral to be more directive"""
        context_section = ""
        if answer_key_context:
            context_section = f"\nFull Answer Key Context: {answer_key_context}"

        return f"""You are an expert exam evaluator. Extract the necessary text alone and evaluate the answer and put mark.

INSTRUCTION: Analyze the student answer. Put a mark based on how well it matches the model answer.

Question: {question}
Model Answer: {model_answer}
Student Answer: {student_answer}{context_section}
Maximum Marks: {max_score}

REQUIRED: Extract the necessary text alone from the student answer and evaluate and put mark.

Format your response as JSON:
{{
    "ai_suggested_score": [numeric score only],
    "reasoning": "Extract the necessary text alone and evaluate and put mark"
}}"""

    def _parse_evaluation_response(self, response_text: str) -> Dict:
        """Parse evaluation response"""
        try:
            # Try to find JSON in response
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
            elif response_text.strip().startswith("{"):
                json_str = response_text.strip()
            else:
                # No JSON found, create basic response
                return {"ai_suggested_score": 5, "reasoning": response_text[:200]}

            return json.loads(json_str)
        except:
            return {"ai_suggested_score": 5, "reasoning": response_text[:200]}

    def _calculate_semantic_similarity(self, student_answer: str, model_answer: str) -> float:
        """Calculate semantic similarity"""
        if not student_answer.strip() or not model_answer.strip():
            return 0.0

        embeddings = self.sentence_model.encode([student_answer, model_answer])
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(similarity)

    def _calculate_keyword_match(self, student_answer: str, model_answer: str) -> float:
        """Calculate keyword match score"""
        if not student_answer.strip() or not model_answer.strip():
            return 0.0

        model_keywords = set(model_answer.lower().split())
        student_keywords = set(student_answer.lower().split())

        if not model_keywords:
            return 0.0

        common_keywords = model_keywords.intersection(student_keywords)
        return len(common_keywords) / len(model_keywords)

    def _calculate_contextual_similarity(self, student_answer: str, context: str) -> float:
        """Calculate contextual similarity"""
        if not student_answer.strip() or not context.strip():
            return 0.0

        embeddings = self.sentence_model.encode([student_answer, context])
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(similarity)

    def _combine_scores(self, ai_score: float, semantic: float, keyword: float, contextual: float, max_score: float) -> float:
        """Combine scores intelligently"""
        # Weights: AI (primary), semantic, keyword, contextual
        weights = [0.5, 0.2, 0.1, 0.2]
        scores = [ai_score/max_score if max_score > 0 else 0, semantic, keyword, contextual]

        combined = sum(w * s for w, s in zip(weights, scores))
        return min(combined * max_score, max_score)

    def extract_text_with_vision(self, image_path: str = None, image_bytes: bytes = None,
                                context_prompt: str = None) -> Dict:
        """Extract text using vision model with enhanced accuracy"""
        try:
            if not image_path and not image_bytes:
                return {"text": "", "confidence": 0.0, "error": "No image provided"}

            # Use vision model for extraction
            vision_model = self.model  # Use the configured Qwen-VL model

            # Prepare image data
            import base64
            if image_path:
                with open(image_path, 'rb') as f:
                    image_data = base64.b64encode(f.read()).decode('utf-8')
            else:
                image_data = base64.b64encode(image_bytes).decode('utf-8')

            # Enhanced prompt for PERFECT handwritten text extraction
            if context_prompt is None:
                context_prompt = """
                ## CRITICAL: EXTRACT HANDWRITTEN TEXT WITH PERFECT ACCURACY

                This is a HANDWRITTEN EXAM SCRIPT. You are EXCELLENT at reading handwriting!

                ### Instructions for Perfect Extraction:
                1. **Focus on Handwriting**: Read each handwritten character carefully
                2. **Character Recognition**: Distinguish between similar letters (a/o, 1/l, m/n, etc.)
                3. **Word Formation**: Group characters into correct words
                4. **Sentence Structure**: Maintain proper word order and spacing
                5. **Context Awareness**: Use exam context to guide interpretation
                6. **Complete Coverage**: Extract EVERY visible handwritten word

                ### Handwritten Reading Tips:
                - Poor handwriting is normal - read patiently
                - Look for letter patterns and word shapes
                - Consider the context of university exam answers
                - Extract abbreviations and technical terms exactly
                - Maintain mathematical symbols and formatting

                ### Output Requirements:
                - Transcribe all handwritten content exactly
                - Preserve word boundaries and punctuation
                - Include all answers, calculations, and notes
                - Don't stop at unclear sections - extract what you can read

                EXTRACT every handwritten word and character from this exam page!
                """

            # Use vision model for extraction (old OpenAI library pattern)
            response = openai.ChatCompletion.create(
                model=vision_model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": context_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                    ]
                }],
                temperature=0.0,  # Zero temperature for exact extraction
                max_tokens=3000,  # More tokens for complete text
                top_p=1.0         # Deterministic output
            )

            extracted_text = response.choices[0].message.content.strip()
            confidence = self._estimate_vision_confidence(extracted_text)

            return {
                "text": extracted_text,
                "confidence": confidence,
                "method": "vlm_vision"
            }

        except Exception as e:
            logger.error(f"VLM vision extraction failed: {str(e)}")
            return {"text": "", "confidence": 0.0, "error": str(e)}

    def _estimate_vision_confidence(self, extracted_text: str) -> float:
        """Estimate confidence of vision extraction"""
        if not extracted_text or len(extracted_text.strip()) < 10:
            return 0.0

        confidence = 0.8
        text = extracted_text.lower()

        # Adjust confidence based on content
        if any(word in text for word in ["unclear", "illegible", "uncertain"]):
            confidence -= 0.3
        if any(indicator in text for indicator in ["question", "answer", "1.", "2."]):
            confidence += 0.1

        return min(max(confidence, 0.0), 1.0)
