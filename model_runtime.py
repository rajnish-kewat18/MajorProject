"""
Runtime configuration for the active segmentation model.

This keeps the currently selected model separate from legacy assets so the
project can switch models without overwriting previous training outputs.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
ACTIVE_MODEL_DIR = PROJECT_ROOT / "externalModels"
LEGACY_MODEL_DIR = PROJECT_ROOT / "saved_model"

ACTIVE_MODEL_PATH = ACTIVE_MODEL_DIR / "best_model.h5"
ACTIVE_MODEL_CONFIG_PATH = ACTIVE_MODEL_DIR / "model_config.json"

LEGACY_MODEL_PATH = LEGACY_MODEL_DIR / "best_model.h5"
DEFAULT_INFERENCE_PYTHON = Path(r"C:\Users\Admin\AppData\Local\Programs\Python\Python311\python.exe")

DISPLAY_CLASS_COLOURS = {
    "Building": [232, 132, 56],
    "Land": [191, 141, 88],
    "Vegetation": [92, 186, 96],
    "Water": [92, 151, 216],
    "Road": [124, 133, 145],
}


def _load_active_model_config() -> dict:
    if not ACTIVE_MODEL_CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Active model config not found: {ACTIVE_MODEL_CONFIG_PATH}"
        )

    with ACTIVE_MODEL_CONFIG_PATH.open("r", encoding="utf-8") as f:
        config = json.load(f)

    config["project_root"] = str(PROJECT_ROOT)
    config["active_model_dir"] = str(ACTIVE_MODEL_DIR)
    config["outputs_dir"] = str(OUTPUTS_DIR)
    config["model_path"] = str(ACTIVE_MODEL_PATH)
    config["legacy_model_path"] = str(LEGACY_MODEL_PATH)
    config["inference_python"] = os.getenv(
        "AEROVISION_INFERENCE_PYTHON",
        str(DEFAULT_INFERENCE_PYTHON),
    )

    class_names = config.get("class_names") or list(DISPLAY_CLASS_COLOURS)
    class_names = ["Road" if name == "Unlabeled" else name for name in class_names]
    config["class_names"] = class_names
    config["num_classes"] = int(config.get("num_classes", len(class_names)))

    class_colours = {}
    for class_name in class_names:
        rgb = DISPLAY_CLASS_COLOURS.get(class_name, [128, 128, 128])
        class_colours[class_name] = [int(channel) for channel in rgb]

    config["class_colours"] = class_colours
    return config


ACTIVE_MODEL_CONFIG = _load_active_model_config()
