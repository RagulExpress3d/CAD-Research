"""
Text-to-CAD: Phase 1 Prototype
================================
Converts a simple natural-language prompt into a valid 3D CAD file.

Supported prompt format:
    "Create a cube with side length <N> mm"

Pipeline:
    Text Prompt -> Rule-Based Parser -> Structured CAD Command
    -> OpenCascade B-Rep Solid -> Export (STEP + STL) -> 3D Viewer
"""

import re
import os
import sys

# =============================================================================
# SECTION 1: Text Parser (Rule-Based)
# =============================================================================

def parse_prompt(prompt: str) -> dict:
    """
    Parse a natural-language prompt and extract a structured CAD command.

    Supports exactly one format:
        "Create a cube with side length <N> mm"

    Args:
        prompt: The user's text input.

    Returns:
        A dict with keys: "shape" (str) and "side_length_mm" (float).

    Raises:
        ValueError: If the prompt does not match the expected format.
    """
    pattern = r"create\s+a\s+cube\s+with\s+side\s+length\s+([\d.]+)\s*mm"
    match = re.search(pattern, prompt.strip(), re.IGNORECASE)

    if not match:
        raise ValueError(
            "Could not parse prompt. Expected format:\n"
            '  "Create a cube with side length <N> mm"\n'
            f'  Got: "{prompt}"'
        )

    side_length = float(match.group(1))

    if side_length <= 0:
        raise ValueError(f"Side length must be positive. Got: {side_length}")

    return {
        "shape": "cube",
        "side_length_mm": side_length,
    }


# =============================================================================
# SECTION 2: CAD Command Executor (OpenCascade B-Rep)
# =============================================================================

def create_brep_cube(side_length_mm: float):
    """
    Create a B-Rep cube solid using OpenCascade's BRepPrimAPI_MakeBox.

    Args:
        side_length_mm: The side length of the cube in millimeters.

    Returns:
        An OCC TopoDS_Shape representing the cube solid.

    Raises:
        RuntimeError: If the shape creation fails.
    """
    from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox

    # BRepPrimAPI_MakeBox creates an axis-aligned box from (0,0,0) to (dx,dy,dz).
    # For a cube, dx = dy = dz = side_length.
    maker = BRepPrimAPI_MakeBox(side_length_mm, side_length_mm, side_length_mm)
    maker.Build()

    if not maker.IsDone():
        raise RuntimeError("BRepPrimAPI_MakeBox failed to create the solid.")

    shape = maker.Shape()

    if shape.IsNull():
        raise RuntimeError("Created shape is null — something went wrong.")

    return shape


# =============================================================================
# SECTION 3: Export (STEP + STL) and 3D Viewer
# =============================================================================

def export_step(shape, filepath: str) -> None:
    """
    Export a B-Rep shape to STEP format (ISO 10303-21).

    STEP preserves exact B-Rep geometry with no tessellation loss.

    Args:
        shape:    An OCC TopoDS_Shape.
        filepath: Output file path (e.g., "output/cube_50.0.step").
    """
    from OCC.Core.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCC.Core.Interface import Interface_Static

    writer = STEPControl_Writer()

    # Set the STEP file unit to millimeters
    Interface_Static.SetCVal("write.step.unit", "MM")

    writer.Transfer(shape, STEPControl_AsIs)
    status = writer.Write(filepath)

    if status != 1:  # IFSelect_RetDone == 1
        raise RuntimeError(f"STEP export failed with status code: {status}")


def export_stl(shape, filepath: str) -> None:
    """
    Export a B-Rep shape to STL format (tessellated triangles).

    STL is widely supported by 3D viewers and slicers, but loses
    exact geometry in favor of a triangle mesh approximation.

    Args:
        shape:    An OCC TopoDS_Shape.
        filepath: Output file path (e.g., "output/cube_50.0.stl").
    """
    from OCC.Core.StlAPI import StlAPI_Writer
    from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh

    # Tessellate the shape first (required before STL export)
    # Linear deflection = 0.1 mm gives a good mesh quality for our use case
    mesh = BRepMesh_IncrementalMesh(shape, 0.1)
    mesh.Perform()

    if not mesh.IsDone():
        raise RuntimeError("Mesh generation failed.")

    writer = StlAPI_Writer()
    writer.SetASCIIMode(True)  # ASCII STL for readability in this learning phase
    writer.Write(shape, filepath)


def display_shape(shape) -> None:
    """
    Open an interactive 3D viewer window to display the shape.

    Uses pythonocc's built-in SimpleGui which provides rotate, zoom, and pan.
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


# =============================================================================
# MAIN: Interactive Pipeline
# =============================================================================

def main():
    print("=" * 50)
    print("  Text-to-CAD: Phase 1 Prototype")
    print("=" * 50)
    print()

    # --- Get user input ---
    print('Enter a prompt (e.g., "Create a cube with side length 50 mm"):')
    prompt = input("> ").strip()
    print()

    if not prompt:
        print("[ERROR] No input provided. Exiting.")
        sys.exit(1)

    # --- STEP 1: Parse the text prompt ---
    print("[STEP 1/4] Parsing input...")
    try:
        command = parse_prompt(prompt)
    except ValueError as e:
        print(f"  [ERROR] {e}")
        sys.exit(1)

    side = command["side_length_mm"]
    print(f"  -> Shape: {command['shape']} | Side length: {side} mm")
    print()

    # --- STEP 2: Create B-Rep geometry ---
    print("[STEP 2/4] Creating B-Rep geometry...")
    try:
        shape = create_brep_cube(side)
    except RuntimeError as e:
        print(f"  [ERROR] {e}")
        sys.exit(1)

    print("  -> Solid created successfully (BRepPrimAPI_MakeBox)")
    print()

    # --- STEP 3: Export files ---
    print("[STEP 3/4] Exporting files...")

    # Ensure output directory exists
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    # Format side length for filename: use int if whole number, else float
    side_str = str(int(side)) if side == int(side) else str(side)

    step_path = os.path.join(output_dir, f"cube_{side_str}.step")
    stl_path = os.path.join(output_dir, f"cube_{side_str}.stl")

    try:
        export_step(shape, step_path)
        print(f"  -> STEP: {step_path}")
    except RuntimeError as e:
        print(f"  [ERROR] STEP export failed: {e}")

    try:
        export_stl(shape, stl_path)
        print(f"  -> STL:  {stl_path}")
    except RuntimeError as e:
        print(f"  [ERROR] STL export failed: {e}")

    print()

    # --- STEP 4: Launch 3D viewer ---
    print("[STEP 4/4] Launching 3D viewer...")
    print("  (Close the viewer window to exit)")
    print()
    display_shape(shape)

    print()
    print("Done.")


if __name__ == "__main__":
    main()
