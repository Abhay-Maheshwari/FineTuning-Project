"""
Pydantic models for API request/response validation
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator

# ============ Dataset Schemas ============

class DatasetCreate(BaseModel):
    """Schema for creating a new dataset"""
    name: str = Field(..., min_length=1, max_length=255, description="Dataset name")
    description: Optional[str] = Field(None, description="Dataset description")
    
    @validator('name')
    def name_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip()

class DatasetResponse(BaseModel):
    """Schema for dataset response"""
    id: int
    name: str
    description: Optional[str]
    file_path: str
    num_examples: int
    avg_instruction_length: Optional[float]
    avg_output_length: Optional[float]
    categories: Optional[List[str]]
    created_at: datetime
    
    class Config:
        from_attributes = True  # Pydantic v2 (was orm_mode in v1)

class DatasetListResponse(BaseModel):
    """Schema for list of datasets"""
    datasets: List[DatasetResponse]
    total: int

class DatasetStatsResponse(BaseModel):
    """Schema for dataset statistics"""
    num_examples: int
    avg_instruction_length: float
    avg_input_length: float
    avg_output_length: float
    min_output_length: int
    max_output_length: int
    sample_examples: List[Dict[str, str]]

class DatasetQualityResponse(BaseModel):
    """Schema for dataset quality check"""
    num_examples: int
    passed: bool
    issues: List[str]
    warnings: List[str]
    recommendations: List[str]
    stats: Dict[str, Any]

# ============ Experiment Schemas ============

class ExperimentCreate(BaseModel):
    """Schema for creating a new experiment"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    base_model: str = Field(..., description="Base model name from Ollama")
    dataset_id: int = Field(..., gt=0, description="Dataset ID to use for training")
    epochs: int = Field(default=3, ge=1, le=20, description="Number of training epochs")
    learning_rate: float = Field(default=0.0001, gt=0, description="Learning rate")
    batch_size: int = Field(default=4, ge=1, description="Batch size")
    system_prompt: Optional[str] = Field(None, description="Custom system prompt")
    custom_parameters: Optional[Dict[str, Any]] = Field(None, description="Additional hyperparameters")

class ExperimentResponse(BaseModel):
    """Schema for experiment response"""
    id: int
    name: str
    description: Optional[str]
    base_model: str
    fine_tuned_model_name: Optional[str]
    dataset_id: int
    epochs: int
    learning_rate: float
    batch_size: int
    status: str
    progress_percent: float
    error_message: Optional[str]
    training_time_seconds: Optional[float]
    notes: Optional[str]
    is_favorite: bool
    is_production: bool
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class ExperimentListResponse(BaseModel):
    """Schema for list of experiments"""
    experiments: List[ExperimentResponse]
    total: int

class ExperimentStatusResponse(BaseModel):
    """Schema for experiment status"""
    id: int
    name: str
    status: str
    progress: float
    is_running: bool
    error: Optional[str]
    created_at: Optional[str]
    started_at: Optional[str]
    completed_at: Optional[str]
    training_time: Optional[float]

class ExperimentUpdateRequest(BaseModel):
    """Schema for updating experiment metadata"""
    notes: Optional[str] = None
    is_favorite: Optional[bool] = None
    is_production: Optional[bool] = None

# ============ Model Schemas ============

class ModelInfo(BaseModel):
    """Schema for Ollama model information"""
    name: str
    size: Optional[int] = None
    modified_at: Optional[str] = None
    digest: Optional[str] = None

class ModelListResponse(BaseModel):
    """Schema for list of available models"""
    models: List[ModelInfo]
    total: int

# ============ Test Result Schemas ============

class TestPromptRequest(BaseModel):
    """Schema for testing a model with a prompt"""
    model_name: str
    prompt: str
    max_tokens: Optional[int] = Field(default=500, ge=1, le=2000)

class TestPromptResponse(BaseModel):
    """Schema for test prompt response"""
    model_name: str
    prompt: str
    response: str
    response_time_ms: float

class TestResultResponse(BaseModel):
    """Schema for test result"""
    id: int
    experiment_id: int
    test_prompt: str
    category: Optional[str]
    model_output: str
    response_time_ms: Optional[float]
    output_length: Optional[int]
    score: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True

# ============ Quality Check Schemas ============

class QualityCheckResponse(BaseModel):
    """Schema for quality check result"""
    id: int
    experiment_id: int
    check_name: str
    category: str
    base_model_score: Optional[float]
    finetuned_model_score: Optional[float]
    improvement_percent: Optional[float]
    passed: Optional[bool]
    details: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True

# ============ Comparison Schemas ============

class ComparisonRequest(BaseModel):
    """Schema for creating a comparison"""
    name: str
    experiment_ids: List[int] = Field(..., min_items=2, max_items=5)
    test_prompts: List[str] = Field(..., min_items=1)

class ComparisonResponse(BaseModel):
    """Schema for comparison result"""
    id: int
    name: str
    experiment_ids: List[int]
    results: Dict[str, Any]
    summary: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

# ============ Generic Responses ============

class MessageResponse(BaseModel):
    """Generic message response"""
    message: str
    details: Optional[Dict[str, Any]] = None

class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: Optional[str] = None
    status_code: int