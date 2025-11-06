"""
Comprehensive API testing script
"""
import requests
import json
import time
from pathlib import Path

BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print a section header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def test_health():
    """Test health endpoints"""
    print_section("Testing Health Endpoints")
    
    # Test root
    response = requests.get(f"{BASE_URL}/")
    print(f"Root endpoint: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    
    # Test health
    response = requests.get(f"{BASE_URL}/health")
    print(f"\nHealth check: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

def test_models():
    """Test model endpoints"""
    print_section("Testing Model Endpoints")
    
    # List models
    response = requests.get(f"{BASE_URL}/models/")
    print(f"List models: {response.status_code}")
    data = response.json()
    print(f"Found {data['total']} models")
    for model in data['models'][:3]:
        print(f"  - {model['name']}")
    
    # Check Ollama health
    response = requests.get(f"{BASE_URL}/models/health")
    print(f"\nOllama health: {response.status_code}")
    print(json.dumps(response.json(), indent=2))

def test_datasets():
    """Test dataset endpoints"""
    print_section("Testing Dataset Endpoints")
    
    # List datasets
    response = requests.get(f"{BASE_URL}/datasets/")
    print(f"List datasets: {response.status_code}")
    data = response.json()
    print(f"Found {data['total']} datasets")
    
    if data['total'] > 0:
        dataset_id = data['datasets'][0]['id']
        
        # Get specific dataset
        response = requests.get(f"{BASE_URL}/datasets/{dataset_id}")
        print(f"\nGet dataset {dataset_id}: {response.status_code}")
        dataset = response.json()
        print(f"Name: {dataset['name']}")
        print(f"Examples: {dataset['num_examples']}")
        
        # Preview dataset
        response = requests.get(f"{BASE_URL}/datasets/{dataset_id}/preview?n=2")
        print(f"\nPreview dataset: {response.status_code}")
        preview = response.json()
        print(f"Preview count: {preview['preview_count']}")
        
        # Get stats
        response = requests.get(f"{BASE_URL}/datasets/{dataset_id}/stats")
        print(f"\nDataset stats: {response.status_code}")
        stats = response.json()
        print(f"Avg instruction length: {stats['avg_instruction_length']:.1f}")
        print(f"Avg output length: {stats['avg_output_length']:.1f}")
        
        # Quality check
        response = requests.get(f"{BASE_URL}/datasets/{dataset_id}/quality")
        print(f"\nQuality check: {response.status_code}")
        quality = response.json()
        print(f"Passed: {quality['passed']}")
        if quality['warnings']:
            print(f"Warnings: {quality['warnings']}")

def test_experiments():
    """Test experiment endpoints"""
    print_section("Testing Experiment Endpoints")
    
    # List experiments
    response = requests.get(f"{BASE_URL}/experiments/")
    print(f"List experiments: {response.status_code}")
    data = response.json()
    print(f"Found {data['total']} experiments")
    
    for exp in data['experiments'][:3]:
        print(f"  - {exp['name']} (Status: {exp['status']})")
    
    if data['total'] > 0:
        experiment_id = data['experiments'][0]['id']
        
        # Get specific experiment
        response = requests.get(f"{BASE_URL}/experiments/{experiment_id}")
        print(f"\nGet experiment {experiment_id}: {response.status_code}")
        exp = response.json()
        print(f"Name: {exp['name']}")
        print(f"Status: {exp['status']}")
        print(f"Base model: {exp['base_model']}")
        
        # Get status
        response = requests.get(f"{BASE_URL}/experiments/{experiment_id}/status")
        print(f"\nExperiment status: {response.status_code}")
        status = response.json()
        print(f"Progress: {status['progress']:.1f}%")
        print(f"Running: {status['is_running']}")

def test_evaluation():
    """Test evaluation endpoints"""
    print_section("Testing Evaluation Endpoints")
    
    # List test prompts
    response = requests.get(f"{BASE_URL}/evaluation/test-prompts")
    print(f"List test prompts: {response.status_code}")
    data = response.json()
    print(f"Found {data['total']} test prompts")
    
    for prompt in data['prompts'][:3]:
        print(f"  - [{prompt['category']}] {prompt['prompt_text'][:50]}...")

def test_model_testing():
    """Test model with a prompt"""
    print_section("Testing Model Prompt")
    
    # Get available models
    response = requests.get(f"{BASE_URL}/models/")
    models = response.json()['models']
    
    if models:
        test_model = models[0]['name']
        
        # Test prompt
        payload = {
            "model_name": test_model,
            "prompt": "Say hello in one sentence.",
            "max_tokens": 50
        }
        
        print(f"Testing model: {test_model}")
        print(f"Prompt: {payload['prompt']}")
        
        response = requests.post(f"{BASE_URL}/models/test", json=payload)
        print(f"\nResponse status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Response time: {result['response_time_ms']:.1f}ms")
            print(f"Response: {result['response'][:100]}...")

def run_all_tests():
    """Run all API tests"""
    print("\n" + "="*60)
    print("  COMPREHENSIVE API TEST SUITE")
    print("="*60)
    
    try:
        test_health()
        time.sleep(0.5)
        
        test_models()
        time.sleep(0.5)
        
        test_datasets()
        time.sleep(0.5)
        
        test_experiments()
        time.sleep(0.5)
        
        test_evaluation()
        time.sleep(0.5)
        
        test_model_testing()
        
        print_section("✅ All Tests Completed Successfully!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise

if __name__ == "__main__":
    print("\nMake sure the API is running: python run_api.py")
    input("Press Enter to start tests...")
    run_all_tests()