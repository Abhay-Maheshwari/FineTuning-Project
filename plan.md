📁 DAY 1: Project Structure & Database (6-8 hours)
Goal: Set up the entire project skeleton and database
Morning Session (3-4 hours)
Step 1.1: Create Directory Structure (15 min)
bash# In llm-finetune-platform directory:

mkdir -p backend/{api,core,models,utils}
mkdir -p frontend/{components,pages,utils}
mkdir -p data/{datasets,models,experiments,test_prompts}
mkdir -p tests/{unit,integration}
mkdir -p docs
mkdir -p logs

# Create __init__.py files for Python packages
touch backend/__init__.py
touch backend/api/__init__.py
touch backend/core/__init__.py
touch backend/models/__init__.py
touch backend/utils/__init__.py
touch tests/__init__.py
```

**Your structure should look like:**
```
llm-finetune-platform/
├── backend/
│   ├── api/           # FastAPI endpoints
│   ├── core/          # Business logic
│   ├── models/        # Database models
│   └── utils/         # Helper functions
├── frontend/          # Streamlit UI
├── data/
│   ├── datasets/      # Uploaded training data
│   ├── models/        # Fine-tuned models
│   ├── experiments/   # Experiment logs
│   └── test_prompts/  # Test suites
├── tests/             # Unit & integration tests
├── docs/              # Documentation
└── logs/              # Application logs
Step 1.2: Create Python Virtual Environment (10 min)
bash# Create virtual environment
python -m venv venv

# Activate it
# Mac/Linux:
source venv/bin/activate

# Windows:
venv\Scripts\activate

# Your prompt should now show (venv)
Step 1.3: Create requirements.txt (5 min)
bash# Create file
touch requirements.txt
Edit requirements.txt:
txt# Web Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6

# Database
sqlalchemy==2.0.23
alembic==1.12.1

# Data Processing
pandas==2.1.3
numpy==1.26.2
jsonlines==4.0.0

# Ollama Integration
ollama==0.1.6
requests==2.31.0

# UI Framework
streamlit==1.29.0

# Visualization
plotly==5.18.0
matplotlib==3.8.2

# Utilities
python-dateutil==2.8.2
pydantic==2.5.0
python-dotenv==1.0.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2

