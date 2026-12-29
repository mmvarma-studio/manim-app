#!/usr/bin/env bash
# Turnkey non-Docker Ubuntu/Debian installer for the Universal Animation Cloud Worker
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/universal-animation-ecosystem}"
SERVICE_USER="${SERVICE_USER:-manimworker}"
INSTALL_LATEX="${INSTALL_LATEX:-false}"

echo "==> Installing system dependencies (NO Docker required)..."
sudo apt-get update -y
sudo apt-get install -y \
  python3.12 python3.12-venv python3-pip \
  ffmpeg espeak-ng libcairo2-dev libpango1.0-dev pkg-config \
  fonts-noto-core fonts-noto-ui-core fonts-liberation

if [ "$INSTALL_LATEX" = "true" ]; then
  echo "==> Installing lightweight TeX packages for optional MathTex..."
  sudo apt-get install -y texlive-latex-base texlive-latex-extra dvisvgm
fi

id -u "$SERVICE_USER" >/dev/null 2>&1 || sudo useradd --system --create-home --shell /bin/false "$SERVICE_USER"

echo "==> Setting up Python 3.12 virtualenv..."
python3.12 -m venv "$APP_DIR/services/renderer/.venv"
"$APP_DIR/services/renderer/.venv/bin/pip" install --upgrade pip
"$APP_DIR/services/renderer/.venv/bin/pip" install -r "$APP_DIR/services/renderer/requirements.txt"

echo "==> Creating cache directory..."
sudo mkdir -p /var/lib/manim-worker/scene_cache
sudo chown -R "$SERVICE_USER:$SERVICE_USER" /var/lib/manim-worker

echo "==> Installing systemd unit..."
sudo cp "$APP_DIR/services/cloud-worker/manim-cloud-worker.service" /etc/systemd/system/
sudo systemctl daemon-reload
echo "Create /etc/manim-worker.env with CLOUD_WEB_BASE_URL and WORKER_API_KEY, then run:"
echo "  sudo systemctl enable --now manim-cloud-worker"
