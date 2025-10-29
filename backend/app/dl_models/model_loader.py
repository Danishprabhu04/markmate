import torch
from transformers import TrOCRProcessor, VisionEncoderDecoderModel
from typing import Tuple

class ModelLoader:
    """Singleton class to load and manage deep learning models"""
    
    _instance = None
    _ocr_model = None
    _ocr_processor = None
    _ocr_loaded = False
    _device = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelLoader, cls).__new__(cls)
            cls._instance._initialize_models()
        return cls._instance
    
    def _initialize_models(self):
        """Initialize device and load models"""
        # Force CPU for consistency - GPU often fails in containers/servers
        self._device = torch.device("cpu")
        print(f"Using device: {self._device} (forced for stability)")

    def load_ocr_model(self) -> Tuple[TrOCRProcessor, VisionEncoderDecoderModel]:
        """Load TrOCR model for handwriting recognition with robust error handling"""
        if not self._ocr_loaded:
            try:
                print("Loading TrOCR model...")
                self._ocr_processor = TrOCRProcessor.from_pretrained('microsoft/trocr-large-handwritten')
                self._ocr_model = VisionEncoderDecoderModel.from_pretrained('microsoft/trocr-large-handwritten')

                # Try to move to device, fallback gracefully
                try:
                    self._ocr_model.to(self._device)
                    print(f"TrOCR model loaded on {self._device}")
                except RuntimeError as gpu_error:
                    if 'cuda' in str(self._device):
                        print(f"GPU memory error: {str(gpu_error)}, falling back to CPU")
                        self._device = torch.device("cpu")
                        self._ocr_model.to(self._device)
                        print("TrOCR model loaded on CPU (fallback)")
                    else:
                        raise gpu_error

                self._ocr_model.eval()
                self._ocr_loaded = True
                print("TrOCR model loaded successfully!")

            except Exception as load_error:
                print(f"Critical error loading TrOCR model: {str(load_error)}")

                # Create minimal fallback processor for OCR text extraction
                class MinimalOCR:
                    def extract_text_with_confidence(self, image):
                        # Fallback: return empty text for now
                        return {
                            "text": "OCR_MODEL_NOT_LOADED",
                            "confidence": 0.0,
                            "confidence_scores": [],
                            "word_bboxes": []
                        }

                # Return dummy models to prevent crashes
                self._ocr_processor = None
                self._ocr_model = MinimalOCR()
                self._ocr_loaded = True
                print("Using fallback OCR (no actual processing)")

        return self._ocr_processor, self._ocr_model
    
    def get_device(self) -> torch.device:
        """Get the device being used"""
        return self._device
