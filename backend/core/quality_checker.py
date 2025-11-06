#### Step 4.2: Create Quality Checker (1.5 hours)


"""
Automated quality checking for fine-tuned models
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import time

from backend.models import TestPrompt
from backend.util.db_helper import (
    get_experiment_by_id,
    create_quality_check,
    get_all_test_prompts
)
from backend.core.ollama_client import ollama_client
from backend.core.evaluation_metric import evaluation_metrics
from backend.util.logger import get_logger

logger = get_logger(__name__)

class QualityChecker:
    """Performs quality checks on fine-tuned models"""
    
    def __init__(self):
        self.metrics = evaluation_metrics
    
    def run_quality_checks(
        self,
        db: Session,
        experiment_id: int,
        test_categories: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Run comprehensive quality checks on an experiment
        
        Args:
            db: Database session
            experiment_id: Experiment to check
            test_categories: Optional list of categories to test
        
        Returns:
            Dictionary with quality check results
        """
        try:
            # Get experiment
            experiment = get_experiment_by_id(db, experiment_id)
            if not experiment:
                return {'error': f'Experiment {experiment_id} not found'}
            
            if experiment.status != 'completed':
                return {'error': 'Experiment must be completed before quality checks'}
            
            if not experiment.fine_tuned_model_name:
                return {'error': 'No fine-tuned model found'}
            
            logger.info(f"Running quality checks for experiment {experiment_id}")
            
            # Get test prompts
            test_prompts = get_all_test_prompts(db, active_only=True)
            
            if test_categories:
                test_prompts = [p for p in test_prompts if p.category in test_categories]
            
            if not test_prompts:
                return {'error': 'No test prompts available'}
            
            # Run checks by category
            results = {
                'experiment_id': experiment_id,
                'checks': [],
                'summary': {},
                'overall_passed': True
            }
            
            # Group prompts by category
            category_prompts = {}
            for prompt in test_prompts:
                if prompt.category not in category_prompts:
                    category_prompts[prompt.category] = []
                category_prompts[prompt.category].append(prompt)
            
            # Run checks for each category
            for category, prompts in category_prompts.items():
                category_result = self._check_category(
                    db,
                    experiment,
                    category,
                    prompts
                )
                results['checks'].append(category_result)
                
                # Update overall pass/fail
                if not category_result.get('passed', True):
                    results['overall_passed'] = False
            
            # Calculate summary
            results['summary'] = self._calculate_summary(results['checks'])
            
            logger.success(f"Quality checks completed for experiment {experiment_id}")
            return results
            
        except Exception as e:
            logger.error(f"Error running quality checks: {e}")
            return {'error': str(e)}
    
    def _check_category(
        self,
        db: Session,
        experiment,
        category: str,
        prompts: List[TestPrompt]
    ) -> Dict[str, Any]:
        """Run quality checks for a specific category"""
        
        logger.info(f"Checking category: {category}")
        
        base_model = experiment.base_model
        # Normalize model name to include :latest tag if needed
        from backend.core.ollama_client import normalize_model_name
        finetuned_model = normalize_model_name(experiment.fine_tuned_model_name)
        
        base_scores = []
        finetuned_scores = []
        
        for prompt in prompts[:5]:  # Limit to 5 prompts per category for speed
            try:
                # Test base model
                base_response = ollama_client.generate(
                    model=base_model,
                    prompt=prompt.prompt_text
                )
                base_text = base_response.get('response', '')
                
                # Test fine-tuned model
                finetuned_response = ollama_client.generate(
                    model=finetuned_model,
                    prompt=prompt.prompt_text
                )
                finetuned_text = finetuned_response.get('response', '')
                
                # Calculate scores
                base_score = self._calculate_response_score(base_text, category)
                finetuned_score = self._calculate_response_score(finetuned_text, category)
                
                base_scores.append(base_score)
                finetuned_scores.append(finetuned_score)
                
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                logger.warning(f"Failed to test prompt in category {category}: {e}")
                continue
        
        # Calculate averages
        avg_base_score = sum(base_scores) / len(base_scores) if base_scores else 0
        avg_finetuned_score = sum(finetuned_scores) / len(finetuned_scores) if finetuned_scores else 0
        
        improvement_percent = ((avg_finetuned_score - avg_base_score) / avg_base_score * 100) if avg_base_score > 0 else 0
        
        # Determine if passed (improvement > 5% or finetuned score > 0.7)
        passed = improvement_percent > 5 or avg_finetuned_score > 0.7
        
        # Save to database
        create_quality_check(
            db=db,
            experiment_id=experiment.id,
            check_name=f"Category: {category}",
            category=category,
            base_score=avg_base_score,
            finetuned_score=avg_finetuned_score,
            passed=passed,
            details={
                'prompts_tested': len(prompts),
                'improvement_percent': improvement_percent
            }
        )
        
        return {
            'category': category,
            'base_score': avg_base_score,
            'finetuned_score': avg_finetuned_score,
            'improvement_percent': improvement_percent,
            'passed': passed,
            'prompts_tested': len(prompts)
        }
    
    def _calculate_response_score(self, response: str, category: str) -> float:
        """
        Calculate an overall quality score for a response
        
        Returns:
            Score from 0-1
        """
        scores = []
        
        # Basic quality metrics
        quality = self.metrics.calculate_response_quality(response)
        if quality['length_appropriate'] and quality['has_punctuation']:
            scores.append(0.3)
        
        # Coherence
        coherence = self.metrics.calculate_coherence_score(response)
        scores.append(coherence * 0.3)
        
        # Readability
        readability = self.metrics.calculate_readability_score(response)
        scores.append(readability * 0.2)
        
        # Category-specific checks
        if category == 'code_generation':
            code_info = self.metrics.detect_code_blocks(response)
            if code_info['has_code_blocks']:
                scores.append(0.2)
        elif category == 'explanation':
            specificity = self.metrics.calculate_specificity_score(response)
            scores.append(specificity * 0.2)
        else:
            # General response quality
            if len(response.split()) > 20:
                scores.append(0.2)
        
        return sum(scores)
    
    def _calculate_summary(self, checks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate summary statistics from all checks"""
        if not checks:
            return {}
        
        total_improvement = sum(c.get('improvement_percent', 0) for c in checks)
        avg_improvement = total_improvement / len(checks)
        
        passed_count = sum(1 for c in checks if c.get('passed', False))
        pass_rate = (passed_count / len(checks) * 100) if checks else 0
        
        return {
            'total_categories': len(checks),
            'categories_passed': passed_count,
            'pass_rate': pass_rate,
            'avg_improvement_percent': avg_improvement,
            'recommendation': self._generate_recommendation(avg_improvement, pass_rate)
        }
    
    def _generate_recommendation(self, avg_improvement: float, pass_rate: float) -> str:
        """Generate a recommendation based on results"""
        if pass_rate >= 80 and avg_improvement >= 10:
            return "Excellent performance. Model is production-ready."
        elif pass_rate >= 60 and avg_improvement >= 5:
            return "Good performance. Consider additional fine-tuning for better results."
        elif pass_rate >= 40:
            return "Moderate performance. Review training data and hyperparameters."
        else:
            return "Poor performance. Significant improvements needed. Check dataset quality and model selection."

# Create singleton instance
quality_checker = QualityChecker()