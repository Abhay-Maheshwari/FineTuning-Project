"""
Ollama client for interacting with local Ollama instance
"""
import ollama
import requests
from typing import List, Dict, Any, Optional
from backend.config import config
from backend.util.logger import get_logger

logger = get_logger(__name__)

def normalize_model_name(model_name: str) -> str:
    """
    Normalize model name to include :latest tag if not present.
    Ollama stores models with :latest tag, but database might store without it.
    
    Args:
        model_name: Model name (with or without tag)
        
    Returns:
        Model name with :latest tag if no tag was present
    """
    if not model_name:
        return model_name
    
    # If model name already has a tag (contains ':'), return as is
    if ':' in model_name:
        return model_name
    
    # Otherwise, append :latest
    return f"{model_name}:latest"

class OllamaClient:
    """Client for interacting with Ollama API"""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or config.OLLAMA_BASE_URL
        self.timeout = config.OLLAMA_TIMEOUT
        logger.info(f"Initialized Ollama client: {self.base_url}")
    
    def check_connection(self) -> bool:
        """Check if Ollama is running"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.success("✅ Connected to Ollama")
                return True
            else:
                logger.error(f"❌ Ollama returned status code: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            logger.error("❌ Cannot connect to Ollama. Is it running?")
            return False
        except Exception as e:
            logger.error(f"❌ Error connecting to Ollama: {e}")
            return False
    
    def list_models(self) -> List[Dict[str, Any]]:
        """List all available models"""
        try:
            response = ollama.list()
            models = response.get('models', [])
            logger.info(f"Found {len(models)} models")
            return models
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific model"""
        try:
            response = ollama.show(model_name)
            return response
        except Exception as e:
            logger.error(f"Error getting model info for {model_name}: {e}")
            return None
    
    def pull_model(self, model_name: str) -> bool:
        """Download a model from Ollama library"""
        try:
            logger.info(f"Pulling model: {model_name}")
            ollama.pull(model_name)
            logger.success(f"✅ Successfully pulled {model_name}")
            return True
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
            return False
    
    def generate(
        self,
        model: str,
        prompt: str,
        stream: bool = False,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate text using a model"""
        try:
            response = ollama.generate(
                model=model,
                prompt=prompt,
                stream=stream,
                options=options
            )
            return response
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            raise
    
    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        stream: bool = False,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Chat with a model"""
        try:
            response = ollama.chat(
                model=model,
                messages=messages,
                stream=stream,
                options=options
            )
            return response
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            raise
    
    def delete_model(self, model_name: str) -> bool:
        """Delete a model"""
        try:
            ollama.delete(model_name)
            logger.info(f"Deleted model: {model_name}")
            return True
        except Exception as e:
            logger.error(f"Error deleting model {model_name}: {e}")
            return False
    
    def create_model_with_training_data(
        self,
        model_name: str,
        base_model: str,
        training_data_path: str,
        system_prompt: Optional[str] = None,
        stream: bool = False
    ) -> bool:
        """
        Create a model using Ollama with a Modelfile
        
        Note: Ollama doesn't support direct fine-tuning through Modelfiles.
        This creates a model configuration with custom system prompts and parameters.
        For actual fine-tuning, you'd need external tools like Unsloth or other frameworks.
        
        Args:
            model_name: Name for the new model
            base_model: Base model to use
            training_data_path: Path to training data (for reference, not used in Modelfile)
            system_prompt: System prompt (already in Modelfile)
            stream: Whether to stream output
            
        Returns:
            True if successful, False otherwise
        """
        import subprocess
        from pathlib import Path
        
        try:
            logger.info(f"Creating model '{model_name}' from base '{base_model}'")
            
            # Find the Modelfile (should be in the same directory as training_data_path)
            training_path = Path(training_data_path)
            modelfile_path = training_path.parent / "Modelfile"
            
            if not modelfile_path.exists():
                logger.error(f"Modelfile not found at: {modelfile_path}")
                return False
            
            # Use ollama create command with Modelfile
            # Format: ollama create <model_name> -f <modelfile_path>
            cmd = [
                "ollama",
                "create",
                model_name,
                "-f",
                str(modelfile_path.absolute())
            ]
            
            logger.info(f"Running: {' '.join(cmd)}")
            
            # Run the command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            if result.returncode == 0:
                logger.success(f"✅ Model '{model_name}' created successfully")
                if result.stdout:
                    logger.info(f"Output: {result.stdout}")
                return True
            else:
                logger.error(f"Failed to create model: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error(f"Model creation timed out after {self.timeout} seconds")
            return False
        except FileNotFoundError:
            logger.error("Ollama command not found. Is Ollama installed and in PATH?")
            return False
        except Exception as e:
            logger.error(f"Error creating model: {e}")
            return False

# Create singleton instance
ollama_client = OllamaClient()