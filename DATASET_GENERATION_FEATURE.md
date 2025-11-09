# Dataset Generation Feature - User Guide

## ✨ New Feature Added!

The platform now includes an AI-powered Dataset Generator that converts raw text into instruction-output pairs ready for fine-tuning.

## 🚀 How to Use

### 1. Start the Platform
```bash
cd "Project Details/FineTuning-Playground-main/FineTuning-Playground-main"
python run_api.py
```

Then open your browser to `http://localhost:8000/`

### 2. Navigate to Generate Dataset
Click on the **"Generate Dataset"** tab in the navigation bar (with sparkles ✨ icon)

### 3. Enter Your Text
- Paste your raw text, documentation, facts, or any information into the text area
- Minimum 20 characters required
- The text can be paragraphs, bullet points, documentation, articles, etc.

### 4. Configure Settings
- **Max Pairs to Generate**: Choose how many Q&A pairs you want (5-100)
- **Model**: Select which Ollama model to use:
  - llama3.2 (default)
  - llama2
  - mistral
  - phi3

### 5. Generate
- Click "✨ Generate Dataset with AI"
- Wait while the AI analyzes your text and creates instruction-output pairs
- This may take 1-2 minutes depending on text length

### 6. Review and Edit
- Review each generated pair
- Click on any instruction to edit it
- Edit any output in the textarea
- Remove unwanted pairs with the trash icon
- The pairs are fully editable before saving

### 7. Save Your Dataset
- Enter a unique dataset name
- Optionally add a description
- Click "💾 Save Dataset"
- Your dataset will be saved as a JSONL file and appear in the Datasets tab

## 📝 Example

**Input Text:**
```
Python is a high-level programming language known for its simplicity and readability. 
It was created by Guido van Rossum and first released in 1991. Python supports 
multiple programming paradigms, including procedural, object-oriented, and functional 
programming. It's widely used in web development, data science, artificial intelligence, 
and automation.
```

**Generated Pairs:**
```json
[
  {
    "instruction": "What is Python known for?",
    "input": "",
    "output": "Python is known for its simplicity and readability as a high-level programming language."
  },
  {
    "instruction": "Who created Python and when was it released?",
    "input": "",
    "output": "Python was created by Guido van Rossum and first released in 1991."
  },
  {
    "instruction": "What programming paradigms does Python support?",
    "input": "",
    "output": "Python supports multiple programming paradigms, including procedural, object-oriented, and functional programming."
  },
  {
    "instruction": "What are common uses of Python?",
    "input": "",
    "output": "Python is widely used in web development, data science, artificial intelligence, and automation."
  }
]
```

## 🎯 Tips for Best Results

1. **Use Clear, Factual Text**: The better structured your input, the better the generated pairs
2. **Break Up Long Documents**: For very long texts, consider processing in sections
3. **Review All Pairs**: Always review and edit generated pairs for accuracy
4. **Use Specific Context**: More specific information leads to better questions
5. **Choose the Right Model**: Different models may generate different styles of questions

## 🔧 Technical Details

### Backend Components
- **`backend/core/dataset_generator.py`**: Core logic for text chunking and pair generation
- **`backend/api/routes/dataset_generation.py`**: API route for handling generation requests
- Integrated with existing Ollama client for LLM access

### Frontend Components
- **React Component in `frontend/index.html`**: Interactive UI with text input and editing
- Editable pair review interface
- Direct integration with dataset upload system

### API Endpoint
- **POST `/datasets/generate`**: Generate pairs from raw text
  - Parameters: `text`, `model_name`, `max_pairs`
  - Returns: List of generated instruction-output pairs

## ⚠️ Requirements

1. **Ollama must be running** with at least one model installed (llama3.2 recommended)
2. **Backend API must be running** on port 8000
3. **Sufficient memory** for the LLM model

## 🐛 Troubleshooting

**Issue**: Generation fails or produces no results
- Solution: Ensure Ollama is running and the selected model is available
- Check: `ollama list` in terminal to see available models
- Try using different model or simpler text

**Issue**: Generated pairs are low quality
- Solution: Edit them manually or regenerate with different model
- Provide more structured input text
- Try increasing or decreasing the max pairs count

**Issue**: Save fails
- Solution: Ensure dataset name is unique and pairs have both instruction and output
- Check browser console for detailed error messages

**Issue**: "Cannot connect to API"
- Solution: Make sure `python run_api.py` is running
- Check that the backend is accessible at `http://localhost:8000/health`

## 🎉 Integration with Existing Features

The generated datasets work seamlessly with all existing features:
- **Experiments**: Use them for fine-tuning immediately after generation
- **Dataset Management**: Appears in the Datasets tab like uploaded datasets
- **Quality Checks**: Run validation on generated datasets
- **Evaluation**: Test models trained on generated data

## 📊 What Happens Behind the Scenes

1. **Text Chunking**: Your text is split into logical chunks (~800 words each)
2. **AI Processing**: Each chunk is sent to the LLM with specific instructions
3. **Pair Extraction**: The LLM generates 3-5 Q&A pairs per chunk
4. **Validation**: Pairs are validated and cleaned
5. **User Review**: You see the results and can edit them
6. **JSONL Creation**: When saved, pairs are converted to JSONL format
7. **Database Storage**: The dataset is stored like any other uploaded dataset

## 🌟 Benefits

- ✅ **Faster Dataset Creation**: Generate training data in minutes instead of hours
- ✅ **Consistent Format**: All pairs follow the instruction-input-output format
- ✅ **Fully Editable**: Complete control over the final dataset
- ✅ **No Manual Formatting**: The system handles JSONL conversion
- ✅ **Immediate Use**: Generated datasets can be used right away for fine-tuning

---

**Need Help?** Check the logs in `logs/app.log` for detailed error messages and debugging information.


