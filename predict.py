"""
Classical-vision land feature detection for the active workflow.

This replaces the fragile model-loading path with a deterministic detector that
still returns the same prediction dictionary and mask artifacts expected by the
rest of the application.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from model_runtime import ACTIVE_MODEL_CONFIG


CFG = ACTIVE_MODEL_CONFIG
CLASS_TO_INDEX = {name: idx for idx, name in enumerate(CFG["class_names"])}


def _resize_for_analysis(rgb: np.ndarray, max_side: int = 768) -> np.ndarray:
    height, width = rgb.shape[:2]
    scale = min(1.0, max_side / max(height, width))
    if scale == 1.0:
        return rgb.copy()

    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return cv2.resize(rgb, new_size, interpolation=cv2.INTER_AREA)


def _build_feature_stack(rgb: np.ndarray) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    rgb_u8 = rgb.astype(np.uint8)
    rgb_f = rgb_u8.astype(np.float32) / 255.0

    hsv = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2HSV).astype(np.float32)
    hue = hsv[..., 0] / 179.0
    sat = hsv[..., 1] / 255.0
    val = hsv[..., 2] / 255.0

    r = rgb_f[..., 0]
    g = rgb_f[..., 1]
    b = rgb_f[..., 2]

    gray = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0

    blurred = cv2.GaussianBlur(gray, (0, 0), 3)
    sq_blurred = cv2.GaussianBlur(gray * gray, (0, 0), 3)
    local_var = np.clip(sq_blurred - (blurred * blurred), 0.0, 1.0)

    grad_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    gradient = cv2.magnitude(grad_x, grad_y)
    gradient = cv2.GaussianBlur(gradient, (0, 0), 2)
    gradient /= np.max(gradient) + 1e-6

    exg = np.clip((2.0 * g) - r - b, -1.0, 1.0)
    blue_delta = np.clip(b - np.maximum(r, g), -1.0, 1.0)
    green_delta = np.clip(g - np.maximum(r, b), -1.0, 1.0)
    warm_delta = np.clip((r + 0.5 * g) - (1.2 * b), -1.0, 1.0)

    feature_stack = np.dstack([
        r,
        g,
        b,
        hue,
        sat,
        val,
        exg * 0.5 + 0.5,
        blue_delta * 0.5 + 0.5,
        gradient,
        np.clip(local_var * 8.0, 0.0, 1.0),
    ]).astype(np.float32)

    aux = {
        "r": r,
        "g": g,
        "b": b,
        "hue": hue,
        "sat": sat,
        "val": val,
        "exg": exg,
        "blue_delta": blue_delta,
        "green_delta": green_delta,
        "warm_delta": warm_delta,
        "gradient": gradient,
        "local_var": local_var,
    }
    return feature_stack, aux


def _run_kmeans(features: np.ndarray, cluster_count: int = 6) -> np.ndarray:
    pixels = features.reshape(-1, features.shape[-1]).astype(np.float32)
    total = pixels.shape[0]

    sample_size = min(total, 50000)
    rng = np.random.default_rng(42)
    sample_idx = rng.choice(total, size=sample_size, replace=False) if sample_size < total else None
    sample = pixels[sample_idx] if sample_idx is not None else pixels

    criteria = (
        cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
        30,
        0.2,
    )
    _compactness, labels, centers = cv2.kmeans(
        sample,
        cluster_count,
        None,
        criteria,
        5,
        cv2.KMEANS_PP_CENTERS,
    )

    if sample_idx is not None:
        diff = pixels[:, None, :] - centers[None, :, :]
        dists = np.sum(diff * diff, axis=2)
        full_labels = np.argmin(dists, axis=1).astype(np.uint8)
    else:
        full_labels = labels.flatten().astype(np.uint8)

    return full_labels.reshape(features.shape[:2])


def _classify_clusters(cluster_map: np.ndarray, aux: dict[str, np.ndarray]) -> np.ndarray:
    class_map = np.full(cluster_map.shape, CLASS_TO_INDEX["Land"], dtype=np.uint8)

    for cluster_id in range(int(cluster_map.max()) + 1):
        mask = cluster_map == cluster_id
        if not np.any(mask):
            continue

        hue = float(np.mean(aux["hue"][mask]))
        val = float(np.mean(aux["val"][mask]))
        sat = float(np.mean(aux["sat"][mask]))
        exg = float(np.mean(aux["exg"][mask]))
        blue_delta = float(np.mean(aux["blue_delta"][mask]))
        green_delta = float(np.mean(aux["green_delta"][mask]))
        gradient = float(np.mean(aux["gradient"][mask]))
        local_var = float(np.mean(aux["local_var"][mask]))

        smoothness = max(0.0, 1.0 - min(1.0, 6.0 * local_var + 1.6 * gradient))

        vegetation_like = (
            (exg > 0.04)
            or (green_delta > 0.02 and sat > 0.10)
            or (0.18 <= hue <= 0.42 and sat > 0.10 and val < 0.72)
        )
        building_like = (gradient > 0.28) or (local_var > 0.015) or (val > 0.65 and gradient > 0.18)
        water_hue_like = 0.52 <= hue <= 0.72 and sat > 0.18
        water_like = (
            smoothness > 0.82
            and val < 0.42
            and 0.04 < sat < 0.32
            and exg < 0.05
            and green_delta < 0.03
            and (blue_delta > 0.05 or water_hue_like)
        )
        if vegetation_like:
            target = "Vegetation"
        elif building_like:
            target = "Building"
        elif water_like:
            target = "Water"
        else:
            target = "Land"

        class_map[mask] = CLASS_TO_INDEX[target]

    return class_map


def _extract_vegetation_mask(aux: dict[str, np.ndarray]) -> np.ndarray:
    vegetation_like = (
        ((aux["exg"] > 0.03) & (aux["sat"] > 0.08))
        | ((aux["green_delta"] > 0.015) & (aux["sat"] > 0.09))
        | (
            (aux["hue"] >= 0.18)
            & (aux["hue"] <= 0.42)
            & (aux["sat"] > 0.10)
            & (aux["val"] > 0.12)
            & (aux["val"] < 0.78)
        )
    )
    vegetation_like &= aux["gradient"] < 0.35

    binary = vegetation_like.astype(np.uint8) * 255
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8), iterations=1)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    return binary > 0


def _extract_road_mask(rgb: np.ndarray, aux: dict[str, np.ndarray]) -> np.ndarray:
    rgb_u8 = rgb.astype(np.uint8)
    gray = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2GRAY)

    candidate = (
        (aux["sat"] < 0.28)
        & (aux["val"] > 0.24)
        & (aux["val"] < 0.88)
        & (aux["exg"] < 0.08)
        & (aux["green_delta"] < 0.05)
        & (aux["blue_delta"] < 0.12)
        & (aux["local_var"] < 0.02)
        & (aux["gradient"] > 0.02)
        & (aux["gradient"] < 0.26)
    )

    edges = cv2.Canny(gray, 60, 150)
    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=22,
        minLineLength=30,
        maxLineGap=20,
    )

    line_mask = np.zeros_like(gray, dtype=np.uint8)
    if lines is not None:
        for line in lines[:, 0]:
            x1, y1, x2, y2 = map(int, line)
            cv2.line(line_mask, (x1, y1), (x2, y2), 255, 6)

    neutral_surface = candidate.astype(np.uint8) * 255
    neutral_surface = cv2.morphologyEx(
        neutral_surface,
        cv2.MORPH_CLOSE,
        np.ones((7, 7), np.uint8),
        iterations=1,
    )

    bright_markings = (
        (aux["val"] > 0.72)
        & (aux["sat"] < 0.25)
        & (aux["gradient"] > 0.05)
    )
    bright_support = cv2.dilate(bright_markings.astype(np.uint8) * 255, np.ones((7, 7), np.uint8), iterations=1) > 0

    line_support = cv2.dilate(line_mask, np.ones((33, 33), np.uint8), iterations=1) > 0
    seeded = ((neutral_surface > 0) & line_support).astype(np.uint8) * 255
    grown_support = cv2.dilate(seeded, np.ones((15, 15), np.uint8), iterations=1) > 0
    road_mask = (((neutral_surface > 0) & grown_support)).astype(np.uint8) * 255
    road_mask = cv2.morphologyEx(road_mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8), iterations=1)
    road_mask = cv2.morphologyEx(road_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    road_mask = cv2.dilate(road_mask, np.ones((3, 3), np.uint8), iterations=1)

    filtered = np.zeros_like(road_mask)
    contours, _ = cv2.findContours(road_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 220:
            continue

        x, y, w, h = cv2.boundingRect(contour)
        aspect = max(w, h) / max(1.0, min(w, h))
        rect_area = float(w * h)
        fill_ratio = area / max(rect_area, 1.0)
        component = np.zeros_like(road_mask)
        cv2.drawContours(component, [contour], -1, 255, thickness=cv2.FILLED)
        line_overlap = float(np.count_nonzero((component > 0) & (line_mask > 0)))
        overlap_ratio = line_overlap / max(area, 1.0)
        bright_overlap = float(np.count_nonzero((component > 0) & bright_support))
        bright_ratio = bright_overlap / max(area, 1.0)

        if (
            (line_overlap > 5000 and bright_overlap > 400)
            or (overlap_ratio > 0.02 and aspect > 2.8)
            or (
                overlap_ratio > 0.01
                and bright_ratio > 0.01
                and (aspect > 1.7 or (aspect > 1.3 and fill_ratio < 0.45))
            )
        ):
            cv2.drawContours(filtered, [contour], -1, 255, thickness=cv2.FILLED)

    widened = cv2.dilate(filtered, np.ones((9, 9), np.uint8), iterations=1)
    widened = ((widened > 0) & (neutral_surface > 0)).astype(np.uint8) * 255
    widened = cv2.morphologyEx(widened, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=1)

    return widened > 0


def _postprocess_mask(mask: np.ndarray) -> np.ndarray:
    processed = mask.copy()
    kernel = np.ones((5, 5), np.uint8)

    for class_name, class_idx in CLASS_TO_INDEX.items():
        binary = (processed == class_idx).astype(np.uint8) * 255

        if class_name in {"Vegetation", "Water"}:
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=1)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
        elif class_name == "Road":
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8), iterations=1)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
        elif class_name == "Building":
            binary = cv2.medianBlur(binary, 5)

        processed[binary > 0] = class_idx

    processed = cv2.medianBlur(processed.astype(np.uint8), 5)
    return processed


def _detect_land_features(rgb: np.ndarray) -> np.ndarray:
    analysis_rgb = _resize_for_analysis(rgb, max_side=768)
    features, aux = _build_feature_stack(analysis_rgb)
    cluster_map = _run_kmeans(features, cluster_count=6)
    class_map = _classify_clusters(cluster_map, aux)

    vegetation_mask = _extract_vegetation_mask(aux)
    road_mask = _extract_road_mask(analysis_rgb, aux)
    road_mask &= ~vegetation_mask
    class_map[road_mask] = CLASS_TO_INDEX["Road"]
    class_map[vegetation_mask] = CLASS_TO_INDEX["Vegetation"]

    class_map = _postprocess_mask(class_map)

    if class_map.shape[:2] != rgb.shape[:2]:
        class_map = cv2.resize(
            class_map.astype(np.uint8),
            (rgb.shape[1], rgb.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )

    return class_map.astype(np.uint8)


def predict(image_path: str) -> dict:
    image = Image.open(image_path).convert("RGB")
    rgb = np.array(image, dtype=np.uint8)

    pred_mask = _detect_land_features(rgb)

    total = pred_mask.size
    predictions = {}
    for idx, name in enumerate(CFG["class_names"]):
        predictions[name] = round(float(np.sum(pred_mask == idx) / total * 100), 2)

    colour_mask = np.zeros((pred_mask.shape[0], pred_mask.shape[1], 3), dtype=np.uint8)
    for idx, name in enumerate(CFG["class_names"]):
        colour_mask[pred_mask == idx] = CFG["class_colours"][name]

    outputs_dir = Path(CFG["outputs_dir"])
    outputs_dir.mkdir(parents=True, exist_ok=True)

    mask_path = outputs_dir / "pred_mask.npy"
    colour_mask_path = outputs_dir / "pred_mask_colour.png"

    np.save(mask_path, pred_mask)
    Image.fromarray(colour_mask).save(colour_mask_path)

    print("[Predict] Results:")
    for name, pct in predictions.items():
        print(f"           {name:<15}: {pct:.2f}%")

    return {
        "predictions": predictions,
        "mask_path": str(mask_path),
        "colour_mask_path": str(colour_mask_path),
        "model_image_size": 768,
        "original_size": list(image.size[::-1]),
        "num_classes": CFG["num_classes"],
        "class_names": CFG["class_names"],
        "model_path": "classical_cv_detector",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    args = parser.parse_args()
    result = predict(args.image)
    print(json.dumps(result, indent=2))
