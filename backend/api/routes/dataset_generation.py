"""
API routes for dataset generation from raw text
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Dict
from sqlalchemy.orm import Session

from backend.core.dataset_generator import dataset_generator
from backend.models import get_db
from backend.util.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/datasets", tags=["dataset-generation"])


class GenerateRequest(BaseModel):
    """Request schema for dataset generation"""
    text: str = Field(..., min_length=10, description="Raw text to convert into dataset")
    model_name: str = Field(default="llama3.2", description="Model to use for generation")
    max_pairs: int = Field(default=50, ge=1, le=200, description="Maximum pairs to generate")


class GeneratedPair(BaseModel):
    """Schema for a generated instruction-output pair"""
    instruction: str
    input: str
    output: str


class GenerateResponse(BaseModel):
    """Response schema for dataset generation"""
    pairs: List[GeneratedPair]
    total_generated: int
    message: str


@router.post("/generate", response_model=GenerateResponse)
async def generate_dataset_from_text(
    request: GenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generate instruction-output pairs from raw text using AI
    
    - **text**: Raw text/information to process
    - **model_name**: Ollama model to use for generation (default: llama3.2)
    - **max_pairs**: Maximum number of pairs to generate (default: 50)
    """
    try:
        logger.info(f"Generating dataset from {len(request.text)} characters of text using model: {request.model_name}")
        
        # Update model if different from default
        if request.model_name != dataset_generator.model_name:
            dataset_generator.model_name = request.model_name
        
        # Generate pairs
        pairs = dataset_generator.generate_from_text(
            text=request.text,
            max_pairs=request.max_pairs
        )
        
        if not pairs:
            raise HTTPException(
                status_code=400,
                detail="Could not generate any valid pairs from the provided text. Please ensure the text contains meaningful information."
            )
        
        logger.success(f"[OK] Successfully generated {len(pairs)} pairs")
        
        return GenerateResponse(
            pairs=[GeneratedPair(**pair) for pair in pairs],
            total_generated=len(pairs),
            message=f"Successfully generated {len(pairs)} instruction-output pairs"
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is (don't wrap them)
        raise
    except RuntimeError as e:
        # Handle RuntimeError from dataset generator (connection/model errors)
        error_msg = str(e)
        logger.error(f"Runtime error generating dataset: {error_msg}")
        
        # Determine appropriate status code based on error message
        if "not running" in error_msg.lower():
            status_code = 503  # Service Unavailable
        elif "not found" in error_msg.lower():
            status_code = 400  # Bad Request
        else:
            status_code = 500  # Internal Server Error
        
        raise HTTPException(
            status_code=status_code,
            detail=error_msg
        )
    except Exception as e:
        # Handle any other unexpected errors
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Unexpected error generating dataset: {e}\n{error_trace}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate dataset: {str(e)}"
        )

