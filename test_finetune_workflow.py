"""
End-to-end test of the fine-tuning workflow
"""
import time
from pathlib import Path
from backend.models import SessionLocal, init_db
from backend.util.db_helper import create_dataset, create_experiment, get_experiment_by_id, get_dataset_by_name
from backend.core.experiment_manager import experiment_manager
from backend.core.ollama_client import ollama_client
from backend.util.logger import logger
from backend.config import config

def test_complete_workflow():
    """Test the complete fine-tuning workflow"""
    
    logger.info("=== Testing Complete Fine-Tuning Workflow ===\n")
    
    # Step 0: Check Ollama connection
    logger.info("Step 0: Checking Ollama connection...")
    if not ollama_client.check_connection():
        logger.error("Ollama is not running! Start it with: ollama serve")
        return
    
    # Ensure base model exists
    models = ollama_client.list_models()
    base_model_name = "llama3.2:1b"
    
    if not any(base_model_name in m['name'] for m in models):
        logger.info(f"Base model {base_model_name} not found. Pulling...")
        ollama_client.pull_model(base_model_name)
    
    logger.success("✅ Ollama is ready\n")
    
    # Initialize database
    init_db()
    db = SessionLocal()
    
    try:
        # Step 1: Create dataset in database
        logger.info("Step 1: Creating dataset record...")
        dataset_path = config.DATASETS_DIR / "sample_customer_support.jsonl"
        
        if not dataset_path.exists():
            logger.error(f"Dataset not found: {dataset_path}")
            logger.info("Run: python create_sample_dataset.py")
            return
        
        # Reuse existing dataset if present to avoid unique constraint errors
        existing_dataset = get_dataset_by_name(db, "test_customer_support")
        if existing_dataset:
            logger.info(f"Using existing dataset: {existing_dataset.name}")
            dataset = existing_dataset
        else:
            dataset = create_dataset(
                db=db,
                name="test_customer_support",
                file_path=str(dataset_path),
                num_examples=10,
                description="Test dataset for customer support"
            )
            logger.success(f"✅ Created dataset: {dataset.name}\n")
        
        # Step 2: Create experiment
        logger.info("Step 2: Creating experiment...")
        experiment = create_experiment(
            db=db,
            name="Test Customer Support Bot",
            base_model=base_model_name,
            dataset_id=dataset.id,
            description="Testing fine-tuning with customer support data",
            epochs=1  # Just 1 epoch for quick testing
        )
        logger.success(f"✅ Created experiment: {experiment.name}\n")
        
        # Step 3: Start fine-tuning
        logger.info("Step 3: Starting fine-tuning...")
        logger.warning("⏳ This will take several minutes. Please wait...")
        
        success = experiment_manager.start_experiment(
            experiment_id=experiment.id,
            system_prompt="You are a helpful customer support assistant."
        )
        
        if not success:
            logger.error("Failed to start experiment")
            return
        
        logger.success("✅ Experiment started\n")
        
        # Step 4: Monitor progress
        logger.info("Step 4: Monitoring progress...")
        while True:
            status = experiment_manager.get_experiment_status(experiment.id)
            logger.info(f"Status: {status['status']} | Progress: {status['progress']:.0f}%")
            
            if status['status'] in ['completed', 'failed', 'cancelled']:
                break
            
            time.sleep(5)  # Check every 5 seconds
        
        # Step 5: Check result
        logger.info("\nStep 5: Checking result...")
        # Ensure we read the latest committed state
        db.expire_all()
        time.sleep(0.5)
        experiment = get_experiment_by_id(db, experiment.id)
        
        if experiment.status == "completed":
            logger.success(f"✅ Fine-tuning completed!")
            logger.success(f"   Model name: {experiment.fine_tuned_model_name}")
            logger.success(f"   Training time: {experiment.training_time_seconds:.1f}s")
            
            # Step 6: Test the model
            logger.info("\nStep 6: Testing fine-tuned model...")
            
            test_prompts = [
                "How do I reset my password?",
                "What are your business hours?",
                "Do you offer refunds?"
            ]
            
            for prompt in test_prompts:
                logger.info(f"\nPrompt: {prompt}")
                response = ollama_client.generate(
                    model=experiment.fine_tuned_model_name,
                    prompt=prompt
                )
                logger.info(f"Response: {response['response'][:200]}...")
            
            logger.success("\n🎉 Complete workflow test PASSED!")
            
        else:
            logger.error(f"❌ Fine-tuning failed: Status='{experiment.status}', Error='{experiment.error_message}'")
            
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    test_complete_workflow()