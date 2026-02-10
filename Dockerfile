# Text-to-CAD — Docker image for cloud deployment
# Uses Conda for pythonocc-core (not available via pip).

FROM continuumio/miniconda3:latest

WORKDIR /app

# Install pythonocc-core and Python 3.11
RUN conda install -c conda-forge pythonocc-core python=3.11 -y && \
    conda clean -afy

# Copy project and install pip dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default port; override with -e PORT=8080
ENV PORT=8000
EXPOSE 8000

CMD uvicorn phase2.app:app --host 0.0.0.0 --port ${PORT}
