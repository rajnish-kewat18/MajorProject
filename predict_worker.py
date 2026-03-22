"""
External inference worker.

This script is meant to be run by the known-good Python environment that can
deserialize the active .h5 model correctly.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--output-json", required=True)
    args = parser.parse_args()

    os.environ["AEROVISION_FORCE_LOCAL"] = "1"

    from predict import predict

    result = predict(args.image)
    output_path = Path(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
