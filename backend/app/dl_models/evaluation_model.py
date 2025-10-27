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
    """Model for semantic evaluation of answers using Qwen and sentence transformers"""
    
    def __init__(self, api_key: str, model: str = "qwen/qwen-2-7b-vision"):
        self.api_key = api_key
        self.model = model
        openai.api_key = api_key
        openai.base_url = "https://openrouter.ai/api/v1"
        
        # Load sentence transformer for semantic similarity
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def evaluate_answer(self, student_answer: str, model_answer: str, question: str, max_score: float,
                       answer_key_context: str = None) -> Dict:
        """
        Evaluate student answer against model answer using Qwen 2.5-VL
        Now supports contextual evaluation using full answer key context
        """
        try:
            # Create evaluation prompt with optional context
            prompt = self._create_evaluation_prompt(
                question, student_answer, model_answer, max_score, answer_key_context
            )

            # Call OpenRouter API
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                temperature=0.3,
                max_tokens=1000
            )

            evaluation_text = response.choices[0].message.content

            # Parse the evaluation
            evaluation_result = self._parse_evaluation_response(evaluation_text)

            # Calculate additional metrics
            semantic_similarity = self._calculate_semantic_similarity(
                student_answer, model_answer
            )

            keyword_match_score = self._calculate_keyword_match(
                student_answer, model_answer
            )

            # Calculate contextual similarity if context provided
            contextual_similarity = 0.0
            if answer_key_context:
                contextual_similarity = self._calculate_contextual_similarity(
                    student_answer, answer_key_context
                )

            # Combine scores with contextual information
            final_score = self._combine_scores(
                evaluation_result.get('ai_suggested_score', 0),
                semantic_similarity,
                keyword_match_score,
                contextual_similarity,
                max_score
            )

            evaluation_result['semantic_similarity'] = semantic_similarity
            evaluation_result['keyword_match_score'] = keyword_match_score
            evaluation_result['contextual_similarity'] = contextual_similarity
            evaluation_result['final_score'] = final_score
            evaluation_result['max_score'] = max_score

            return evaluation_result

        except Exception as e:
            logger.error(f"Semantic evaluation failed: {str(e)}")
            return {
                "ai_suggested_score": 0,
                "reasoning": "Evaluation failed",
                "semantic_similarity": 0,
                "keyword_match_score": 0,
                "contextual_similarity": 0,
                "final_score": 0,
                "max_score": max_score
            }
    
    def _create_evaluation_prompt(self, question: str, student_answer: str, model_answer: str, max_score: float, answer_key_context: str = None) -> str:
        """
        Create prompt for Qwen evaluation with optional answer key context
        """
        context_section = ""
        if answer_key_context:
            context_section = f"""

        Full Answer Key Context (for reference):
        {answer_key_context}

        """

        prompt = f"""{context_section}
        You are an expert teacher evaluating exam answers. Please evaluate the student's answer based on the following criteria:

        Question: {question}
        Model Answer: {model_answer}
        Student Answer: {student_answer}
        Maximum Score: {max_score}

        Please provide your evaluation in the following JSON format:
        {{
            "ai_suggested_score": [0-{max_score}],
            "reasoning": "Detailed explanation of why this score was given",
            "key_points_present": ["list", "of", "key", "points", "from", "model", "answer", "that", "were", "present"],
            "key_points_missing": ["list", "of", "key", "points", "from", "model", "answer", "that", "were", "missing"],
            "relevance_score": [0-1],
            "completeness_score": [0-1],
            "accuracy_score": [0-1]
        }}

        Scoring Guidelines:
        - Consider accuracy, completeness, and relevance
        - Use the full context if provided to better understand the subject matter
        - Give partial credit for partially correct answers
        - Be fair but rigorous in evaluation
        """
        return prompt
    
    def _parse_evaluation_response(self, response_text: str) -> Dict:
        """
        Parse the evaluation response from the model
        """
        try:
            # Extract JSON from response if wrapped in markdown
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
            elif response_text.strip().startswith("{"):
                json_str = response_text.strip()
            else:
                # If no JSON found, try to extract score from text
                import re
                score_match = re.search(r'"ai_suggested_score":\s*(\d+\.?\d*)', response_text)
                if score_match:
                    score = float(score_match.group(1))
                    return {"ai_suggested_score": score, "reasoning": response_text}
                return {"ai_suggested_score": 0, "reasoning": response_text}
            
            return json.loads(json_str)
        except json.JSONDecodeError:
            logger.warning(f"Could not parse evaluation response as JSON: {response_text}")
            return {"ai_suggested_score": 0, "reasoning": response_text}
    
    def _calculate_semantic_similarity(self, student_answer: str, model_answer: str) -> float:
        """
        Calculate semantic similarity between answers
        """
        if not student_answer.strip() or not model_answer.strip():
            return 0.0
        
        embeddings = self.sentence_model.encode([student_answer, model_answer])
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(similarity)
    
    def _calculate_keyword_match(self, student_answer: str, model_answer: str) -> float:
        """
        Calculate keyword match score
        """
        if not student_answer.strip() or not model_answer.strip():
            return 0.0
        
        # Extract keywords (simple approach - in production use NER or keyword extraction)
        model_keywords = set(model_answer.lower().split())
        student_keywords = set(student_answer.lower().split())
        
        if not model_keywords:
            return 0.0
        
        common_keywords = model_keywords.intersection(student_keywords)
        keyword_match_score = len(common_keywords) / len(model_keywords)
        
        return keyword_match_score
    
    def _calculate_contextual_similarity(self, student_answer: str, context: str) -> float:
        """
        Calculate similarity between student answer and full answer key context
        """
        if not student_answer.strip() or not context.strip():
            return 0.0

        # Calculate semantic similarity with the full context
        embeddings = self.sentence_model.encode([student_answer, context])
        similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
        return float(similarity)

    def _combine_scores(self, ai_score: float, semantic_similarity: float,
                       keyword_match_score: float, contextual_similarity: float, max_score: float) -> float:
        """
        Combine different scores into final score including contextual information
        """
        # Adjusted weights with contextual information
        ai_weight = 0.5
        semantic_weight = 0.2
        keyword_weight = 0.1
        contextual_weight = 0.2  # New weight for contextual similarity

        # Normalize AI score to 0-1 range first
        normalized_ai_score = ai_score / max_score if max_score > 0 else 0

        final_score = (
            normalized_ai_score * ai_weight +
            semantic_similarity * semantic_weight +
            keyword_match_score * keyword_weight +
            contextual_similarity * contextual_weight
        ) * max_score

        return min(final_score, max_score)  # Cap at max score
