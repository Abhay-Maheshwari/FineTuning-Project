"""
Dataset-based evaluation for fine-tuned models
Evaluates models using test splits from uploaded datasets
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from pathlib import Path
import json
import time

from backend.config import config
from backend.util.db_helper import (
    get_experiment_by_id,
    create_quality_check,
    get_dataset_by_id
)
from backend.core.ollama_client import ollama_client, normalize_model_name
from backend.core.evaluation_metric import evaluation_metrics
from backend.util.logger import get_logger

logger = get_logger(__name__)

class DatasetEvaluator:
    """Evaluates fine-tuned models using test split from dataset"""
    
    def __init__(self):
        self.metrics = evaluation_metrics
    
    def evaluate_on_test_set(
        self,
        db: Session,
        experiment_id: int,
        max_samples: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Evaluate experiment's fine-tuned model on test split
        
        Args:
            db: Database session
            experiment_id: Experiment to evaluate
            max_samples: Maximum number of test samples to use (default from config)
        
        Returns:
            Dictionary with evaluation results
        """
        try:
            # Get experiment
            experiment = get_experiment_by_id(db, experiment_id)
            if not experiment:
                return {'error': f'Experiment {experiment_id} not found'}
            
            if experiment.status != 'completed':
                return {'error': 'Experiment must be completed before evaluation'}
            
            if not experiment.fine_tuned_model_name:
                return {'error': 'No fine-tuned model found'}
            
            # Get dataset
            dataset = get_dataset_by_id(db, experiment.dataset_id)
            if not dataset:
                return {'error': f'Dataset {experiment.dataset_id} not found'}
            
            if not dataset.test_file_path:
                return {'error': 'Dataset has no test split. Please re-upload the dataset.'}
            
            logger.info(f"Running evaluation for experiment {experiment_id} using test split")
            
            # Load test samples
            test_samples = self._load_test_samples(
                Path(dataset.test_file_path),
                max_samples or config.MAX_TEST_SAMPLES_FOR_EVAL
            )
            
            if not test_samples:
                return {'error': 'No test samples found'}
            
            logger.info(f"Evaluating on {len(test_samples)} test samples")
            
            # Normalize model names
            base_model = experiment.base_model
            finetuned_model = normalize_model_name(experiment.fine_tuned_model_name)
            
            # Evaluate each test sample
            results = {
                'experiment_id': experiment_id,
                'test_samples_evaluated': len(test_samples),
                'evaluations': [],
                'summary': {}
            }
            
            for idx, sample in enumerate(test_samples):
                eval_result = self._evaluate_sample(
                    db=db,
                    experiment_id=experiment_id,
                    test_index=idx,
                    sample=sample,
                    base_model=base_model,
                    finetuned_model=finetuned_model
                )
                results['evaluations'].append(eval_result)
                
                # Rate limiting
                time.sleep(0.5)
            
            # Calculate summary statistics
            results['summary'] = self._calculate_summary(results['evaluations'])
            
            logger.success(f"Evaluation completed for experiment {experiment_id}")
            return results
            
        except Exception as e:
            logger.error(f"Error running evaluation: {e}")
            return {'error': str(e)}
    
    def _load_test_samples(
        self,
        test_file_path: Path,
        max_samples: int
    ) -> List[Dict[str, Any]]:
        """Load test samples from test split file"""
        try:
            samples = []
            with open(test_file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            sample = json.loads(line)
                            samples.append(sample)
                            if len(samples) >= max_samples:
                                break
                        except json.JSONDecodeError:
                            continue
            
            logger.info(f"Loaded {len(samples)} test samples")
            return samples
            
        except Exception as e:
            logger.error(f"Error loading test samples: {e}")
            return []
    
    def _evaluate_sample(
        self,
        db: Session,
        experiment_id: int,
        test_index: int,
        sample: Dict[str, Any],
        base_model: str,
        finetuned_model: str
    ) -> Dict[str, Any]:
        """Evaluate a single test sample"""
        try:
            # Extract prompt and expected output
            instruction = sample.get('instruction', '')
            input_text = sample.get('input', '')
            expected_output = sample.get('output', '')
            
            # Create prompt
            prompt = instruction
            if input_text:
                prompt += f"\n\n{input_text}"
            
            # Get base model response
            base_response = ollama_client.generate(
                model=base_model,
                prompt=prompt
            )
            base_output = base_response.get('response', '')
            
            # Get fine-tuned model response
            finetuned_response = ollama_client.generate(
                model=finetuned_model,
                prompt=prompt
            )
            predicted_output = finetuned_response.get('response', '')
            
            # Calculate metrics
            exact_match = self.metrics.calculate_exact_match(predicted_output, expected_output)
            token_overlap = self.metrics.calculate_token_overlap(predicted_output, expected_output)
            semantic_similarity = self.metrics.calculate_semantic_similarity(predicted_output, expected_output)
            
            # Calculate overall scores (combining metrics)
            finetuned_score = (exact_match + token_overlap['f1'] + semantic_similarity) / 3
            
            # Also calculate base model score for comparison
            base_exact_match = self.metrics.calculate_exact_match(base_output, expected_output)
            base_token_overlap = self.metrics.calculate_token_overlap(base_output, expected_output)
            base_semantic_similarity = self.metrics.calculate_semantic_similarity(base_output, expected_output)
            base_score = (base_exact_match + base_token_overlap['f1'] + base_semantic_similarity) / 3
            
            # Determine if passed (fine-tuned model is better than base model)
            passed = finetuned_score > base_score
            
            # Save to database
            category = sample.get('category', 'general')
            create_quality_check(
                db=db,
                experiment_id=experiment_id,
                check_name=f"Test Sample {test_index}",
                category=category,
                test_index=test_index,
                predicted_output=predicted_output,
                expected_output=expected_output,
                base_model_output=base_output,
                exact_match_score=exact_match,
                token_overlap_score=token_overlap['f1'],
                semantic_similarity_score=semantic_similarity,
                base_score=base_score,
                finetuned_score=finetuned_score,
                passed=passed,
                details={
                    'instruction': instruction,
                    'input': input_text,
                    'token_overlap_precision': token_overlap['precision'],
                    'token_overlap_recall': token_overlap['recall']
                }
            )
            
            return {
                'test_index': test_index,
                'exact_match': exact_match,
                'token_overlap_f1': token_overlap['f1'],
                'semantic_similarity': semantic_similarity,
                'finetuned_score': finetuned_score,
                'base_score': base_score,
                'passed': passed
            }
            
        except Exception as e:
            logger.warning(f"Failed to evaluate test sample {test_index}: {e}")
            return {
                'test_index': test_index,
                'error': str(e),
                'passed': False
            }
    
    def _calculate_summary(self, evaluations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate summary statistics from all evaluations"""
        if not evaluations:
            return {}
        
        # Filter out failed evaluations
        valid_evals = [e for e in evaluations if 'error' not in e]
        
        if not valid_evals:
            return {'error': 'No valid evaluations'}
        
        # Calculate averages
        avg_exact_match = sum(e.get('exact_match', 0) for e in valid_evals) / len(valid_evals)
        avg_token_overlap = sum(e.get('token_overlap_f1', 0) for e in valid_evals) / len(valid_evals)
        avg_semantic_similarity = sum(e.get('semantic_similarity', 0) for e in valid_evals) / len(valid_evals)
        avg_finetuned_score = sum(e.get('finetuned_score', 0) for e in valid_evals) / len(valid_evals)
        avg_base_score = sum(e.get('base_score', 0) for e in valid_evals) / len(valid_evals)
        
        # Calculate pass rate
        passed_count = sum(1 for e in valid_evals if e.get('passed', False))
        pass_rate = (passed_count / len(valid_evals)) * 100 if valid_evals else 0
        
        # Calculate improvement
        improvement_percent = ((avg_finetuned_score - avg_base_score) / avg_base_score * 100) if avg_base_score > 0 else 0
        
        return {
            'total_samples': len(evaluations),
            'valid_evaluations': len(valid_evals),
            'samples_passed': passed_count,
            'pass_rate': pass_rate,
            'avg_exact_match': avg_exact_match,
            'avg_token_overlap_f1': avg_token_overlap,
            'avg_semantic_similarity': avg_semantic_similarity,
            'avg_finetuned_score': avg_finetuned_score,
            'avg_base_score': avg_base_score,
            'improvement_percent': improvement_percent,
            'recommendation': self._generate_recommendation(
                avg_finetuned_score,
                improvement_percent,
                pass_rate
            )
        }
    
    def _generate_recommendation(
        self,
        avg_score: float,
        improvement_percent: float,
        pass_rate: float
    ) -> str:
        """Generate a recommendation based on evaluation results"""
        if avg_score >= 0.8 and improvement_percent >= 20:
            return "Excellent performance. Model shows strong improvement and is production-ready."
        elif avg_score >= 0.6 and improvement_percent >= 10:
            return "Good performance. Model shows meaningful improvement over base model."
        elif avg_score >= 0.4 or improvement_percent >= 5:
            return "Moderate performance. Consider additional fine-tuning or more training data."
        else:
            return "Poor performance. Review dataset quality, model selection, and hyperparameters."

# Create singleton instance
dataset_evaluator = DatasetEvaluator()


