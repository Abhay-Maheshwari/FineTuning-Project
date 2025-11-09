"""
Main FastAPI application
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from backend.config import config
from backend.util.logger import get_logger
from backend.models import init_db
from backend.api.routes import datasets, experiments, models, evaluation, comparisions, dataset_generation

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="LLM Fine-Tuning Platform API",
    description="API for fine-tuning large language models locally with Ollama",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(datasets.router)
app.include_router(experiments.router)
app.include_router(models.router)
app.include_router(evaluation.router)
app.include_router(comparisions.router)
app.include_router(dataset_generation.router)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("Starting LLM Fine-Tuning Platform API...")
    init_db()
    logger.success("✅ Database initialized")
    logger.info(f"API running on http://{config.API_HOST}:{config.API_PORT}")

@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("Shutting down API...")

# Serve frontend static files
FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

# Root endpoint - serve frontend HTML
@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint - serves the frontend web interface"""
    frontend_file = FRONTEND_DIR / "index.html"
    if frontend_file.exists():
        return FileResponse(frontend_file)
    else:
        # Fallback to API info if frontend not found
        return HTMLResponse(content="""
        <html>
            <head><title>LLM Fine-Tuning Platform API</title></head>
            <body>
                <h1>LLM Fine-Tuning Platform API</h1>
                <p>API is running. Access the documentation:</p>
                <ul>
                    <li><a href="/docs">Swagger UI</a></li>
                    <li><a href="/redoc">ReDoc</a></li>
                </ul>
                <p>Frontend not found. Please ensure frontend/index.html exists.</p>
            </body>
        </html>
        """)

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    from backend.core.ollama_client import ollama_client
    
    ollama_status = ollama_client.check_connection()
    
    return {
        "status": "healthy" if ollama_status else "degraded",
        "database": "connected",
        "ollama": "connected" if ollama_status else "disconnected"
    }

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle all uncaught exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )
