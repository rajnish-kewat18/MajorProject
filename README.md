# AeroVision

AeroVision is an aerial land-feature analysis project with a FastAPI backend and a React + Vite frontend.
It lets a user upload an aerial image, identify major land features, generate an annotated output image, request planning suggestions, and download a report.

## What The Project Does

Given an uploaded aerial image, the project currently:

- detects land features using a classical computer-vision pipeline
- estimates percentage distribution for each supported class
- generates an annotated image with visible feature masking
- stores the latest analysis session
- generates planning suggestions
- prepares downloadable report content

## Supported Land Features

The current workflow is built around these 5 classes:

- `Building`
- `Land`
- `Vegetation`
- `Water`
- `Road`

## Current Architecture

### Backend

The backend is built with FastAPI and exposes API routes for:

- health check
- image prediction
- suggestion generation
- report download

Important backend files:

- [api/main.py](/d:/MajorProject/api/main.py)
- [api/routes/predict.py](/d:/MajorProject/api/routes/predict.py)
- [api/routes/suggest.py](/d:/MajorProject/api/routes/suggest.py)
- [api/routes/download.py](/d:/MajorProject/api/routes/download.py)
- [predict.py](/d:/MajorProject/predict.py)
- [annotate.py](/d:/MajorProject/annotate.py)
- [model_runtime.py](/d:/MajorProject/model_runtime.py)
- [api/session.py](/d:/MajorProject/api/session.py)

### Frontend

The frontend is built with React, Vite, Zustand, Axios, and Recharts.

It provides:

- image upload
- land-feature percentage cards
- pie/bar charts
- annotated image comparison
- suggestions panel
- report download UI

Important frontend files:

- [frontend/package.json](/d:/MajorProject/frontend/package.json)
- [frontend/src/App.jsx](/d:/MajorProject/frontend/src/App.jsx)
- [frontend/src/components/ImageUpload.jsx](/d:/MajorProject/frontend/src/components/ImageUpload.jsx)
- [frontend/src/components/ClassificationResults.jsx](/d:/MajorProject/frontend/src/components/ClassificationResults.jsx)
- [frontend/src/components/AnnotatedImageView.jsx](/d:/MajorProject/frontend/src/components/AnnotatedImageView.jsx)
- [frontend/src/components/SuggestionsPanel.jsx](/d:/MajorProject/frontend/src/components/SuggestionsPanel.jsx)
- [frontend/src/components/ReportDownload.jsx](/d:/MajorProject/frontend/src/components/ReportDownload.jsx)

## Project Structure

```text
MajorProject/
|-- api/
|   |-- main.py
|   |-- session.py
|   `-- routes/
|       |-- download.py
|       |-- health.py
|       |-- predict.py
|       `-- suggest.py
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- constants/
|   |   |-- services/
|   |   `-- store/
|   |-- index.html
|   |-- package.json
|   `-- vite.config.js
|-- reports/
|-- suggestions/
|-- externalModels/
|   `-- model_config.json
|-- saved_model/
|-- annotate.py
|-- augment.py
|-- evaluate.py
|-- model_runtime.py
|-- predict.py
|-- predict_worker.py
|-- train.py
|-- requirements.txt
`-- README.md
```

## How The Workflow Runs

### 1. Upload Image

The user uploads an aerial image from the frontend.
Accepted file types are handled in [api/routes/predict.py](/d:/MajorProject/api/routes/predict.py).

### 2. Prediction

The backend route `/api/predict`:

- saves the uploaded image into `outputs/uploads`
- calls [predict.py](/d:/MajorProject/predict.py)
- creates a predicted class mask
- computes class percentages

### 3. Annotation

[annotate.py](/d:/MajorProject/annotate.py) converts the predicted mask into an annotated output image by:

- cleaning class regions
- drawing land-feature overlays
- drawing class boundaries
- adding limited labels for dominant regions

### 4. Result Display

The frontend receives:

- `predictions`
- `class_names`
- `num_classes`
- `annotated_image_url`

Then it renders:

- class composition cards
- pie chart
- bar chart
- original vs annotated image tabs

### 5. Suggestions

