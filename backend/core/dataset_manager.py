"""
Dataset management: validation, analysis, and preparation
"""
import json
import jsonlines
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from collections import Counter
from backend.config import config
from backend.util.logger import get_logger

logger = get_logger(__name__)

class DatasetManager:
    """Manages dataset operations"""
    
    @staticmethod
    def validate_jsonl_file(file_path: Path) -> Tuple[bool, str, int]:
        """
        Validate a JSONL dataset file
        
        Returns:
            (is_valid, error_message, num_examples)
        """
        try:
            if not file_path.exists():
                return False, "File does not exist", 0
            
            # Check file size
            file_size_mb = file_path.stat().st_size / (1024 * 1024)
            if file_size_mb > config.MAX_DATASET_SIZE_MB:
                return False, f"File too large: {file_size_mb:.1f}MB (max: {config.MAX_DATASET_SIZE_MB}MB)", 0
            
            # Check file extension
            if file_path.suffix.lower() != '.jsonl':
                return False, "File must be .jsonl format", 0
            
            # Validate content
            valid_lines = 0
            invalid_lines = []
            
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:  # Skip empty lines
                        continue
                    
                    try:
                        item = json.loads(line)
                        
                        # Check required keys
                        missing_keys = [
                            key for key in config.REQUIRED_JSONL_KEYS 
                            if key not in item
                        ]
                        
                        if missing_keys:
                            invalid_lines.append(f"Line {line_num}: Missing keys {missing_keys}")
                            continue
                        
                        # Check that values are not empty
                        if not item['instruction'] or not item['output']:
                            invalid_lines.append(f"Line {line_num}: Empty instruction or output")
                            continue
                        
                        valid_lines += 1
                        
                    except json.JSONDecodeError:
                        invalid_lines.append(f"Line {line_num}: Invalid JSON")
            
            # Check if we have enough valid examples
            if valid_lines == 0:
                return False, "No valid examples found", 0
            
            # Warn about invalid lines but don't fail
            if invalid_lines and len(invalid_lines) <= 5:
                logger.warning(f"Found {len(invalid_lines)} invalid lines:\n" + "\n".join(invalid_lines[:5]))
            elif invalid_lines:
                logger.warning(f"Found {len(invalid_lines)} invalid lines (showing first 5):\n" + "\n".join(invalid_lines[:5]))
            
            return True, f"Valid dataset with {valid_lines} examples", valid_lines
            
        except Exception as e:
            return False, f"Error validating file: {str(e)}", 0
    
    @staticmethod
    def analyze_dataset(file_path: Path) -> Dict[str, Any]:
        """
        Analyze a dataset and return statistics
        
        Returns:
            Dictionary with dataset statistics
        """
        try:
            stats = {
                'num_examples': 0,
                'avg_instruction_length': 0,
                'avg_input_length': 0,
                'avg_output_length': 0,
                'instruction_lengths': [],
                'output_lengths': [],
                'categories': [],
                'sample_examples': []
            }
            
            instruction_lengths = []
            input_lengths = []
            output_lengths = []
            
            with jsonlines.open(file_path) as reader:
                for idx, item in enumerate(reader):
                    stats['num_examples'] += 1
                    
                    # Collect lengths
                    instruction_lengths.append(len(item.get('instruction', '')))
                    input_lengths.append(len(item.get('input', '')))
                    output_lengths.append(len(item.get('output', '')))
                    
                    # Save first 3 examples as samples
                    if idx < 3:
                        stats['sample_examples'].append({
                            'instruction': item.get('instruction', '')[:100],
                            'input': item.get('input', '')[:100] if item.get('input') else '',
                            'output': item.get('output', '')[:100]
                        })
            
            # Calculate averages
            if stats['num_examples'] > 0:
                stats['avg_instruction_length'] = sum(instruction_lengths) / len(instruction_lengths)
                stats['avg_input_length'] = sum(input_lengths) / len(input_lengths)
                stats['avg_output_length'] = sum(output_lengths) / len(output_lengths)
                stats['min_output_length'] = min(output_lengths)
                stats['max_output_length'] = max(output_lengths)
            
            return stats
            
        except Exception as e:
            logger.error(f"Error analyzing dataset: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def preview_dataset(file_path: Path, n: int = 5) -> List[Dict[str, Any]]:
        """
        Get first N examples from dataset
        
        Args:
            file_path: Path to dataset file
            n: Number of examples to return
        
        Returns:
            List of examples
        """
        try:
            examples = []
            with jsonlines.open(file_path) as reader:
                for idx, item in enumerate(reader):
                    if idx >= n:
                        break
                    examples.append(item)
            return examples
        except Exception as e:
            logger.error(f"Error previewing dataset: {e}")
            return []
    
    @staticmethod
    def split_dataset(
        file_path: Path,
        train_ratio: float = None
    ) -> Tuple[Optional[Path], Optional[Path], int, int]:
        """
        Split dataset into train and test sets
        
        Args:
            file_path: Path to original dataset file
            train_ratio: Ratio of training data (default from config)
        
        Returns:
            (train_file_path, test_file_path, train_count, test_count)
        """
        try:
            if train_ratio is None:
                train_ratio = config.TRAIN_TEST_SPLIT_RATIO
            
            logger.info(f"Splitting dataset with ratio {train_ratio:.2f}")
            
            # Read all examples
            examples = []
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:  # Skip empty lines
                        try:
                            examples.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
            
            if len(examples) == 0:
                logger.error("No valid examples found in dataset")
                return None, None, 0, 0
            
            # Shuffle with fixed seed for reproducibility
            import random
            random.seed(config.TRAIN_TEST_RANDOM_SEED)
            random.shuffle(examples)
            
            # Split
            split_index = int(len(examples) * train_ratio)
            train_examples = examples[:split_index]
            test_examples = examples[split_index:]
            
            # Generate file names
            base_name = file_path.stem
            train_file_path = file_path.parent / f"{base_name}_train.jsonl"
            test_file_path = file_path.parent / f"{base_name}_test.jsonl"
            
            # Save train split
            with open(train_file_path, 'w', encoding='utf-8') as f:
                for example in train_examples:
                    f.write(json.dumps(example) + '\n')
            
            # Save test split
            with open(test_file_path, 'w', encoding='utf-8') as f:
                for example in test_examples:
                    f.write(json.dumps(example) + '\n')
            
            logger.success(f"Split dataset: {len(train_examples)} train, {len(test_examples)} test")
            return train_file_path, test_file_path, len(train_examples), len(test_examples)
            
        except Exception as e:
            logger.error(f"Error splitting dataset: {e}")
            return None, None, 0, 0
    
    @staticmethod
    def save_uploaded_dataset(
        uploaded_file_content: bytes,
        filename: str
    ) -> Tuple[bool, str, Optional[Path]]:
        """
        Save an uploaded dataset file
        
        Returns:
            (success, message, file_path)
        """
        try:
            # Sanitize filename
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
            file_path = config.DATASETS_DIR / safe_filename
            
            # Check if file already exists
            if file_path.exists():
                # Add timestamp to make unique
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                name, ext = safe_filename.rsplit('.', 1)
                safe_filename = f"{name}_{timestamp}.{ext}"
                file_path = config.DATASETS_DIR / safe_filename
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(uploaded_file_content)
            
            logger.info(f"Saved dataset: {file_path}")
            return True, f"Dataset saved as {safe_filename}", file_path
            
        except Exception as e:
            logger.error(f"Error saving dataset: {e}")
            return False, f"Error: {str(e)}", None
    
    @staticmethod
    def check_dataset_quality(file_path: Path) -> Dict[str, Any]:
        """
        Perform quality checks on dataset
        
        Returns:
            Dictionary with quality check results and recommendations
        """
        try:
            issues = []
            warnings = []
            recommendations = []
            
            stats = DatasetManager.analyze_dataset(file_path)
            
            if 'error' in stats:
                return {'error': stats['error']}
            
            # Check 1: Minimum examples
            if stats['num_examples'] < 10:
                issues.append(f"Very small dataset ({stats['num_examples']} examples). Recommended: at least 50 examples")
            elif stats['num_examples'] < 50:
                warnings.append(f"Small dataset ({stats['num_examples']} examples). More data usually improves results")
            
            # Check 2: Output length consistency
            if stats['max_output_length'] > stats['avg_output_length'] * 5:
                warnings.append("Some outputs are much longer than average. Consider checking for outliers")
            
            # Check 3: Very short outputs
            if stats['min_output_length'] < 10:
                warnings.append("Some outputs are very short (< 10 characters). Verify data quality")
            
            # Recommendations
            if stats['num_examples'] < 100:
                recommendations.append("Consider adding more examples for better fine-tuning results")
            
            if stats['avg_output_length'] < 50:
                recommendations.append("Average output length is short. Ensure outputs are detailed enough")
            
            return {
                'num_examples': stats['num_examples'],
                'passed': len(issues) == 0,
                'issues': issues,
                'warnings': warnings,
                'recommendations': recommendations,
                'stats': stats
            }
            
        except Exception as e:
            logger.error(f"Error checking dataset quality: {e}")
            return {'error': str(e)}

# Create singleton instance
dataset_manager = DatasetManager()