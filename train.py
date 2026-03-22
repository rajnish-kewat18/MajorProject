"""
train.py
--------
AeroVision M-01 — 5-Class Model Training (CPU Optimised).

Classes: Building, Water, Barren, Forest, Agriculture

LoveDA pixel → new class index:
    0 (Background) → ignored (mapped to 0, near-zero weight)
    1 (Building)   → class 0
    2 (Road)       → ignored (mapped to 0, near-zero weight)
    3 (Water)      → class 1
    4 (Barren)     → class 2
    5 (Forest)     → class 3
    6 (Agriculture)→ class 4

Usage:
    python train.py
"""

import os
import json
import numpy as np
import tensorflow as tf
from pathlib import Path
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from augment import build_augmented_dataset, build_eval_dataset

# ══════════════════════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════════════════════
CFG = {
    "image_size":          128,
    "num_classes":         5,
    "batch_size":          4,
    "max_epochs":          150,
    "learning_rate":       1e-3,
    "early_stop_patience": 20,
    "val_split":           0.15,
    "test_split":          0.15,
    "dropout_rate":        0.3,
    "class_names":         ["Building", "Water", "Barren", "Forest", "Agriculture"],
    "data_raw_dir":        r"D:\MajorProject\DATASETS",
    "data_proc_dir":       r"D:\MajorProject\DATASETS\processed",
    "model_save_dir":      r"D:\MajorProject\saved_model",
    "eval_output_dir":     r"D:\MajorProject\outputs\evaluation",
}

# Remap table: LoveDA pixel values 0–6 → new class indices 0–4
# pixel 0(Background)→0, 1(Building)→0, 2(Road)→0,
# 3(Water)→1, 4(Barren)→2, 5(Forest)→3, 6(Agriculture)→4
_REMAP = tf.constant([0, 0, 0, 1, 2, 3, 4], dtype=tf.int32)


# ══════════════════════════════════════════════════════════════════════════════
# DATASET
# ══════════════════════════════════════════════════════════════════════════════

def load_image_mask(image_path, mask_path):
    size = CFG["image_size"]

    img = tf.io.read_file(image_path)
    img = tf.image.decode_png(img, channels=3)
    img = tf.image.resize(img, [size, size])
    img = tf.cast(img, tf.float32) / 255.0

    msk = tf.io.read_file(mask_path)
    msk = tf.image.decode_png(msk, channels=1)
    msk = tf.image.resize(msk, [size, size], method="nearest")
    msk = tf.cast(msk, tf.int32)
    msk = tf.squeeze(msk, axis=-1)
    msk = tf.clip_by_value(msk, 0, 6)
    msk = tf.gather(_REMAP, msk)                           # remap to 5 classes
    return img, tf.one_hot(msk, depth=CFG["num_classes"])


def build_tf_dataset(image_paths, mask_paths):
    ds = tf.data.Dataset.from_tensor_slices((image_paths, mask_paths))
    return ds.map(load_image_mask, num_parallel_calls=tf.data.AUTOTUNE)


def collect_file_paths(root_dir):
    root   = Path(root_dir)
    images = sorted((root/"Train").rglob("images_png/*.png")) + \
             sorted((root/"Val").rglob("images_png/*.png"))
    masks  = sorted((root/"Train").rglob("masks_png/*.png")) + \
             sorted((root/"Val").rglob("masks_png/*.png"))

    if not images:
        raise FileNotFoundError(f"No images found in {root_dir}")
    if len(images) != len(masks):
        raise ValueError(f"Mismatch: {len(images)} images vs {len(masks)} masks")

    print(f"[Dataset] Found {len(images)} image-mask pairs.")
    return [str(p) for p in images], [str(p) for p in masks]


def split_paths(image_paths, mask_paths):
    rng  = np.random.default_rng(seed=42)
    idx  = rng.permutation(len(image_paths))
    n    = len(idx)
    nv   = int(n * CFG["val_split"])
    nt   = int(n * CFG["test_split"])
    imgs = np.array(image_paths)
    msks = np.array(mask_paths)
    return {
        "train": (imgs[idx[:n-nv-nt]].tolist(),   msks[idx[:n-nv-nt]].tolist()),
        "val":   (imgs[idx[n-nv-nt:n-nt]].tolist(),msks[idx[n-nv-nt:n-nt]].tolist()),
        "test":  (imgs[idx[n-nt:]].tolist(),        msks[idx[n-nt:]].tolist()),
    }


