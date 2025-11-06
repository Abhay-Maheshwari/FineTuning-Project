"""
API routes for dataset management
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from pathlib import Path

from backend.api.schemes import (
    DatasetCreate,
    DatasetResponse,
    DatasetListResponse,
    DatasetStatsResponse,
    DatasetQualityResponse,
    MessageResponse
)
from backend.models import get_db
from backend.util.db_helper import (
    create_dataset,
    get_dataset_by_id,
    get_dataset_by_name,
    get_all_datasets,
    delete_dataset
)
from backend.core.dataset_manager import dataset_manager
from backend.config import config
from backend.util.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/datasets", tags=["datasets"])

@router.post("/upload", response_model=DatasetResponse, status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Query(..., description="Dataset name"),
    description: str = Query(None, description="Dataset description"),
    db: Session = Depends(get_db)
):
    """
    Upload a new dataset file
    
    - **file**: JSONL file with instruction data
    - **name**: Unique name for the dataset
    - **description**: Optional description
    """
    try:
        # Check if name already exists
        existing = get_dataset_by_name(db, name)
        if existing:
            raise HTTPException(status_code=400, detail=f"Dataset with name '{name}' already exists")
        
        # Read file content
        content = await file.read()
        
        # Save file
        success, message, file_path = dataset_manager.save_uploaded_dataset(content, file.filename)
        if not success:
            raise HTTPException(status_code=400, detail=message)
        
        # Validate file
        is_valid, validation_message, num_examples = dataset_manager.validate_jsonl_file(file_path)
        if not is_valid:
            # Delete invalid file
            file_path.unlink()
            raise HTTPException(status_code=400, detail=f"Invalid dataset: {validation_message}")
        
        # Analyze dataset
        stats = dataset_manager.analyze_dataset(file_path)
        
        # Split dataset into train/test
        train_path, test_path, train_count, test_count = dataset_manager.split_dataset(file_path)
        
        if train_path is None or test_path is None:
            # Delete files if split failed
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail="Failed to split dataset")
        
        # Create database record
        dataset = create_dataset(
            db=db,
            name=name,
            file_path=str(file_path),
            num_examples=num_examples,
            description=description,
            stats=stats,
            train_file_path=str(train_path),
            test_file_path=str(test_path),
            train_examples=train_count,
            test_examples=test_count,
            split_ratio=config.TRAIN_TEST_SPLIT_RATIO
        )
        
        logger.info(f"Uploaded dataset: {name} ({num_examples} examples: {train_count} train, {test_count} test)")
        return dataset
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading dataset: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=DatasetListResponse)
async def list_datasets(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """
    List all datasets with pagination
    
    - **skip**: Number of records to skip
    - **limit**: Maximum number of records to return
    """
    try:
        datasets = get_all_datasets(db, skip=skip, limit=limit)
        total = len(datasets)  # In production, use count query
        
        return DatasetListResponse(
            datasets=datasets,
            total=total
        )
    except Exception as e:
        logger.error(f"Error listing datasets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific dataset by ID
    
    - **dataset_id**: Dataset ID
    """
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    return dataset

@router.get("/{dataset_id}/stats", response_model=DatasetStatsResponse)
async def get_dataset_stats(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed statistics for a dataset
    
    - **dataset_id**: Dataset ID
    """
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    
    file_path = Path(dataset.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Dataset file not found")
    
    stats = dataset_manager.analyze_dataset(file_path)
    if 'error' in stats:
        raise HTTPException(status_code=500, detail=stats['error'])
    
    return DatasetStatsResponse(**stats)

@router.get("/{dataset_id}/preview")
async def preview_dataset(
    dataset_id: int,
    n: int = Query(5, ge=1, le=20, description="Number of examples to preview"),
    db: Session = Depends(get_db)
):
    """
    Preview first N examples from a dataset
    
    - **dataset_id**: Dataset ID
    - **n**: Number of examples to return
    """
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    
    file_path = Path(dataset.file_path)
    examples = dataset_manager.preview_dataset(file_path, n=n)
    
    return {
        "dataset_id": dataset_id,
        "dataset_name": dataset.name,
        "preview_count": len(examples),
        "examples": examples
    }

@router.get("/{dataset_id}/quality", response_model=DatasetQualityResponse)
async def check_dataset_quality(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    """
    Run quality checks on a dataset
    
    - **dataset_id**: Dataset ID
    """
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    
    file_path = Path(dataset.file_path)
    quality = dataset_manager.check_dataset_quality(file_path)
    
    if 'error' in quality:
        raise HTTPException(status_code=500, detail=quality['error'])
    
    return DatasetQualityResponse(**quality)

@router.delete("/{dataset_id}", response_model=MessageResponse)
async def delete_dataset_endpoint(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a dataset
    
    - **dataset_id**: Dataset ID
    """
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=f"Dataset {dataset_id} not found")
    
    # Delete file
    file_path = Path(dataset.file_path)
    if file_path.exists():
        file_path.unlink()
    
    # Delete database record
    success = delete_dataset(db, dataset_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete dataset")
    
    return MessageResponse(
        message=f"Dataset '{dataset.name}' deleted successfully"
    )