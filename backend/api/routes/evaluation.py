"""
API routes for model evaluation and testing
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import time

from backend.api.schemes import (
    TestResultResponse,
    MessageResponse
)
from backend.models import get_db, TestPrompt
from backend.util.db_helper import (
    get_experiment_by_id,
    create_test_result,
    get_test_results_for_experiment,
    get_all_test_prompts,
    get_quality_checks_for_experiment
)
from backend.core.ollama_client import ollama_client
from backend.core.quality_checker import quality_checker  # Legacy support
from backend.core.dataset_evaluator import dataset_evaluator  # New evaluator
from backend.core.change_analyzer import change_analyzer
from backend.core.batch_evaluator import batch_evaluator
from backend.util.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/evaluation", tags=["evaluation"])

@router.post("/experiments/{experiment_id}/run-tests", response_model=MessageResponse)
async def run_evaluation_tests(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Run automated evaluation tests on an experiment's fine-tuned model
    
    - **experiment_id**: Experiment ID
    """
    try:
        # Get experiment
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        if experiment.status != "completed":
            raise HTTPException(status_code=400, detail="Experiment must be completed before evaluation")
        
        if not experiment.fine_tuned_model_name:
            raise HTTPException(status_code=400, detail="No fine-tuned model found for this experiment")
        
        # Get test prompts
        test_prompts = get_all_test_prompts(db, active_only=True)
        if not test_prompts:
            raise HTTPException(status_code=400, detail="No test prompts available")
        
        # Run tests
        results_count = 0
        # Normalize model name to include :latest tag if needed
        from backend.core.ollama_client import normalize_model_name
        model_name = normalize_model_name(experiment.fine_tuned_model_name)
        
        for test_prompt in test_prompts:
            try:
                start_time = time.time()
                
                response = ollama_client.generate(
                    model=model_name,
                    prompt=test_prompt.prompt_text
                )
                
                end_time = time.time()
                response_time_ms = (end_time - start_time) * 1000
                
                # Save result
                create_test_result(
                    db=db,
                    experiment_id=experiment_id,
                    test_prompt=test_prompt.prompt_text,
                    model_output=response.get('response', ''),
                    category=test_prompt.category,
                    response_time_ms=response_time_ms
                )
                results_count += 1
                
            except Exception as e:
                logger.warning(f"Failed to test prompt: {e}")
                continue
        
        return MessageResponse(
            message=f"Evaluation completed: {results_count} tests run",
            details={"experiment_id": experiment_id, "tests_run": results_count}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running evaluation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/experiments/{experiment_id}/results", response_model=List[TestResultResponse])
async def get_experiment_results(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all test results for an experiment
    
    - **experiment_id**: Experiment ID
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        results = get_test_results_for_experiment(db, experiment_id)
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test-prompts")
async def list_test_prompts(
    category: str = None,
    db: Session = Depends(get_db)
):
    """
    List all available test prompts
    
    - **category**: Optional filter by category
    """
    try:
        prompts = get_all_test_prompts(db, category=category, active_only=True)
        return {
            "prompts": [
                {
                    "id": p.id,
                    "category": p.category,
                    "prompt_text": p.prompt_text,
                    "expected_behavior": p.expected_behavior
                }
                for p in prompts
            ],
            "total": len(prompts)
        }
    except Exception as e:
        logger.error(f"Error listing test prompts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test-prompts", response_model=MessageResponse)
async def create_test_prompt(
    category: str,
    prompt_text: str,
    expected_behavior: str = None,
    db: Session = Depends(get_db)
):
    """
    Create a new test prompt
    
    - **category**: Category of the test
    - **prompt_text**: The prompt text
    - **expected_behavior**: Description of expected behavior
    """
    try:
        test_prompt = TestPrompt(
            category=category,
            prompt_text=prompt_text,
            expected_behavior=expected_behavior,
            is_active=True
        )
        db.add(test_prompt)
        db.commit()
        
        return MessageResponse(
            message="Test prompt created successfully",
            details={"id": test_prompt.id}
        )
    except Exception as e:
        logger.error(f"Error creating test prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/experiments/{experiment_id}/quality-check", response_model=MessageResponse)
async def run_quality_check(
    experiment_id: int,
    max_samples: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    Run dataset-based evaluation on an experiment using test split
    
    - **experiment_id**: Experiment ID
    - **max_samples**: Optional maximum number of test samples to evaluate (default: 100)
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        if experiment.status != "completed":
            raise HTTPException(status_code=400, detail="Experiment must be completed before evaluation")
        
        # Run dataset-based evaluation using test split
        results = dataset_evaluator.evaluate_on_test_set(
            db=db,
            experiment_id=experiment_id,
            max_samples=max_samples
        )
        
        if 'error' in results:
            raise HTTPException(status_code=400, detail=results['error'])
        
        return MessageResponse(
            message=f"Evaluation completed on {results.get('test_samples_evaluated', 0)} test samples",
            details=results
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running evaluation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/experiments/{experiment_id}/quality-results")
async def get_quality_results(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """
    Get quality check results for an experiment
    
    - **experiment_id**: Experiment ID
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        quality_checks = get_quality_checks_for_experiment(db, experiment_id)
        
        return {
            "experiment_id": experiment_id,
            "quality_checks": [
                {
                    "id": qc.id,
                    "check_name": qc.check_name,
                    "category": qc.category,
                    "base_model_score": qc.base_model_score,
                    "finetuned_model_score": qc.finetuned_model_score,
                    "improvement_percent": qc.improvement_percent,
                    "passed": qc.passed,
                    "details": qc.details,
                    "created_at": qc.created_at.isoformat()
                }
                for qc in quality_checks
            ],
            "total": len(quality_checks)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting quality results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/experiments/{experiment_id}/changes")
async def analyze_experiment_changes(
    experiment_id: int,
    num_prompts: int = 10,
    db: Session = Depends(get_db)
):
    """
    Analyze what changed after fine-tuning
    
    - **experiment_id**: Experiment ID
    - **num_prompts**: Number of test prompts to use
    """
    try:
        experiment = get_experiment_by_id(db, experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        
        if experiment.status != "completed":
            raise HTTPException(status_code=400, detail="Experiment must be completed")
        
        # Analyze changes
        changes = change_analyzer.analyze_changes(
            db=db,
            experiment_id=experiment_id,
            num_test_prompts=num_prompts
        )
        
        if 'error' in changes:
            raise HTTPException(status_code=400, detail=changes['error'])
        
        return changes
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing changes: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class BatchEvaluateRequest(BaseModel):
    """Request model for batch evaluation"""
    experiment_ids: List[int]
    test_prompt_categories: Optional[List[str]] = None
    max_prompts_per_category: int = 5

@router.post("/batch-evaluate")
async def batch_evaluate_experiments(
    request: BatchEvaluateRequest,
    db: Session = Depends(get_db)
):
    """
    Evaluate multiple experiments in batch and compare them
    
    - **experiment_ids**: List of experiment IDs to evaluate
    - **test_prompt_categories**: Optional list of categories to test
    - **max_prompts_per_category**: Max prompts per category (default: 5)
    """
    try:
        results = batch_evaluator.evaluate_experiments(
            db=db,
            experiment_ids=request.experiment_ids,
            test_prompt_categories=request.test_prompt_categories,
            max_prompts_per_category=request.max_prompts_per_category
        )
        
        if 'error' in results:
            raise HTTPException(status_code=400, detail=results['error'])
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch evaluation: {e}")
        raise HTTPException(status_code=500, detail=str(e))