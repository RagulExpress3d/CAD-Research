"""
Shape registry — the central dispatch table for the pipeline.

Adding a new shape requires:
  1. Write a builder function in primitives.py
  2. Add a regex pattern in parser.py
  3. Register it here with its parameter list and filename formatter

No other pipeline code needs to change.
"""

from .primitives import (
    make_box,
    make_cylinder,
    make_cone,
    make_sphere,
    make_torus,
    make_wedge,
)


def _fmt(val: float) -> str:
    """Format a float for filenames: 50.0 -> '50', 50.5 -> '50.5'."""
    return str(int(val)) if val == int(val) else str(val)


# ---------------------------------------------------------------------------
# Registry: shape_name -> { builder, params, filename_fn, description }
#
# - builder:     callable(**params) -> TopoDS_Shape
# - params:      list of parameter names the builder expects
# - filename_fn: callable(params_dict) -> str for output filenames
# - description: human-readable description for help text
# ---------------------------------------------------------------------------

SHAPE_REGISTRY = {
    "box": {
        "builder": make_box,
        "params": ["length", "width", "height"],
        "filename_fn": lambda p: f"box_{_fmt(p['length'])}x{_fmt(p['width'])}x{_fmt(p['height'])}",
        "description": "Rectangular box (length x width x height)",
    },
    "cube": {
        "builder": lambda side: make_box(side, side, side),
        "params": ["side"],
        "filename_fn": lambda p: f"cube_{_fmt(p['side'])}",
        "description": "Cube (equal side lengths)",
    },
    "cylinder": {
        "builder": make_cylinder,
        "params": ["radius", "height"],
        "filename_fn": lambda p: f"cylinder_r{_fmt(p['radius'])}_h{_fmt(p['height'])}",
        "description": "Cylinder (radius x height)",
    },
    "cone": {
        "builder": make_cone,
        "params": ["base_radius", "top_radius", "height"],
        "filename_fn": lambda p: f"cone_r{_fmt(p['base_radius'])}_r{_fmt(p['top_radius'])}_h{_fmt(p['height'])}",
        "description": "Cone or truncated cone (base radius, top radius, height)",
    },
    "sphere": {
        "builder": make_sphere,
        "params": ["radius"],
        "filename_fn": lambda p: f"sphere_r{_fmt(p['radius'])}",
        "description": "Sphere (radius)",
    },
    "torus": {
        "builder": make_torus,
        "params": ["major_radius", "minor_radius"],
        "filename_fn": lambda p: f"torus_R{_fmt(p['major_radius'])}_r{_fmt(p['minor_radius'])}",
        "description": "Torus / donut (major radius, minor radius)",
    },
    "wedge": {
        "builder": make_wedge,
        "params": ["dx", "dy", "dz", "ltx"],
        "filename_fn": lambda p: f"wedge_{_fmt(p['dx'])}x{_fmt(p['dy'])}x{_fmt(p['dz'])}_top{_fmt(p['ltx'])}",
        "description": "Wedge / ramp (base dims + top length)",
    },
}


def build_shape(command: dict):
    """
    Dispatch to the correct shape builder based on a parsed command.

    Args:
        command: Dict with "shape" key and shape-specific parameter keys.

    Returns:
        TopoDS_Shape from the appropriate builder.

    Raises:
        ValueError: If the shape type is not registered.
    """
    shape_name = command["shape"]

    if shape_name not in SHAPE_REGISTRY:
        supported = ", ".join(sorted(SHAPE_REGISTRY.keys()))
        raise ValueError(
            f"Unknown shape: '{shape_name}'. Supported shapes: {supported}"
        )

    entry = SHAPE_REGISTRY[shape_name]
    builder = entry["builder"]
    params = {k: command[k] for k in entry["params"]}

    return builder(**params)


def get_filename(command: dict) -> str:
    """Generate a descriptive filename base from a parsed command."""
    shape_name = command["shape"]
    entry = SHAPE_REGISTRY[shape_name]
    params = {k: command[k] for k in entry["params"]}
    return entry["filename_fn"](params)


def get_supported_shapes() -> list[str]:
    """Return a sorted list of supported shape names."""
    return sorted(SHAPE_REGISTRY.keys())
