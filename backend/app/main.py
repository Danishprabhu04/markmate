from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AI Exam Paper Correction System",
    description="An AI-powered system for automated exam paper correction",
    version="1.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers with lazy initialization
try:
    from app.api.v1.endpoints import auth, exams
    app.include_router(auth.router, prefix="/api/v1", tags=["authentication"])
    app.include_router(exams.router, prefix="/api/v1", tags=["exams"])
except ImportError:
    # Lazy loading - will be resolved when needed
    pass

# Root endpoints
@app.get("/")
async def root():
    return {"message": "AI Exam Paper Correction System API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
