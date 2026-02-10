"""
Text-to-CAD: Phase 2B — FastAPI Web Application

Provides a REST API and serves a single-page frontend for generating
3D CAD files from natural-language prompts.

Usage:
    cd "E:\\CAD Research"
    uvicorn phase2.app:app --reload --port 8000

Environment:
    PORT, CORS_ORIGINS, OUTPUT_DIR, OPENAI_API_KEY (optional, for Phase 3 AI).
"""

import os
import sys

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase2.pipeline import run_pipeline, run_pipeline_from_command
from phase2.parser import get_help_text
from phase2.shapes.registry import SHAPE_REGISTRY, get_supported_shapes

# ---------------------------------------------------------------------------
# Config from environment
# ---------------------------------------------------------------------------

PHASE2_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(PHASE2_DIR)
_default_output = os.path.join(PHASE2_DIR, "output")
_out = os.environ.get("OUTPUT_DIR", _default_output)
OUTPUT_DIR = os.path.abspath(_out) if os.path.isabs(_out) else os.path.abspath(os.path.join(PROJECT_ROOT, _out))
STATIC_DIR = os.path.join(PHASE2_DIR, "static")

CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").strip()
if CORS_ORIGINS == "*":
    CORS_ORIGINS_LIST = ["*"]
else:
    CORS_ORIGINS_LIST = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Text-to-CAD",
    description="Generate 3D CAD files from natural-language prompts.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS_LIST,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated STEP/STL files
app.mount("/output", StaticFiles(directory=OUTPUT_DIR), name="output")

# Serve static frontend assets (must be mounted AFTER /output)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class GenerateRequest(BaseModel):
    prompt: str
    use_ai: bool = False  # If True, use LLM to parse free-form text (Phase 3)


class GenerateResponse(BaseModel):
    shape: str
    params: dict
    stl_url: str
    step_url: str


class ShapeInfo(BaseModel):
    name: str
    description: str
    params: list[str]
    example: str


# ---------------------------------------------------------------------------
# Example prompts for each shape (used by /api/shapes and the frontend)
# ---------------------------------------------------------------------------

SHAPE_EXAMPLES = {
    "box": "Create a box with length 100, width 50, height 30 mm",
    "cube": "Create a cube with side length 50 mm",
    "cylinder": "Create a cylinder with radius 25 and height 60 mm",
    "cone": "Create a cone with base radius 30, top radius 10, and height 50 mm",
    "sphere": "Create a sphere with radius 40 mm",
    "torus": "Create a torus with major radius 40 and minor radius 10 mm",
    "wedge": "Create a wedge with dx 60, dy 40, dz 30, and top length 20 mm",
}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    """Health check for load balancers and monitoring."""
    return {"status": "ok", "version": "0.2.0"}


@app.get("/")
async def root():
    """Serve the single-page frontend."""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Frontend not found.")
    return FileResponse(index_path)


@app.post("/api/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    """
    Generate a 3D shape from a text prompt.

    If use_ai is True, the prompt is interpreted by an LLM (Phase 3); otherwise
    the rule-based parser is used. When use_ai is False and the prompt does not
    match any pattern, the backend does not fall back to the LLM unless you
    explicitly set use_ai=True.

    Returns shape info and URLs to download STEP and STL files.
    """
    prompt = req.prompt.strip()

    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")

    if req.use_ai:
        # Phase 3: LLM only (free-form description)
        try:
            from phase2.llm_parser import parse_with_llm
            command = parse_with_llm(prompt)
            result = run_pipeline_from_command(command, OUTPUT_DIR)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))
    else:
        # Rule-based parser; optional LLM fallback when regex fails
        try:
            result = run_pipeline(prompt, OUTPUT_DIR)
        except ValueError as regex_err:
            try:
                from phase2.llm_parser import llm_available, parse_with_llm
                if llm_available():
                    command = parse_with_llm(prompt)
                    result = run_pipeline_from_command(command, OUTPUT_DIR)
                else:
                    raise HTTPException(status_code=400, detail=str(regex_err))
            except HTTPException:
                raise
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))

    command = result["command"]
    shape_name = command["shape"]

    # Build params dict (exclude "shape" key)
    params = {k: v for k, v in command.items() if k != "shape"}

    # Build relative URLs for file downloads
    step_filename = os.path.basename(result["step_path"])
    stl_filename = os.path.basename(result["stl_path"])

    return GenerateResponse(
        shape=shape_name,
        params=params,
        stl_url=f"/output/{stl_filename}",
        step_url=f"/output/{step_filename}",
    )


@app.get("/api/ai/status")
async def ai_status():
    """Return whether AI-assisted parsing is available (OPENAI_API_KEY set and openai installed)."""
    try:
        from phase2.llm_parser import llm_available
        return {"available": llm_available()}
    except Exception:
        return {"available": False}


@app.get("/api/shapes", response_model=list[ShapeInfo])
async def shapes():
    """Return all supported shapes with metadata and example prompts."""
    result = []
    for name in get_supported_shapes():
        entry = SHAPE_REGISTRY[name]
        result.append(ShapeInfo(
            name=name,
            description=entry["description"],
            params=entry["params"],
            example=SHAPE_EXAMPLES.get(name, ""),
        ))
    return result
