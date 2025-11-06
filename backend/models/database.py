"""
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
    file_path = Column(String(500), nullable=False)  # Original uploaded file
    num_examples = Column(Integer, nullable=False)  # Total examples
    
    # Train/Test split information
    train_file_path = Column(String(500), nullable=True)
    test_file_path = Column(String(500), nullable=True)
    train_examples = Column(Integer, nullable=True)
    test_examples = Column(Integer, nullable=True)
    split_ratio = Column(Float, default=0.8)
    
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
    
    # Test sample identification
    test_index = Column(Integer, nullable=True)  # Index in test dataset
    check_name = Column(String(100), nullable=False)  # For backward compatibility
    category = Column(String(100), nullable=False)
    
    # Outputs
    predicted_output = Column(Text, nullable=True)  # Model's predicted output
    expected_output = Column(Text, nullable=True)  # Ground truth from dataset
    base_model_output = Column(Text, nullable=True)  # Base model output for comparison
    
    # Evaluation metrics
    exact_match_score = Column(Float, nullable=True)  # 0 or 1
    token_overlap_score = Column(Float, nullable=True)  # F1 score
    semantic_similarity_score = Column(Float, nullable=True)  # 0-1
    
    # Legacy scores (for overall comparison)
    base_model_score = Column(Float, nullable=True)
    finetuned_model_score = Column(Float, nullable=True)
    improvement_percent = Column(Float, nullable=True)
    
    # Status
    passed = Column(Boolean, nullable=True)
    details = Column(JSON, nullable=True)  # Stores metric breakdown
    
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
    """
    DEPRECATED: Stores reusable test prompts for evaluation
    
    Note: This model is deprecated in favor of dataset-based evaluation using
    test splits from uploaded datasets. Kept for backward compatibility.
    """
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