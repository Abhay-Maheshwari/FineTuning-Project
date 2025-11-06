"""
Batch evaluation system for testing multiple experiments
"""
from typing import List, Dict, Any
from sqlalchemy.orm import Session
import time

from backend.util.db_helper import get_experiment_by_id, get_all_test_prompts
from backend.core.ollama_client import ollama_client
from backend.core.evaluation_metric import evaluation_metrics
from backend.util.logger import get_logger

logger = get_logger(__name__)

class BatchEvaluator:
    """Evaluate multiple experiments in batch"""
    
    def __init__(self):
        self.metrics = evaluation_metrics
    
    def evaluate_experiments(
        self,
        db: Session,
        experiment_ids: List[int],
        test_prompt_categories: List[str] = None,
        max_prompts_per_category: int = 5
    ) -> Dict[str, Any]:
        """
        Evaluate multiple experiments and compare them
        
        Args:
            db: Database session
            experiment_ids: List of experiment IDs to evaluate
            test_prompt_categories: Categories to test (None = all)
            max_prompts_per_category: Max prompts per category
        
        Returns:
            Comprehensive evaluation results
        """
        try:
            logger.info(f"Starting batch evaluation for {len(experiment_ids)} experiments")
            
            # Validate all experiments
            experiments = []
            for exp_id in experiment_ids:
                exp = get_experiment_by_id(db, exp_id)
                if not exp:
                    return {'error': f'Experiment {exp_id} not found'}
                if exp.status != 'completed':
                    return {'error': f'Experiment {exp_id} is not completed'}
                if not exp.fine_tuned_model_name:
                    return {'error': f'Experiment {exp_id} has no fine-tuned model'}
                experiments.append(exp)
            
            # Get test prompts
            test_prompts = get_all_test_prompts(db, active_only=True)
            
            if test_prompt_categories:
                test_prompts = [p for p in test_prompts if p.category in test_prompt_categories]
            
            # Group by category and limit
            category_prompts = {}
            for prompt in test_prompts:
                if prompt.category not in category_prompts:
                    category_prompts[prompt.category] = []
                if len(category_prompts[prompt.category]) < max_prompts_per_category:
                    category_prompts[prompt.category].append(prompt)
            
            # Evaluate each experiment
            results = {
                'experiments': [],
                'category_scores': {},
                'rankings': {},
                'recommendations': []
            }
            
            for exp in experiments:
                exp_result = self._evaluate_single_experiment(
                    exp,
                    category_prompts
                )
                results['experiments'].append(exp_result)
            
            # Calculate rankings
            results['rankings'] = self._calculate_rankings(results['experiments'])
            
            # Generate recommendations
            results['recommendations'] = self._generate_recommendations(results)
            
            logger.success("Batch evaluation completed")
            return results
            
        except Exception as e:
            logger.error(f"Error in batch evaluation: {e}")
            return {'error': str(e)}
    
    def _evaluate_single_experiment(
        self,
        experiment,
        category_prompts: Dict[str, List]
    ) -> Dict[str, Any]:
        """Evaluate a single experiment across all categories"""
        
        logger.info(f"Evaluating experiment: {experiment.name}")
        
        exp_result = {
            'experiment_id': experiment.id,
            'experiment_name': experiment.name,
            'model_name': experiment.fine_tuned_model_name,
            'base_model': experiment.base_model,
            'category_scores': {},
            'overall_score': 0.0,
            'avg_response_time': 0.0
        }
        
        total_score = 0.0
        total_time = 0.0
        total_tests = 0
        
        # Test each category
        for category, prompts in category_prompts.items():
            category_score = 0.0
            category_time = 0.0
            
            # Normalize model name to include :latest tag if needed
            from backend.core.ollama_client import normalize_model_name
            model_name = normalize_model_name(experiment.fine_tuned_model_name)
            
            for prompt in prompts:
                try:
                    start_time = time.time()
                    
                    response = ollama_client.generate(
                        model=model_name,
                        prompt=prompt.prompt_text
                    )
                    
                    end_time = time.time()
                    response_time = (end_time - start_time) * 1000
                    
                    response_text = response.get('response', '')
                    
                    # Calculate score
                    score = self._calculate_comprehensive_score(response_text, category)
                    
                    category_score += score
                    category_time += response_time
                    total_tests += 1
                    
                    time.sleep(0.3)  # Rate limiting
                    
                except Exception as e:
                    logger.warning(f"Failed to evaluate prompt: {e}")
                    continue
            
            # Calculate category averages
            if len(prompts) > 0:
                avg_category_score = category_score / len(prompts)
                avg_category_time = category_time / len(prompts)
                
                exp_result['category_scores'][category] = {
                    'score': avg_category_score,
                    'avg_response_time_ms': avg_category_time,
                    'prompts_tested': len(prompts)
                }
                
                total_score += category_score
                total_time += category_time
        
        # Calculate overall metrics
        if total_tests > 0:
            exp_result['overall_score'] = total_score / total_tests
            exp_result['avg_response_time'] = total_time / total_tests
        
        return exp_result
    
    def _calculate_comprehensive_score(self, response: str, category: str) -> float:
        """Calculate comprehensive quality score"""
        
        scores = []
        
        # Quality metrics
        quality = self.metrics.calculate_response_quality(response)
        quality_score = 0.0
        if quality['length_appropriate']:
            quality_score += 0.3
        if quality['has_proper_capitalization']:
            quality_score += 0.1
        if quality['has_punctuation']:
            quality_score += 0.1
        scores.append(quality_score)
        
        # Coherence
        coherence = self.metrics.calculate_coherence_score(response)
        scores.append(coherence * 0.25)
        
        # Readability
        readability = self.metrics.calculate_readability_score(response)
        scores.append(readability * 0.15)
        
        # Specificity
        specificity = self.metrics.calculate_specificity_score(response)
        scores.append(specificity * 0.15)
        
        # Category-specific bonus
        if category == 'code_generation':
            code_info = self.metrics.detect_code_blocks(response)
            if code_info['has_code_blocks']:
                scores.append(0.2)
        
        return sum(scores)
    
    def _calculate_rankings(self, experiment_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate rankings based on scores"""
        
        # Overall ranking
        sorted_by_score = sorted(
            experiment_results,
            key=lambda x: x['overall_score'],
            reverse=True
        )
        
        rankings = {
            'by_overall_score': [
                {
                    'rank': idx + 1,
                    'experiment_id': exp['experiment_id'],
                    'experiment_name': exp['experiment_name'],
                    'score': exp['overall_score'],
                    'model_name': exp.get('model_name', 'N/A')
                }
                for idx, exp in enumerate(sorted_by_score)
            ],
            'by_speed': []
        }
        
        # Speed ranking
        sorted_by_speed = sorted(
            experiment_results,
            key=lambda x: x['avg_response_time']
        )
        
        rankings['by_speed'] = [
            {
                'rank': idx + 1,
                'experiment_id': exp['experiment_id'],
                'experiment_name': exp['experiment_name'],
                'avg_response_time_ms': exp['avg_response_time'],
                'model_name': exp.get('model_name', 'N/A')
            }
            for idx, exp in enumerate(sorted_by_speed)
        ]
        
        # Category-specific rankings
        all_categories = set()
        for exp in experiment_results:
            all_categories.update(exp['category_scores'].keys())
        
        rankings['by_category'] = {}
        for category in all_categories:
            category_ranking = []
            for exp in experiment_results:
                if category in exp['category_scores']:
                    category_ranking.append({
                        'experiment_id': exp['experiment_id'],
                        'experiment_name': exp['experiment_name'],
                        'score': exp['category_scores'][category]['score'],
                        'model_name': exp.get('model_name', 'N/A')
                    })
            
            category_ranking.sort(key=lambda x: x['score'], reverse=True)
            rankings['by_category'][category] = category_ranking
        
        return rankings
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on evaluation results"""
        
        recommendations = []
        
        if not results['experiments']:
            return recommendations
        
        # Find best overall
        best_overall = results['rankings']['by_overall_score'][0]
        recommendations.append(
            f"Best overall performer: '{best_overall['experiment_name']}' (ID: {best_overall['experiment_id']}, score: {best_overall['score']:.3f})"
        )
        
        # Find fastest
        fastest = results['rankings']['by_speed'][0]
        recommendations.append(
            f"Fastest model: '{fastest['experiment_name']}' (ID: {fastest['experiment_id']}, {fastest['avg_response_time_ms']:.1f}ms avg)"
        )
        
        # Category recommendations - only show if there's a clear winner or show comparison
        for category, ranking in results['rankings']['by_category'].items():
            if ranking and len(ranking) > 0:
                best_in_category = ranking[0]
                # Show score and compare with second place if available
                if len(ranking) > 1:
                    second_place = ranking[1]
                    score_diff = best_in_category['score'] - second_place['score']
                    if score_diff > 0.05:  # Significant difference
                        recommendations.append(
                            f"Best for {category}: '{best_in_category['experiment_name']}' (ID: {best_in_category['experiment_id']}, score: {best_in_category['score']:.3f}, +{score_diff:.3f} over 2nd)"
                        )
                    else:  # Close competition
                        recommendations.append(
                            f"Best for {category}: '{best_in_category['experiment_name']}' (ID: {best_in_category['experiment_id']}, score: {best_in_category['score']:.3f}, narrowly ahead of '{second_place['experiment_name']}' by {score_diff:.3f})"
                        )
                else:
                    recommendations.append(
                        f"Best for {category}: '{best_in_category['experiment_name']}' (ID: {best_in_category['experiment_id']}, score: {best_in_category['score']:.3f})"
                    )
        
        # Performance spread
        scores = [exp['overall_score'] for exp in results['experiments']]
        if len(scores) > 1:
            score_range = max(scores) - min(scores)
            if score_range < 0.1:
                recommendations.append("All models perform similarly. Consider other factors like speed or specific use cases.")
            else:
                recommendations.append(f"Performance varies significantly (range: {score_range:.3f}). Choose based on your specific needs.")
        
        return recommendations

# Create singleton instance
batch_evaluator = BatchEvaluator()