"""
Helper functions for database operations
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.models import Dataset, Experiment, TestResult, QualityCheck, Comparison, TestPrompt
from backend.util.logger import get_logger

logger = get_logger(__name__)

# ============ Dataset Operations ============

def create_dataset(
    db: Session,
    name: str,
    file_path: str,
    num_examples: int,
    description: Optional[str] = None,
    stats: Optional[Dict[str, Any]] = None,
    train_file_path: Optional[str] = None,
    test_file_path: Optional[str] = None,
    train_examples: Optional[int] = None,
    test_examples: Optional[int] = None,
    split_ratio: float = 0.8
) -> Dataset:
    """Create a new dataset record"""
    try:
        dataset = Dataset(
            name=name,
            description=description,
            file_path=file_path,
            num_examples=num_examples,
            train_file_path=train_file_path,
            test_file_path=test_file_path,
            train_examples=train_examples,
            test_examples=test_examples,
            split_ratio=split_ratio,
            avg_instruction_length=stats.get('avg_instruction_length') if stats else None,
            avg_output_length=stats.get('avg_output_length') if stats else None,
            categories=stats.get('categories') if stats else None,
            stats_json=stats
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        logger.info(f"Created dataset: {name} with {num_examples} examples ({train_examples} train, {test_examples} test)")
        return dataset
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating dataset: {e}")
        raise

def get_dataset_by_id(db: Session, dataset_id: int) -> Optional[Dataset]:
    """Get dataset by ID"""
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()

def get_dataset_by_name(db: Session, name: str) -> Optional[Dataset]:
    """Get dataset by name"""
    return db.query(Dataset).filter(Dataset.name == name).first()

def get_all_datasets(db: Session, skip: int = 0, limit: int = 100) -> List[Dataset]:
    """Get all datasets with pagination"""
    return db.query(Dataset).offset(skip).limit(limit).all()

def delete_dataset(db: Session, dataset_id: int) -> bool:
    """Delete a dataset"""
    try:
        dataset = get_dataset_by_id(db, dataset_id)
        if dataset:
            db.delete(dataset)
            db.commit()
            logger.info(f"Deleted dataset: {dataset.name}")
            return True
        return False
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting dataset: {e}")
        raise

# ============ Experiment Operations ============

def create_experiment(
    db: Session,
    name: str,
    base_model: str,
    dataset_id: int,
    description: Optional[str] = None,
    epochs: int = 3,
    learning_rate: float = 0.0001,
    batch_size: int = 4,
    hyperparams: Optional[Dict[str, Any]] = None
) -> Experiment:
    """Create a new experiment"""
    try:
        experiment = Experiment(
            name=name,
            description=description,
            base_model=base_model,
            dataset_id=dataset_id,
            epochs=epochs,
            learning_rate=learning_rate,
            batch_size=batch_size,
            hyperparams_json=hyperparams,
            status="pending"
        )
        db.add(experiment)
        db.commit()
        db.refresh(experiment)
        logger.info(f"Created experiment: {name}")
        return experiment
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating experiment: {e}")
        raise

def update_experiment_status(
    db: Session,
    experiment_id: int,
    status: str,
    progress: Optional[float] = None,
    error_message: Optional[str] = None
) -> Optional[Experiment]:
    """Update experiment status"""
    try:
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if experiment:
            experiment.status = status
            if progress is not None:
                experiment.progress_percent = progress
            if error_message:
                experiment.error_message = error_message
            db.commit()
            db.refresh(experiment)
            logger.info(f"Updated experiment {experiment_id} status: {status}")
            return experiment
        return None
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating experiment status: {e}")
        raise

def get_experiment_by_id(db: Session, experiment_id: int) -> Optional[Experiment]:
    """Get experiment by ID"""
    return db.query(Experiment).filter(Experiment.id == experiment_id).first()

def get_all_experiments(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None
) -> List[Experiment]:
    """Get all experiments with optional filtering"""
    query = db.query(Experiment)
    if status:
        query = query.filter(Experiment.status == status)
    return query.order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()

def get_experiments_by_dataset(db: Session, dataset_id: int) -> List[Experiment]:
    """Get all experiments for a specific dataset"""
    return db.query(Experiment).filter(Experiment.dataset_id == dataset_id).all()

# ============ Test Result Operations ============

def create_test_result(
    db: Session,
    experiment_id: int,
    test_prompt: str,
    model_output: str,
    category: Optional[str] = None,
    response_time_ms: Optional[float] = None,
    score: Optional[float] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> TestResult:
    """Create a test result"""
    try:
        result = TestResult(
            experiment_id=experiment_id,
            test_prompt=test_prompt,
            category=category,
            model_output=model_output,
            response_time_ms=response_time_ms,
            output_length=len(model_output),
            score=score,
            metadata_json=metadata
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return result
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating test result: {e}")
        raise

def get_test_results_for_experiment(db: Session, experiment_id: int) -> List[TestResult]:
    """Get all test results for an experiment"""
    return db.query(TestResult).filter(TestResult.experiment_id == experiment_id).all()

# ============ Quality Check Operations ============

def create_quality_check(
    db: Session,
    experiment_id: int,
    check_name: str,
    category: str,
    base_score: Optional[float] = None,
    finetuned_score: Optional[float] = None,
    passed: Optional[bool] = None,
    details: Optional[Dict[str, Any]] = None,
    test_index: Optional[int] = None,
    predicted_output: Optional[str] = None,
    expected_output: Optional[str] = None,
    base_model_output: Optional[str] = None,
    exact_match_score: Optional[float] = None,
    token_overlap_score: Optional[float] = None,
    semantic_similarity_score: Optional[float] = None
) -> QualityCheck:
    """Create a quality check record"""
    try:
        improvement = None
        if base_score is not None and finetuned_score is not None and base_score > 0:
            improvement = ((finetuned_score - base_score) / base_score) * 100
        
        check = QualityCheck(
            experiment_id=experiment_id,
            check_name=check_name,
            category=category,
            test_index=test_index,
            predicted_output=predicted_output,
            expected_output=expected_output,
            base_model_output=base_model_output,
            exact_match_score=exact_match_score,
            token_overlap_score=token_overlap_score,
            semantic_similarity_score=semantic_similarity_score,
            base_model_score=base_score,
            finetuned_model_score=finetuned_score,
            improvement_percent=improvement,
            passed=passed,
            details=details
        )
        db.add(check)
        db.commit()
        db.refresh(check)
        return check
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating quality check: {e}")
        raise

def get_quality_checks_for_experiment(db: Session, experiment_id: int) -> List[QualityCheck]:
    """Get all quality checks for an experiment"""
    return db.query(QualityCheck).filter(QualityCheck.experiment_id == experiment_id).all()

# ============ Test Prompt Operations ============

def get_all_test_prompts(db: Session, category: Optional[str] = None, active_only: bool = True) -> List[TestPrompt]:
    """Get all test prompts, optionally filtered by category"""
    query = db.query(TestPrompt)
    if active_only:
        query = query.filter(TestPrompt.is_active == True)
    if category:
        query = query.filter(TestPrompt.category == category)
    return query.all()

def get_test_prompt_categories(db: Session) -> List[str]:
    """Get all unique test prompt categories"""
    results = db.query(TestPrompt.category).distinct().all()
    return [r[0] for r in results]