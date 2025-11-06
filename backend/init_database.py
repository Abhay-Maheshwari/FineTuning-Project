"""
Initialize the database and create tables
"""
from backend.models import init_db, SessionLocal, TestPrompt
from backend.util.logger import logger

def create_default_test_prompts():
    """
    DEPRECATED: Create some default test prompts
    
    Note: This function is deprecated. The evaluation system now uses
    dataset test splits instead of generic test prompts. This is kept
    for backward compatibility only.
    """
    db = SessionLocal()
    try:
        # Check if we already have test prompts
        existing = db.query(TestPrompt).count()
        if existing > 0:
            logger.info(f"Database already has {existing} test prompts. Skipping...")
            return
        
        logger.warning("Creating deprecated test prompts. Note: Evaluation now uses dataset test splits.")
        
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