The suggestions layer uses the computed percentages to generate planning insights.
This is handled mainly in [suggestions/gpt_agent.py](/d:/MajorProject/suggestions/gpt_agent.py).

### 6. Report Download

The report route collects the latest session information and generates downloadable output using the files in [reports](/d:/MajorProject/reports).

## Detection Approach

The current land-feature detection is not using the `.h5` model directly for inference.
Instead, the active workflow uses a classical computer-vision detector in [predict.py](/d:/MajorProject/predict.py).

This detector currently uses:

- image resizing for analysis
- feature extraction from RGB/HSV/texture/gradient signals
- K-means clustering
- heuristic class assignment
- dedicated road extraction rules
- vegetation recovery rules
- morphological cleanup

This approach was introduced because the provided `.h5` model had runtime compatibility issues in the current environment.

## Setup Instructions

### 1. Clone The Repository

```bash
git clone https://github.com/rajnish-kewat18/MajorProject.git
cd MajorProject
```

### 2. Create And Activate Virtual Environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

```powershell
pip install -r requirements.txt
```

If needed, you can also use:

```powershell
pip install -r requirements_fixed.txt
```

### 4. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

### 5. Configure Environment Variables

Create a `.env` file in the project root if you need API-backed suggestions.

Example:

```env
GROQ_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
```

Do not commit `.env`.

## Running The Project

### Start The Backend

From the project root:

```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --reload
```

Backend default URL:

```text
http://127.0.0.1:8000
```

### Start The Frontend

In a second terminal:

```powershell
cd frontend
npm run dev
```

Frontend default URL:

```text
http://localhost:5173
```

## API Endpoints

Main API routes:

- `GET /api/health`
- `POST /api/predict`
- `GET /api/annotated-image`
- `POST /api/suggest`
- `GET /api/download-report`

## Input And Output

### Input

Supported image formats:

- `.jpg`
- `.jpeg`
- `.png`
- `.tif`
- `.tiff`

Maximum upload size:

- `20 MB`

### Prediction Output Example

```json
{
  "predictions": {
    "Building": 7.06,
    "Land": 25.41,
    "Vegetation": 6.61,
    "Water": 0.0,
    "Road": 60.92
  },
  "class_names": [
    "Building",
    "Land",
    "Vegetation",
    "Water",
    "Road"
  ],
  "num_classes": 5,
  "annotated_image_url": "/api/annotated-image"
}
```

### Generated Artifacts

The workflow can generate files inside `outputs/`, such as:

- uploaded images
- `pred_mask.npy`
- `pred_mask_colour.png`
- `annotated_result.png`

## Files Intentionally Not Pushed To GitHub

The GitHub repository does not include some large or sensitive files.

Excluded items include:

- `DATASETS/`
- `venv/`
- `frontend/node_modules/`
- `.env`
- `outputs/`
- `.h5` model files inside `externalModels/` and `saved_model/`

That means the repo contains the source code, but not all heavy runtime assets.

## Known Limitations

- The current detector is heuristic, not a fully trained production segmentation model.
- Accuracy depends heavily on image quality, lighting, shadows, and scene type.
- Road/building/vegetation separation can still require tuning for different aerial views.
- Suggestion generation may fail if the external LLM provider is unavailable or blocked by DNS/network issues.
- The `.h5` model is not part of the pushed repository.

## Common Issues

### 1. Annotated Image Looks Distorted

This was caused by square resizing in earlier versions.
The current annotation flow keeps the original aspect ratio.

### 2. Suggestion API Fails With `api.groq.com` Error

That is usually a DNS or internet connectivity problem, not an image-analysis problem.

### 3. Vegetation Or Roads Seem Missing

This usually means the current heuristic thresholds need tuning for that image type.
The relevant file is [predict.py](/d:/MajorProject/predict.py).

### 4. Frontend Build Issues

If `node_modules` is missing, run:

```powershell
cd frontend
npm install
```

## Future Improvements

- replace heuristic detection with a stable trained segmentation model
- add confusion matrix support using ground-truth masks
- add a separate full segmentation-mask view
- improve report generation
- improve road/building/vegetation separation
- support Git LFS for large model files

## Author

Repository:

- https://github.com/rajnish-kewat18/MajorProject
