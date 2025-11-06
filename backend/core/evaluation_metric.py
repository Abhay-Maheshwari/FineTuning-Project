"""
Evaluation metrics for assessing model performance
"""
import re
import time
from typing import Dict, Any, List, Optional
from collections import Counter
from backend.util.logger import get_logger

logger = get_logger(__name__)

class EvaluationMetrics:
    """Calculate various metrics for model evaluation"""
    
    @staticmethod
    def calculate_response_quality(
        response: str,
        expected_keywords: Optional[List[str]] = None,
        min_length: int = 10,
        max_length: int = 1000
    ) -> Dict[str, Any]:
        """
        Calculate basic quality metrics for a response
        
        Returns:
            Dictionary with quality metrics
        """
        metrics = {
            'length': len(response),
            'word_count': len(response.split()),
            'sentence_count': len(re.split(r'[.!?]+', response)),
            'avg_word_length': 0,
            'has_proper_capitalization': False,
            'has_punctuation': False,
            'length_appropriate': False,
            'keyword_coverage': 0.0
        }
        
        # Average word length
        words = response.split()
        if words:
            metrics['avg_word_length'] = sum(len(word) for word in words) / len(words)
        
        # Capitalization check
        metrics['has_proper_capitalization'] = response[0].isupper() if response else False
        
        # Punctuation check
        metrics['has_punctuation'] = any(p in response for p in '.!?,:;')
        
        # Length appropriateness
        metrics['length_appropriate'] = min_length <= metrics['length'] <= max_length
        
        # Keyword coverage
        if expected_keywords:
            response_lower = response.lower()
            found_keywords = sum(1 for kw in expected_keywords if kw.lower() in response_lower)
            metrics['keyword_coverage'] = found_keywords / len(expected_keywords) if expected_keywords else 0
        
        return metrics
    
    @staticmethod
    def calculate_coherence_score(response: str) -> float:
        """
        Calculate a simple coherence score (0-1)
        Based on sentence structure and flow
        """
        score = 0.0
        factors = 0
        
        # Check 1: Has multiple sentences
        sentences = re.split(r'[.!?]+', response)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) >= 2:
            score += 0.3
        factors += 1
        
        # Check 2: Sentences have reasonable length
        if sentences:
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
            if 5 <= avg_sentence_length <= 30:
                score += 0.3
        factors += 1
        
        # Check 3: Uses transition words
        transition_words = ['however', 'therefore', 'additionally', 'furthermore', 'moreover', 
                          'consequently', 'thus', 'hence', 'also', 'besides']
        response_lower = response.lower()
        if any(word in response_lower for word in transition_words):
            score += 0.2
        factors += 1
        
        # Check 4: Has proper paragraph structure (if long enough)
        if '\n' in response and len(response) > 200:
            score += 0.2
        factors += 1
        
        return score
    
    @staticmethod
    def calculate_readability_score(response: str) -> float:
        """
        Calculate readability score (simplified Flesch reading ease)
        Returns score from 0-1 (higher is easier to read)
        """
        sentences = re.split(r'[.!?]+', response)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        words = response.split()
        if not words:
            return 0.0
        
        # Calculate syllables (simplified - count vowel groups)
        syllable_count = 0
        for word in words:
            word_lower = word.lower()
            syllable_count += len(re.findall(r'[aeiouy]+', word_lower))
        
        # Flesch Reading Ease approximation
        # Score = 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
        avg_sentence_length = len(words) / len(sentences)
        avg_syllables_per_word = syllable_count / len(words) if words else 0
        
        score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
        
        # Normalize to 0-1 range (Flesch score typically 0-100)
        normalized_score = max(0, min(1, score / 100))
        
        return normalized_score
    
    @staticmethod
    def calculate_formality_score(response: str) -> float:
        """
        Calculate formality score (0-1, higher is more formal)
        """
        score = 0.0
        
        # Formal indicators
        formal_words = ['therefore', 'furthermore', 'consequently', 'accordingly', 
                       'nevertheless', 'thus', 'hence', 'whereas', 'thereby']
        
        # Informal indicators
        informal_words = ['yeah', 'gonna', 'wanna', 'kinda', 'sorta', 'hey', 
                         'cool', 'awesome', 'stuff', 'thing']
        
        response_lower = response.lower()
        
        formal_count = sum(1 for word in formal_words if word in response_lower)
        informal_count = sum(1 for word in informal_words if word in response_lower)
        
        # Check for contractions (informal)
        contractions = len(re.findall(r"\b\w+'\w+\b", response))
        
        # Calculate score
        if formal_count > informal_count + contractions:
            score = 0.7 + (0.3 * (formal_count / (formal_count + informal_count + contractions + 1)))
        else:
            score = 0.3 - (0.3 * (informal_count + contractions) / (formal_count + informal_count + contractions + 1))
        
        return max(0, min(1, score))
    
    @staticmethod
    def detect_code_blocks(response: str) -> Dict[str, Any]:
        """
        Detect and analyze code blocks in response
        """
        # Match markdown code blocks
        code_blocks = re.findall(r'```[\w]*\n(.*?)```', response, re.DOTALL)
        inline_code = re.findall(r'`([^`]+)`', response)
        
        return {
            'has_code_blocks': len(code_blocks) > 0,
            'num_code_blocks': len(code_blocks),
            'has_inline_code': len(inline_code) > 0,
            'num_inline_code': len(inline_code),
            'code_block_lengths': [len(block) for block in code_blocks]
        }
    
    @staticmethod
    def calculate_specificity_score(response: str) -> float:
        """
        Calculate how specific/detailed the response is (0-1)
        """
        score = 0.0
        
        # Check for numbers (indicates specific data)
        has_numbers = bool(re.search(r'\d+', response))
        if has_numbers:
            score += 0.25
        
        # Check for examples
        example_indicators = ['for example', 'for instance', 'such as', 'e.g.', 'i.e.']
        response_lower = response.lower()
        if any(indicator in response_lower for indicator in example_indicators):
            score += 0.25
        
        # Check for detailed descriptions (longer responses with specifics)
        if len(response.split()) > 50:
            score += 0.25
        
        # Check for technical terms or specific vocabulary
        # (words longer than 8 characters are often more specific)
        long_words = [word for word in response.split() if len(word) > 8]
        if len(long_words) > 3:
            score += 0.25
        
        return score
    
    @staticmethod
    def calculate_exact_match(predicted: str, expected: str) -> float:
        """
        Calculate exact match score
        
        Returns:
            1.0 if exact match (case-insensitive, whitespace normalized), 0.0 otherwise
        """
        # Normalize: lowercase and strip whitespace
        pred_normalized = predicted.strip().lower()
        exp_normalized = expected.strip().lower()
        
        # Exact match
        return 1.0 if pred_normalized == exp_normalized else 0.0
    
    @staticmethod
    def calculate_token_overlap(predicted: str, expected: str) -> Dict[str, float]:
        """
        Calculate token-level overlap using precision, recall, and F1 score
        
        Returns:
            Dictionary with precision, recall, and f1 scores (0-1)
        """
        # Tokenize by splitting on whitespace and punctuation
        import re
        
        def tokenize(text: str) -> set:
            # Simple tokenization: lowercase, split on whitespace and punctuation
            tokens = re.findall(r'\b\w+\b', text.lower())
            return set(tokens)
        
        pred_tokens = tokenize(predicted)
        exp_tokens = tokenize(expected)
        
        if len(pred_tokens) == 0 and len(exp_tokens) == 0:
            return {'precision': 1.0, 'recall': 1.0, 'f1': 1.0}
        
        if len(pred_tokens) == 0 or len(exp_tokens) == 0:
            return {'precision': 0.0, 'recall': 0.0, 'f1': 0.0}
        
        # Calculate overlap
        overlap = pred_tokens.intersection(exp_tokens)
        
        precision = len(overlap) / len(pred_tokens) if len(pred_tokens) > 0 else 0
        recall = len(overlap) / len(exp_tokens) if len(exp_tokens) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        return {
            'precision': precision,
            'recall': recall,
            'f1': f1
        }
    
    @staticmethod
    def calculate_semantic_similarity(predicted: str, expected: str) -> float:
        """
        Calculate semantic similarity using cosine similarity with TF-IDF vectors
        
        Returns:
            Similarity score from 0-1
        """
        import re
        from collections import Counter
        import math
        
        def tokenize(text: str) -> list:
            # Simple tokenization
            tokens = re.findall(r'\b\w+\b', text.lower())
            return tokens
        
        # Tokenize
        pred_tokens = tokenize(predicted)
        exp_tokens = tokenize(expected)
        
        if len(pred_tokens) == 0 or len(exp_tokens) == 0:
            return 0.0
        
        # Create vocabulary
        all_tokens = set(pred_tokens + exp_tokens)
        
        # Calculate term frequency (TF)
        pred_tf = Counter(pred_tokens)
        exp_tf = Counter(exp_tokens)
        
        # Calculate IDF (simplified - just inverse document frequency)
        # In a real implementation, you'd use a corpus
        def calculate_idf(token, doc1_tokens, doc2_tokens):
            docs_with_token = 0
            if token in doc1_tokens:
                docs_with_token += 1
            if token in doc2_tokens:
                docs_with_token += 1
            return math.log(2 / docs_with_token) if docs_with_token > 0 else 0
        
        # Build TF-IDF vectors
        pred_vector = {}
        exp_vector = {}
        
        for token in all_tokens:
            idf = calculate_idf(token, pred_tokens, exp_tokens)
            pred_vector[token] = (pred_tf.get(token, 0) / len(pred_tokens)) * idf
            exp_vector[token] = (exp_tf.get(token, 0) / len(exp_tokens)) * idf
        
        # Calculate cosine similarity
        dot_product = sum(pred_vector.get(token, 0) * exp_vector.get(token, 0) for token in all_tokens)
        
        pred_magnitude = math.sqrt(sum(val ** 2 for val in pred_vector.values()))
        exp_magnitude = math.sqrt(sum(val ** 2 for val in exp_vector.values()))
        
        if pred_magnitude == 0 or exp_magnitude == 0:
            return 0.0
        
        similarity = dot_product / (pred_magnitude * exp_magnitude)
        
        # Normalize to 0-1 range (cosine similarity is already -1 to 1, but we want 0 to 1)
        return max(0.0, min(1.0, similarity))
    
    @staticmethod
    def compare_responses(
        response1: str,
        response2: str
    ) -> Dict[str, Any]:
        """
        Compare two responses and return differences
        """
        metrics1 = EvaluationMetrics.calculate_response_quality(response1)
        metrics2 = EvaluationMetrics.calculate_response_quality(response2)
        
        comparison = {
            'length_diff': metrics2['length'] - metrics1['length'],
            'length_diff_percent': ((metrics2['length'] - metrics1['length']) / metrics1['length'] * 100) if metrics1['length'] > 0 else 0,
            'word_count_diff': metrics2['word_count'] - metrics1['word_count'],
            'coherence1': EvaluationMetrics.calculate_coherence_score(response1),
            'coherence2': EvaluationMetrics.calculate_coherence_score(response2),
            'readability1': EvaluationMetrics.calculate_readability_score(response1),
            'readability2': EvaluationMetrics.calculate_readability_score(response2),
            'formality1': EvaluationMetrics.calculate_formality_score(response1),
            'formality2': EvaluationMetrics.calculate_formality_score(response2)
        }
        
        # Calculate improvement scores
        comparison['coherence_improvement'] = comparison['coherence2'] - comparison['coherence1']
        comparison['readability_improvement'] = comparison['readability2'] - comparison['readability1']
        comparison['formality_improvement'] = comparison['formality2'] - comparison['formality1']
        
        return comparison

# Create singleton instance
evaluation_metrics = EvaluationMetrics()
