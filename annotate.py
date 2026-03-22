"""
Create an annotated overlay for the active land-cover model.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from model_runtime import ACTIVE_MODEL_CONFIG


CFG = ACTIVE_MODEL_CONFIG
OUTPUT_DIR = Path(CFG["outputs_dir"])
ANNOTATED_PATH = OUTPUT_DIR / "annotated_result.png"


def _build_class_config() -> dict[str, tuple[int, tuple[int, int, int], int]]:
    config = {}
    for idx, class_name in enumerate(CFG["class_names"]):
        rgb = CFG["class_colours"][class_name]
        bgr = (rgb[2], rgb[1], rgb[0])
        if class_name == "Road":
            min_area = 450
        elif class_name == "Water":
            min_area = 2500
        elif class_name == "Building":
            min_area = 700
        else:
            min_area = 900
        config[class_name] = (idx, bgr, min_area)
    return config


CLASS_CONFIG = _build_class_config()


def _clean_binary_mask(binary: np.ndarray, class_name: str) -> np.ndarray:
    if class_name == "Road":
        close_kernel = np.ones((7, 7), np.uint8)
        open_kernel = np.ones((3, 3), np.uint8)
    elif class_name == "Building":
        close_kernel = np.ones((5, 5), np.uint8)
        open_kernel = np.ones((3, 3), np.uint8)
    else:
        close_kernel = np.ones((9, 9), np.uint8)
        open_kernel = np.ones((5, 5), np.uint8)

    cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, close_kernel, iterations=1)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, open_kernel, iterations=1)
    return cleaned


def annotate_image(image_path: str, mask_path: str) -> str:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    image = Image.open(image_path).convert("RGB")
    display = np.array(image)
    image_bgr = cv2.cvtColor(display, cv2.COLOR_RGB2BGR)
    overlay = image_bgr.copy()

    pred_mask = np.load(mask_path)
    if pred_mask.shape[:2] != display.shape[:2]:
        pred_mask = cv2.resize(
            pred_mask.astype(np.uint8),
            (display.shape[1], display.shape[0]),
            interpolation=cv2.INTER_NEAREST,
        )
    else:
        pred_mask = pred_mask.astype(np.uint8)

    total_pixels = pred_mask.size
    class_percentages = {
        name: float(np.sum(pred_mask == idx) / total_pixels * 100.0)
        for name, (idx, _, _) in CLASS_CONFIG.items()
    }

    min_dimension = min(display.shape[:2])
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = max(0.42, min_dimension / 1600.0)
    text_thickness = 1
    label_padding = 4

    for class_name, (class_idx, bgr, min_area) in CLASS_CONFIG.items():
        if class_percentages[class_name] < 1.0:
            continue

        binary = (pred_mask == class_idx).astype(np.uint8) * 255
        binary = _clean_binary_mask(binary, class_name)
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        kept_labels = 0

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area:
                continue

            epsilon = 0.002 * cv2.arcLength(contour, True)
            simplified = cv2.approxPolyDP(contour, epsilon, True)
            cv2.drawContours(overlay, [simplified], -1, bgr, thickness=cv2.FILLED)
            cv2.drawContours(image_bgr, [simplified], -1, bgr, thickness=1)

            x, y, w, h = cv2.boundingRect(simplified)
            dominant_component = area >= max(min_area * 4, total_pixels * 0.005)
            elongated_road = class_name == "Road" and max(w, h) / max(1, min(w, h)) > 2.5
            should_label = kept_labels < 3 and (dominant_component or elongated_road)
            if not should_label:
                continue

            moments = cv2.moments(simplified)
            if moments["m00"] > 0:
                cx = int(moments["m10"] / moments["m00"])
                cy = int(moments["m01"] / moments["m00"])
            else:
                cx = x + (w // 2)
                cy = y + (h // 2)

            label = class_name
            (text_w, text_h), _ = cv2.getTextSize(label, font, font_scale, text_thickness)
            label_x = int(np.clip(cx - text_w / 2 - label_padding, 0, max(0, display.shape[1] - text_w - 2 * label_padding - 1)))
            label_y = int(np.clip(cy, text_h + label_padding + 2, max(text_h + label_padding + 2, display.shape[0] - 4)))
            cv2.rectangle(
                image_bgr,
                (label_x, label_y - text_h - label_padding),
                (label_x + text_w + 2 * label_padding, label_y + label_padding // 2),
                bgr,
                -1,
            )
            cv2.putText(
                image_bgr,
                label,
                (label_x + label_padding, label_y - 2),
                font,
                font_scale,
                (255, 255, 255),
                text_thickness,
                cv2.LINE_AA,
            )
            kept_labels += 1

    image_bgr = cv2.addWeighted(overlay, 0.28, image_bgr, 0.72, 0.0)

    legend_height = max(36, min(56, display.shape[0] // 18))
    legend = np.zeros((legend_height, display.shape[1], 3), dtype=np.uint8)
    class_count = max(len(CLASS_CONFIG), 1)
    cell_width = display.shape[1] // class_count
    for index, (name, (_, bgr, _)) in enumerate(CLASS_CONFIG.items()):
        x_start = index * cell_width
        x_end = display.shape[1] if index == class_count - 1 else x_start + cell_width
        cv2.rectangle(legend, (x_start, 0), (x_end, legend_height), bgr, -1)
        cv2.putText(
            legend,
            name,
            (x_start + 6, int(legend_height * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            max(0.38, min(display.shape[:2]) / 1800.0),
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    annotated = np.vstack([image_bgr, legend])
    cv2.imwrite(str(ANNOTATED_PATH), annotated)
    print(f"[Annotate] Saved: {ANNOTATED_PATH}")
    return str(ANNOTATED_PATH)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--mask", required=True)
    args = parser.parse_args()
    annotate_image(args.image, args.mask)
