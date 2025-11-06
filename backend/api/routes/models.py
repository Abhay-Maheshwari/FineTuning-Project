"""
API routes for Ollama model management
"""
from fastapi import APIRouter, HTTPException, Query
from typing import List

from backend.api.schemes import (
    ModelInfo,
    ModelListResponse,
    TestPromptRequest,
    TestPromptResponse,
    MessageResponse
)
from backend.core.ollama_client import ollama_client
from backend.util.logger import get_logger
import time

logger = get_logger(__name__)
router = APIRouter(prefix="/models", tags=["models"])

@router.get("/", response_model=ModelListResponse)
async def list_models():
    """
    List all available models in Ollama
    """
    try:
        models = ollama_client.list_models()
        
        model_infos = [
            ModelInfo(
                name=m.get('name', ''),
                size=m.get('size'),
                modified_at=m.get('modified_at'),
                digest=m.get('digest')
            )
            for m in models
        ]
        
        return ModelListResponse(
            models=model_infos,
            total=len(model_infos)
        )
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{model_name}/info")
async def get_model_info(model_name: str):
    """
    Get detailed information about a specific model
    
    - **model_name**: Name of the model
    """
    try:
        info = ollama_client.get_model_info(model_name)
        if not info:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        return info
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/pull", response_model=MessageResponse)
async def pull_model(
    model_name: str = Query(..., description="Model name to pull from Ollama library")
):
    """
    Pull (download) a model from Ollama library
    
    - **model_name**: Name of model to pull (e.g., 'llama3.2', 'mistral')
    """
    try:
        logger.info(f"Pulling model: {model_name}")
        success = ollama_client.pull_model(model_name)
        
        if not success:
            raise HTTPException(status_code=500, detail=f"Failed to pull model '{model_name}'")
        
        return MessageResponse(
            message=f"Model '{model_name}' pulled successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pulling model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{model_name}", response_model=MessageResponse)
async def delete_model(model_name: str):
    """
    Delete a model from Ollama
    
    - **model_name**: Name of the model to delete
    """
    try:
        success = ollama_client.delete_model(model_name)
        if not success:
            raise HTTPException(status_code=500, detail=f"Failed to delete model '{model_name}'")
        
        return MessageResponse(
            message=f"Model '{model_name}' deleted successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test", response_model=TestPromptResponse)
async def test_model_with_prompt(request: TestPromptRequest):
    """
    Test a model with a specific prompt
    
    - **model_name**: Name of the model to test
    - **prompt**: Prompt to send to the model
    - **max_tokens**: Maximum tokens to generate
    """
    try:
        start_time = time.time()
        
        response = ollama_client.generate(
            model=request.model_name,
            prompt=request.prompt,
            options={"num_predict": request.max_tokens}
        )
        
        end_time = time.time()
        response_time_ms = (end_time - start_time) * 1000
        
        return TestPromptResponse(
            model_name=request.model_name,
            prompt=request.prompt,
            response=response.get('response', ''),
            response_time_ms=response_time_ms
        )
    except Exception as e:
        logger.error(f"Error testing model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def check_ollama_health():
    """
    Check if Ollama service is running and healthy
    """
    try:
        is_connected = ollama_client.check_connection()
        models = ollama_client.list_models() if is_connected else []
        
        return {
            "status": "healthy" if is_connected else "unhealthy",
            "connected": is_connected,
            "num_models": len(models)
        }
    except Exception as e:
        logger.error(f"Error checking Ollama health: {e}")
        return {
            "status": "unhealthy",
            "connected": False,
            "error": str(e)
        }