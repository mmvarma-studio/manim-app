# Cloudflare Container image for Manim Studio Renderer (linux/amd64)
# Build remotely via GitHub Actions (.github/workflows/build-renderer-image.yml)
# and push to registry.cloudflare.com/<account-id>/manim-renderer.
# No Docker installation required on local laptop.

FROM python:3.12-slim

ARG INSTALL_LATEX=false

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    MANIM_CONTAINER_MODE=1 \
    MAX_CONCURRENT_RENDERS=2 \
    RENDER_TIMEOUT_SEC=240

# System dependencies required by Manim CE (Cairo, Pango, FFmpeg, fonts, build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libcairo2-dev \
    libpango1.0-dev \
    pkg-config \
    build-essential \
    libffi-dev \
    libglib2.0-0 \
    libgl1 \
    fonts-dejavu-core \
    fonts-liberation \
    fonts-noto-core \
    curl \
    ca-certificates \
  && if [ "$INSTALL_LATEX" = "true" ]; then \
       apt-get install -y --no-install-recommends \
         texlive-latex-base \
         texlive-latex-extra \
         texlive-fonts-recommended \
         dvipng \
         dvisvgm; \
     fi \
  && rm -rf /var/lib/apt/lists/*

# Install uv for fast deterministic Python dependency installs
COPY --from=ghcr.io/astral-sh/uv:0.6 /uv /uvx /bin/

WORKDIR /app

# Copy lockfile first for optimal Docker layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project || uv sync --no-dev --no-install-project

# Copy renderer source (excluding local storage/generated via .dockerignore)
COPY app ./app
COPY engine ./engine
COPY assets ./assets

# Create ephemeral writable directories inside the container
RUN mkdir -p /app/generated /app/storage/videos /app/work \
  && useradd -m -u 10001 manim \
  && chown -R manim:manim /app

USER manim

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
