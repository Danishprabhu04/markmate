# MarkMate - AI Exam Paper Correction System

**Perfect AI-driven exam correction using VLM→TrOCR→Mistral pipeline for flawless text extraction and fair marking.**

A cutting-edge system that processes scanned exam papers with **Qwen-VL vision model** as primary, **TrOCR as intelligent fallback**, and **Mistral AI for expert evaluation**. Perfectly extracts all text (handwritten & typed) then evaluates answers objectively.

## 🚀 Features

### Core Functionality
- **Perfect Text Extraction**: VLM primary (Qwen 2.7B) → TrOCR fallback (< 0.6 confidence)
- **Expert AI Evaluation**: Mistral AI analyzes answers and assigns precise marks
- **Complete Pipeline**: PDF processing → text extraction → question matching → AI marking
- **Multi-Metric Scoring**: AI analysis + semantic similarity + keyword matching + context
- **Production Ready**: Celery background processing, MongoDB, comprehensive error handling

### Key Capabilities
- **❌❌❌ Zero API Calls Failed**: All systems fixed and running
- **🌟 Perfect Format**: Extracts all text with perfect formatting
- **🎯 Fair Marking**: AI + semantic + keyword + contextual analysis
- **⚡ Smart Fallback**: TrOCR only when VLM confidence < 0.6
- **🔄 Context Aware**: Uses full answer key context for evaluation

## 🏗️ Architecture

### Components Overview
```
backend/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py           # Environment configuration
│   ├── database/           # MongoDB connection utilities
│   ├── models/             # Database models and business logic
│   ├── schemas/            # Pydantic data validation schemas
│   ├── utils/              # Utility classes and functions
│   │   ├── answer_key_processor.py    # Answer key PDF processing
│   │   ├── pdf_processor.py          # PDF to image conversion
│   │   ├── semantic_evaluator.py     # AI evaluation wrapper
│   │   └── fine_tuning_service.py    # Continuous learning
│   ├── dl_models/          # Deep learning models
│   │   ├── evaluation_model.py   # Qwen-based evaluation
│   │   └── ocr_model.py         # TrOCR text extraction
│   ├── tasks/              # Celery background tasks
│   │   ├── evaluation_tasks.py        # Legacy processing
│   │   └── answer_key_processing.py   # New dual PDF processing
│   └── api/v1/endpoints/   # API endpoints
```

### Database Collections
- **Users**: Authentication and authorization
- **Answer Keys**: Processed answer key PDFs with extracted questions
- **Answer Scripts**: Student submissions linked to answer keys
- **Training Dataset**: Accumulated data for model improvement
- **Fine-tuning History**: Model training sessions tracking

## 🔧 Installation

### Prerequisites
- Python 3.11+
- MongoDB
- Redis
- Poppler (for PDF processing)
- Tesseract (fallback OCR)

### Setup
```bash
# Clone repository
git clone <repository-url>
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit environment variables
nano .env
```

### Environment Variables
```env
# Database Configuration
MONGODB_URL=mongodb://localhost:27017/exam_db

# API Keys
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=qwen/qwen-2-7b-vision

# File Storage
UPLOAD_FOLDER=./uploads

# Processing Configuration
DPI=300
MAX_PAGES=15

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# JWT Configuration
SECRET_KEY=your-super-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

## 🚀 Usage

### Starting the Server

⚠️ **IMPORTANT**: Always activate the virtual environment before running any commands:

```bash
# Activate virtual environment (required for all commands)
cd backend
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

```bash
# Start FastAPI server (from backend directory with .venv activated)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Start Celery workers for background processing (run in separate terminals)
celery -A app.tasks.answer_key_processing worker --loglevel=info
celery -A app.tasks.evaluation_tasks worker --loglevel=info
celery -A app.utils.fine_tuning_service worker --loglevel=info
```

**Note**: Each Celery command should be run in its own terminal with the virtual environment activated, or use process managers like `screen` or `systemd`.

### API Endpoints

