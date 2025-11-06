"""
Create a sample dataset for testing fine-tuning
"""
import json
from pathlib import Path
from backend.config import config

def create_sample_dataset():
    """Create a small sample dataset for testing"""
    
    # Sample data: simple customer support responses
    sample_data = [
        {
            "instruction": "How do I reset my password?",
            "input": "",
            "output": "To reset your password, please visit our password reset page at www.example.com/reset and enter your email address. You'll receive a reset link within 5 minutes."
        },
        {
            "instruction": "What are your business hours?",
            "input": "",
            "output": "Our business hours are Monday through Friday, 9 AM to 5 PM EST. We're closed on weekends and major holidays."
        },
        {
            "instruction": "How can I track my order?",
            "input": "",
            "output": "You can track your order by logging into your account and visiting the 'My Orders' section. You'll see real-time tracking information for all your shipments."
        },
        {
            "instruction": "Do you offer international shipping?",
            "input": "",
            "output": "Yes, we ship to over 50 countries worldwide. Shipping costs and delivery times vary by destination. Please check our shipping page for details."
        },
        {
            "instruction": "What is your return policy?",
            "input": "",
            "output": "We offer a 30-day money-back guarantee on all products. Items must be unused and in original packaging. Please contact our support team to initiate a return."
        },
        {
            "instruction": "How do I contact customer support?",
            "input": "",
            "output": "You can reach our customer support team by email at support@example.com, by phone at 1-800-123-4567, or through our live chat during business hours."
        },
        {
            "instruction": "Do you have a mobile app?",
            "input": "",
            "output": "Yes! Our mobile app is available for both iOS and Android. You can download it from the App Store or Google Play Store."
        },
        {
            "instruction": "How do I cancel my subscription?",
            "input": "",
            "output": "To cancel your subscription, log into your account, go to 'Subscription Settings', and click 'Cancel Subscription'. You'll continue to have access until the end of your billing period."
        },
        {
            "instruction": "Is my payment information secure?",
            "input": "",
            "output": "Yes, we use industry-standard SSL encryption to protect your payment information. We never store your full credit card details on our servers."
        },
        {
            "instruction": "Can I change my delivery address?",
            "input": "",
            "output": "If your order hasn't shipped yet, you can change the delivery address in your account settings. Once shipped, please contact our support team for assistance."
        }
    ]
    
    # Save to data/datasets directory
    output_path = config.DATASETS_DIR / "sample_customer_support.jsonl"
    
    with open(output_path, 'w', encoding='utf-8') as f:
        for item in sample_data:
            f.write(json.dumps(item) + '\n')
    
    print(f"✅ Created sample dataset: {output_path}")
    print(f"   Total examples: {len(sample_data)}")
    return output_path

if __name__ == "__main__":
    create_sample_dataset()