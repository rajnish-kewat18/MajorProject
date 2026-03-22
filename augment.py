"""
augment.py
----------
Data augmentation pipeline for AeroVision M-01 Model Training.
All augmentations are applied ONLY to the training set as per PRD Section 4.1.5.
"""

import numpy as np
import tensorflow as tf
from typing import Tuple


def apply_augmentation(image: tf.Tensor, mask: tf.Tensor) -> Tuple[tf.Tensor, tf.Tensor]:
    """
    Apply a full suite of augmentations to a single image-mask pair.

    Augmentations applied (training only):
        - Horizontal and vertical flips
        - Random rotation (up to 30 degrees)
        - Random zoom (10–20%)
        - Brightness and contrast jitter
        - Gaussian noise injection

    Args:
        image (tf.Tensor): Normalised float32 image tensor of shape (H, W, 3).
        mask  (tf.Tensor): One-hot encoded mask tensor of shape (H, W, 7).

    Returns:
        Tuple[tf.Tensor, tf.Tensor]: Augmented (image, mask) pair.
    """
    # ── 1. Random horizontal flip ──────────────────────────────────────────────
    if tf.random.uniform(()) > 0.5:
        image = tf.image.flip_left_right(image)
        mask  = tf.image.flip_left_right(mask)

    # ── 2. Random vertical flip ────────────────────────────────────────────────
    if tf.random.uniform(()) > 0.5:
        image = tf.image.flip_up_down(image)
        mask  = tf.image.flip_up_down(mask)

    # ── 3. Random rotation (up to ±30°) ───────────────────────────────────────
    angle = tf.random.uniform((), minval=-30.0, maxval=30.0) * (np.pi / 180.0)
    image = _rotate_tensor(image, angle)
    mask  = _rotate_tensor(mask,  angle)

    # ── 4. Random zoom (10–20%) ────────────────────────────────────────────────
    zoom_factor = tf.random.uniform((), minval=0.80, maxval=0.90)
    image, mask = _random_zoom(image, mask, zoom_factor)

    # ── 5. Brightness jitter ───────────────────────────────────────────────────
    image = tf.image.random_brightness(image, max_delta=0.2)

    # ── 6. Contrast jitter ────────────────────────────────────────────────────
    image = tf.image.random_contrast(image, lower=0.8, upper=1.2)

    # ── 7. Gaussian noise injection ───────────────────────────────────────────
    noise = tf.random.normal(shape=tf.shape(image), mean=0.0, stddev=0.02)
    image = tf.clip_by_value(image + noise, 0.0, 1.0)

    return image, mask


# ── Private helpers ────────────────────────────────────────────────────────────

def _rotate_tensor(tensor: tf.Tensor, angle_rad: float) -> tf.Tensor:
    """
    Rotate a 3-D tensor by angle_rad radians around its centre.
    Uses native TensorFlow ops — no tensorflow_addons required.

    Args:
        tensor    (tf.Tensor): Shape (H, W, C).
        angle_rad (float):     Rotation angle in radians.

    Returns:
        tf.Tensor: Rotated tensor of the same shape.
    """
    # Build the affine transform matrix for rotation around centre
    cos_angle = tf.math.cos(angle_rad)
    sin_angle = tf.math.sin(angle_rad)

    h = tf.cast(tf.shape(tensor)[0], tf.float32)
    w = tf.cast(tf.shape(tensor)[1], tf.float32)

    # Centre of the image
    cx = w / 2.0
    cy = h / 2.0

    # Affine transform: [cos, -sin, tx, sin, cos, ty, 0, 0]
    # where tx, ty shift rotation around centre
    tx = cx - cos_angle * cx + sin_angle * cy
    ty = cy - sin_angle * cx - cos_angle * cy

    # Flatten transform into the 8-element format required by tf.raw_ops
    transform = [cos_angle, -sin_angle, tx,
                 sin_angle,  cos_angle, ty,
                 0.0, 0.0]
    transform = tf.stack(transform)
    transform = tf.reshape(transform, [1, 8])  # batch dim

    # Add batch dimension, apply transform, remove batch dimension
    tensor_4d  = tf.expand_dims(tensor, axis=0)
    rotated_4d = tf.raw_ops.ImageProjectiveTransformV3(
        images            = tensor_4d,
        transforms        = transform,
        output_shape      = tf.shape(tensor)[:2],
        interpolation     = "BILINEAR",
        fill_mode         = "REFLECT",
        fill_value        = 0.0,
    )
    return tf.squeeze(rotated_4d, axis=0)


def _random_zoom(
    image: tf.Tensor,
    mask: tf.Tensor,
    zoom_factor: float,
    target_size: int = 128,          # ✅ Updated from 256 to match train.py image_size
) -> Tuple[tf.Tensor, tf.Tensor]:
    """
    Crop the central zoomed region and resize back to target_size.

    Args:
        image       (tf.Tensor): Float32 image (H, W, 3).
        mask        (tf.Tensor): Float32 mask  (H, W, 7).
        zoom_factor (float):     Fraction of image to keep (0.80–0.90).
        target_size (int):       Output spatial dimension.

    Returns:
        Tuple[tf.Tensor, tf.Tensor]: Zoomed-and-resized (image, mask).
    """
    h = tf.cast(tf.shape(image)[0], tf.float32)
    w = tf.cast(tf.shape(image)[1], tf.float32)

    new_h = tf.cast(h * zoom_factor, tf.int32)
    new_w = tf.cast(w * zoom_factor, tf.int32)

    offset_h = tf.cast((h - tf.cast(new_h, tf.float32)) / 2, tf.int32)
    offset_w = tf.cast((w - tf.cast(new_w, tf.float32)) / 2, tf.int32)

    image = tf.image.crop_to_bounding_box(image, offset_h, offset_w, new_h, new_w)
    mask  = tf.image.crop_to_bounding_box(mask,  offset_h, offset_w, new_h, new_w)

    image = tf.image.resize(image, [target_size, target_size])
    mask  = tf.image.resize(mask,  [target_size, target_size], method="nearest")

    return image, mask


def build_augmented_dataset(
    dataset: tf.data.Dataset,
    batch_size: int = 4,
) -> tf.data.Dataset:
    """
    Wrap a tf.data.Dataset with augmentation, shuffling, batching, and prefetching.

    Args:
        dataset    (tf.data.Dataset): Unbatched (image, mask) dataset.
        batch_size (int):             Mini-batch size (default 16 per PRD).

    Returns:
        tf.data.Dataset: Augmented, batched, prefetched dataset ready for model.fit().
    """
    dataset = dataset.map(
        apply_augmentation,
        num_parallel_calls=tf.data.AUTOTUNE,
    )
    dataset = dataset.shuffle(buffer_size=500, reshuffle_each_iteration=True)
    dataset = dataset.batch(batch_size)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)
    return dataset


def build_eval_dataset(
    dataset: tf.data.Dataset,
    batch_size: int = 4,
) -> tf.data.Dataset:
    """
    Wrap a validation/test tf.data.Dataset — NO augmentation, only batch + prefetch.

    Args:
        dataset    (tf.data.Dataset): Unbatched (image, mask) dataset.
        batch_size (int):             Mini-batch size.

    Returns:
        tf.data.Dataset: Batched, prefetched dataset.
    """
    dataset = dataset.batch(batch_size)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)
    return dataset