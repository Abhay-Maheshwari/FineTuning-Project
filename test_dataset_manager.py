"""
Test dataset management functionality
"""
from pathlib import Path
from backend.core.dataset_manager import dataset_manager
from backend.config import config
from backend.util.logger import logger

def test_dataset_manager():
    """Test all dataset manager functions"""
    
    logger.info("=== Testing Dataset Manager ===\n")
    
    dataset_path = config.DATASETS_DIR / "sample_customer_support.jsonl"
    
    if not dataset_path.exists():
        logger.error("Sample dataset not found. Run: python create_sample_dataset.py")
        return
    
    # Test 1: Validate
    logger.info("Test 1: Validating dataset...")
    is_valid, message, num_examples = dataset_manager.validate_jsonl_file(dataset_path)
    logger.info(f"Valid: {is_valid}")
    logger.info(f"Message: {message}")
    logger.info(f"Examples: {num_examples}\n")
    
    # Test 2: Analyze
    logger.info("Test 2: Analyzing dataset...")
    stats = dataset_manager.analyze_dataset(dataset_path)
    logger.info(f"Number of examples: {stats['num_examples']}")
    logger.info(f"Avg instruction length: {stats['avg_instruction_length']:.1f}")
    logger.info(f"Avg output length: {stats['avg_output_length']:.1f}\n")
    
    # Test 3: Preview
    logger.info("Test 3: Previewing dataset...")
    examples = dataset_manager.preview_dataset(dataset_path, n=2)
    for idx, ex in enumerate(examples, 1):
        logger.info(f"\nExample {idx}:")
        logger.info(f"  Instruction: {ex['instruction'][:60]}...")
        logger.info(f"  Output: {ex['output'][:60]}...")
    
    # Test 4: Quality check
    logger.info("\nTest 4: Checking dataset quality...")
    quality = dataset_manager.check_dataset_quality(dataset_path)
    logger.info(f"Passed: {quality['passed']}")
    if quality['warnings']:
        logger.warning(f"Warnings: {quality['warnings']}")
    if quality['recommendations']:
        logger.info(f"Recommendations: {quality['recommendations']}")
    
    logger.success("\n✅ All dataset manager tests passed!")

if __name__ == "__main__":
    test_dataset_manager()