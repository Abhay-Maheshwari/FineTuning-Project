"""
Manages the complete lifecycle of fine-tuning experiments
"""
import threading
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.models import SessionLocal
from backend.util.db_helper import (
    get_experiment_by_id,
    update_experiment_status,
    get_dataset_by_id
)
from backend.core.finetune_pipeline import finetune_pipeline
from backend.util.logger import get_logger

logger = get_logger(__name__)

class ExperimentManager:
    """Orchestrates fine-tuning experiments"""
    
    def __init__(self):
        self.active_experiments: Dict[int, threading.Thread] = {}
    
    def start_experiment(
        self,
        experiment_id: int,
        system_prompt: Optional[str] = None,
        custom_parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Start a fine-tuning experiment in a background thread
        
        Args:
            experiment_id: ID of the experiment to start
            system_prompt: Optional system prompt for the model
            custom_parameters: Optional custom model parameters
        
        Returns:
            True if experiment started successfully
        """
        try:
            # Check if experiment is already running
            if experiment_id in self.active_experiments:
                logger.warning(f"Experiment {experiment_id} is already running")
                return False
            
            # Get experiment details from database
            db = SessionLocal()
            try:
                experiment = get_experiment_by_id(db, experiment_id)
                if not experiment:
                    logger.error(f"Experiment {experiment_id} not found")
                    return False
                
                # Get dataset
                dataset = get_dataset_by_id(db, experiment.dataset_id)
                if not dataset:
                    logger.error(f"Dataset {experiment.dataset_id} not found")
                    return False
                
                # Use train split for training
                training_data_path = dataset.train_file_path if dataset.train_file_path else dataset.file_path
                if not training_data_path:
                    logger.error(f"No training data path found for dataset {experiment.dataset_id}")
                    return False
                
                logger.info(f"Using training data: {training_data_path} ({dataset.train_examples} examples)")
                
                # Update status to running
                update_experiment_status(db, experiment_id, "running", progress=0)
                
                # Start fine-tuning in background thread
                thread = threading.Thread(
                    target=self._run_experiment,
                    args=(
                        experiment_id,
                        experiment.base_model,
                        Path(training_data_path),
                        experiment.name,
                        system_prompt,
                        custom_parameters
                    )
                )
                thread.start()
                
                self.active_experiments[experiment_id] = thread
                logger.info(f"Started experiment {experiment_id} in background")
                return True
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error starting experiment: {e}")
            return False
    
    def _run_experiment(
        self,
        experiment_id: int,
        base_model: str,
        dataset_path: Path,
        experiment_name: str,
        system_prompt: Optional[str],
        custom_parameters: Optional[Dict[str, Any]]
    ):
        """
        Internal method to run fine-tuning (runs in background thread)
        """
        db = SessionLocal()
        start_time = datetime.now()
        
        try:
            logger.info(f"[Experiment {experiment_id}] Starting fine-tuning")
            
            # Generate unique model name
            fine_tuned_model_name = f"{experiment_name.lower().replace(' ', '_')}"
            
            # Update database
            experiment = get_experiment_by_id(db, experiment_id)
            experiment.fine_tuned_model_name = fine_tuned_model_name
            experiment.started_at = start_time
            db.commit()
            
            # Run fine-tuning
            update_experiment_status(db, experiment_id, "running", progress=25)
            
            success = finetune_pipeline.create_fine_tuned_model(
                experiment_id=experiment_id,
                base_model=base_model,
                dataset_path=dataset_path,
                fine_tuned_model_name=fine_tuned_model_name,
                system_prompt=system_prompt,
                parameters=custom_parameters
            )
            
            end_time = datetime.now()
            training_time = (end_time - start_time).total_seconds()
            
            if success:
                # Update experiment as completed
                experiment = get_experiment_by_id(db, experiment_id)
                experiment.status = "completed"
                experiment.progress_percent = 100.0
                experiment.completed_at = end_time
                experiment.training_time_seconds = training_time
                db.commit()
                
                logger.success(f"[Experiment {experiment_id}] ✅ Completed in {training_time:.1f}s")
                
                # Test the model
                test_response = finetune_pipeline.test_model(
                    fine_tuned_model_name,
                    "Hello, introduce yourself."
                )
                if test_response:
                    logger.info(f"[Experiment {experiment_id}] Test response: {test_response[:100]}...")
            else:
                # Update experiment as failed
                update_experiment_status(
                    db,
                    experiment_id,
                    "failed",
                    error_message="Fine-tuning process failed"
                )
                logger.error(f"[Experiment {experiment_id}] ❌ Failed")
                
        except Exception as e:
            logger.error(f"[Experiment {experiment_id}] Exception: {e}")
            update_experiment_status(
                db,
                experiment_id,
                "failed",
                error_message=str(e)
            )
        finally:
            db.close()
            # Remove from active experiments
            if experiment_id in self.active_experiments:
                del self.active_experiments[experiment_id]
    
    def get_experiment_status(self, experiment_id: int) -> Dict[str, Any]:
        """Get current status of an experiment"""
        db = SessionLocal()
        try:
            experiment = get_experiment_by_id(db, experiment_id)
            if not experiment:
                return {'error': 'Experiment not found'}
            
            is_running = experiment_id in self.active_experiments
            
            # Default progress to 0.0 if None, or 100.0 if completed
            progress = experiment.progress_percent
            if progress is None:
                progress = 100.0 if experiment.status == 'completed' else 0.0
            
            return {
                'id': experiment.id,
                'name': experiment.name,
                'status': experiment.status,
                'progress': progress,
                'is_running': is_running,
                'error': experiment.error_message,
                'created_at': experiment.created_at.isoformat() if experiment.created_at else None,
                'started_at': experiment.started_at.isoformat() if experiment.started_at else None,
                'completed_at': experiment.completed_at.isoformat() if experiment.completed_at else None,
                'training_time': experiment.training_time_seconds
            }
        finally:
            db.close()
    
    def cancel_experiment(self, experiment_id: int) -> bool:
        """
        Cancel a running experiment
        
        Note: This is a soft cancel - we can't really stop Ollama mid-training,
        but we can mark it as cancelled in our database
        """
        try:
            if experiment_id not in self.active_experiments:
                logger.warning(f"Experiment {experiment_id} is not running")
                return False
            
            db = SessionLocal()
            try:
                update_experiment_status(
                    db,
                    experiment_id,
                    "cancelled",
                    error_message="Cancelled by user"
                )
                logger.info(f"Cancelled experiment {experiment_id}")
                return True
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error cancelling experiment: {e}")
            return False

# Create singleton instance
experiment_manager = ExperimentManager()