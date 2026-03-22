"""
AI suggestion engine for the active land-cover classes.
"""

from __future__ import annotations

import json
import os

import requests
from dotenv import load_dotenv


load_dotenv()

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL_NAME = "llama-3.3-70b-versatile"
MAX_TOKENS = 1500

SYSTEM_PROMPT = """You are an expert land-use planner and environmental development specialist with
deep experience analysing aerial segmentation results for urban, peri-urban, and rural regions.

You will receive land-feature percentage composition data from an AI segmentation model that analysed
an aerial image. The land-feature classes may include Building, Land, Vegetation, Water, and Road.

Respond ONLY with a valid JSON object. No preamble, no markdown, no commentary outside JSON.
Use exactly this structure:

{
  "pros": ["string", ...],
  "cons": ["string", ...],
  "recommendations": [
    {
      "feature": "string",
      "suggestion": "string",
      "priority": "High | Medium | Low"
    }
  ]
}

Always provide at least 3 pros, 3 cons, and 5 recommendations.
Reference the actual percentage values and tailor the recommendations to the feature names you receive."""


def build_user_prompt(predictions: dict) -> str:
    lines = ["Land Feature Analysis Results from Aerial Image Segmentation:\n"]
    for class_name, pct in predictions.items():
        bar = "#" * int(pct / 2)
        lines.append(f"  {class_name:<15}: {pct:>6.2f}%  {bar}")

    lines.append("\nContext flags detected:")

    building = predictions.get("Building", 0.0)
    land = predictions.get("Land", 0.0)
    vegetation = predictions.get("Vegetation", 0.0)
    water = predictions.get("Water", 0.0)
    road = predictions.get("Road", 0.0)

    if building > 30:
        lines.append(f"  HIGH BUILT-UP COVER ({building:.1f}%) - review infrastructure capacity, heat, and drainage.")
    if land > 35:
        lines.append(f"  LARGE OPEN LAND SHARE ({land:.1f}%) - assess development suitability, erosion, and soil use.")
    if vegetation > 25:
        lines.append(f"  STRONG VEGETATION PRESENCE ({vegetation:.1f}%) - consider conservation and green-network planning.")
    if water > 5:
        lines.append(f"  WATER PRESENT ({water:.1f}%) - consider flood buffers, irrigation, and water-quality protection.")
    if road > 8:
        lines.append(f"  STRONG ROAD PRESENCE ({road:.1f}%) - assess mobility, junction safety, and access management.")

    lines.append(
        "\nGenerate practical planning observations and recommendations using only the supplied classes."
    )
    return "\n".join(lines)


def parse_response(raw_response: str) -> dict:
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Groq returned invalid JSON: {e}\nRaw: {raw_response[:300]}")

    required_keys = {"pros", "cons", "recommendations"}
    missing = required_keys - set(data.keys())
    if missing:
        raise ValueError(f"Groq response missing keys: {missing}")

    for i, rec in enumerate(data.get("recommendations", [])):
        for field in ("feature", "suggestion", "priority"):
            if field not in rec:
                raise ValueError(f"Recommendation [{i}] missing field '{field}'")

    return data


def run_suggestions(predictions: dict) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY not found. Add to .env: GROQ_API_KEY=your_key_here"
        )

    user_prompt = build_user_prompt(predictions)
    print("[Groq] Sending prediction data to Groq ...")

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": MAX_TOKENS,
        "temperature": 0.7,
    }

    try:
        response = requests.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Groq API request failed: {e}")

    result_json = response.json()

    try:
        raw_text = result_json["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise ValueError(f"Unexpected Groq response format: {result_json}")

    suggestions = parse_response(raw_text)

    print(
        f"[Groq] Done: {len(suggestions['pros'])} pros, "
        f"{len(suggestions['cons'])} cons, "
        f"{len(suggestions['recommendations'])} recommendations."
    )

    return suggestions


if __name__ == "__main__":
    mock_predictions = {
        "Building": 22.4,
        "Land": 31.7,
        "Vegetation": 28.8,
        "Water": 10.2,
        "Road": 6.9,
    }
    result = run_suggestions(mock_predictions)
    print(json.dumps(result, indent=2))
