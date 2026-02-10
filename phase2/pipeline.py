"""
Pipeline orchestrator — wires parsing, building, and exporting together.

This module contains no UI logic. It takes a text prompt and produces
CAD files, returning structured results. Can be called from CLI, API,
or any future frontend.
"""

import os

from .parser import parse_prompt
from .shapes.registry import build_shape, get_filename
from .export import export_step, export_stl


def run_pipeline(prompt: str, output_dir: str) -> dict:
    """
    Execute the full text-to-CAD pipeline.

    Args:
        prompt:     Natural-language text describing the shape.
        output_dir: Directory where STEP and STL files will be written.

    Returns:
        A dict with:
            - "command":   The parsed command dict
            - "shape":     The OCC TopoDS_Shape object
            - "step_path": Absolute path to the exported STEP file
            - "stl_path":  Absolute path to the exported STL file

    Raises:
        ValueError:  If the prompt cannot be parsed.
        RuntimeError: If shape creation or export fails.
    """
    # Step 1: Parse
    command = parse_prompt(prompt)

    # Step 2: Build B-Rep
    shape = build_shape(command)

    # Step 3: Export
    os.makedirs(output_dir, exist_ok=True)
    filename_base = get_filename(command)

    step_path = os.path.join(output_dir, f"{filename_base}.step")
    stl_path = os.path.join(output_dir, f"{filename_base}.stl")

    export_step(shape, step_path)
    export_stl(shape, stl_path)

    return {
        "command": command,
        "shape": shape,
        "step_path": os.path.abspath(step_path),
        "stl_path": os.path.abspath(stl_path),
    }


def run_pipeline_from_command(command: dict, output_dir: str) -> dict:
    """
    Run the build and export steps only, using a pre-parsed command.

    Used when the command comes from an LLM or other source instead of
    the rule-based parser.

    Args:
        command: Dict with "shape" and shape-specific params (e.g. from llm_parser).
        output_dir: Directory where STEP and STL files will be written.

    Returns:
        Same structure as run_pipeline(): command, shape, step_path, stl_path.
    """
    shape = build_shape(command)
    os.makedirs(output_dir, exist_ok=True)
    filename_base = get_filename(command)
    step_path = os.path.join(output_dir, f"{filename_base}.step")
    stl_path = os.path.join(output_dir, f"{filename_base}.stl")
    export_step(shape, step_path)
    export_stl(shape, stl_path)
    return {
        "command": command,
        "shape": shape,
        "step_path": os.path.abspath(step_path),
        "stl_path": os.path.abspath(stl_path),
    }
