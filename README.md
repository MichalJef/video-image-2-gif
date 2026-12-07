# GIF Converter

A cross-platform graphical application for converting videos and images into GIFs using **FFmpeg**.

The conversion process uses a two-pass approach with optimized palette generation, ensuring better color accuracy and output quality.

## Requirements

* **Python 3.10+**
* **FFmpeg** available as `ffmpeg` in the system `PATH`
* **Tkinter** (usually included with Python on Windows; may require a separate installation on Linux)

## Launching

### Manual Launch

**Windows:**

```powershell
python gif_converter.py
```

**Linux:**

```bash
python3 gif_converter.py
```

### Quick Launch™

For a hassle-free setup, use the included launch scripts. They automatically check for required dependencies, install missing components where possible, and launch the application.

**Windows:**

Run `WINDOWS-quick-launch.bat`

**Linux:**

Run `LINUX-quick-launch.sh`

Make the Linux script executable before the first launch:

```bash
chmod +x LINUX-quick-launch.sh
```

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
* Configurable output width, optional height, FPS, color count, and dithering.
* Exact output dimensions when both width and height are specified. Aspect ratio is automatically preserved when height is left empty.
* Optional start time and duration for video and animation clips.
* Infinite GIF looping.
* Custom output directory, conversion progress, logging, and cancellation.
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