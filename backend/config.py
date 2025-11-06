"""
Configuration settings for the application
"""
import os
from pathlib import Path
from typing import Optional

# Base directories
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
DATASETS_DIR = DATA_DIR / "datasets"
MODELS_DIR = DATA_DIR / "models"
EXPERIMENTS_DIR = DATA_DIR / "experiments"
TEST_PROMPTS_DIR = DATA_DIR / "test_prompts"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for dir_path in [DATA_DIR, DATASETS_DIR, MODELS_DIR, EXPERIMENTS_DIR, TEST_PROMPTS_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/finetune_platform.db")

# Ollama settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "300"))  # 5 minutes

# Fine-tuning defaults
DEFAULT_EPOCHS = 3
DEFAULT_LEARNING_RATE = 0.0001
DEFAULT_BATCH_SIZE = 4

# Dataset validation
MAX_DATASET_SIZE_MB = 100
REQUIRED_JSONL_KEYS = ["instruction", "output"]

# Test suite
DEFAULT_TEST_PROMPTS_COUNT = 10

# API settings
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Frontend settings
FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", "8501"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "app.log"

# Model comparison
MAX_MODELS_TO_COMPARE = 5

# Train/Test Split
TRAIN_TEST_SPLIT_RATIO = 0.8
TRAIN_TEST_RANDOM_SEED = 42
MAX_TEST_SAMPLES_FOR_EVAL = 100  # Limit for performance

class Config:
    """Configuration class with all settings"""
    
    # Directories
    BASE_DIR = BASE_DIR
    DATA_DIR = DATA_DIR
    DATASETS_DIR = DATASETS_DIR
    MODELS_DIR = MODELS_DIR
    EXPERIMENTS_DIR = EXPERIMENTS_DIR
    TEST_PROMPTS_DIR = TEST_PROMPTS_DIR
    LOGS_DIR = LOGS_DIR
    
    # Database
    DATABASE_URL = DATABASE_URL
    
    # Ollama
    OLLAMA_BASE_URL = OLLAMA_BASE_URL
    OLLAMA_TIMEOUT = OLLAMA_TIMEOUT
    
    # Defaults
    DEFAULT_EPOCHS = DEFAULT_EPOCHS
    DEFAULT_LEARNING_RATE = DEFAULT_LEARNING_RATE
    DEFAULT_BATCH_SIZE = DEFAULT_BATCH_SIZE
    
    # Validation
    MAX_DATASET_SIZE_MB = MAX_DATASET_SIZE_MB
    REQUIRED_JSONL_KEYS = REQUIRED_JSONL_KEYS
    
    # Testing
    DEFAULT_TEST_PROMPTS_COUNT = DEFAULT_TEST_PROMPTS_COUNT
    
    # API
    API_HOST = API_HOST
    API_PORT = API_PORT
    
    # Frontend
    FRONTEND_PORT = FRONTEND_PORT
    
    # Logging
    LOG_LEVEL = LOG_LEVEL
    LOG_FILE = LOG_FILE
    
    # Comparison
    MAX_MODELS_TO_COMPARE = MAX_MODELS_TO_COMPARE
    
    # Train/Test Split
    TRAIN_TEST_SPLIT_RATIO = TRAIN_TEST_SPLIT_RATIO
    TRAIN_TEST_RANDOM_SEED = TRAIN_TEST_RANDOM_SEED
    MAX_TEST_SAMPLES_FOR_EVAL = MAX_TEST_SAMPLES_FOR_EVAL

# Create a singleton instance
config = Config()