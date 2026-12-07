#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONVERTER_DIR="$SCRIPT_DIR/converter"

echo "================================"
echo "       Media Converter"
echo "================================"
echo

BREW="$(command -v brew || true)"
if [ -z "$BREW" ]; then
    for candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
        if [ -x "$candidate" ]; then
            BREW="$candidate"
            break
        fi
    done
fi

if [ -z "$BREW" ]; then
    echo "[ERROR] Homebrew is required but was not found."
    echo "Install Homebrew from https://brew.sh, then run this script again."
    exit 1
fi

eval "$("$BREW" shellenv)"

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[INFO] FFmpeg not found. Installing with Homebrew..."
    "$BREW" install ffmpeg
fi

if ! ffmpeg -hide_banner -h encoder=libwebp >/dev/null 2>&1; then
    echo "[ERROR] FFmpeg is missing the libwebp encoder required for WebP output."
    echo "Reinstall FFmpeg with Homebrew: brew reinstall ffmpeg"
    exit 1
fi

if ! "$BREW" list --versions python >/dev/null 2>&1; then
    echo "[INFO] Homebrew Python not found. Installing..."
    "$BREW" install python
fi

PYTHON="$("$BREW" --prefix python)/bin/python3"
if [ ! -x "$PYTHON" ]; then
    echo "[ERROR] Homebrew Python was not found at the expected location."
    exit 1
fi

if ! "$PYTHON" -c "import tkinter" >/dev/null 2>&1; then
    PYTHON_VERSION="$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
    echo "[INFO] Tkinter is missing. Installing Homebrew python-tk@$PYTHON_VERSION..."
    "$BREW" install "python-tk@$PYTHON_VERSION"
fi

if ! "$PYTHON" -c "import tkinter" >/dev/null 2>&1; then
    echo "[ERROR] Tkinter is still unavailable for Homebrew Python."
    exit 1
fi

cd "$CONVERTER_DIR"

if [ ! -x ".venv/bin/python" ]; then
    echo "[INFO] Creating the application Python environment..."
    "$PYTHON" -m venv .venv
fi

APP_PYTHON=".venv/bin/python"
if ! "$APP_PYTHON" -c "import tkinterdnd2" >/dev/null 2>&1; then
    echo "[INFO] Installing Python dependencies..."
    "$APP_PYTHON" -m pip install -r requirements.txt
fi

echo
echo "[OK] All dependencies are available."
echo "[INFO] Starting Media Converter..."
echo

exec "$APP_PYTHON" gif_converter.py
