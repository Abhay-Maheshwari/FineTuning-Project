# Dataset-Based Evaluation System - Implementation Summary

## Overview

The evaluation system has been successfully upgraded from generic test prompts to dataset-specific evaluation using train/test splits. This provides meaningful, domain-relevant evaluation metrics.

## What Changed

### 1. Train/Test Split at Dataset Upload
- Datasets are now automatically split into 80% train / 20% test
- Split uses fixed random seed (42) for reproducibility
- Both splits are stored separately and tracked in the database

### 2. Training Uses Train Split Only
- Fine-tuning now uses only the training split
- Test split is reserved exclusively for evaluation
- Prevents data leakage and overfitting

### 3. New Evaluation Metrics
The system now calculates three advanced metrics:
- **Exact Match**: Binary match (case-insensitive, whitespace normalized)
- **Token Overlap F1**: Precision, recall, and F1 score at token level
- **Semantic Similarity**: TF-IDF cosine similarity between predicted and expected outputs

### 4. Dataset-Based Evaluation
- Evaluation uses test samples from the uploaded dataset
- Compares model output to ground truth expected output
- Evaluates both base and fine-tuned models for comparison
- Provides per-sample and aggregate metrics

## Files Modified

### Backend Core
1. **backend/config.py**
   - Added `TRAIN_TEST_SPLIT_RATIO = 0.8`
   - Added `TRAIN_TEST_RANDOM_SEED = 42`
   - Added `MAX_TEST_SAMPLES_FOR_EVAL = 100`

2. **backend/models/database.py**
   - Updated `Dataset` model with train/test split fields
   - Updated `QualityCheck` model with new metric fields
   - Marked `TestPrompt` model as deprecated

3. **backend/core/dataset_manager.py**
   - Added `split_dataset()` method for 80/20 splitting
   - Implements reproducible shuffle with fixed seed

4. **backend/core/evaluation_metric.py**
   - Added `calculate_exact_match()` method
   - Added `calculate_token_overlap()` method (returns precision, recall, F1)
   - Added `calculate_semantic_similarity()` method (TF-IDF cosine)

5. **backend/core/dataset_evaluator.py** (NEW FILE)
   - Complete replacement for quality_checker
   - Loads test split from dataset
   - Evaluates using ground truth comparisons
   - Calculates all three metrics per sample
   - Provides aggregate statistics

### Backend API
6. **backend/api/routes/datasets.py**
   - Upload endpoint now calls `split_dataset()`
   - Stores train/test paths and counts in database

7. **backend/api/routes/evaluation.py**
   - Updated quality-check endpoint to use `dataset_evaluator`
   - Returns new metric structure

8. **backend/core/experiment_manager.py**
   - Uses `dataset.train_file_path` for training
   - Logs train split usage

### Database Helpers
9. **backend/util/db_helper.py**
   - Updated `create_dataset()` to accept train/test parameters
   - Updated `create_quality_check()` to accept new metric fields

### Frontend
10. **frontend/index.html**
    - Datasets table now shows train/test split counts
    - Evaluation results display new metrics
    - Shows exact match, token overlap F1, semantic similarity
    - Displays test sample count and recommendation

### Deprecation
11. **backend/init_database.py**
    - Added deprecation notice to `create_default_test_prompts()`
    - Generic test prompts are no longer used

## Database Schema Changes

### Dataset Table
```
train_file_path: String(500) - Path to train split
test_file_path: String(500) - Path to test split
train_examples: Integer - Number of training examples
test_examples: Integer - Number of test examples
split_ratio: Float - Train/test split ratio (default 0.8)
```

### QualityCheck Table
```
test_index: Integer - Index in test dataset
predicted_output: Text - Model's prediction
expected_output: Text - Ground truth
base_model_output: Text - Base model output
exact_match_score: Float - 0 or 1
token_overlap_score: Float - F1 score (0-1)
semantic_similarity_score: Float - Cosine similarity (0-1)
```

## How It Works

### Dataset Upload Flow
1. User uploads JSONL file
2. System validates format
3. **NEW**: System automatically splits into train (80%) and test (20%)
4. **NEW**: Saves original file + train split + test split
5. Database stores all three paths and counts

### Training Flow
1. Experiment created with dataset reference
2. **NEW**: Training uses `dataset.train_file_path` only
3. Model is fine-tuned on training data
4. Test data never seen during training

### Evaluation Flow
1. User runs evaluation on completed experiment
2. **NEW**: System loads test split from dataset
3. **NEW**: For each test sample:
   - Extract instruction + input as prompt
   - Generate output from fine-tuned model
   - Generate output from base model
   - Compare both to ground truth (expected output)
   - Calculate exact match, token overlap, semantic similarity
4. **NEW**: Aggregate metrics across all test samples
5. Display results with recommendations

## Benefits

1. **Relevant Evaluation**: Tests on same domain as training data
2. **No Data Leakage**: Test split never used in training
3. **Quantitative Metrics**: Exact match, F1, similarity scores
4. **Ground Truth Comparison**: Compares to expected outputs
5. **Base Model Baseline**: Shows improvement over base model
6. **Reproducible**: Fixed random seed ensures consistent splits

## Usage

### Upload Dataset
```bash
POST /datasets/upload
- Automatically splits into train/test
- Returns train_examples and test_examples
```

### Run Evaluation
```bash
POST /evaluation/experiments/{id}/quality-check
- Uses test split automatically
- Returns new metrics structure
```

### View Results
```bash
GET /evaluation/experiments/{id}/quality-results
- Shows per-sample metrics
- Provides aggregate statistics
```

## Metrics Explanation

### Exact Match Score
- **Range**: 0 or 1
- **Meaning**: 1 if output exactly matches expected (case-insensitive)
- **Use**: Strict correctness measure

### Token Overlap F1
- **Range**: 0-1
- **Meaning**: F1 score of token overlap between prediction and expected
- **Use**: Measures content similarity at word level

### Semantic Similarity
- **Range**: 0-1
- **Meaning**: TF-IDF cosine similarity
- **Use**: Captures meaning similarity even with different wording

### Overall Score
- Average of all three metrics
- Used to determine if model "passed" (better than base model)

## Next Steps

1. **Recreate Database**: Run `python -m backend.init_database` to apply schema changes
2. **Re-upload Datasets**: Existing datasets need re-upload to get train/test splits
3. **Test Workflow**: Upload dataset → Create experiment → Train → Evaluate
4. **Review Metrics**: Check evaluation results with new metric structure

## Backward Compatibility

- Old `TestPrompt` system is deprecated but still functional
- Old quality checks remain in database
- New evaluations use new system automatically

## Configuration

Adjust settings in `backend/config.py`:
- `TRAIN_TEST_SPLIT_RATIO`: Change split ratio (default 0.8)
- `TRAIN_TEST_RANDOM_SEED`: Change for different splits (default 42)
- `MAX_TEST_SAMPLES_FOR_EVAL`: Limit eval samples for speed (default 100)


