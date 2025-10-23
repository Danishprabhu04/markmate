import torch
from PIL import Image
import numpy as np
from typing import Dict, List
from .model_loader import ModelLoader

class OCRModel:
    """OCR model for extracting text from handwritten images"""
    
    def __init__(self):
        self.model_loader = ModelLoader()
        self.processor, self.model = self.model_loader.load_ocr_model()
        self.device = self.model_loader.get_device()
    
    def extract_text_with_confidence(self, image: Image.Image) -> Dict:
        """
        Extract text from image with confidence scores
        """
        try:
            # Preprocess image
            pixel_values = self.processor(images=image, return_tensors="pt").pixel_values
            pixel_values = pixel_values.to(self.device)
            
            # Generate text
            with torch.no_grad():
                generated_ids = self.model.generate(pixel_values)
            
            generated_text = self.processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            
            # Return result with placeholder confidence (TrOCR doesn't provide per-word confidence directly)
            return {
                "text": generated_text,
                "confidence": 0.8,  # Placeholder confidence
                "confidence_scores": [],  # Placeholder
                "word_bboxes": []  # Placeholder
            }
        except Exception as e:
            print(f"OCR processing failed: {str(e)}")
            return {
                "text": "",
                "confidence": 0.0,
                "confidence_scores": [],
                "word_bboxes": []
            }
    
    def batch_extract_text(self, images: List[Image.Image]) -> List[Dict]:
        """
        Batch process multiple images
        """
        results = []
        for img in images:
            result = self.extract_text_with_confidence(img)
            results.append(result)
        return results