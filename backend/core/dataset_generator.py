"""
Dataset Generator - Convert raw text into instruction-output pairs for fine-tuning
"""
import json
import re
from typing import List, Dict, Any
from backend.core.ollama_client import ollama_client
from backend.util.logger import get_logger

logger = get_logger(__name__)


class DatasetGenerator:
    """Generate instruction-output pairs from raw text using LLM"""
    
    def __init__(self, model_name: str = "llama3.2"):
        """
        Initialize the dataset generator
        
        Args:
            model_name: The Ollama model to use for generation
        """
        self.model_name = model_name
        self.chunk_size = 800  # words per chunk
        logger.info(f"Initialized DatasetGenerator with model: {model_name}")
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into logical chunks for processing
        
        Args:
            text: Raw input text
            
        Returns:
            List of text chunks
        """
        # Split by paragraphs first
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk = []
        current_word_count = 0
        
        for paragraph in paragraphs:
            words = paragraph.split()
            word_count = len(words)
            
            # If adding this paragraph exceeds chunk size, start new chunk
            if current_word_count + word_count > self.chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [paragraph]
                current_word_count = word_count
            else:
                current_chunk.append(paragraph)
                current_word_count += word_count
        
        # Add remaining chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks
    
    def generate_pairs_from_chunk(self, chunk: str) -> List[Dict[str, str]]:
        """
        Generate instruction-output pairs from a text chunk using LLM
        
        Args:
            chunk: Text chunk to process
            
        Returns:
            List of instruction-output pairs
            
        Raises:
            RuntimeError: If generation fails with a specific error
        """
        prompt = f"""You are a dataset creator for fine-tuning language models. Given the following information, generate 3-5 natural question-answer pairs that would help train a model on this content.

IMPORTANT RULES:
1. Generate questions that someone might naturally ask about this information
2. Answers should be direct, accurate, and based solely on the provided text
3. Create diverse question types (what, how, why, when, etc.)
4. Return ONLY valid JSON array format: [{{"instruction": "question here", "output": "answer here"}}, ...]
5. Do NOT include any markdown formatting, code blocks, or explanatory text
6. Each question should be self-contained and answerable from the text

TEXT TO PROCESS:
{chunk}

