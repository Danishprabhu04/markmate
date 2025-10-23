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
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self._device}")
    
    def load_ocr_model(self) -> Tuple[TrOCRProcessor, VisionEncoderDecoderModel]:
        """Load TrOCR model for handwriting recognition"""
        if not self._ocr_loaded:
            print("Loading TrOCR model...")
            self._ocr_processor = TrOCRProcessor.from_pretrained('microsoft/trocr-large-handwritten')
            self._ocr_model = VisionEncoderDecoderModel.from_pretrained('microsoft/trocr-large-handwritten')
            self._ocr_model.to(self._device)
            self._ocr_model.eval()
            self._ocr_loaded = True
            print("TrOCR model loaded successfully!")
        
        return self._ocr_processor, self._ocr_model
    
    def get_device(self) -> torch.device:
        """Get the device being used"""
        return self._device