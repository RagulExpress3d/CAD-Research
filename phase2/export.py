"""
CAD file export module — STEP and STL writers.

Extracted from Phase 1 into a standalone module for reuse
across CLI, API, and any future frontend.
"""

import os


def export_step(shape, filepath: str) -> None:
    """
    Export a B-Rep shape to STEP format (ISO 10303-21).

    STEP preserves exact B-Rep geometry with no tessellation loss.

    Args:
        shape:    An OCC TopoDS_Shape.
        filepath: Output file path (e.g., "output/cube_50.step").

    Raises:
        RuntimeError: If the export fails.
    """
    from OCC.Core.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCC.Core.Interface import Interface_Static

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    writer = STEPControl_Writer()
    Interface_Static.SetCVal("write.step.unit", "MM")

    writer.Transfer(shape, STEPControl_AsIs)
    status = writer.Write(filepath)

    if status != 1:  # IFSelect_RetDone == 1
        raise RuntimeError(f"STEP export failed with status code: {status}")


def export_stl(shape, filepath: str, ascii_mode: bool = True) -> None:
    """
    Export a B-Rep shape to STL format (tessellated triangles).

    The shape is tessellated (meshed) before export. STL is widely
    supported by viewers and slicers but loses exact geometry.

    Args:
        shape:      An OCC TopoDS_Shape.
        filepath:   Output file path (e.g., "output/cube_50.stl").
        ascii_mode: If True, write human-readable ASCII STL. If False, binary.

    Raises:
        RuntimeError: If meshing or export fails.
    """
    from OCC.Core.StlAPI import StlAPI_Writer
    from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    # Tessellate: linear deflection 0.1 mm for good mesh quality
    mesh = BRepMesh_IncrementalMesh(shape, 0.1)
    mesh.Perform()

    if not mesh.IsDone():
        raise RuntimeError("Mesh tessellation failed.")

    writer = StlAPI_Writer()
    writer.SetASCIIMode(ascii_mode)
    writer.Write(shape, filepath)


def display_shape(shape) -> None:
    """
    Open an interactive 3D viewer window to display the shape.

    Uses pythonocc's built-in SimpleGui (Qt backend).
    The viewer window blocks until closed by the user.

    Args:
        shape: An OCC TopoDS_Shape to display.
    """
    try:
        from OCC.Display.SimpleGui import init_display

        display, start_display, add_menu, add_function_to_menu = init_display()
        display.DisplayShape(shape, update=True)
        display.FitAll()
        start_display()
    except Exception as e:
        print(f"  [!] 3D viewer could not be launched: {e}")
        print("      The STEP and STL files have been exported successfully.")
        print("      You can open them in any CAD viewer (e.g., FreeCAD, CAD Assistant).")
