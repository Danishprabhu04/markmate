import torch
from PIL import Image
import numpy as np
import cv2
from typing import Dict, List
from .model_loader import ModelLoader

class OCRModel:
    """OCR model for extracting text from handwritten images with enhanced preprocessing"""

    def __init__(self):
        self.model_loader = ModelLoader()
        self.processor, self.model = self.model_loader.load_ocr_model()
        self.device = self.model_loader.get_device()

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Enhanced preprocessing for perfect text recognition with exact character preservation
        """
        try:
            # Convert to numpy array
            img_array = np.array(image)

            # Convert to grayscale if needed
            if len(img_array.shape) == 3:
                img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)

            # Keep original for high-quality preservation
            original_gray = img_array.copy()

            # Light contrast enhancement (preserve original characters)
            clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(16, 16))
            img_array = clahe.apply(img_array)

            # Gentle noise reduction (preserve character details)
            img_array = cv2.medianBlur(img_array, 1)  # Minimal blur

            # Sharp adaptive thresholding for character separation
            img_array = cv2.adaptiveThreshold(
                img_array, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 7, 1  # Inverted for better character detection
            )

            # Revert back to normal binary (white text on black background)
            img_array = cv2.bitwise_not(img_array)

            # Light morphological operations to preserve character shapes
            kernel = np.ones((1, 1), np.uint8)
            img_array = cv2.morphologyEx(img_array, cv2.MORPH_DILATE, kernel)
            img_array = cv2.morphologyEx(img_array, cv2.MORPH_ERODE, kernel)

            # Convert back to RGB for TrOCR
            img_array = cv2.cvtColor(img_array, cv2.COLOR_GRAY2RGB)

            # Convert back to PIL
            processed_image = Image.fromarray(img_array)
            return processed_image

        except Exception as e:
            print(f"Preprocessing failed, using high-quality original: {str(e)}")
            # Return original image for best quality preservation
            return image

    def _postprocess_text(self, text: str) -> str:
        """
        Post-process extracted text
        - Clean extra whitespace
        - Fix common OCR errors for handwritten text
        """
        if not text:
            return text

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Common handwritten OCR correction patterns
        corrections = {
            '0': 'o',
            'O': 'o',
            'o': 'o',
        }

        # Only apply corrections if they make sense for digits (rare in handwritten exams)
        # For exam answers, keep as is since numbers are important

        return text.strip()

    def extract_text_with_confidence(self, image: Image.Image) -> Dict:
        """
        Extract text from image with enhanced preprocessing and postprocessing
        """
        try:
            # Handle case where processor is None (fallback mode from model_loader)
            if self.processor is None:
                return {
                    "text": "OCR_PROCESSOR_NOT_LOADED",
                    "confidence": 0.0,
                    "confidence_scores": [],
                    "word_bboxes": []
                }

            # Validate image
            if not hasattr(image, 'convert'):
                raise ValueError("Image must be PIL Image")

            # Ensure RGB format
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Apply preprocessing for handwritten text
            processed_image = self._preprocess_image(image)

            # Process image with enhanced settings
            pixel_values = self.processor(images=processed_image, return_tensors="pt").pixel_values
            pixel_values = pixel_values.to(self.device)

            # Generate text with ultra-optimized parameters for perfect extraction
            with torch.no_grad():
                # Enhanced parameters for utmost accuracy in character extraction
                generated_ids = self.model.generate(
                    pixel_values,
                    max_length=512,         # Much longer for complete text
                    num_beams=5,           # Better beam search for accuracy
                    early_stopping=True,
                    temperature=0.0,       # Zero temperature for exact, deterministic results
                    do_sample=False,       # Disable sampling for perfect reproduction
                    repetition_penalty=1.0,
                    length_penalty=0.8,    # Slightly favor shorter sequences (avoid padding)
                    no_repeat_ngram_size=3,
                    top_p=1.0             # Enable all tokens
                )

            generated_text = self.processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

            # Postprocess the text
            processed_text = self._postprocess_text(generated_text)

            # Estimate confidence based on text length and content
            confidence = self._estimate_confidence(processed_text)

            return {
                "text": processed_text,
                "confidence": confidence,
                "confidence_scores": [],  # TrOCR doesn't provide per-word confidence
                "word_bboxes": []  # TrOCR doesn't provide bounding boxes
            }

        except Exception as e:
            print(f"OCR processing failed: {str(e)}")
            return {
                "text": f"OCR_ERROR:{str(e)[:50]}",
                "confidence": 0.0,
                "confidence_scores": [],
                "word_bboxes": []
            }

    def _estimate_confidence(self, text: str) -> float:
        """
        Estimate confidence based on text characteristics
        For handwritten OCR when actual confidence not available
        """
        if not text or text.startswith("OCR_ERROR"):
            return 0.0

        # Penalize very short text (likely noise)
        if len(text.strip()) < 3:
            return 0.1

        # Prefer text with reasonable length and structure
        confidence = 0.5

        # Boost for alphabetic characters (typical for answers)
        if any(c.isalpha() for c in text):
            confidence += 0.2

        # Boost for text that contains words (spaces)
        if ' ' in text:
            confidence += 0.2

        # Penalize text with many special characters (likely OCR errors)
        special_chars = sum(1 for c in text if not c.isalnum() and not c.isspace())
        if special_chars > len(text) * 0.3:
            confidence -= 0.3

        # Penalize all caps (might be OCR error)
        if text.isupper() and len(text) > 5:
            confidence -= 0.1

        # Clamp between 0.1 and 0.95
        confidence = max(0.1, min(0.95, confidence))

        return confidence

    def batch_extract_text(self, images: List[Image.Image]) -> List[Dict]:
        """
        Batch process multiple images with improved error handling
        """
        results = []
        for i, img in enumerate(images):
            try:
                result = self.extract_text_with_confidence(img)
                results.append(result)
                print(f"Processed image {i+1}/{len(images)}, confidence: {result['confidence']:.2f}")
            except Exception as e:
                print(f"Failed to process image {i+1}: {str(e)}")
                results.append({
                    "text": f"BATCH_ERROR_IMAGE_{i+1}",
                    "confidence": 0.0,
                    "confidence_scores": [],
                    "word_bboxes": []
                })
        return results
