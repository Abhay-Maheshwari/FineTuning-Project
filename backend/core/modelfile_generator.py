"""
Generate Modelfiles for fine-tuning
"""
from pathlib import Path
from typing import Dict, Any, Optional
from backend.config import config
from backend.util.logger import get_logger

logger = get_logger(__name__)

class ModelfileGenerator:
    """Generate Ollama Modelfiles for fine-tuning"""
    
    @staticmethod
    def create_modelfile(
        base_model: str,
        dataset_path: str,
        model_name: str,
        system_prompt: Optional[str] = None,
        template: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a Modelfile content string
        
        Args:
            base_model: Name of the base model (e.g., 'llama3.2')
            dataset_path: Path to the training dataset (JSONL)
            model_name: Name for the new fine-tuned model
            system_prompt: Optional system prompt
            template: Optional template for model responses
            parameters: Optional model parameters (temperature, top_p, etc.)
        
        Returns:
            Modelfile content as string
        """
        
        modelfile_content = []
        
        # 1. Specify base model
        modelfile_content.append(f"FROM {base_model}")
        modelfile_content.append("")
        
        # 2. Add system prompt if provided
        if system_prompt:
            modelfile_content.append(f'SYSTEM """{system_prompt}"""')
            modelfile_content.append("")
        
        # 3. Add template if provided
        if template:
            modelfile_content.append(f"TEMPLATE {template}")
            modelfile_content.append("")
        
        # 4. Add parameters
        if parameters:
            for key, value in parameters.items():
                modelfile_content.append(f"PARAMETER {key} {value}")
            modelfile_content.append("")
        else:
            # Default parameters
            modelfile_content.append("PARAMETER temperature 0.7")
            modelfile_content.append("PARAMETER top_p 0.9")
            modelfile_content.append("")
        
        # Note: Training data is passed separately via API, not in Modelfile
        # The ADAPTER directive is not supported in Ollama Modelfiles
        
        return "\n".join(modelfile_content)
    
    @staticmethod
    def save_modelfile(
        content: str,
        output_path: Path
    ) -> bool:
        """Save Modelfile to disk"""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                f.write(content)
            logger.info(f"Saved Modelfile to: {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving Modelfile: {e}")
            return False
    
    @staticmethod
    def create_and_save_modelfile(
        experiment_id: int,
        base_model: str,
        dataset_path: str,
        model_name: str,
        system_prompt: Optional[str] = None,
        template: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Optional[Path]:
        """
        Create and save a Modelfile for an experiment
        
        Returns:
            Path to the saved Modelfile, or None if failed
        """
        try:
            # Generate content
            content = ModelfileGenerator.create_modelfile(
                base_model=base_model,
                dataset_path=dataset_path,
                model_name=model_name,
                system_prompt=system_prompt,
                template=template,
                parameters=parameters
            )
            
            # Save to experiments directory
            modelfile_path = config.EXPERIMENTS_DIR / f"experiment_{experiment_id}" / "Modelfile"
            
            if ModelfileGenerator.save_modelfile(content, modelfile_path):
                return modelfile_path
            return None
            
        except Exception as e:
            logger.error(f"Error creating Modelfile: {e}")
            return None

# Example Modelfile output:
"""
FROM llama3.2

SYSTEM ""You are a helpful assistant specialized in customer support.""

PARAMETER temperature 0.7
PARAMETER top_p 0.9

ADAPTER /path/to/training_data.jsonl
"""