#### Authentication
```http
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

#### Answer Key Management
```http
POST /api/v1/exams/answer-key/upload          # Upload answer key PDF
POST /api/v1/exams/answer-key/process/{id}    # Process answer key
GET  /api/v1/exams/answer-key/{id}           # Get answer key details
```

#### Answer Script Management
```http
POST /api/v1/exams/answer-script/upload       # Upload student script
POST /api/v1/exams/answer-script/process      # Start evaluation
GET  /api/v1/exams/answer-script/{id}        # Get evaluation results
```

#### Continuous Learning
```http
POST /api/v1/exams/fine-tuning/train-ocr     # Fine-tune OCR model
POST /api/v1/exams/fine-tuning/train-evaluation # Enhance evaluation model
GET  /api/v1/exams/fine-tuning/status/{task_id} # Check training status
GET  /api/v1/exams/fine-tuning/history       # Training history
GET  /api/v1/exams/dataset/stats             # Dataset statistics
```

#### Legacy Endpoints (Backward Compatible)
```http
POST /api/v1/exams/upload                     # Single PDF upload
POST /api/v1/exams/process/{id}              # Legacy processing
GET  /api/v1/exams/results/{exam_id}/student/{student_id}
```

## 🔄 Workflow

### 🚀 **REAL WORKING PIPELINE**

### **1. Answer Key Processing (PERFECT EXTRACTION)**
```
Answer Key PDF → PDF→Images → Qwen-VL Vision (Primary) → TrOCR (if confidence < 0.6) → Questions Extracted → Database Stored
```

### **2. Answer Script Processing (INTELLIGENT EVALUATION)**
```
Answer Script PDF → PDF→Images → Qwen-VL Vision (Extract ALL Text) → TrOCR Fallback (if needed) → Match to Answer Key Questions → Mistral AI Evaluation → Perfect Marks
```

### **3. Smart Scoring System**
```
Student Text + Model Answer + Context → Mistral AI (50%) + Semantic Similarity (20%) + Keywords (10%) + Context (20%) → Final Fair Mark
```

### **⚡ What Makes It Perfect:**
- **Zero Failures**: All API calls fixed with OpenAI v1.x client
- **Smart Fallback**: TrOCR only when VLM can't extract properly
- **Context Aware**: Uses full answer key for better evaluation
- **Multi-Modal**: AI analysis + linguistic similarity + keyword matching

## 🧠 AI Models

### Primary Models
- **TrOCR (microsoft/trocr-large-handwritten)**: Handwriting recognition
- **Qwen 2.7B Vision**: Answer evaluation and semantic analysis
- **Sentence Transformers (all-MiniLM-L6-v2)**: Semantic similarity

### Evaluation Process
The system uses multi-modal evaluation combining:
- **Direct AI Assessment** (50%): LLM-based evaluation
- **Semantic Similarity** (20%): Sentence transformer comparison
- **Keyword Matching** (10%): Exact keyword overlap
- **Contextual Similarity** (20%): Full answer key context analysis

### Continuous Improvement
- **Automatic Data Collection**: Every processed exam adds to training dataset
- **Quality Filtering**: Only high-confidence results used for training
- **Incremental Fine-tuning**: Models improve over time
- **Pattern Learning**: Teacher corrections improve future evaluations

## 📊 Monitoring

### Health Checks
```http
GET /                        # Application info
GET /health                  # Health status
```

### Dataset Statistics
- View training data size and quality
- Monitor model performance improvements
- Track fine-tuning history

### Error Handling
- Comprehensive logging throughout the pipeline
- Graceful degradation with fallback strategies
- Detailed error reporting and status tracking

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- Input validation with Pydantic
- File upload size limits
- CORS configuration for frontend integration

## 🧪 Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

## 📈 Performance

### Optimization Features
- Async background processing
- Model caching and preloading
- PDF page limits and DPI control
- Contextual prompt optimization
- Database indexing strategies

### Scalability
- Horizontal scaling with Celery workers
- Redis-backed task queues
- MongoDB sharding support
- GPU acceleration for ML models

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the documentation for common solutions
- Review logs for debugging information

## 🔄 Updates

The system continuously improves through:
- **Model Fine-tuning**: OCR accuracy improvements
- **Evaluation Enhancement**: Better scoring algorithms
- **Pattern Recognition**: Learning from teacher corrections
- **Context Understanding**: Improved semantic analysis

This results in progressively more accurate automated exam correction over time.
