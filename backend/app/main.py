from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import auth, exams
from app.config import ACCESS_TOKEN_EXPIRE_MINUTES

app = FastAPI(
    title="AI Exam Paper Correction System",
    description="An AI-powered system for automated exam paper correction with authentication",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(exams.router, prefix="/api/v1/exams", tags=["exams"])

@app.get("/")
async def root():
    return {"message": "AI Exam Paper Correction System API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

from fastapi.responses import JSONResponse

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": str(exc.detail), "status_code": exc.status_code}
    )
