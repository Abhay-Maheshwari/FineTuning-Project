"""
API routes for experiment management
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.api.schemes import (
    ExperimentCreate,
    ExperimentResponse,
    ExperimentListResponse,
    ExperimentStatusResponse,
    ExperimentUpdateRequest,
    MessageResponse
)
from backend.models import get_db, Experiment
from backend.util.db_helper import (
    create_experiment,
    get_experiment_by_id,
    get_all_experiments,
    get_dataset_by_id,
    update_experiment_status
)
from backend.core.experiment_manager import experiment_manager
from backend.core.ollama_client import ollama_client
from backend.util.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/experiments", tags=["experiments"])

@router.post("/", response_model=ExperimentResponse, status_code=201)
async def create_new_experiment(
    experiment: ExperimentCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new fine-tuning experiment
    
    - **name**: Experiment name
    - **base_model**: Base model to fine-tune
    - **dataset_id**: Dataset to use for training
    - **epochs**: Number of training epochs
    - **learning_rate**: Learning rate
    - **batch_size**: Batch size
    - **system_prompt**: Optional system prompt
    """
    try:
        # Verify dataset exists
        dataset = get_dataset_by_id(db, experiment.dataset_id)
        if not dataset:
            raise HTTPException(status_code=404, detail=f"Dataset {experiment.dataset_id} not found")
        
        # Verify base model exists in Ollama
        models = ollama_client.list_models()
        model_names = [m['name'] for m in models]
        
        # Check exact match or base name match
        model_found = any(
            experiment.base_model == name or experiment.base_model in name 
            for name in model_names
        )
        
        if not model_found:
            raise HTTPException(
                status_code=404,
                detail=f"Base model '{experiment.base_model}' not found in Ollama. Available: {model_names}"
            )
        
        # Create experiment record
        new_experiment = create_experiment(
            db=db,
            name=experiment.name,
            base_model=experiment.base_model,
            dataset_id=experiment.dataset_id,
            description=experiment.description,
            epochs=experiment.epochs,
            learning_rate=experiment.learning_rate,
            batch_size=experiment.batch_size,
            hyperparams=experiment.custom_parameters
        )
        
        logger.info(f"Created experiment: {experiment.name} (ID: {new_experiment.id})")
        return new_experiment
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating experiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{experiment_id}/start", response_model=MessageResponse)
async def start_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Start a fine-tuning experiment
    
    - **experiment_id**: Experiment ID to start
    """
    try:
        # Get experiment
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        # Check if already running or completed
        if experiment.status == "running":
            raise HTTPException(status_code=400, detail="Experiment is already running")
        if experiment.status == "completed":
            raise HTTPException(status_code=400, detail="Experiment already completed")
        
        # Start experiment
        success = experiment_manager.start_experiment(
            experiment_id=experiment_id,
            system_prompt=experiment.hyperparams_json.get('system_prompt') if experiment.hyperparams_json else None,
            custom_parameters=experiment.hyperparams_json
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to start experiment")
        
        return MessageResponse(
            message=f"Experiment '{experiment.name}' started successfully",
            details={"experiment_id": experiment_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting experiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=ExperimentListResponse)
async def list_experiments(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: Session = Depends(get_db)
):
    """
    List all experiments with optional filtering
    
    - **skip**: Number of records to skip
    - **limit**: Maximum number of records to return
    - **status**: Filter by status (pending, running, completed, failed)
    """
    try:
        experiments = get_all_experiments(db, skip=skip, limit=limit, status=status)
        total = len(experiments)
        
        return ExperimentListResponse(
            experiments=experiments,
            total=total
        )
    except Exception as e:
        logger.error(f"Error listing experiments: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific experiment by ID
    
    - **experiment_id**: Experiment ID
    """
    experiment = get_experiment_by_id(db, experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
    return experiment

@router.get("/{experiment_id}/status", response_model=ExperimentStatusResponse)
async def get_experiment_status(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Get current status of an experiment
    
    - **experiment_id**: Experiment ID
    """
    status = experiment_manager.get_experiment_status(experiment_id)
    if 'id' not in status:  # Check if experiment wasn't found
        raise HTTPException(status_code=404, detail=status['error'])
    return ExperimentStatusResponse(**status)

@router.patch("/{experiment_id}", response_model=ExperimentResponse)
async def update_experiment(
    experiment_id: int,
    update_data: ExperimentUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Update experiment metadata (notes, favorites, etc.)
    
    - **experiment_id**: Experiment ID
    - **notes**: Update notes
    - **is_favorite**: Mark as favorite
    - **is_production**: Mark as production-ready
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        # Update fields
        if update_data.notes is not None:
            experiment.notes = update_data.notes
        if update_data.is_favorite is not None:
            experiment.is_favorite = update_data.is_favorite
        if update_data.is_production is not None:
            experiment.is_production = update_data.is_production
        
        db.commit()
        db.refresh(experiment)
        
        return experiment
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating experiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{experiment_id}/cancel", response_model=MessageResponse)
async def cancel_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Cancel a running experiment
    
    - **experiment_id**: Experiment ID
    """
    try:
        success = experiment_manager.cancel_experiment(experiment_id)
        if not success:
            raise HTTPException(status_code=400, detail="Experiment is not running or cannot be cancelled")
        
        return MessageResponse(
            message=f"Experiment {experiment_id} cancelled"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling experiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{experiment_id}", response_model=MessageResponse)
async def delete_experiment(
    experiment_id: int,
    delete_model: bool = Query(False, description="Also delete the fine-tuned model from Ollama"),
    db: Session = Depends(get_db)
):
    """
    Delete an experiment
    
    - **experiment_id**: Experiment ID
    - **delete_model**: If true, also delete the fine-tuned model
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        # Delete model if requested
        if delete_model and experiment.fine_tuned_model_name:
            try:
                ollama_client.delete_model(experiment.fine_tuned_model_name)
            except Exception as e:
                logger.warning(f"Failed to delete model: {e}")
        
        # Delete database record
        db.delete(experiment)
        db.commit()
        
        return MessageResponse(
            message=f"Experiment '{experiment.name}' deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting experiment: {e}")
        raise HTTPException(status_code=500, detail=str(e))