# ══════════════════════════════════════════════════════════════════════════════
# MODEL
# ══════════════════════════════════════════════════════════════════════════════

def build_model(num_classes=5, dropout=0.3):
    inp      = tf.keras.Input((128,128,3), name="input_image")
    backbone = tf.keras.applications.ResNet50(
        include_top=False, weights="imagenet", input_tensor=inp
    )
    s1 = backbone.get_layer("conv1_relu").output
    s2 = backbone.get_layer("conv2_block3_1_relu").output
    s3 = backbone.get_layer("conv3_block4_1_relu").output
    s4 = backbone.get_layer("conv4_block6_1_relu").output

    x = backbone.output
    x = _dec(x, s4, 256, dropout, "d1")
    x = _dec(x, s3, 128, dropout, "d2")
    x = _dec(x, s2, 64,  dropout, "d3")
    x = _dec(x, s1, 32,  dropout, "d4")
    x = tf.keras.layers.UpSampling2D((2,2), interpolation="bilinear")(x)
    x = tf.keras.layers.Conv2D(num_classes, 1, padding="same",
                                activation="softmax", name="out")(x)

    m = tf.keras.Model(inp, x, name="AeroVision_5Class")
    backbone.trainable = False
    return m


def _dec(x, skip, f, drop, name):
    x = tf.keras.layers.UpSampling2D((2,2), interpolation="bilinear", name=f"{name}_up")(x)
    x = tf.keras.layers.Concatenate(name=f"{name}_cat")([x, skip])
    x = tf.keras.layers.Conv2D(f, 3, padding="same", activation="relu", name=f"{name}_c1")(x)
    x = tf.keras.layers.Conv2D(f, 3, padding="same", activation="relu", name=f"{name}_c2")(x)
    x = tf.keras.layers.SpatialDropout2D(drop, name=f"{name}_dr")(x)
    return x


# ══════════════════════════════════════════════════════════════════════════════
# LOSS & METRICS
# ══════════════════════════════════════════════════════════════════════════════

def dice_loss(y_true, y_pred, smooth=1e-6):
    yt = tf.reshape(y_true, [-1])
    yp = tf.reshape(y_pred, [-1])
    inter = tf.reduce_sum(yt * yp)
    return 1.0 - (2.0*inter + smooth) / (tf.reduce_sum(yt) + tf.reduce_sum(yp) + smooth)


def combined_loss(y_true, y_pred):
    return tf.reduce_mean(
        tf.keras.losses.categorical_crossentropy(y_true, y_pred)
    ) + dice_loss(y_true, y_pred)


class MeanIoU(tf.keras.metrics.MeanIoU):
    def update_state(self, y_true, y_pred, sample_weight=None):
        return super().update_state(
            tf.argmax(y_true, axis=-1),
            tf.argmax(y_pred, axis=-1),
            sample_weight
        )


# ══════════════════════════════════════════════════════════════════════════════
# CLASS WEIGHTS
# ══════════════════════════════════════════════════════════════════════════════

def compute_class_weights(mask_paths):
    counts = np.zeros(CFG["num_classes"], dtype=np.float64)
    remap  = np.array([0, 0, 0, 1, 2, 3, 4], dtype=np.int32)

    for mp in mask_paths[:400]:
        raw  = tf.io.read_file(mp)
        mask = tf.image.decode_png(raw, channels=1).numpy().flatten()
        mask = remap[np.clip(mask, 0, 6)]
        for c in range(CFG["num_classes"]):
            counts[c] += np.sum(mask == c)

    counts   = np.maximum(counts, 1)
    weights  = 1.0 / (counts ** 0.5)
    weights /= weights.sum()
    weights *= CFG["num_classes"]

    # Boost rare classes: Water ×3, Barren ×4
    weights[1] *= 3.0
    weights[2] *= 4.0

    cw = {i: float(weights[i]) for i in range(CFG["num_classes"])}
    print("[Train] Class weights:")
    for k, v in cw.items():
        print(f"         {CFG['class_names'][k]:<15}: {v:.4f}")
    return cw


# ══════════════════════════════════════════════════════════════════════════════
# TRAINING
# ══════════════════════════════════════════════════════════════════════════════

