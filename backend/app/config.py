import os
from dotenv import load_dotenv

load_dotenv()

# Database configurations - Using only MongoDB
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017/exam_db")

# API Keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2-7b-vision")

# File storage
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

# Processing configurations
DPI = 300  # For PDF to image conversion
MAX_PAGES = 15  # Maximum pages to process

# Celery configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))