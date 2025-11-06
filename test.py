"""
Test the evaluation system
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def test_quality_checks():
    """Test quality check functionality"""
    print_section("Testing Quality Checks")
    
    # Get completed experiments
    response = requests.get(f"{BASE_URL}/experiments/?status=completed")
    experiments = response.json()['experiments']
    
    if not experiments:
        print("No completed experiments found. Please run a fine-tuning first.")
        return
    
    experiment_id = experiments[0]['id']
    print(f"Testing with experiment {experiment_id}: {experiments[0]['name']}")
    
    # Run quality check
    print("\n1. Running quality check...")
    response = requests.post(f"{BASE_URL}/evaluation/experiments/{experiment_id}/quality-check")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Message: {result['message']}")
        if 'details' in result:
            details = result['details']
            if 'summary' in details:
                print(f"\nSummary:")
                for key, value in details['summary'].items():
                    print(f"  {key}: {value}")
    
    # Get quality results
    print("\n2. Getting quality results...")
    response = requests.get(f"{BASE_URL}/evaluation/experiments/{experiment_id}/quality-results")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        results = response.json()
        print(f"Total checks: {results['total']}")
        for check in results['quality_checks'][:3]:
            print(f"\n  Check: {check['check_name']}")
            print(f"  Category: {check['category']}")
            print(f"  Passed: {check['passed']}")
            
            # Handle None values for numeric fields
            base_score = check.get('base_model_score')
            finetuned_score = check.get('finetuned_model_score')
            improvement = check.get('improvement_percent')
            
            if base_score is not None:
                print(f"  Base model score: {base_score:.3f}")
            else:
                print(f"  Base model score: N/A")
            
            if finetuned_score is not None:
                print(f"  Fine-tuned model score: {finetuned_score:.3f}")
            else:
                print(f"  Fine-tuned model score: N/A")
            
            if improvement is not None:
                print(f"  Improvement: {improvement:.1f}%")
            else:
                print(f"  Improvement: N/A")

def test_change_analysis():
    """Test change analysis functionality"""
    print_section("Testing Change Analysis")
    
    # Get completed experiments
    response = requests.get(f"{BASE_URL}/experiments/?status=completed")
    experiments = response.json()['experiments']
    
    if not experiments:
        print("No completed experiments found.")
        return
    
    experiment_id = experiments[0]['id']
    print(f"Analyzing experiment {experiment_id}: {experiments[0]['name']}")
    
    # Analyze changes
    response = requests.get(f"{BASE_URL}/evaluation/experiments/{experiment_id}/changes?num_prompts=5")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        changes = response.json()
        
        print(f"\nBase model: {changes['base_model']}")
        print(f"Fine-tuned model: {changes['finetuned_model']}")
        
        print(f"\nBehavioral Changes:")
        for change in changes['behavioral_changes']:
            print(f"  • {change}")
        
        print(f"\nSummary:")
        print(f"  {changes['summary']}")
        
        if changes['examples']:
            print(f"\nExample (first one):")
            ex = changes['examples'][0]
            print(f"  Prompt: {ex['prompt'][:60]}...")
            print(f"  Base: {ex['base_response'][:80]}...")
            print(f"  Fine-tuned: {ex['finetuned_response'][:80]}...")

def test_batch_evaluation():
    """Test batch evaluation"""
    print_section("Testing Batch Evaluation")
    
    # Get completed experiments
    response = requests.get(f"{BASE_URL}/experiments/?status=completed")
    experiments = response.json()['experiments']
    
    if len(experiments) < 2:
        print("Need at least 2 completed experiments for batch evaluation.")
        return
    
    experiment_ids = [exp['id'] for exp in experiments[:3]]  # Use up to 3
    print(f"Evaluating experiments: {experiment_ids}")
    
    # Run batch evaluation
    payload = {
        "experiment_ids": experiment_ids,
        "max_prompts_per_category": 3
    }
    
    response = requests.post(f"{BASE_URL}/evaluation/batch-evaluate", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        results = response.json()
        
        print(f"\nEvaluated {len(results['experiments'])} experiments")
        
        print(f"\nOverall Rankings:")
        for rank_info in results['rankings']['by_overall_score']:
            print(f"  #{rank_info['rank']}: {rank_info['experiment_name']} (score: {rank_info['score']:.3f})")
        
        print(f"\nSpeed Rankings:")
        for rank_info in results['rankings']['by_speed']:
            print(f"  #{rank_info['rank']}: {rank_info['experiment_name']} ({rank_info['avg_response_time_ms']:.1f}ms)")
        
        print(f"\nRecommendations:")
        for rec in results['recommendations']:
            print(f"  • {rec}")

def run_all_tests():
    print("\n" + "="*60)
    print("  EVALUATION SYSTEM TEST SUITE")
    print("="*60)
    
    try:
        test_quality_checks()
        time.sleep(2)
        
        test_change_analysis()
        time.sleep(2)
        
        test_batch_evaluation()
        
        print_section("✅ All Evaluation Tests Completed!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise

if __name__ == "__main__":
    print("\nMake sure:")
    print("1. API is running: python run_api.py")
    print("2. You have at least one completed experiment")
    input("\nPress Enter to start tests...")
    run_all_tests()