Generate the question-answer pairs now as a JSON array:"""

        try:
            # Check Ollama connection first
            if not ollama_client.check_connection():
                raise RuntimeError("Ollama is not running. Please start Ollama and try again.")
            
            # Check if model is available
            available_models = ollama_client.list_models()
            model_names = [m.get('name', '') for m in available_models]
            
            # Try to find the model with flexible matching
            model_found = False
            actual_model_name = self.model_name
            base_model_name = self.model_name.split(':')[0]  # Get base name without tag
            
            # Strategy 1: Check exact match first
            if self.model_name in model_names:
                model_found = True
                actual_model_name = self.model_name
            else:
                # Strategy 2: Try with :latest tag
                if ':' not in self.model_name:
                    model_with_latest = f"{self.model_name}:latest"
                    if model_with_latest in model_names:
                        actual_model_name = model_with_latest
                        model_found = True
                
                # Strategy 3: Try to find models that start with the base name
                # This handles cases like "llama3.2" matching "llama3.2:1b", "llama3.2:3b", etc.
                if not model_found:
                    matching_models = [name for name in model_names if name.startswith(base_model_name + ':') or name == base_model_name]
                    if matching_models:
                        # Prefer :latest if available, otherwise use the first match
                        latest_match = [m for m in matching_models if m.endswith(':latest')]
                        if latest_match:
                            actual_model_name = latest_match[0]
                        else:
                            actual_model_name = matching_models[0]
                        model_found = True
                
                # Strategy 4: Try base name without any tag
                if not model_found and base_model_name in model_names:
                    actual_model_name = base_model_name
                    model_found = True
            
            if not model_found:
                available_list = ', '.join(model_names[:5]) if model_names else 'none'
                raise RuntimeError(
                    f"Model '{self.model_name}' not found. Available models: {available_list}. "
                    f"Please install the model using: ollama pull {self.model_name} or use one of the available models."
                )
            
            logger.info(f"Using model: {actual_model_name} (requested: {self.model_name})")
            
            response = ollama_client.generate(
                model=actual_model_name,
                prompt=prompt,
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_predict": 1000
                }
            )
            
            response_text = response.get('response', '').strip()
            logger.debug(f"LLM Response: {response_text[:200]}...")
            
            if not response_text:
                raise RuntimeError("Received empty response from Ollama. The model may not be responding correctly.")
            
            # Try to extract JSON from response
            pairs = self._extract_json_pairs(response_text)
            
            if not pairs:
                logger.warning(f"Failed to extract valid pairs from LLM response. Response preview: {response_text[:500]}")
                # Return empty list but don't raise error - let the caller handle it
                return []
            
            # Validate and clean pairs
            validated_pairs = []
            for pair in pairs:
                if isinstance(pair, dict) and 'instruction' in pair and 'output' in pair:
                    # Ensure both fields have content
                    if pair['instruction'].strip() and pair['output'].strip():
                        validated_pairs.append({
                            'instruction': pair['instruction'].strip(),
                            'input': '',  # Keep empty for consistency with existing format
                            'output': pair['output'].strip()
                        })
            
            logger.info(f"Generated {len(validated_pairs)} valid pairs from chunk")
            return validated_pairs
            
        except RuntimeError:
            # Re-raise RuntimeError (connection/model errors) as-is
            raise
        except Exception as e:
            error_msg = f"Error generating pairs from chunk: {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)
    
    def _extract_json_pairs(self, text: str) -> List[Dict[str, str]]:
        """
        Extract JSON array from LLM response, handling various formats
        
        Args:
            text: LLM response text
            
        Returns:
            List of instruction-output pairs
        """
        # Remove markdown code blocks if present
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        text = text.strip()
        
        # Try to find JSON array in the text
        try:
            # First, try direct parsing
            pairs = json.loads(text)
            if isinstance(pairs, list):
                return pairs
            elif isinstance(pairs, dict):
                return [pairs]
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON array pattern
        array_match = re.search(r'\[\s*\{.*?\}\s*\]', text, re.DOTALL)
        if array_match:
            try:
                pairs = json.loads(array_match.group())
                if isinstance(pairs, list):
                    return pairs
            except json.JSONDecodeError:
                pass
        
        # Try to find individual objects
        object_matches = re.findall(r'\{[^{}]*"instruction"[^{}]*"output"[^{}]*\}', text, re.DOTALL)
        if object_matches:
            pairs = []
            for match in object_matches:
                try:
                    pair = json.loads(match)
                    pairs.append(pair)
                except json.JSONDecodeError:
                    continue
            if pairs:
                return pairs
        
        logger.warning("Could not extract valid JSON from response")
        return []
    
    def generate_from_text(self, text: str, max_pairs: int = 50) -> List[Dict[str, str]]:
        """
        Generate instruction-output pairs from raw text
        
        Args:
            text: Raw input text
            max_pairs: Maximum number of pairs to generate
            
        Returns:
            List of instruction-output pairs
            
        Raises:
            RuntimeError: If generation fails with a specific error
        """
        if not text or not text.strip():
            logger.warning("Empty text provided")
            return []
        
        logger.info("Starting dataset generation from text")
        
        # Chunk the text
        chunks = self.chunk_text(text)
        
        if not chunks:
            raise RuntimeError("Failed to chunk text. Please ensure the text contains valid content.")
        
        # Generate pairs from each chunk
        all_pairs = []
        errors = []
        
        for i, chunk in enumerate(chunks):
            logger.info(f"Processing chunk {i+1}/{len(chunks)}")
            try:
                pairs = self.generate_pairs_from_chunk(chunk)
                all_pairs.extend(pairs)
                
                # Stop if we've reached max pairs
                if len(all_pairs) >= max_pairs:
                    all_pairs = all_pairs[:max_pairs]
                    break
            except RuntimeError as e:
                # Collect errors but continue with other chunks
                errors.append(str(e))
                logger.warning(f"Error processing chunk {i+1}: {e}")
                # If it's a connection/model error, raise immediately
                if "not running" in str(e).lower() or "not found" in str(e).lower():
                    raise
        
        # If we have errors and no pairs, raise an error
        if errors and not all_pairs:
            error_msg = errors[0] if len(errors) == 1 else f"Multiple errors occurred: {'; '.join(errors[:3])}"
            raise RuntimeError(error_msg)
        
        # If we have some pairs but also errors, log warning but continue
        if errors:
            logger.warning(f"Generated {len(all_pairs)} pairs but encountered {len(errors)} errors")
        
        if not all_pairs:
            raise RuntimeError(
                "Failed to generate any valid pairs. This could be due to: "
                "1) The model not responding correctly, "
                "2) The text format not being suitable for generation, or "
                "3) JSON parsing issues. Please check the logs for more details."
            )
        
        logger.success(f"[OK] Generated {len(all_pairs)} total pairs from text")
        return all_pairs


# Create singleton instance
dataset_generator = DatasetGenerator()

