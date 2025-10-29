import cv2
import numpy as np
from PIL import Image
import pdf2image
import os
from typing import List, Tuple, Dict
import logging
import re

logger = logging.getLogger(__name__)

class PDFProcessor:
    def __init__(self, dpi=300, max_pages=15):
        self.dpi = dpi
        self.max_pages = max_pages
        self.question_patterns = [
            r'question\s+\d+',  # question 1, question 2, etc.
            r'q\s*\d+',         # q1, q2, etc.
            r'no\s*\.?\s*\d+',  # no. 1, no. 2, etc.
            r'ques\s+\d+',      # ques 1, ques 2, etc.
        ]
    
    def pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """
        Convert PDF to ultra-high-quality images with enhanced resolution
        """
        try:
            # Use maximum DPI for perfect text extraction
            enhanced_dpi = max(600, self.dpi)  # Minimum 600 DPI for quality

            images = pdf2image.convert_from_path(
                pdf_path,
                dpi=enhanced_dpi,
                first_page=1,
                last_page=self.max_pages,
                grayscale=False,  # Keep color for better OCR
                size=None,        # Use original page size
                fmt='PNG'         # PNG for better quality than JPEG
            )

            logger.info(f"Converted PDF to {len(images)} ultra-high-quality images ({enhanced_dpi} DPI)")

            # Apply quality enhancement to each image
            enhanced_images = []
            for img in images:
                enhanced_img = self._enhance_image_quality(img, enhanced_dpi)
                enhanced_images.append(enhanced_img)

            return enhanced_images

        except Exception as e:
            logger.error(f"Error converting PDF to images: {str(e)}")
            raise

    def _enhance_image_quality(self, image: Image.Image, dpi: int) -> Image.Image:
        """
        Enhance image quality for perfect OCR results
        """
        try:
            img_array = np.array(image)

            # Convert to grayscale
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array

            # Ultra-fine contrast enhancement for character clarity
            clahe = cv2.createCLAHE(clipLimit=1.0, tileGridSize=(5, 5))  # Smaller tiles for finer control
            enhanced = clahe.apply(gray)

            # Multiple iterations of light enhancement
            for _ in range(2):
                enhanced = cv2.GaussianBlur(enhanced, (3, 3), 0)  # Light sharpening preparation
                enhanced = cv2.filter2D(enhanced, -1, np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]]))  # Sharpen

            # Cleanup noise while preserving character details
            enhanced = cv2.bilateralFilter(enhanced, d=11, sigmaColor=15, sigmaSpace=15)

            # Optimal binarization for character separation in handwritten/exam text
            enhanced = cv2.adaptiveThreshold(
                enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY,
                blockSize=11, C=3
            )

            # Light cleanup of artifacts
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 1))
            enhanced = cv2.morphologyEx(enhanced, cv2.MORPH_OPEN, kernel)

            # Convert back to RGB for consistency
            enhanced_rgb = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2RGB)

            return Image.fromarray(enhanced_rgb)

        except Exception as e:
            logger.warning(f"Quality enhancement failed, using original: {str(e)}")
            return image
    
    def deskew_image(self, image: np.ndarray) -> np.ndarray:
        """
        Deskew an image using OpenCV
        """
        coords = np.column_stack(np.where(image > 0))
        angle = cv2.minAreaRect(coords)[-1]
        
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        
        return rotated
    
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for OCR: deskew, denoise, contrast enhancement
        """
        # Convert PIL to OpenCV
        img_array = np.array(image)
        
        # Convert to grayscale if needed
        if len(img_array.shape) == 3:
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            img_array = img_array
        
        # Deskew
        img_array = self.deskew_image(img_array)
        
        # Denoise
        img_array = cv2.fastNlMeansDenoising(img_array)
        
        # Contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        img_array = clahe.apply(img_array)
        
        # Convert back to PIL
        return Image.fromarray(img_array)
    
    def detect_question_blocks(self, page_image: Image.Image) -> List[Dict]:
        """
        Detect question blocks with their content and position
        """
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
        
        question_blocks = []
        for i, contour in enumerate(contours):
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter based on size and aspect ratio (likely answer blocks)
            if w > 100 and h > 50 and w/h < 10:  # Adjust thresholds as needed
                # Crop the region to check for question identifiers
                roi = gray[y:y+h, x:x+w]
                
                # Check if this region contains question identifiers
                roi_text = self._detect_question_identifier(roi)
                
                question_blocks.append({
                    "bbox": (x, y, x+w, y+h),
                    "question_identifier": roi_text,
                    "area": w * h,
                    "position": (y, x)  # Sort by y-coordinate (top to bottom)
                })
        
        # Sort blocks by position (top to bottom, left to right)
        question_blocks.sort(key=lambda b: b["position"])
        
        return question_blocks
    
    def _detect_question_identifier(self, roi: np.ndarray) -> str:
        """
        Detect if a region contains a question identifier
        """
        # This is a simplified approach - in production you might use OCR to detect question numbers
        # For now, we'll use a simple pattern matching approach
        # In a real implementation, you'd use OCR to read the text in the region
        
        # Convert to string representation for pattern matching
        # This is just a placeholder - real OCR would be used here
        return f"Question {len(str(roi.sum())) % 10}"  # Placeholder
    
    def extract_answer_regions(self, page_image: Image.Image) -> List[Dict]:
        """
        Extract answer regions from the page, handling unordered questions
        """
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
        
        answer_regions = []
        for i, contour in enumerate(contours):
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter based on size (likely answer regions)
            if w > 150 and h > 80:  # Minimum size for answer regions
                # Crop the answer region
                cropped = page_image.crop((x, y, x+w, y+h))
                
                answer_regions.append({
                    "image": cropped,
                    "bbox": (x, y, x+w, y+h),
                    "area": w * h,
                    "position": (y, x),  # Used for ordering
                    "confidence": 0.0  # Will be updated by OCR
                })
        
        # Sort by position (top to bottom, left to right)
        answer_regions.sort(key=lambda r: r["position"])
        
        return answer_regions
