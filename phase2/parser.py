"""
Multi-shape rule-based text parser for the Text-to-CAD pipeline.

Parses natural-language prompts and extracts structured CAD commands.
Each supported shape has its own regex pattern. Patterns are tried
in order until one matches.

Supported prompt formats:
  - "Create a cube with side length 50 mm"
  - "Create a box with length 100, width 50, height 30 mm"
  - "Create a cylinder with radius 25 and height 60 mm"
  - "Create a cone with base radius 30, top radius 10, and height 50 mm"
  - "Create a sphere with radius 40 mm"
  - "Create a torus with major radius 40 and minor radius 10 mm"
  - "Create a wedge with dx 60, dy 40, dz 30, and top length 20 mm"
"""

import re

# Number pattern: matches integers and decimals (e.g., 50, 50.5, 0.5)
_NUM = r"([\d.]+)"
_MM = r"\s*mm"
_SEP = r"[\s,]+(?:and\s+)?"  # comma, space, or "and" separator


def _float(val: str) -> float:
    """Parse a string to float, raising ValueError if not positive."""
    f = float(val)
    if f <= 0:
        raise ValueError(f"Dimension must be positive. Got: {f}")
    return f


def _float_non_negative(val: str) -> float:
    """Parse a string to float, allowing zero (for cone top radius, wedge ltx)."""
    f = float(val)
    if f < 0:
        raise ValueError(f"Dimension must be non-negative. Got: {f}")
    return f


# ---------------------------------------------------------------------------
# Shape pattern definitions.
# Each entry: (compiled_regex, extractor_function)
#
# The extractor receives the regex match and returns a command dict.
# ---------------------------------------------------------------------------

def _patterns():
    """Build and return the list of (regex, extractor) tuples."""
    patterns = []

    # --- Cube ---
    # "Create a cube with side length 50 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+cube\s+with\s+side\s+(?:length\s+)?" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "cube",
            "side": _float(m.group(1)),
        },
    ))

    # --- Box ---
    # "Create a box with length 100, width 50, height 30 mm"
    # "Create a box 100 x 50 x 30 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+box\s+with\s+length\s+" + _NUM
            + _SEP + r"width\s+" + _NUM
            + _SEP + r"height\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "box",
            "length": _float(m.group(1)),
            "width": _float(m.group(2)),
            "height": _float(m.group(3)),
        },
    ))

    # Short form: "Create a box 100x50x30 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+box\s+" + _NUM + r"\s*[xX×]\s*"
            + _NUM + r"\s*[xX×]\s*" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "box",
            "length": _float(m.group(1)),
            "width": _float(m.group(2)),
            "height": _float(m.group(3)),
        },
    ))

    # --- Cylinder ---
    # "Create a cylinder with radius 25 and height 60 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+cylinder\s+with\s+radius\s+" + _NUM
            + _SEP + r"height\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "cylinder",
            "radius": _float(m.group(1)),
            "height": _float(m.group(2)),
        },
    ))

    # --- Cone ---
    # "Create a cone with base radius 30, top radius 10, and height 50 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+cone\s+with\s+(?:base\s+)?radius\s+" + _NUM
            + _SEP + r"top\s+radius\s+" + _NUM
            + _SEP + r"height\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "cone",
            "base_radius": _float(m.group(1)),
            "top_radius": _float_non_negative(m.group(2)),
            "height": _float(m.group(3)),
        },
    ))

    # --- Sphere ---
    # "Create a sphere with radius 40 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+sphere\s+with\s+radius\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "sphere",
            "radius": _float(m.group(1)),
        },
    ))

    # --- Torus ---
    # "Create a torus with major radius 40 and minor radius 10 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+torus\s+with\s+major\s+radius\s+" + _NUM
            + _SEP + r"minor\s+radius\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "torus",
            "major_radius": _float(m.group(1)),
            "minor_radius": _float(m.group(2)),
        },
    ))

    # --- Wedge ---
    # "Create a wedge with dx 60, dy 40, dz 30, and top length 20 mm"
    patterns.append((
        re.compile(
            r"create\s+a\s+wedge\s+with\s+dx\s+" + _NUM
            + _SEP + r"dy\s+" + _NUM
            + _SEP + r"dz\s+" + _NUM
            + _SEP + r"(?:top\s+)?(?:length|ltx)\s+" + _NUM + _MM,
            re.IGNORECASE,
        ),
        lambda m: {
            "shape": "wedge",
            "dx": _float(m.group(1)),
            "dy": _float(m.group(2)),
            "dz": _float(m.group(3)),
            "ltx": _float_non_negative(m.group(4)),
        },
    ))

    return patterns


# Build patterns once at module load
_PATTERNS = _patterns()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_prompt(prompt: str) -> dict:
    """
    Parse a natural-language prompt into a structured CAD command.

    Tries each registered pattern in order. Returns the first match.

    Args:
        prompt: The user's text input.

    Returns:
        A dict with "shape" key and shape-specific parameter keys.

    Raises:
        ValueError: If no pattern matches.
    """
    text = prompt.strip()

    for regex, extractor in _PATTERNS:
        match = regex.search(text)
        if match:
            return extractor(match)

    raise ValueError(
        "Could not parse prompt. Supported formats:\n"
        + _get_help_text()
        + f'\n\nGot: "{prompt}"'
    )


def _get_help_text() -> str:
    """Return a formatted help string showing all supported prompt formats."""
    examples = [
        '  "Create a cube with side length 50 mm"',
        '  "Create a box with length 100, width 50, height 30 mm"',
        '  "Create a box 100x50x30 mm"',
        '  "Create a cylinder with radius 25 and height 60 mm"',
        '  "Create a cone with base radius 30, top radius 10, and height 50 mm"',
        '  "Create a sphere with radius 40 mm"',
        '  "Create a torus with major radius 40 and minor radius 10 mm"',
        '  "Create a wedge with dx 60, dy 40, dz 30, and top length 20 mm"',
    ]
    return "\n".join(examples)


def get_help_text() -> str:
    """Public accessor for the help text."""
    return _get_help_text()
