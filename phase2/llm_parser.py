"""
Phase 3: LLM-based parser for free-form user descriptions.

Converts natural-language descriptions (e.g. "a small cylinder for a pen holder,
about 30mm tall and 20mm wide") into the same structured command dict the
rule-based parser produces, so the rest of the pipeline is unchanged.

Requires OPENAI_API_KEY. Uses OpenAI API with JSON mode for structured output.
"""

import json
import os
import re

# Optional: only used when OPENAI_API_KEY is set
def _openai_available():
    try:
        import openai
        return True
    except ImportError:
        return False


# Schema of allowed shapes and params for the LLM
SHAPE_SCHEMA = """
You are a CAD assistant. The user describes a part they want. You must output exactly one shape from this list, with all dimensions in millimeters.

Allowed shapes and their parameters (use these exact keys):
- cube: {"shape": "cube", "side": number}
- box: {"shape": "box", "length": number, "width": number, "height": number}
- cylinder: {"shape": "cylinder", "radius": number, "height": number}
- cone: {"shape": "cone", "base_radius": number, "top_radius": number, "height": number}
- sphere: {"shape": "sphere", "radius": number}
- torus: {"shape": "torus", "major_radius": number, "minor_radius": number}
- wedge: {"shape": "wedge", "dx": number, "dy": number, "dz": number, "ltx": number}

Rules:
- All numbers must be positive (except top_radius and ltx which can be 0).
- For cylinder, "radius" is the circular cross-section radius.
- For cone, base_radius is the bottom, top_radius is the top (0 for a point).
- For torus, major_radius > minor_radius.
- Output ONLY a single JSON object, no markdown, no explanation.
"""


def parse_with_llm(user_text: str) -> dict:
    """
    Convert free-form user text into a structured CAD command using an LLM.

    Args:
        user_text: Natural-language description of the part.

    Returns:
        A command dict compatible with the pipeline (shape + params).

    Raises:
        ValueError: If OPENAI_API_KEY is not set, or the LLM response is invalid.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "AI parsing is not configured. Set OPENAI_API_KEY to enable free-form descriptions."
        )

    if not _openai_available():
        raise ValueError(
            "OpenAI package is not installed. Run: pip install openai"
        )

    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SHAPE_SCHEMA},
            {"role": "user", "content": user_text},
        ],
        response_format={"type": "json_object"},
        max_tokens=300,
    )

    raw = response.choices[0].message.content
    # Strip markdown code blocks if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```\s*$", "", raw)

    try:
        command = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}")

    if not isinstance(command, dict) or "shape" not in command:
        raise ValueError("LLM response must be a dict with a 'shape' key.")

    # Validate shape name and required params (delegate to registry at runtime)
    from phase2.shapes.registry import SHAPE_REGISTRY

    shape_name = command.get("shape")
    if shape_name not in SHAPE_REGISTRY:
        raise ValueError(
            f"LLM returned unknown shape '{shape_name}'. "
            f"Allowed: {list(SHAPE_REGISTRY.keys())}"
        )

    entry = SHAPE_REGISTRY[shape_name]
    for key in entry["params"]:
        if key not in command:
            raise ValueError(f"LLM response missing required parameter: {key}")
        try:
            command[key] = float(command[key])
        except (TypeError, ValueError):
            raise ValueError(f"Parameter '{key}' must be a number.")

    return command


def llm_available() -> bool:
    """Return True if LLM parsing can be used (key set and openai installed)."""
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        return False
    return _openai_available()
