"""
Run the FastAPI application
"""
import uvicorn
from backend.config import config

if __name__ == "__main__":
    uvicorn.run(
        "backend.api.main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=True,  # Auto-reload on code changes (development only)
        log_level="info"
    )