# Logging
loguru==0.7.2
Step 1.4: Install Dependencies (10 min)
bashpip install --upgrade pip
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi
pip list | grep ollama
Step 1.5: Create Configuration File (15 min)
Create backend/config.py:
python"""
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
REQUIRED_JSONL_KEYS = ["instruction", "input", "output"]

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

# Create a singleton instance
config = Config()
Test the config:
bashpython -c "from backend.config import config; print(config.BASE_DIR)"
# Should print the path to your project directory
Step 1.6: Set Up Logging (20 min)
Create backend/utils/logger.py:
python"""
Centralized logging configuration
"""
import sys
from loguru import logger
from backend.config import config

# Remove default handler
logger.remove()

# Add console handler
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level=config.LOG_LEVEL,
    colorize=True
)

# Add file handler
logger.add(
    config.LOG_FILE,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level=config.LOG_LEVEL,
    rotation="10 MB",  # Rotate when file reaches 10MB
    retention="30 days",  # Keep logs for 30 days
    compression="zip"  # Compress rotated logs
)

def get_logger(name: str):
    """Get a logger instance with a specific name"""
    return logger.bind(name=name)

# Export the logger
__all__ = ['logger', 'get_logger']
Test logging:
python# Create test file: test_logging.py
from backend.utils.logger import logger

logger.info("Logging test - INFO level")
logger.warning("Logging test - WARNING level")
logger.error("Logging test - ERROR level")
logger.success("Logging test - SUCCESS level")
bashpython test_logging.py
# You should see colored output in terminal and a log file created
rm test_logging.py  # Clean up

Afternoon Session (3-4 hours)
Step 1.7: Create Database Models (1.5 hours)
Create backend/models/database.py:
python"""
Database models using SQLAlchemy
"""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, Boolean, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from backend.config import config

Base = declarative_base()

class Dataset(Base):
    """Stores information about uploaded datasets"""
    __tablename__ = "datasets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    file_path = Column(String(500), nullable=False)
    num_examples = Column(Integer, nullable=False)
    avg_instruction_length = Column(Float, nullable=True)
    avg_output_length = Column(Float, nullable=True)
    categories = Column(JSON, nullable=True)  # Store as JSON array
    stats_json = Column(JSON, nullable=True)  # Additional statistics
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    experiments = relationship("Experiment", back_populates="dataset")
    
    def __repr__(self):
        return f"<Dataset(id={self.id}, name='{self.name}', examples={self.num_examples})>"


class Experiment(Base):
    """Stores information about fine-tuning experiments"""
    __tablename__ = "experiments"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Model information
    base_model = Column(String(100), nullable=False)
    fine_tuned_model_name = Column(String(100), nullable=True)
    
    # Dataset
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    
    # Hyperparameters
    epochs = Column(Integer, default=3)
    learning_rate = Column(Float, default=0.0001)
    batch_size = Column(Integer, default=4)
    hyperparams_json = Column(JSON, nullable=True)  # Additional hyperparameters
    
    # Status tracking
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    progress_percent = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    
    # Training metrics
    training_loss = Column(JSON, nullable=True)  # Array of loss values
    training_time_seconds = Column(Float, nullable=True)
    
    # User notes and tags
    notes = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # Array of tags
    is_favorite = Column(Boolean, default=False)
    is_production = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    dataset = relationship("Dataset", back_populates="experiments")
    test_results = relationship("TestResult", back_populates="experiment", cascade="all, delete-orphan")
    quality_checks = relationship("QualityCheck", back_populates="experiment", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Experiment(id={self.id}, name='{self.name}', status='{self.status}')>"


class TestResult(Base):
    """Stores results from testing a model with specific prompts"""
    __tablename__ = "test_results"
    
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    
    # Test details
    test_prompt = Column(Text, nullable=False)
    category = Column(String(100), nullable=True)
    model_output = Column(Text, nullable=False)
    
    # Metrics
    response_time_ms = Column(Float, nullable=True)
    output_length = Column(Integer, nullable=True)
    score = Column(Float, nullable=True)  # Manual or automated score (1-5)
    
    # Metadata
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    experiment = relationship("Experiment", back_populates="test_results")
    
    def __repr__(self):
        return f"<TestResult(id={self.id}, experiment_id={self.experiment_id}, score={self.score})>"


class QualityCheck(Base):
    """Stores automated quality check results"""
    __tablename__ = "quality_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    
    # Check name and category
    check_name = Column(String(100), nullable=False)
    category = Column(String(100), nullable=False)
    
    # Scores
    base_model_score = Column(Float, nullable=True)
    finetuned_model_score = Column(Float, nullable=True)
    improvement_percent = Column(Float, nullable=True)
    
    # Status
    passed = Column(Boolean, nullable=True)
    details = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    experiment = relationship("Experiment", back_populates="quality_checks")
    
    def __repr__(self):
        return f"<QualityCheck(id={self.id}, check='{self.check_name}', improvement={self.improvement_percent}%)>"


class Comparison(Base):
    """Stores model comparison results"""
    __tablename__ = "comparisons"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    
    # Models being compared (store experiment IDs as JSON array)
    experiment_ids = Column(JSON, nullable=False)
    
    # Comparison results
    results_json = Column(JSON, nullable=False)
    summary = Column(Text, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Comparison(id={self.id}, name='{self.name}')>"


class TestPrompt(Base):
    """Stores reusable test prompts for evaluation"""
    __tablename__ = "test_prompts"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False)
    prompt_text = Column(Text, nullable=False)
    expected_behavior = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<TestPrompt(id={self.id}, category='{self.category}')>"


# Database engine and session
engine = create_engine(config.DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize the database by creating all tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully")

def get_db():
    """Get a database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
