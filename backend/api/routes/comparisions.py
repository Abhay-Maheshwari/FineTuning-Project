"""
API routes for model comparison
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import time

from backend.api.schemes import (
    ComparisonRequest,
    ComparisonResponse,
    MessageResponse
)
from backend.models import get_db, Comparison
from backend.util.db_helper import get_experiment_by_id
from backend.core.ollama_client import ollama_client
from backend.util.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/comparisons", tags=["comparisons"])

@router.post("/", response_model=ComparisonResponse, status_code=201)
async def create_comparison(
    comparison_request: ComparisonRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new model comparison
    
    - **name**: Comparison name
    - **experiment_ids**: List of experiment IDs to compare (2-5)
    - **test_prompts**: List of prompts to test on all models
    """
    try:
        # Validate experiments exist and are completed
        experiments = []
        for exp_id in comparison_request.experiment_ids:
            experiment = get_experiment_by_id(db, exp_id)
            if not experiment:
                raise HTTPException(status_code=404, detail=f"Experiment {exp_id} not found")
            if experiment.status != "completed":
                raise HTTPException(status_code=400, detail=f"Experiment {exp_id} is not completed")
            if not experiment.fine_tuned_model_name:
                raise HTTPException(status_code=400, detail=f"Experiment {exp_id} has no fine-tuned model")
            experiments.append(experiment)
        
        # Run comparison tests
        comparison_results = {
            "experiments": [],
            "test_results": []
        }
        
        # Add experiment info
        for exp in experiments:
            comparison_results["experiments"].append({
                "id": exp.id,
                "name": exp.name,
                "model_name": exp.fine_tuned_model_name,
                "base_model": exp.base_model
            })
        
        # Test each prompt on each model
        for prompt_idx, prompt in enumerate(comparison_request.test_prompts):
            test_result = {
                "prompt_index": prompt_idx,
                "prompt": prompt,
                "responses": []
            }
            
            for exp in experiments:
                try:
                    # Normalize model name to include :latest tag if needed
                    from backend.core.ollama_client import normalize_model_name
                    model_name = normalize_model_name(exp.fine_tuned_model_name)
                    
                    start_time = time.time()
                    
                    response = ollama_client.generate(
                        model=model_name,
                        prompt=prompt
                    )
                    
                    end_time = time.time()
                    response_time_ms = (end_time - start_time) * 1000
                    
                    test_result["responses"].append({
                        "experiment_id": exp.id,
                        "model_name": exp.fine_tuned_model_name,
                        "response": response.get('response', ''),
                        "response_time_ms": response_time_ms,
                        "response_length": len(response.get('response', ''))
                    })
                    
                except Exception as e:
                    logger.warning(f"Failed to get response from {exp.fine_tuned_model_name}: {e}")
                    test_result["responses"].append({
                        "experiment_id": exp.id,
                        "model_name": exp.fine_tuned_model_name,
                        "error": str(e)
                    })
            
            comparison_results["test_results"].append(test_result)
        
        # Calculate summary statistics
        summary_stats = _calculate_comparison_summary(comparison_results)
        comparison_results["summary_stats"] = summary_stats
        
        # Save to database
        comparison = Comparison(
            name=comparison_request.name,
            experiment_ids=comparison_request.experiment_ids,
            results_json=comparison_results,
            summary=_generate_summary_text(comparison_results)
        )
        db.add(comparison)
        db.commit()
        db.refresh(comparison)
        
        logger.info(f"Created comparison: {comparison.name} (ID: {comparison.id})")
        
        return ComparisonResponse(
            id=comparison.id,
            name=comparison.name,
            experiment_ids=comparison.experiment_ids,
            results=comparison.results_json,
            summary=comparison.summary,
            created_at=comparison.created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/")
async def list_comparisons(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List all comparisons
    
    - **skip**: Number of records to skip
    - **limit**: Maximum number of records to return
    """
    try:
        comparisons = db.query(Comparison).offset(skip).limit(limit).all()
        
        return {
            "comparisons": [
                {
                    "id": c.id,
                    "name": c.name,
                    "experiment_ids": c.experiment_ids,
                    "summary": c.summary,
                    "created_at": c.created_at.isoformat()
                }
                for c in comparisons
            ],
            "total": len(comparisons)
        }
    except Exception as e:
        logger.error(f"Error listing comparisons: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{comparison_id}", response_model=ComparisonResponse)
async def get_comparison(
    comparison_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific comparison by ID
    
    - **comparison_id**: Comparison ID
    """
    comparison = db.query(Comparison).filter(Comparison.id == comparison_id).first()
    if not comparison:
        raise HTTPException(status_code=404, detail=f"Comparison {comparison_id} not found")
    
    return ComparisonResponse(
        id=comparison.id,
        name=comparison.name,
        experiment_ids=comparison.experiment_ids,
        results=comparison.results_json,
        summary=comparison.summary,
        created_at=comparison.created_at
    )

@router.delete("/{comparison_id}", response_model=MessageResponse)
async def delete_comparison(
    comparison_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a comparison
    
    - **comparison_id**: Comparison ID
    """
    try:
        comparison = db.query(Comparison).filter(Comparison.id == comparison_id).first()
        if not comparison:
            raise HTTPException(status_code=404, detail=f"Comparison {comparison_id} not found")
        
        db.delete(comparison)
        db.commit()
        
        return MessageResponse(
            message=f"Comparison '{comparison.name}' deleted successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def _calculate_comparison_summary(results: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate summary statistics for comparison"""
    summary = {
        "avg_response_times": {},
        "avg_response_lengths": {},
        "total_tests": len(results["test_results"])
    }
    
    # Calculate averages for each model
    for exp_info in results["experiments"]:
        exp_id = exp_info["id"]
        model_name = exp_info["model_name"]
        
        times = []
        lengths = []
        
        for test in results["test_results"]:
            for response in test["responses"]:
                if response.get("experiment_id") == exp_id and "error" not in response:
                    times.append(response.get("response_time_ms", 0))
                    lengths.append(response.get("response_length", 0))
        
        if times:
            summary["avg_response_times"][model_name] = sum(times) / len(times)
        if lengths:
            summary["avg_response_lengths"][model_name] = sum(lengths) / len(lengths)
    
    return summary

def _generate_summary_text(results: Dict[str, Any]) -> str:
    """Generate human-readable summary text"""
    summary_parts = []
    
    summary_parts.append(f"Compared {len(results['experiments'])} models")
    summary_parts.append(f"Ran {len(results['test_results'])} test prompts")
    
    # Find fastest model
    stats = results.get("summary_stats", {})
    if stats.get("avg_response_times"):
        fastest = min(stats["avg_response_times"].items(), key=lambda x: x[1])
        summary_parts.append(f"Fastest: {fastest[0]} ({fastest[1]:.1f}ms avg)")
    
    return ". ".join(summary_parts) + "."