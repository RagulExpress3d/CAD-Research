# Text-to-CAD

Generate 3D CAD files (STEP + STL) from natural-language prompts. Built with Python, OpenCascade (pythonocc), and a FastAPI web app with an in-browser 3D viewer.

## Features

- **Phase 1:** Single prompt → cube → B-Rep → STEP/STL (CLI + 3D viewer).
- **Phase 2:** Multi-primitive pipeline (box, cube, cylinder, cone, sphere, torus, wedge) with rule-based parser, FastAPI backend, and a web UI with three.js 3D viewer.
- **Phase 3 (optional):** AI-assisted prompts — describe your part in free form; the LLM converts it to a structured command.

## Quick Start

### Prerequisites

- **Python 3.11** and **Conda** (Miniconda or Anaconda).  
  [Install Miniconda](https://docs.anaconda.com/miniconda/) if needed.

### 1. Clone and enter the project

```bash
git clone https://github.com/YOUR_USERNAME/text-to-cad.git
cd text-to-cad
```

### 2. Create the Conda environment

```bash
conda create -n cadresearch python=3.11 -y
conda activate cadresearch
conda install -c conda-forge pythonocc-core -y
pip install -r requirements.txt
```

> **Note:** `pythonocc-core` is large (~500MB). Install can take a few minutes.

### 3. Run the web app

```bash
uvicorn phase2.app:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser. Type a prompt (e.g. *"Create a sphere with radius 40 mm"*) or click an example chip, then click **Generate**. Download STEP/STL and view the model in the 3D viewer.

### 4. Run the CLI (optional)

```bash
python -m phase2.main --help-shapes
python -m phase2.main "Create a torus with major radius 40 and minor radius 10 mm"
python -m phase2.main --view "Create a cylinder with radius 25 and height 60 mm"
```

Use `--view` to open the desktop 3D viewer after generating files.

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8000` | Port for the web server. |
| `CORS_ORIGINS` | `*` | Comma-separated origins for CORS (e.g. `https://myapp.com`). Use `*` for development. |
| `OUTPUT_DIR` | `phase2/output` | Directory for generated STEP/STL files (path relative to project root or absolute). |
| `OPENAI_API_KEY` | *(none)* | If set, enables AI-assisted parsing in the web app (Phase 3). Leave unset to use only the rule-based parser. |

Example:

```bash
export PORT=8080
export CORS_ORIGINS="https://myapp.com,https://www.myapp.com"
export OPENAI_API_KEY="sk-..."
uvicorn phase2.app:app --host 0.0.0.0 --port $PORT
```

---

## Project Structure

```
text-to-cad/
  phase1/                 # Minimal prototype (single cube)
    text_to_cube.py
    output/
  phase2/                 # Multi-primitive pipeline + web app
    app.py                # FastAPI app, /api/generate, /api/shapes, /health
    pipeline.py           # parse → build → export
    parser.py             # Rule-based regex parser
    llm_parser.py         # Optional LLM-based parser (Phase 3)
    export.py             # STEP + STL export
    shapes/
      registry.py         # Shape dispatch table
      primitives.py       # B-Rep builders (box, cylinder, etc.)
    static/
      index.html          # Single-page frontend + three.js viewer
    output/               # Generated files
  requirements.txt
  README.md
```

---

## Deployment (Cloud)

The app is a single-process FastAPI server. For production:

1. **Set environment variables** (see above). Do not commit `.env` or API keys to Git.
2. **Use a process manager** (e.g. systemd, supervisor) or a platform that runs a long-lived process.
3. **Optional — Docker:** Use a Conda-based image to install `pythonocc-core`, then run `uvicorn phase2.app:app --host 0.0.0.0 --port ${PORT}`. Example:

   ```dockerfile
   FROM continuumio/miniconda3:latest
   RUN conda install -c conda-forge pythonocc-core python=3.11 -y
   WORKDIR /app
   COPY . .
   RUN pip install -r requirements.txt
   ENV PORT=8000
   EXPOSE 8000
   CMD uvicorn phase2.app:app --host 0.0.0.0 --port $PORT
   ```

4. **Platforms:** Render, Railway, Fly.io, or a VPS can run the app if they support Conda or the Docker image above. Set `PORT` and `CORS_ORIGINS` for the public URL.

---

## Phase 3: AI-Assisted Prompts

To let users **describe their part in free form** (e.g. *"I need a small cylinder for a pen holder, about 30mm tall and 20mm wide"*):

1. **Flow:** User text → (optional) rule-based parser; if it fails or "Use AI" is selected → **LLM** → structured command `{ "shape": "cylinder", "radius": 10, "height": 30 }` → existing pipeline (build + export). No change to B-Rep or export logic.
2. **Module:** `phase2/llm_parser.py` — calls an LLM with a fixed system prompt that describes the allowed shapes and asks for JSON. Validate the JSON against `SHAPE_REGISTRY` before use.
3. **API:** `POST /api/generate` accepts an optional `"use_ai": true`. When `use_ai` is true (or when the rule-based parser fails and `OPENAI_API_KEY` is set), the backend calls the LLM parser and uses the returned command.
4. **Frontend:** Add a "Use AI" toggle or a second input mode so users can opt into free-form descriptions. When enabled, send `use_ai: true` with the prompt.

This keeps the pipeline unchanged and makes AI an optional layer in front of the existing parser.

---

## License

MIT (or your choice).