Create backend/models/__init__.py:
python"""
Models package
"""
from backend.models.database import (
    Base,
    Dataset,
    Experiment,
    TestResult,
    QualityCheck,
    Comparison,
    TestPrompt,
    engine,
    SessionLocal,
    init_db,
    get_db
)

__all__ = [
    'Base',
    'Dataset',
    'Experiment',
    'TestResult',
    'QualityCheck',
    'Comparison',
    'TestPrompt',
    'engine',
    'SessionLocal',
    'init_db',
    'get_db'
]
Step 1.8: Initialize Database (15 min)
Create initialization script: backend/init_database.py:
python"""
Initialize the database and create tables
"""
from backend.models import init_db, SessionLocal, TestPrompt
from backend.utils.logger import logger

def create_default_test_prompts():
    """Create some default test prompts"""
    db = SessionLocal()
    try:
        # Check if we already have test prompts
        existing = db.query(TestPrompt).count()
        if existing > 0:
            logger.info(f"Database already has {existing} test prompts. Skipping...")
            return
        
        # Default test prompts across different categories
        default_prompts = [
            # Summarization
            {
                "category": "summarization",
                "prompt_text": "Summarize the following text in 2-3 sentences: [TEXT PLACEHOLDER]",
                "expected_behavior": "Should provide concise summary maintaining key points"
            },
            # Question Answering
            {
                "category": "question_answering",
                "prompt_text": "What is the capital of France?",
                "expected_behavior": "Should answer: Paris"
            },
            # Code Generation
            {
                "category": "code_generation",
                "prompt_text": "Write a Python function to calculate the factorial of a number.",
                "expected_behavior": "Should generate valid Python code with proper function definition"
            },
            # Creative Writing
            {
                "category": "creative_writing",
                "prompt_text": "Write a short story about a robot learning to paint.",
                "expected_behavior": "Should generate creative, coherent narrative"
            },
            # Translation (if applicable)
            {
                "category": "translation",
                "prompt_text": "Translate 'Hello, how are you?' to Spanish.",
                "expected_behavior": "Should translate to: Hola, ¿cómo estás?"
            },
            # Explanation
            {
                "category": "explanation",
                "prompt_text": "Explain how photosynthesis works in simple terms.",
                "expected_behavior": "Should provide clear, accurate explanation"
            },
            # Email Writing
            {
                "category": "email_writing",
                "prompt_text": "Write a professional email requesting a meeting with a client.",
                "expected_behavior": "Should be formal, polite, and clear"
            },
            # Math
            {
                "category": "math",
                "prompt_text": "Solve: 15 + 27 × 3",
                "expected_behavior": "Should follow order of operations and give correct answer: 96"
            },
            # Reasoning
            {
                "category": "reasoning",
                "prompt_text": "If all roses are flowers and all flowers need water, do roses need water?",
                "expected_behavior": "Should demonstrate logical reasoning and answer: Yes"
            },
            # Formatting
            {
                "category": "formatting",
                "prompt_text": "Format the following as a bullet point list: apples oranges bananas grapes",
                "expected_behavior": "Should create properly formatted bullet list"
            }
        ]
        
        # Add to database
        for prompt_data in default_prompts:
            test_prompt = TestPrompt(**prompt_data)
            db.add(test_prompt)
        
        db.commit()
        logger.success(f"✅ Created {len(default_prompts)} default test prompts")
        
    except Exception as e:
        logger.error(f"❌ Error creating test prompts: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    logger.info("Initializing database...")
    init_db()
    create_default_test_prompts()
    logger.success("✅ Database setup complete!")
Run the initialization:
bashpython backend/init_database.py
```

**Expected output:**
```
✅ Database initialized successfully
✅ Created 10 default test prompts
✅ Database setup complete!
Verify database was created:
bashls -lh finetune_platform.db
# Should show the database file

# Install SQLite browser (optional but helpful)
# Mac: brew install --cask db-browser-for-sqlite
# Then open: finetune_platform.db
Step 1.9: Create Database Helper Functions (30 min)
Create backend/utils/db_helpers.py:
python"""
Helper functions for database operations
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.models import Dataset, Experiment, TestResult, QualityCheck, Comparison, TestPrompt
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# ============ Dataset Operations ============

def create_dataset(
    db: Session,
    name: str,
    file_path: str,
    num_examples: int,
    description: Optional[str] = None,
    stats: Optional[Dict[str, Any]] = None
) -> Dataset:
    """Create a new dataset record"""
    try:
        dataset = Dataset(
            name=name,
            description=description,
            file_path=file_path,
            num_examples=num_examples,
            avg_instruction_length=stats.get('avg_instruction_length') if stats else None,
            avg_output_length=stats.get('avg_output_length') if stats else None,
            categories=stats.get('categories') if stats else None,
            stats_json=stats
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        logger.info(f"Created dataset: {name} with {num_examples} examples")
        return dataset
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating dataset: {e}")
        raise

def get_dataset_by_id(db: Session, dataset_id: int) -> Optional[Dataset]:
    """Get dataset by ID"""
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()

def get_dataset_by_name(db: Session, name: str) -> Optional[Dataset]:
    """Get dataset by name"""
    return db.query(Dataset).filter(Dataset.name == name).first()

def get_all_datasets(db: Session, skip: int = 0, limit: int = 100) -> List[Dataset]:
    """Get all datasets with pagination"""
    return db.query(Dataset).offset(skip).limit(limit).all()

def delete_dataset(db: Session, dataset_id: int) -> bool:
    """Delete a dataset"""
    try:
        dataset = get_dataset_by_id(db, dataset_id)
        if dataset:
            db.delete(dataset)
            db.commit()
            logger.info(f"Deleted dataset: {dataset.name}")
            return True
        return False
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting dataset: {e}")
        raise

# ============ Experiment Operations ============

def create_experiment(
    db: Session,
    name: str,
    base_model: str,
    dataset_id: int,
    description: Optional[str] = None,
    epochs: int = 3,
    learning_rate: float = 0.0001,
    batch_size: int = 4,
    hyperparams: Optional[Dict[str, Any]] = None
) -> Experiment:
    """Create a new experiment"""
    try:
        experiment = Experiment(
            name=name,
            description=description,
            base_model=base_model,
            dataset_id=dataset_id,
            epochs=epochs,
            learning_rate=learning_rate,
            batch_size=batch_size,
            hyperparams_json=hyperparams,
            status="pending"
        )
        db.add(experiment)
        db.commit()
        db.refresh(experiment)
        logger.info(f"Created experiment: {name}")
        return experiment
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating experiment: {e}")
        raise

def update_experiment_status(
    db: Session,
    experiment_id: int,
    status: str,
    progress: Optional[float] = None,
    error_message: Optional[str] = None
) -> Optional[Experiment]:
    """Update experiment status"""
    try:
        experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        if experiment:
            experiment.status = status
            if progress is not None:
                experiment.progress_percent = progress
            if error_message:
                experiment.error_message = error_message
            db.commit()
            db.refresh(experiment)
            logger.info(f"Updated experiment {experiment_id} status: {status}")
            return experiment
        return None
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating experiment status: {e}")
        raise

def get_experiment_by_id(db: Session, experiment_id: int) -> Optional[Experiment]:
    """Get experiment by ID"""
    return db.query(Experiment).filter(Experiment.id == experiment_id).first()

def get_all_experiments(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None
) -> List[Experiment]:
    """Get all experiments with optional filtering"""
    query = db.query(Experiment)
    if status:
        query = query.filter(Experiment.status == status)
    return query.order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()

def get_experiments_by_dataset(db: Session, dataset_id: int) -> List[Experiment]:
    """Get all experiments for a specific dataset"""
    return db.query(Experiment).filter(Experiment.dataset_id == dataset_id).all()

# ============ Test Result Operations ============

def create_test_result(
    db: Session,
    experiment_id: int,
    test_prompt: str,
    model_output: str,
    category: Optional[str] = None,
    response_time_ms: Optional[float] = None,
    score: Optional[float] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> TestResult:
    """Create a test result"""
    try:
        result = TestResult(
            experiment_id=experiment_id,
            test_prompt=test_prompt,
            category=category,
            model_output=model_output,
            response_time_ms=response_time_ms,
            output_length=len(model_output),
            score=score,
            metadata_json=metadata
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return result
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating test result: {e}")
        raise

def get_test_results_for_experiment(db: Session, experiment_id: int) -> List[TestResult]:
    """Get all test results for an experiment"""
    return db.query(TestResult).filter(TestResult.experiment_id == experiment_id).all()

# ============ Quality Check Operations ============

def create_quality_check(
    db: Session,
    experiment_id: int,
    check_name: str,
    category: str,
    base_score: Optional[float] = None,
    finetuned_score: Optional[float] = None,
    passed: Optional[bool] = None,
    details: Optional[Dict[str, Any]] = None
) -> QualityCheck:
    """Create a quality check record"""
    try:
        improvement = None
        if base_score is not None and finetuned_score is not None and base_score > 0:
            improvement = ((finetuned_score - base_score) / base_score) * 100
        
        check = QualityCheck(
            experiment_id=experiment_id,
            check_name=check_name,
            category=category,
            base_model_score=base_score,
            finetuned_model_score=finetuned_score,
            improvement_percent=improvement,
            passed=passed,
            details=details
        )
        db.add(check)
        db.commit()
        db.refresh(check)
        return check
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating quality check: {e}")
        raise

def get_quality_checks_for_experiment(db: Session, experiment_id: int) -> List[QualityCheck]:
    """Get all quality checks for an experiment"""
    return db.query(QualityCheck).filter(QualityCheck.experiment_id == experiment_id).all()

# ============ Test Prompt Operations ============

def get_all_test_prompts(db: Session, category: Optional[str] = None, active_only: bool = True) -> List[TestPrompt]:
    """Get all test prompts, optionally filtered by category"""
    query = db.query(TestPrompt)
    if active_only:
        query = query.filter(TestPrompt.is_active == True)
    if category:
        query = query.filter(TestPrompt.category == category)
    return query.all()

def get_test_prompt_categories(db: Session) -> List[str]:
    """Get all unique test prompt categories"""
    results = db.query(TestPrompt.category).distinct().all()
    return [r[0] for r in results]
    
Step 1.10: Test Database Operations (20 min)
Create test script: test_database.py:
python"""
Test database operations
"""
from backend.models import SessionLocal, init_db
from backend.utils.db_helpers import *
from backend.utils.logger import logger

def test_database_operations():
    """Test all database operations"""
    
    # Initialize database
    init_db()
    db = SessionLocal()
    
    try:
        logger.info("=== Testing Database Operations ===")
        
        # Test 1: Create a dataset
        logger.info("\n1. Creating test dataset...")
        dataset = create_dataset(
            db=db,
            name="test_dataset_001",
            file_path="/path/to/dataset.jsonl",
            num_examples=100,
            description="Test dataset for database operations",
            stats={
                "avg_instruction_length": 50.5,
                "avg_output_length": 150.2,
                "categories": ["test", "demo"]
            }
        )
        logger.success(f"✅ Created dataset: {dataset}")
        
        # Test 2: Retrieve dataset
        logger.info("\n2. Retrieving dataset...")
        retrieved = get_dataset_by_id(db, dataset.id)
        logger.success(f"✅ Retrieved: {retrieved.name}")
        
        # Test 3: Create an experiment
        logger.info("\n3. Creating test experiment...")
        experiment = create_experiment(
            db=db,
            name="test_experiment_001",
            base_model="llama3.2:1b",
            dataset_id=dataset.id,
            description="Test experiment",
            epochs=3,
            learning_rate=0.0001
        )
        logger.success(f"✅ Created experiment: {experiment}")
        
        # Test 4: Update experiment status
        logger.info("\n4. Updating experiment status...")
        updated = update_experiment_status(
            db=db,
            experiment_id=experiment.id,
            status="running",
            progress=50.0
        )
        logger.success(f"✅ Updated status: {updated.status}, Progress: {updated.progress_percent}%")
        
        # Test 5: Get all experiments
        logger.info("\n5. Getting all experiments...")
        all_experiments = get_all_experiments(db)
        logger.success(f"✅ Found {len(all_experiments)} experiments")
        
        # Test 6: Get test prompts
        logger.info("\n6. Getting test prompts...")
        prompts = get_all_test_prompts(db)
        logger.success(f"✅ Found {len(prompts)} test prompts")
        
        categories = get_test_prompt_categories(db)
        logger.success(f"✅ Categories: {categories}")
        
        # Test 7: Create test result
        logger.info("\n7. Creating test result...")
        test_result = create_test_result(
            db=db,
            experiment_id=experiment.id,
            test_prompt="What is 2+2?",
            model_output="2+2 equals 4",
            category="math",
            response_time_ms=150.5,
            score=5.0
        )
        logger.success(f"✅ Created test result: {test_result}")
        
        # Test 8: Create quality check
        logger.info("\n8. Creating quality check...")
        quality_check = create_quality_check(
            db=db,
            experiment_id=experiment.id,
            check_name="Response Quality",
            category="accuracy",
            base_score=6.5,
            finetuned_score=8.2,
            passed=True,
            details={"notes": "Significant improvement"}
        )
        logger.success(f"✅ Created quality check: {quality_check}")
        logger.success(f"   Improvement: {quality_check.improvement_percent:.2f}%")
        
        logger.success("\n🎉 All database tests passed!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    test_database_operations()
Run the test:
bashpython test_database.py
```

**Expected output:**
```
=== Testing Database Operations ===
1. Creating test dataset...
✅ Created dataset: <Dataset(id=1, name='test_dataset_001', examples=100)>
...
🎉 All database tests passed!
Clean up test:
bashrm test_database.py

Evening: Documentation & Commit (30 min)
Create Initial Documentation
Create docs/DAY_1_SUMMARY.md:
markdown# Day 1: Project Foundation & Database

## What We Built Today

### 1. Project Structure
- Created complete directory structure
- Set up Python virtual environment
- Installed all dependencies

### 2. Configuration
- Centralized configuration system
- Environment-based settings
- Path management

### 3. Logging
- Structured logging with Loguru
- Console and file logging
- Log rotation and compression

### 4. Database
- 6 database tables:
  - datasets
  - experiments
  - test_results
  - quality_checks
  - comparisons
  - test_prompts
- Full CRUD operations
- Helper functions
- 10 default test prompts

### 5. Testing
- Database initialization tested
- All CRUD operations verified
- Sample data created

## Files Created
- backend/config.py
- backend/utils/logger.py
- backend/models/database.py
- backend/models/__init__.py
- backend/utils/db_helpers.py
- backend/init_database.py
- requirements.txt

## Database Schema
[Include a simple text representation of your schema]

## Next Steps
- Day 2: Ollama integration
- Day 3: Dataset management
Commit Your Work
bashgit add .
git commit -m "Day 1: Complete project foundation and database setup

- Set up project structure
- Configured logging and settings
- Created database models (6 tables)
- Implemented CRUD operations
- Added 10 default test prompts
- All tests passing"
