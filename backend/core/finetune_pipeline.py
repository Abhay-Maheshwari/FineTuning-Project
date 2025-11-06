"""
Fine-tuning pipeline for training models with Ollama
"""
import subprocess
import time
import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from backend.config import config
from backend.core.ollama_client import ollama_client
from backend.core.modelfile_generator import ModelfileGenerator
from backend.util.logger import get_logger

logger = get_logger(__name__)

class FineTunePipeline:
    """Handles the complete fine-tuning workflow"""
    
    def __init__(self):
        self.ollama_client = ollama_client
    
    def prepare_training_data(
        self,
        dataset_path: Path,
        output_path: Path
    ) -> bool:
        """
        Prepare and validate training data for Ollama format
        
        Ollama expects JSONL with this format:
        {"prompt": "instruction + input", "response": "output"}
        OR
        {"instruction": "...", "input": "...", "output": "..."}
        """
        try:
            logger.info(f"Preparing training data from: {dataset_path}")
            
            # Read original dataset
            with open(dataset_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Transform to Ollama format if needed
            prepared_data = []
            for line in lines:
                try:
                    item = json.loads(line.strip())
                    
                    # Check if already in correct format
                    if 'prompt' in item and 'response' in item:
                        prepared_data.append(item)
                    elif 'instruction' in item and 'output' in item:
                        # Convert to Ollama format
                        prompt = item['instruction']
                        if item.get('input'):
                            prompt += f"\n\n{item['input']}"
                        
                        prepared_item = {
                            'prompt': prompt,
                            'response': item['output']
                        }
                        prepared_data.append(prepared_item)
                    else:
                        logger.warning(f"Skipping invalid item: {item}")
                        
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping invalid JSON line: {line[:50]}...")
            
            # Save prepared data
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                for item in prepared_data:
                    f.write(json.dumps(item) + '\n')
            
            logger.success(f"✅ Prepared {len(prepared_data)} training examples")
            return True
            
        except Exception as e:
            logger.error(f"Error preparing training data: {e}")
            return False
    
    def create_fine_tuned_model(
        self,
        experiment_id: int,
        base_model: str,
        dataset_path: Path,
        fine_tuned_model_name: str,
        system_prompt: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Create a fine-tuned model using Ollama
        
        Steps:
        1. Prepare training data in Ollama format
        2. Create Modelfile
        3. Build model using Ollama CLI
        """
        try:
            logger.info(f"Starting fine-tuning for experiment {experiment_id}")
            
            # Create experiment directory
            exp_dir = config.EXPERIMENTS_DIR / f"experiment_{experiment_id}"
            exp_dir.mkdir(parents=True, exist_ok=True)
            
            # Step 1: Prepare training data
            prepared_data_path = exp_dir / "training_data.jsonl"
            if not self.prepare_training_data(dataset_path, prepared_data_path):
                logger.error("Failed to prepare training data")
                return False
            
            # Step 2: Create Modelfile
            logger.info("Creating Modelfile...")
            modelfile_path = ModelfileGenerator.create_and_save_modelfile(
                experiment_id=experiment_id,
                base_model=base_model,
                dataset_path=str(prepared_data_path.absolute()),
                model_name=fine_tuned_model_name,
                system_prompt=system_prompt,
                parameters=parameters
            )
            
            if not modelfile_path:
                logger.error("Failed to create Modelfile")
                return False
            
            logger.success(f"✅ Modelfile created: {modelfile_path}")
            
            # Step 3: Build model using Ollama with training data
            logger.info(f"Building fine-tuned model '{fine_tuned_model_name}' (this may take several minutes)...")
            
            # Use the Ollama client to create model with training data
            success = self.ollama_client.create_model_with_training_data(
                model_name=fine_tuned_model_name,
                base_model=base_model,
                training_data_path=str(prepared_data_path.absolute()),
                system_prompt=system_prompt,
                stream=False
            )
            
            if success:
                logger.success(f"✅ Model '{fine_tuned_model_name}' created successfully!")
                
                # Save creation log
                log_path = exp_dir / "creation_log.txt"
                with open(log_path, 'w') as f:
                    f.write(f"Model: {fine_tuned_model_name}\n")
                    f.write(f"Base Model: {base_model}\n")
                    f.write(f"Created: {datetime.now().isoformat()}\n")
                    f.write(f"Training Data: {prepared_data_path}\n")
                    f.write(f"System Prompt: {system_prompt}\n")
                
                return True
            else:
                logger.error(f"Failed to create fine-tuned model")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"Fine-tuning timed out after {config.OLLAMA_TIMEOUT} seconds")
            return False
        except Exception as e:
            logger.error(f"Error during fine-tuning: {e}")
            return False
    
    def test_model(
        self,
        model_name: str,
        test_prompt: str
    ) -> Optional[str]:
        """Test a model with a simple prompt"""
        try:
            logger.info(f"Testing model: {model_name}")
            response = self.ollama_client.generate(
                model=model_name,
                prompt=test_prompt
            )
            return response.get('response', '')
        except Exception as e:
            logger.error(f"Error testing model: {e}")
            return None
    
    def validate_model_exists(self, model_name: str) -> bool:
        """Check if a model exists in Ollama"""
        models = self.ollama_client.list_models()
        model_names = [m['name'] for m in models]
        return model_name in model_names
    
    def get_training_progress(self, experiment_id: int) -> Dict[str, Any]:
        """
        Get training progress for an experiment
        
        Note: Ollama doesn't provide real-time progress during creation,
        so this is a simplified version that checks if model exists
        """
        try:
            exp_dir = config.EXPERIMENTS_DIR / f"experiment_{experiment_id}"
            log_path = exp_dir / "creation_log.txt"
            
            if log_path.exists():
                with open(log_path, 'r') as f:
                    log_content = f.read()
                
                return {
                    'status': 'completed',
                    'progress': 100,
                    'log': log_content
                }
            else:
                return {
                    'status': 'running',
                    'progress': 50,  # Approximate
                    'log': 'Training in progress...'
                }
                
        except Exception as e:
            logger.error(f"Error getting training progress: {e}")
            return {
                'status': 'unknown',
                'progress': 0,
                'log': str(e)
            }

# Create singleton instance
finetune_pipeline = FineTunePipeline()