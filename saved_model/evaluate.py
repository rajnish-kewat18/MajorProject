"""
evaluate.py
-----------
AeroVision M-01 — Model Evaluation Pipeline.

Loads the best trained model and evaluates it on the held-out test set.
Generates all evaluation artefacts required by PRD Section 4.1.8:
    - Overall pixel accuracy
    - Per-class accuracy
    - Confusion matrix (7×7 heatmap PNG)
    - Precision, Recall, F1-Score per class
    - Mean Intersection over Union (mIoU)

All visualisations are saved as PNG files in outputs/evaluation/.

Usage:
    python evaluate.py
"""

import os
import sys
import json
import numpy as np
import tensorflow as tf
from pathlib import Path
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
)

# ── Local imports ──────────────────────────────────────────────────────────────
sys.path.append(str(Path(__file__).resolve().parent))
from train import (
    CFG,
    collect_file_paths,
    split_paths,
    build_tf_dataset,
    combined_loss,
    MeanIoU,
)
from augment import build_eval_dataset


# ══════════════════════════════════════════════════════════════════════════════
# EVALUATION HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def load_model(model_path: str) -> tf.keras.Model:
    """
    Load a trained Keras model from disk.

    Args:
        model_path (str): Path to the .h5 model file.

    Returns:
        tf.keras.Model: Loaded and compiled model.

    Raises:
        FileNotFoundError: If the model file does not exist.
    """
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"Model not found at: {model_path}\n"
            "Please run train.py first to generate the trained model."
        )

    print(f"[Eval] Loading model from: {model_path}")
    model = tf.keras.models.load_model(
        model_path,
        custom_objects={"combined_loss": combined_loss, "MeanIoU": MeanIoU},
    )
    return model


def predict_test_set(model: tf.keras.Model, test_ds: tf.data.Dataset) -> tuple:
    """
    Run inference on the entire test dataset and collect flat label arrays.

    Args:
        model   (tf.keras.Model):  Trained segmentation model.
        test_ds (tf.data.Dataset): Batched test dataset.

    Returns:
        Tuple[np.ndarray, np.ndarray]:
            y_true_flat — 1-D array of ground-truth class indices.
            y_pred_flat — 1-D array of predicted class indices.
    """
    all_true = []
    all_pred = []

    for batch_images, batch_masks in test_ds:
        preds   = model.predict(batch_images, verbose=0)        # (B, H, W, 7)
        true_cl = np.argmax(batch_masks.numpy(), axis=-1)       # (B, H, W)
        pred_cl = np.argmax(preds,              axis=-1)        # (B, H, W)

        all_true.append(true_cl.flatten())
        all_pred.append(pred_cl.flatten())

    return np.concatenate(all_true), np.concatenate(all_pred)


# ══════════════════════════════════════════════════════════════════════════════
# METRIC CALCULATIONS
# ══════════════════════════════════════════════════════════════════════════════

