#!/usr/bin/env bash

set -e

echo "================================"
echo "       GIF Converter"
echo "================================"
echo

# Detect package manager
if command -v pacman >/dev/null 2>&1; then
    PM="pacman"
elif command -v apt-get >/dev/null 2>&1; then
    PM="apt"
elif command -v dnf >/dev/null 2>&1; then
    PM="dnf"
elif command -v zypper >/dev/null 2>&1; then
    PM="zypper"
elif command -v apk >/dev/null 2>&1; then
    PM="apk"
else
    echo "[ERROR] Unsupported package manager."
    exit 1
fi

echo "[INFO] Detected package manager: $PM"

# Select Python executable
if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
else
    PYTHON=""
fi

# Check Python
if [ -z "$PYTHON" ]; then
    echo "[INFO] Python not found. Installing..."

    case "$PM" in
        pacman)
            sudo pacman -S --needed --noconfirm python
            ;;
        apt)
            sudo apt-get update
            sudo apt-get install -y python3
            ;;
        dnf)
            sudo dnf install -y python3
            ;;
        zypper)
            sudo zypper --non-interactive install python3
            ;;
        apk)
            sudo apk add python3
            ;;
    esac

    PYTHON="python3"
fi

# Check Tkinter
if ! "$PYTHON" -c "import tkinter" >/dev/null 2>&1; then
    echo "[INFO] Tkinter not found. Installing..."

    case "$PM" in
        pacman)
            sudo pacman -S --needed --noconfirm tk
            ;;
        apt)
            sudo apt-get update
            sudo apt-get install -y python3-tk
            ;;
        dnf)
            sudo dnf install -y python3-tkinter
            ;;
        zypper)
            sudo zypper --non-interactive install python3-tk
            ;;
        apk)
            sudo apk add py3-tkinter
            ;;
    esac
fi

# Verify Tkinter
if ! "$PYTHON" -c "import tkinter" >/dev/null 2>&1; then
    echo "[ERROR] Tkinter is still unavailable."
    exit 1
fi

# Check FFmpeg
if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[INFO] FFmpeg not found. Installing..."

    case "$PM" in
        pacman)
            sudo pacman -S --needed --noconfirm ffmpeg
            ;;
        apt)
            sudo apt-get update
            sudo apt-get install -y ffmpeg
            ;;
        dnf)
            sudo dnf install -y ffmpeg
            ;;
        zypper)
            sudo zypper --non-interactive install ffmpeg
            ;;
        apk)
            sudo apk add ffmpeg
            ;;
    esac
fi

# Verify FFmpeg
if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "[ERROR] FFmpeg is still unavailable."
    exit 1
fi

echo
echo "[OK] All dependencies are available."
echo "[INFO] Starting GIF Converter..."
echo

"$PYTHON" gif_converter.py
