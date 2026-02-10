"""
Primitive shape builders for OpenCascade (pythonocc).

Each function takes explicit keyword parameters and returns a TopoDS_Shape.
All dimensions are in millimeters.
"""

from OCC.Core.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeSphere,
    BRepPrimAPI_MakeTorus,
    BRepPrimAPI_MakeWedge,
)


def _build_and_validate(maker, shape_name: str):
    """Common build + validate logic for all primitive makers."""
    maker.Build()

    if not maker.IsDone():
        raise RuntimeError(f"{shape_name} creation failed: Build() did not complete.")

    shape = maker.Shape()

    if shape.IsNull():
        raise RuntimeError(f"{shape_name} creation failed: resulting shape is null.")

    return shape


def make_box(length: float, width: float, height: float):
    """
    Create a rectangular box (or cube if all sides equal).

    Aligned from origin (0,0,0) to (length, width, height).

    Args:
        length: X dimension in mm.
        width:  Y dimension in mm.
        height: Z dimension in mm.

    Returns:
        TopoDS_Shape of the box solid.
    """
    if length <= 0 or width <= 0 or height <= 0:
        raise ValueError(
            f"Box dimensions must all be positive. "
            f"Got: length={length}, width={width}, height={height}"
        )

    maker = BRepPrimAPI_MakeBox(length, width, height)
    return _build_and_validate(maker, "Box")


def make_cylinder(radius: float, height: float):
    """
    Create a cylinder centered on the Z axis.

    Base circle at Z=0, top at Z=height.

    Args:
        radius: Cylinder radius in mm.
        height: Cylinder height in mm.

    Returns:
        TopoDS_Shape of the cylinder solid.
    """
    if radius <= 0 or height <= 0:
        raise ValueError(
            f"Cylinder dimensions must be positive. "
            f"Got: radius={radius}, height={height}"
        )

    maker = BRepPrimAPI_MakeCylinder(radius, height)
    return _build_and_validate(maker, "Cylinder")


def make_cone(base_radius: float, top_radius: float, height: float):
    """
    Create a cone or truncated cone centered on the Z axis.

    - Full cone: set top_radius=0.
    - Truncated cone (frustum): both radii > 0.

    Args:
        base_radius: Bottom circle radius in mm.
        top_radius:  Top circle radius in mm (0 for a point / full cone).
        height:      Cone height in mm.

    Returns:
        TopoDS_Shape of the cone solid.
    """
    if base_radius <= 0:
        raise ValueError(f"Base radius must be positive. Got: {base_radius}")
    if top_radius < 0:
        raise ValueError(f"Top radius must be >= 0. Got: {top_radius}")
    if height <= 0:
        raise ValueError(f"Height must be positive. Got: {height}")
    if base_radius == top_radius:
        raise ValueError(
            "Base and top radius are equal — that's a cylinder, not a cone."
        )

    maker = BRepPrimAPI_MakeCone(base_radius, top_radius, height)
    return _build_and_validate(maker, "Cone")


def make_sphere(radius: float):
    """
    Create a sphere centered at the origin.

    Args:
        radius: Sphere radius in mm.

    Returns:
        TopoDS_Shape of the sphere solid.
    """
    if radius <= 0:
        raise ValueError(f"Sphere radius must be positive. Got: {radius}")

    maker = BRepPrimAPI_MakeSphere(radius)
    return _build_and_validate(maker, "Sphere")


def make_torus(major_radius: float, minor_radius: float):
    """
    Create a torus (donut) centered at the origin, lying in the XY plane.

    The major_radius is the distance from the center of the torus to the
    center of the tube. The minor_radius is the radius of the tube itself.

    Args:
        major_radius: Distance from center to tube center, in mm.
        minor_radius: Tube radius, in mm.

    Returns:
        TopoDS_Shape of the torus solid.
    """
    if major_radius <= 0:
        raise ValueError(f"Major radius must be positive. Got: {major_radius}")
    if minor_radius <= 0:
        raise ValueError(f"Minor radius must be positive. Got: {minor_radius}")
    if minor_radius >= major_radius:
        raise ValueError(
            f"Minor radius ({minor_radius}) must be less than major radius "
            f"({major_radius}) to form a valid torus."
        )

    maker = BRepPrimAPI_MakeTorus(major_radius, minor_radius)
    return _build_and_validate(maker, "Torus")


def make_wedge(dx: float, dy: float, dz: float, ltx: float):
    """
    Create a wedge (ramp / tapered box).

    The wedge is a box that tapers along the X axis at the top.
    At Z=0, the full X dimension is dx. At Z=dz, the X dimension is ltx.

    Args:
        dx:  Full X dimension at the base, in mm.
        dy:  Y dimension, in mm.
        dz:  Z dimension (height), in mm.
        ltx: X dimension at the top (Z=dz), in mm. 0 for a triangular wedge.

    Returns:
        TopoDS_Shape of the wedge solid.
    """
    if dx <= 0 or dy <= 0 or dz <= 0:
        raise ValueError(
            f"Wedge base dimensions must be positive. "
            f"Got: dx={dx}, dy={dy}, dz={dz}"
        )
    if ltx < 0:
        raise ValueError(f"Top length (ltx) must be >= 0. Got: {ltx}")
    if ltx >= dx:
        raise ValueError(
            f"Top length ({ltx}) must be less than base length ({dx}) "
            f"to form a valid wedge."
        )

    maker = BRepPrimAPI_MakeWedge(dx, dy, dz, ltx)
    return _build_and_validate(maker, "Wedge")
