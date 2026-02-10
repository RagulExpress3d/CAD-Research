"""
Shape builders and registry for the Text-to-CAD pipeline.
"""

from .registry import SHAPE_REGISTRY, build_shape, get_supported_shapes
from .primitives import (
    make_box,
    make_cylinder,
    make_cone,
    make_sphere,
    make_torus,
    make_wedge,
)

__all__ = [
    "SHAPE_REGISTRY",
    "build_shape",
    "get_supported_shapes",
    "make_box",
    "make_cylinder",
    "make_cone",
    "make_sphere",
    "make_torus",
    "make_wedge",
]
