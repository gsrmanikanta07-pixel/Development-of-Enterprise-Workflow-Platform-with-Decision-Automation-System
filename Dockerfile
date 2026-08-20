# AI Placement Portal - container image
#
# Builds one image used by both services in docker-compose.yml:
#   - "web": Chainlit conversational UI (app.py)
#   - "api": FastAPI REST layer (api.py)
# The command run is selected per-service in docker-compose.yml,
# so this Dockerfile only needs to install dependencies once.

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps needed by pdfplumber/fpdf2 (fonts) and general builds.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Chainlit UI port and FastAPI port. Only one is used depending
# on which CMD/entrypoint is active for a given container.
EXPOSE 8000 8001

# Default: run the Chainlit conversational UI.
# Override in docker-compose.yml (or `docker run ... uvicorn ...`)
# to run the REST API service instead.
CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "8000"]