def compute_pixel_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Compute overall pixel accuracy.

    Args:
        y_true (np.ndarray): Ground-truth class indices (flat).
        y_pred (np.ndarray): Predicted class indices (flat).

    Returns:
        float: Overall pixel accuracy in [0, 1].
    """
    return float(np.mean(y_true == y_pred))


def compute_per_class_accuracy(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    num_classes: int,
) -> dict:
    """
    Compute per-class pixel accuracy.

    Args:
        y_true      (np.ndarray): Ground-truth class indices.
        y_pred      (np.ndarray): Predicted class indices.
        num_classes (int):        Total number of classes.

    Returns:
        dict: {class_name: accuracy_float}
    """
    per_class = {}
    for c in range(num_classes):
        mask  = (y_true == c)
        total = mask.sum()
        if total == 0:
            per_class[CFG["class_names"][c]] = None   # class absent in test set
        else:
            per_class[CFG["class_names"][c]] = float((y_pred[mask] == c).sum() / total)
    return per_class


def compute_miou(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    num_classes: int,
) -> tuple:
    """
    Compute Mean Intersection over Union (mIoU) and per-class IoU.

    Args:
        y_true      (np.ndarray): Ground-truth class indices.
        y_pred      (np.ndarray): Predicted class indices.
        num_classes (int):        Total number of classes.

    Returns:
        Tuple[float, dict]:
            mIoU — mean IoU over all present classes.
            per_class_iou — {class_name: iou_value}.
    """
    iou_per_class = {}
    iou_values    = []

    for c in range(num_classes):
        tp = np.sum((y_true == c) & (y_pred == c))
        fp = np.sum((y_true != c) & (y_pred == c))
        fn = np.sum((y_true == c) & (y_pred != c))

        denom = tp + fp + fn
        if denom == 0:
            iou_per_class[CFG["class_names"][c]] = None
        else:
            iou = tp / denom
            iou_per_class[CFG["class_names"][c]] = float(iou)
            iou_values.append(iou)

    miou = float(np.mean(iou_values)) if iou_values else 0.0
    return miou, iou_per_class


# ══════════════════════════════════════════════════════════════════════════════
# VISUALISATIONS
# ══════════════════════════════════════════════════════════════════════════════

def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: list,
    output_dir: str,
) -> None:
    """
    Plot and save a normalised 7×7 confusion matrix heatmap.
    Per PRD Section 4.1.8.

    Args:
        y_true      (np.ndarray): Ground-truth class indices.
        y_pred      (np.ndarray): Predicted class indices.
        class_names (list):       List of class name strings.
        output_dir  (str):        Directory to save the PNG.
    """
    cm      = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
    cm_norm = cm.astype("float") / cm.sum(axis=1, keepdims=True).clip(min=1)

    plt.figure(figsize=(10, 8))
    sns.heatmap(
        cm_norm,
        annot=True,
        fmt=".2f",
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names,
        linewidths=0.5,
    )
    plt.title("Normalised Confusion Matrix — Test Set", fontsize=14)
    plt.ylabel("True Label"); plt.xlabel("Predicted Label")
    plt.tight_layout()
    path = os.path.join(output_dir, "confusion_matrix.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"[Eval] Confusion matrix saved: {path}")


def plot_per_class_metrics(metrics_dict: dict, output_dir: str) -> None:
    """
    Plot and save bar charts for per-class Precision, Recall, F1, and IoU.

    Args:
        metrics_dict (dict): Dict with keys precision, recall, f1, iou —
                             each mapping class_name → float.
        output_dir   (str): Directory to save the PNG.
    """
    class_names = CFG["class_names"]
    n           = len(class_names)
    x           = np.arange(n)
    width       = 0.2

    fig, ax = plt.subplots(figsize=(14, 6))

    for i, (metric_name, color) in enumerate(
        [("precision", "#2980B9"), ("recall", "#27AE60"),
         ("f1", "#E74C3C"), ("iou", "#F1C40F")]
    ):
        vals = [metrics_dict[metric_name].get(c, 0) or 0 for c in class_names]
        ax.bar(x + i * width, vals, width, label=metric_name.capitalize(), color=color)

    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(class_names, rotation=20, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("Per-Class Metrics — Test Set")
    ax.legend()
    plt.tight_layout()

    path = os.path.join(output_dir, "per_class_metrics.png")
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"[Eval] Per-class metrics chart saved: {path}")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    """
    End-to-end evaluation pipeline for AeroVision M-01.

    Steps:
        1. Load test file paths
        2. Build test tf.data pipeline (no augmentation)
        3. Load trained model
        4. Run inference → collect y_true, y_pred
        5. Compute all metrics
        6. Plot and save all visualisation PNGs
        7. Print and save JSON summary
    """
    print("=" * 60)
    print("  AeroVision — M-01 Model Evaluation")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    os.makedirs(CFG["eval_output_dir"], exist_ok=True)

    # ── 1. File paths & split ─────────────────────────────────────────────────
    image_paths, mask_paths = collect_file_paths(CFG["data_raw_dir"])
    splits   = split_paths(image_paths, mask_paths)
    test_raw = build_tf_dataset(*splits["test"])
    test_ds  = build_eval_dataset(test_raw, CFG["batch_size"])

    # ── 2. Load model ─────────────────────────────────────────────────────────
    best_model_path = os.path.join(CFG["model_save_dir"], "best_model.h5")
    model           = load_model(best_model_path)

    # ── 3. Inference ──────────────────────────────────────────────────────────
    print("[Eval] Running inference on test set …")
    y_true, y_pred = predict_test_set(model, test_ds)

    # ── 4. Metrics ────────────────────────────────────────────────────────────
    pixel_acc      = compute_pixel_accuracy(y_true, y_pred)
    per_class_acc  = compute_per_class_accuracy(y_true, y_pred, CFG["num_classes"])
    miou, iou_dict = compute_miou(y_true, y_pred, CFG["num_classes"])

    precision = dict(zip(
        CFG["class_names"],
        precision_score(y_true, y_pred, average=None, labels=list(range(CFG["num_classes"])),
                        zero_division=0).tolist()
    ))
    recall = dict(zip(
        CFG["class_names"],
        recall_score(y_true, y_pred, average=None, labels=list(range(CFG["num_classes"])),
                     zero_division=0).tolist()
    ))
    f1 = dict(zip(
        CFG["class_names"],
        f1_score(y_true, y_pred, average=None, labels=list(range(CFG["num_classes"])),
                 zero_division=0).tolist()
    ))

    # ── 5. Print summary ──────────────────────────────────────────────────────
    print(f"\n{'─'*50}")
    print(f"  Overall Pixel Accuracy : {pixel_acc:.4f}")
    print(f"  Mean IoU (mIoU)        : {miou:.4f}")
    print(f"{'─'*50}")
    print(f"\n  {'Class':<15} {'Acc':>6} {'Prec':>6} {'Rec':>6} {'F1':>6} {'IoU':>6}")
    print(f"  {'─'*50}")
    for c in CFG["class_names"]:
        acc_v  = per_class_acc.get(c)
        iou_v  = iou_dict.get(c)
        print(
            f"  {c:<15} "
            f"{(acc_v or 0):>6.3f} "
            f"{precision.get(c, 0):>6.3f} "
            f"{recall.get(c, 0):>6.3f} "
            f"{f1.get(c, 0):>6.3f} "
            f"{(iou_v or 0):>6.3f}"
        )
    print()

    # ── 6. Check PRD acceptance criterion (mIoU >= 0.60) ─────────────────────
    if miou >= 0.60:
        print(f"  ✅ Acceptance criterion MET: mIoU = {miou:.4f} >= 0.60")
    else:
        print(f"  ⚠️  Acceptance criterion NOT met: mIoU = {miou:.4f} < 0.60")
        print("     See PRD Section 4.1.10 for improvement guidelines.")

    # ── 7. Visualisations ─────────────────────────────────────────────────────
    plot_confusion_matrix(y_true, y_pred, CFG["class_names"], CFG["eval_output_dir"])

    metrics_for_plot = {"precision": precision, "recall": recall, "f1": f1, "iou": iou_dict}
    plot_per_class_metrics(metrics_for_plot, CFG["eval_output_dir"])

    # ── 8. Save JSON summary ──────────────────────────────────────────────────
    summary = {
        "timestamp":        datetime.now().isoformat(),
        "pixel_accuracy":   pixel_acc,
        "miou":             miou,
        "per_class_acc":    per_class_acc,
        "per_class_iou":    iou_dict,
        "per_class_precision": precision,
        "per_class_recall": recall,
        "per_class_f1":     f1,
        "classification_report": classification_report(
            y_true, y_pred,
            target_names=CFG["class_names"],
            zero_division=0,
        ),
    }

    summary_path = os.path.join(CFG["eval_output_dir"], "evaluation_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"[Eval] Summary saved: {summary_path}")
    print("[Eval] ✅ Evaluation complete.")


if __name__ == "__main__":
    main()
