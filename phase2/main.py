"""
Text-to-CAD: Phase 2 — CLI Entry Point

Interactive command-line interface for generating 3D CAD files from text.

Usage:
    python -m phase2.main                # Interactive prompt
    python -m phase2.main --view         # Also open 3D viewer after export
    python -m phase2.main --help-shapes  # Show all supported formats
"""

import argparse
import os
import sys

# Add parent directory to path so phase2 can be imported as a package
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase2.pipeline import run_pipeline
from phase2.parser import get_help_text
from phase2.export import display_shape
from phase2.shapes.registry import get_supported_shapes


def print_banner():
    """Print the application header."""
    print("=" * 56)
    print("  Text-to-CAD: Phase 2 — Multi-Primitive Pipeline")
    print("=" * 56)
    print()


def print_supported_shapes():
    """Print all supported prompt formats."""
    print("Supported shapes and prompt formats:")
    print()
    print(get_help_text())
    print()


def main():
    arg_parser = argparse.ArgumentParser(
        description="Text-to-CAD: Generate 3D CAD files from text prompts."
    )
    arg_parser.add_argument(
        "--view",
        action="store_true",
        help="Open an interactive 3D viewer after export.",
    )
    arg_parser.add_argument(
        "--help-shapes",
        action="store_true",
        help="Show all supported prompt formats and exit.",
    )
    arg_parser.add_argument(
        "prompt",
        nargs="?",
        default=None,
        help='Optional: pass the prompt directly (e.g., "Create a sphere with radius 30 mm").',
    )

    args = arg_parser.parse_args()

    print_banner()

    # --help-shapes: show formats and exit
    if args.help_shapes:
        print_supported_shapes()
        shapes = get_supported_shapes()
        print(f"Total supported primitives: {len(shapes)} ({', '.join(shapes)})")
        sys.exit(0)

    # Get prompt: from argument or interactive input
    if args.prompt:
        prompt = args.prompt
    else:
        print_supported_shapes()
        print("Enter your prompt:")
        prompt = input("> ").strip()
        print()

    if not prompt:
        print("[ERROR] No input provided. Exiting.")
        sys.exit(1)

    # Output directory: relative to this file
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

    # --- STEP 1: Parse ---
    print("[STEP 1/4] Parsing input...")
    try:
        from phase2.parser import parse_prompt
        command = parse_prompt(prompt)
    except ValueError as e:
        print(f"  [ERROR] {e}")
        sys.exit(1)

    # Format the parsed parameters for display
    params_str = " | ".join(
        f"{k}: {v}" for k, v in command.items() if k != "shape"
    )
    print(f"  -> Shape: {command['shape']} | {params_str}")
    print()

    # --- STEP 2: Build ---
    print("[STEP 2/4] Creating B-Rep geometry...")
    try:
        result = run_pipeline(prompt, output_dir)
    except (ValueError, RuntimeError) as e:
        print(f"  [ERROR] {e}")
        sys.exit(1)

    print(f"  -> Solid created successfully")
    print()

    # --- STEP 3: Export ---
    print("[STEP 3/4] Exporting files...")
    print(f"  -> STEP: {result['step_path']}")
    print(f"  -> STL:  {result['stl_path']}")
    print()

    # --- STEP 4: Viewer (optional) ---
    if args.view:
        print("[STEP 4/4] Launching 3D viewer...")
        print("  (Close the viewer window to continue)")
        print()
        display_shape(result["shape"])
    else:
        print("[STEP 4/4] Skipping 3D viewer (use --view to enable)")

    print()
    print("Done.")


if __name__ == "__main__":
    main()
