# AeroVision — M-01: Model Training

## Overview
This module trains a **U-Net with ResNet-50 encoder** on aerial
imagery datasets to classify land features into 5 classes:

| Class | Colour |
|-------|--------|
| Building | Cyan |
| Land | Yellow |
| Vegetation | Green |
| Water | Blue |
| Road | Slate Grey |

---

## Folder Structure
```
aerovision/
├── backend/
│   ├── model/
│   │   ├── train.py          ← Training pipeline (run this first)
│   │   ├── evaluate.py       ← Evaluation pipeline (run after training)
│   │   ├── predict.py        ← Inference module (used by M-03 API)
│   │   ├── augment.py        ← Data augmentation helpers
│   │   └── saved_model/      ← Best model weights saved here
│   ├── data/
│   │   ├── raw/              ← Place downloaded LoveDA dataset here
│   │   └── processed/        ← Auto-generated train/val/test splits
│   └── requirements.txt
└── outputs/
    └── evaluation/           ← Confusion matrix, curves, metrics saved here
```

---

## Step 1 — Install Dependencies

```bash
# Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install all dependencies
pip install -r backend/requirements.txt
```

---

## Step 2 — Download the LoveDA Dataset

1. Go to: https://www.kaggle.com/datasets/mohammedjaveed/loveda-dataset
2. Download and extract the dataset
3. Place the extracted folders inside `backend/data/raw/`

Expected structure after extraction:
```
backend/data/raw/
├── Train/
│   ├── Urban/
│   │   ├── images_png/
│   │   └── masks_png/
│   └── Rural/
│       ├── images_png/
│       └── masks_png/
└── Val/
    ├── Urban/
    │   ├── images_png/
    │   └── masks_png/
    └── Rural/
        ├── images_png/
        └── masks_png/
```

---

## Step 3 — Train the Model

```bash
cd aerovision
python backend/model/train.py
```

**Training phases:**
- **Phase 1** (30 epochs): Encoder frozen, only decoder trained
- **Phase 2** (up to 100 epochs with early stopping): Full network fine-tuned

**Outputs:**
- `backend/model/saved_model/best_model.h5` — best weights by val mIoU
- `backend/model/saved_model/final_model.h5` — weights at end of training
- `backend/model/saved_model/training_log.csv` — epoch-by-epoch metrics
- `outputs/evaluation/loss_curve.png` — training/validation loss chart
- `outputs/evaluation/miou_curve.png` — training/validation mIoU chart

---

## Step 4 — Evaluate the Model

```bash
python backend/model/evaluate.py
```

**Outputs saved to `outputs/evaluation/`:**
- `confusion_matrix.png` — 7×7 normalised confusion matrix heatmap
- `per_class_metrics.png` — Bar chart of Precision, Recall, F1, IoU per class
- `evaluation_summary.json` — All metrics in JSON format

**Acceptance criterion (PRD Section 9):**
- ✅ `mIoU >= 0.60` on the test set

---

## Step 5 — Run a Single Prediction

```bash
python backend/model/predict.py --image path/to/your_aerial_image.png
```

**Example output:**
```json
{
  "predictions": {
    "Building":   22.4,
    "Land":       31.7,
    "Vegetation": 28.8,
    "Water":      10.2,
    "Road":        6.9
  },
  "annotated_image_path": "outputs/annotated_result.png",
  "mask_path": "outputs/pred_mask.npy"
}
```

---

## Model Improvement (if mIoU < 0.65)

Per PRD Section 4.1.10:
1. Increase dropout rate to 0.4–0.5 in `train.py` → `CFG["dropout_rate"]`
2. Try DeepLabV3+ — replace `build_unet_resnet50()` in `train.py`
3. Enable test-time augmentation in `predict.py`
4. Train with mixed precision: add `tf.keras.mixed_precision.set_global_policy("mixed_float16")`

---

## Environment Variables

Create a `.env` file in the project root (see `.env.example`):
```
OPENAI_API_KEY=your_key_here     # Required for M-05 (not used in M-01)
```

**Never commit `.env` to Git.** It is listed in `.gitignore`.

---

## Next Module

Once M-01 is validated (mIoU ≥ 0.60, prediction dict verified), proceed to:
**M-02 — Image Annotation** (`backend/annotation/annotate.py`)
