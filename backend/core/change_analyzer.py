"""
Analyze what changed after fine-tuning
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
import time

from backend.util.db_helper import get_experiment_by_id, get_all_test_prompts
from backend.core.ollama_client import ollama_client
from backend.core.evaluation_metric import evaluation_metrics
from backend.util.logger import get_logger

logger = get_logger(__name__)

class ChangeAnalyzer:
    """Analyzes changes between base and fine-tuned models"""
    
    def __init__(self):
        self.metrics = evaluation_metrics
    
    def analyze_changes(
        self,
        db: Session,
        experiment_id: int,
        num_test_prompts: int = 10
    ) -> Dict[str, Any]:
        """
        Analyze what changed after fine-tuning
        
        Args:
            db: Database session
            experiment_id: Experiment to analyze
            num_test_prompts: Number of prompts to test
        
        Returns:
            Dictionary with change analysis
        """
        try:
            # Get experiment
            experiment = get_experiment_by_id(db, experiment_id)
            if not experiment:
                return {'error': f'Experiment {experiment_id} not found'}
            
            if experiment.status != 'completed':
                return {'error': 'Experiment must be completed'}
            
            logger.info(f"Analyzing changes for experiment {experiment_id}")
            
            # Get test prompts
            test_prompts = get_all_test_prompts(db, active_only=True)
            test_prompts = test_prompts[:num_test_prompts]
            
            if not test_prompts:
                return {'error': 'No test prompts available'}
            
            # Analyze changes
            changes = {
                'experiment_id': experiment_id,
                'experiment_name': experiment.name,
                'base_model': experiment.base_model,
                'finetuned_model': experiment.fine_tuned_model_name,
                'behavioral_changes': [],
                'metric_changes': {},
                'examples': [],
                'summary': ''
            }
            
            # Test each prompt
            for idx, prompt in enumerate(test_prompts):
                logger.info(f"Testing prompt {idx+1}/{num_test_prompts}")
                try:
                    # Get responses from both models
                    base_response = ollama_client.generate(
                        model=experiment.base_model,
                        prompt=prompt.prompt_text
                    )
                    base_text = base_response.get('response', '')
                    
                    # Normalize model name to include :latest tag if needed
                    from backend.core.ollama_client import normalize_model_name
                    finetuned_model_name = normalize_model_name(experiment.fine_tuned_model_name)
                    
                    finetuned_response = ollama_client.generate(
                        model=finetuned_model_name,
                        prompt=prompt.prompt_text
                    )
                    finetuned_text = finetuned_response.get('response', '')
                    
                    # Compare responses
                    comparison = self.metrics.compare_responses(base_text, finetuned_text)
                    
                    # Save example
                    if idx < 3:  # Save first 3 as examples
                        changes['examples'].append({
                            'prompt': prompt.prompt_text,
                            'category': prompt.category,
                            'base_response': base_text[:200] + '...' if len(base_text) > 200 else base_text,
                            'finetuned_response': finetuned_text[:200] + '...' if len(finetuned_text) > 200 else finetuned_text,
                            'length_change': comparison['length_diff'],
                            'coherence_change': comparison['coherence_improvement']
                        })
                    
                    # Aggregate metrics
                    for key in ['coherence_improvement', 'readability_improvement', 'formality_improvement']:
                        if key not in changes['metric_changes']:
                            changes['metric_changes'][key] = []
                        changes['metric_changes'][key].append(comparison[key])
                    
                    time.sleep(0.5)  # Rate limiting
                    
                except Exception as e:
                    logger.warning(f"Failed to analyze prompt: {e}")
                    continue
            
            # Calculate average changes
            for key in list(changes['metric_changes'].keys()):  # Use list() to create a copy
                values = changes['metric_changes'][key]
                if isinstance(values, list):  # Only process list values
                    changes['metric_changes'][f'avg_{key}'] = sum(values) / len(values) if values else 0
            
            # Detect behavioral changes
            changes['behavioral_changes'] = self._detect_behavioral_changes(changes)
            
            # Generate summary
            changes['summary'] = self._generate_summary(changes)
            
            logger.success(f"Change analysis completed for experiment {experiment_id}")
            return changes
            
        except Exception as e:
            logger.error(f"Error analyzing changes: {e}")
            return {'error': str(e)}

    def _detect_behavioral_changes(self, changes: Dict[str, Any]) -> List[str]:
        """Detect significant behavioral changes"""
        behaviors = []
        metrics = changes['metric_changes']
        
        # Check coherence
        if 'avg_coherence_improvement' in metrics:
            improvement = metrics['avg_coherence_improvement']
            if improvement > 0.1:
                behaviors.append(f"Responses are more coherent (+{improvement*100:.1f}%)")
            elif improvement < -0.1:
                behaviors.append(f"Responses are less coherent ({improvement*100:.1f}%)")
        
        # Check readability
        if 'avg_readability_improvement' in metrics:
            improvement = metrics['avg_readability_improvement']
            if improvement > 0.1:
                behaviors.append(f"Responses are easier to read (+{improvement*100:.1f}%)")
            elif improvement < -0.1:
                behaviors.append(f"Responses are harder to read ({improvement*100:.1f}%)")
        
        # Check formality
        if 'avg_formality_improvement' in metrics:
            improvement = metrics['avg_formality_improvement']
            if improvement > 0.15:
                behaviors.append("Tone became significantly more formal")
            elif improvement < -0.15:
                behaviors.append("Tone became significantly more casual")
            elif abs(improvement) < 0.05:
                behaviors.append("Tone remained consistent")
        
        # Check length changes from examples
        if changes['examples']:
            length_changes = [ex['length_change'] for ex in changes['examples']]
            avg_length_change = sum(length_changes) / len(length_changes)
            
            if avg_length_change > 50:
                behaviors.append(f"Responses are much longer (+{avg_length_change:.0f} characters on average)")
            elif avg_length_change < -50:
                behaviors.append(f"Responses are much shorter ({avg_length_change:.0f} characters on average)")
        
        if not behaviors:
            behaviors.append("No significant behavioral changes detected")
        
        return behaviors

    def _generate_summary(self, changes: Dict[str, Any]) -> str:
        """Generate human-readable summary"""
        summary_parts = []
        
        summary_parts.append(f"Analysis of fine-tuned model '{changes['finetuned_model']}'")
        summary_parts.append(f"compared to base model '{changes['base_model']}'.")
        
        if changes['behavioral_changes']:
            summary_parts.append("\n\nKey Changes:")
            for change in changes['behavioral_changes']:
                summary_parts.append(f"• {change}")
        
        # Add metric improvements
        metrics = changes['metric_changes']
        if 'avg_coherence_improvement' in metrics:
            coherence = metrics['avg_coherence_improvement'] * 100
            summary_parts.append(f"\n\nCoherence: {coherence:+.1f}%")
        if 'avg_readability_improvement' in metrics:
            readability = metrics['avg_readability_improvement'] * 100
            summary_parts.append(f"Readability: {readability:+.1f}%")
        if 'avg_formality_improvement' in metrics:
            formality = metrics['avg_formality_improvement'] * 100
            summary_parts.append(f"Formality: {formality:+.1f}%")
        
        return " ".join(summary_parts)


# Create singleton instance
change_analyzer = ChangeAnalyzer()
