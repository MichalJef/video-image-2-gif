# Media Converter

A cross-platform graphical application for converting videos and images into GIFs or animated WebP files using **FFmpeg**.

GIF conversion uses a two-pass approach with optimized palette generation. Animated WebP can use either direct full-color encoding with an adjustable quality setting or the same two-pass palette workflow.

## Requirements

* **Python 3.10+**
* **FFmpeg** available as `ffmpeg` in the system `PATH` (with the `libwebp` encoder for WebP output)
* **Tkinter** (usually included with Python on Windows; may require a separate installation on Linux and macOS)
* **tkinterdnd2** for drag-and-drop support

## Launching

### Manual Launch

**Windows:**

```powershell
python converter\gif_converter.py
```

**Linux:**

```bash
python3 converter/gif_converter.py
```

**macOS:**

```bash
brew install ffmpeg python
PYTHON="$(brew --prefix python)/bin/python3"
brew install "python-tk@$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
"$PYTHON" -m venv converter/.venv
converter/.venv/bin/python -m pip install -r converter/requirements.txt
converter/.venv/bin/python converter/gif_converter.py
```

Install the Python dependency in the same environment used to launch the app. From the project root:

```bash
python -m pip install -r converter/requirements.txt
```

> **Note:** The converter's functionality on macOS devices has not been verified.

On Linux distributions that manage system Python packages, use a virtual environment or the Quick Launch script instead of installing into system Python.

### Quick Launch™

For a hassle-free setup, use the launch scripts in the project root. They automatically check for required dependencies, install missing components where possible, create an isolated Python environment inside `converter`, and install `tkinterdnd2` for drag-and-drop support.

**Windows:**

Run `WINDOWS-quick-launch.bat` from the project root.

**Linux:**

Run `LINUX-quick-launch.sh` from the project root.

Make the Linux script executable before the first launch:

```bash
chmod +x LINUX-quick-launch.sh
```

**macOS:**

Install [Homebrew](https://brew.sh) first. Make the launcher executable once, then run it from the project root:

```bash
chmod +x MACOS-quick-launch.sh
./MACOS-quick-launch.sh
```

The script installs FFmpeg and the matching Homebrew Tkinter package when needed, creates `converter/.venv`, installs Python dependencies, and starts the app.

#### Supported Linux distributions

Quick Launch™ automatically detects the available package manager.

* **pacman** – Arch Linux, Manjaro, etc.
* **apt** – Debian, Ubuntu, Linux Mint, etc.
* **dnf** – Fedora
* **zypper** – openSUSE
* **apk** – Alpine Linux

> **Note:** Automatic dependency installation may require administrator privileges. On Windows, Quick Launch™ uses winget.

## Features

* Select multiple files or entire directories, with optional recursive subdirectory scanning.
* Drag and drop media files into the input list.
* Choose GIF or animated WebP, with configurable output width, optional height, and FPS.
* Choose quality-based or palette-optimized encoding for WebP.
* Palette color count and dithering controls for GIF and palette-optimized WebP.
* Adjustable WebP encoder quality (0-100) for either WebP method. In palette mode, it affects encoding after color reduction and cannot restore colors removed by the palette.
* Still images exported as animated WebP display for one second by default; set a duration to change this.
* Exact output dimensions when both width and height are specified. Aspect ratio is automatically preserved when height is left empty.
* Optional start time and duration for video and animation clips.
* Optional infinite looping for animations.
* Custom output directory, conversion progress, logging, and cancellation.
* The default `gif-output` folder is created in the project root, next to `converter`.
* Safe handling of existing output files, with options to skip or overwrite them.
* Automatic filename conflict resolution. Additional outputs sharing the same filename receive suffixes such as `-2`, `-3`, etc.

## Supported input formats

The application automatically recognizes these file extensions when scanning folders:

* **Video:** `.3g2`, `.3gp`, `.asf`, `.avi`, `.flv`, `.m2ts`, `.m4v`, `.mkv`, `.mov`, `.mp4`, `.mpeg`, `.mpg`, `.mts`, `.ogv`, `.ts`, `.webm`, `.wmv`
* **Images and animations:** `.apng`, `.avif`, `.bmp`, `.gif`, `.heic`, `.jpeg`, `.jpg`, `.png`, `.tif`, `.tiff`, `.webp`

When selecting individual files, choose *All Files* to try a format with a different extension. Whether a file can actually be read depends on the formats and codecs supported by your FFmpeg build.

## Privacy

All conversions are performed locally using FFmpeg. No files are uploaded to external services, and no internet connection is required for the actual conversion process.

Quick Launch™ may require an internet connection to download missing dependencies during initial setup.
