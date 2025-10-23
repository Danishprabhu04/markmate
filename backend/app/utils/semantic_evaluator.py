from typing import Dict
from app.dl_models.evaluation_model import EvaluationModel

class SemanticEvaluator:
    """Wrapper class for evaluation model"""
    
    def __init__(self, api_key: str, model: str = "qwen/qwen-2-7b-vision"):
        self.evaluation_model = EvaluationModel(api_key, model)
    
    def evaluate_answer(self, student_answer: str, model_answer: str, question: str, max_score: float) -> Dict:
        """
        Evaluate student answer against model answer using Qwen 2.5-VL
        """
        return self.evaluation_model.evaluate_answer(student_answer, model_answer, question, max_score)