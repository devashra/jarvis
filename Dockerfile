# API do JARVIS (Python). Imagem enxuta, usuário sem privilégios.
# Imagem oficial "python". Alternativa sem limite do Docker Hub: --build-arg PYTHON_IMAGE=public.ecr.aws/docker/library/python:3.13-slim
ARG PYTHON_IMAGE=python:3.13-slim
FROM ${PYTHON_IMAGE} AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libgl1 libegl1 libgles2 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "uv==0.11.32"
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --group ai --no-default-groups
COPY jarvis ./jarvis
COPY config ./config
RUN useradd -m -u 10001 jarvis && mkdir -p /app/data /app/models && chown -R jarvis /app
USER jarvis
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uv", "run", "--no-sync", "uvicorn", "jarvis.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