def get_callbacks():
    os.makedirs(CFG["model_save_dir"], exist_ok=True)
    return [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_mean_io_u", patience=CFG["early_stop_patience"],
            mode="max", restore_best_weights=True, verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=8, min_lr=1e-7, verbose=1,
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=os.path.join(CFG["model_save_dir"], "best_model.h5"),
            monitor="val_mean_io_u", save_best_only=True, mode="max", verbose=1,
        ),
        tf.keras.callbacks.CSVLogger(
            os.path.join(CFG["model_save_dir"], "training_log.csv"), append=False,
        ),
    ]


def plot_curves(history):
    os.makedirs(CFG["eval_output_dir"], exist_ok=True)

    plt.figure(figsize=(10,4))
    plt.plot(history["loss"],     label="Train",      color="#2980B9")
    plt.plot(history["val_loss"], label="Validation", color="#E74C3C")
    plt.title("Loss — 5-Class Model"); plt.xlabel("Epoch"); plt.ylabel("Loss")
    plt.legend(); plt.tight_layout()
    plt.savefig(os.path.join(CFG["eval_output_dir"], "loss_curve.png"), dpi=150)
    plt.close()

    if "mean_io_u" in history:
        plt.figure(figsize=(10,4))
        plt.plot(history["mean_io_u"],     label="Train",      color="#27AE60")
        plt.plot(history["val_mean_io_u"], label="Validation", color="#F1C40F")
        plt.title("mIoU — 5-Class Model"); plt.xlabel("Epoch"); plt.ylabel("mIoU")
        plt.legend(); plt.tight_layout()
        plt.savefig(os.path.join(CFG["eval_output_dir"], "miou_curve.png"), dpi=150)
        plt.close()

    print(f"[Train] Curves saved → {CFG['eval_output_dir']}")


def main():
    print("=" * 60)
    print("  AeroVision — 5-Class Training")
    print(f"  Classes : {CFG['class_names']}")
    print(f"  Started : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    imgs, msks = collect_file_paths(CFG["data_raw_dir"])
    splits     = split_paths(imgs, msks)
    cw         = compute_class_weights(splits["train"][1])

    print(f"[Split] Train {len(splits['train'][0])} | "
          f"Val {len(splits['val'][0])} | Test {len(splits['test'][0])}")

    train_ds = build_augmented_dataset(build_tf_dataset(*splits["train"]), CFG["batch_size"])
    val_ds   = build_eval_dataset(build_tf_dataset(*splits["val"]),        CFG["batch_size"])

    model = build_model(CFG["num_classes"], CFG["dropout_rate"])
    model.summary(line_length=100)

    # ── Phase 1: frozen encoder ───────────────────────────────────────────────
    model.compile(
        optimizer = tf.keras.optimizers.Adam(CFG["learning_rate"]),
        loss      = combined_loss,
        metrics   = ["accuracy", MeanIoU(num_classes=5, name="mean_io_u")],
    )
    print("\n[Phase 1] Frozen encoder — training decoder only ...")
    cb = get_callbacks()
    h1 = model.fit(train_ds, validation_data=val_ds,
                   epochs=min(40, CFG["max_epochs"]),
                   callbacks=cb, class_weight=cw, verbose=1)

    # ── Phase 2: full fine-tune ───────────────────────────────────────────────
    model.layers[1].trainable = True
    model.compile(
        optimizer = tf.keras.optimizers.Adam(CFG["learning_rate"] / 10),
        loss      = combined_loss,
        metrics   = ["accuracy", MeanIoU(num_classes=5, name="mean_io_u")],
    )
    print("\n[Phase 2] Full fine-tuning ...")
    h2 = model.fit(train_ds, validation_data=val_ds,
                   epochs=CFG["max_epochs"],
                   initial_epoch=len(h1.history["loss"]),
                   callbacks=cb, class_weight=cw, verbose=1)

    # ── Save ──────────────────────────────────────────────────────────────────
    merged = {k: h1.history[k] + h2.history.get(k,[]) for k in h1.history}
    plot_curves(merged)

    model.save(os.path.join(CFG["model_save_dir"], "final_model.h5"))
    with open(os.path.join(CFG["model_save_dir"], "model_config.json"), "w") as f:
        json.dump(CFG, f, indent=2)

    print(f"\n[Train] ✅ Done — best_model.h5 saved to {CFG['model_save_dir']}")


if __name__ == "__main__":
    main()
