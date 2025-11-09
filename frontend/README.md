# Frontend Web Interface

This is the web-based user interface for the LLM Fine-Tuning Platform.

## Features

- **Dashboard**: Overview of experiments, datasets, and system health
- **Dataset Management**: Upload and manage training datasets
- **Experiment Management**: Create, start, and monitor fine-tuning experiments
- **Model Testing**: Test models with custom prompts and compare responses
- **Evaluation**: Run automated quality checks and view results

## Access

Once the API server is running, access the frontend at:

```
http://localhost:8000/
```

The frontend is automatically served by the FastAPI application.

## API Endpoint

The frontend connects to the API at:
```
http://localhost:8000
```

Make sure the API server is running before using the frontend.

## Technology Stack

- React 18 (via CDN)
- Tailwind CSS (via CDN)
- Chart.js for visualizations
- Lucide icons
- Babel for JSX transformation

## Features

### Dashboard
- Real-time metrics and statistics
- Experiment status distribution chart
- Recent activity feed

### Datasets
- Upload JSONL files
- View dataset statistics
- Delete datasets

### Experiments
- Create new experiments
- Start training
- Monitor progress
- View experiment details

### Model Testing
- Test any model with custom prompts
- Compare base vs fine-tuned models
- View side-by-side responses

### Evaluation
- Run automated quality checks
- View evaluation results
- See improvement metrics


