from __future__ import annotations

import math
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None


MEDIA_EXTENSIONS = {
    ".3g2", ".3gp", ".apng", ".asf", ".avi", ".avif", ".bmp", ".flv",
    ".gif", ".heic", ".jpeg", ".jpg", ".m2ts", ".m4v", ".mkv", ".mov",
    ".mp4", ".mpeg", ".mpg", ".mts", ".ogv", ".png", ".tif", ".tiff",
    ".ts", ".webm", ".webp", ".wmv",
}
STILL_IMAGE_EXTENSIONS = {
    ".avif", ".bmp", ".heic", ".ico", ".jpeg", ".jpg", ".png", ".tif", ".tiff",
    ".webp",
}


class GifConverterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Media Converter")
        self.root.geometry("820x750")
        self.root.minsize(700, 620)

        self.events: queue.Queue[tuple] = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        self.input_paths: list[Path] = []

        output_dir = Path(__file__).resolve().parent.parent / "gif-output"
        self.output_dir = tk.StringVar(value=str(output_dir))
        self.recursive = tk.BooleanVar(value=True)
        self.width = tk.StringVar(value="640")
        self.height = tk.StringVar()
        self.output_format = tk.StringVar(value="GIF")
        self.webp_method = tk.StringVar(value="Quality-based")
        self.webp_quality = tk.StringVar(value="90")
        self.fps = tk.StringVar(value="15")
        self.colors = tk.StringVar(value="256")
        self.dither = tk.StringVar(value="sierra2_4a")
        self.infinite_loop = tk.BooleanVar(value=True)
        self.start_time = tk.StringVar()
        self.duration = tk.StringVar()
        self.overwrite = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Add files or a folder to get started.")

        self._build_ui()
        self.root.after(100, self._process_events)

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        inputs = ttk.LabelFrame(self.root, text="Input files", padding=10)
        inputs.grid(row=0, column=0, sticky="nsew", padx=12, pady=(12, 6))
        inputs.columnconfigure(0, weight=1)
        inputs.rowconfigure(1, weight=1)

        buttons = ttk.Frame(inputs)
        buttons.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.add_files_button = ttk.Button(buttons, text="Add files...", command=self._add_files)
        self.add_files_button.pack(side="left")
        self.add_folder_button = ttk.Button(buttons, text="Add folder...", command=self._add_folder)
        self.add_folder_button.pack(side="left", padx=(6, 0))
        self.remove_button = ttk.Button(buttons, text="Remove selected", command=self._remove_selected)
        self.remove_button.pack(side="left", padx=(6, 0))
        self.clear_button = ttk.Button(buttons, text="Clear list", command=self._clear_inputs)
        self.clear_button.pack(side="left", padx=(6, 0))
        recursive_group = ttk.Frame(buttons)
        recursive_group.pack(side="right")
        ttk.Checkbutton(
            recursive_group, text="Include subfolders", variable=self.recursive,
        ).pack(side="left")
        self._add_help(
            recursive_group,
            "When adding a folder, also search all nested subfolders for media files.",
        ).pack(side="left", padx=(3, 0))

        list_frame = ttk.Frame(inputs)
        list_frame.grid(row=1, column=0, columnspan=2, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.file_list = tk.Listbox(list_frame, selectmode=tk.EXTENDED, height=8)
        self.file_list.grid(row=0, column=0, sticky="nsew")
        if DND_FILES is not None:
            self.file_list.drop_target_register(DND_FILES)
            self.file_list.dnd_bind("<<Drop>>", self._handle_drop)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.file_list.configure(yscrollcommand=scrollbar.set)
        drop_tip = (
            "Tip: Drag and drop media files here, or use Add files..."
            if DND_FILES is not None
            else "Tip: Use Quick Launch or install requirements.txt for drag and drop; otherwise use Add files..."
        )
        ttk.Label(inputs, text=drop_tip, foreground="#555555").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(6, 0),
        )
        self.count_label = ttk.Label(inputs, text="Files: 0")
        self.count_label.grid(row=3, column=0, sticky="w", pady=(2, 0))

        options = ttk.LabelFrame(self.root, text="Conversion settings", padding=10)
        options.grid(row=1, column=0, sticky="nsew", padx=12, pady=6)
        options.columnconfigure(1, weight=1)
        options.columnconfigure(3, weight=1)

        self._label_with_help(
            options, "Output folder",
            "Converted files will be saved here. The folder is created if needed.",
        ).grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(options, textvariable=self.output_dir).grid(
            row=0, column=1, columnspan=3, sticky="ew", padx=8, pady=4,
        )
        self.browse_output_button = ttk.Button(options, text="Browse...", command=self._choose_output)
        self.browse_output_button.grid(row=0, column=4, pady=4)

        self._label_with_help(
            options, "Width (px)",
            "Output width in pixels. Allowed range: 16-4096. The default is 640 px.",
        ).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(options, textvariable=self.width, width=12).grid(
            row=1, column=1, sticky="w", padx=8, pady=4,
        )
        self._label_with_help(
            options, "Height (px)",
            "Output height in pixels (16-4096). Leave blank to preserve the source aspect ratio.",
        ).grid(
            row=1, column=2, sticky="w", pady=4,
        )
        ttk.Entry(options, textvariable=self.height, width=12).grid(
            row=1, column=3, sticky="w", padx=8, pady=4,
        )

        self._label_with_help(
            options, "Frame rate (FPS)",
            "Frames per second in the output. Higher values look smoother but make larger files. Range: 1-60.",
        ).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(options, textvariable=self.fps, width=12).grid(
            row=2, column=1, sticky="w", padx=8, pady=4,
        )
        self.colors_label = self._label_with_help(
            options, "Colors (2-256)",
            "Maximum colors for GIF or palette-optimized WebP. More colors preserve detail but may increase file size.",
        )
        self.colors_label.grid(row=2, column=2, sticky="w", pady=4)
        self.colors_entry = ttk.Entry(options, textvariable=self.colors, width=12)
        self.colors_entry.grid(
            row=2, column=3, sticky="w", padx=8, pady=4,
        )

        self.dither_label = self._label_with_help(
            options, "Dithering",
            "Controls how colors are approximated when the source has more colors than the palette. Try 'none' for a cleaner, smaller result.",
        )
        self.dither_label.grid(row=3, column=0, sticky="w", pady=4)
        self.dither_box = ttk.Combobox(
            options,
            textvariable=self.dither,
            values=("sierra2_4a", "sierra2", "bayer", "floyd_steinberg", "none"),
            state="readonly",
            width=18,
        )
        self.dither_box.grid(row=3, column=1, sticky="w", padx=8, pady=4)
        loop_group = ttk.Frame(options)
        loop_group.grid(row=3, column=2, columnspan=2, sticky="w", pady=4)
        ttk.Checkbutton(loop_group, text="Loop forever", variable=self.infinite_loop).pack(side="left")
        self._add_help(
            loop_group, "Repeat the animation continuously. Uncheck this to play it once.",
        ).pack(side="left", padx=(3, 0))

        self._label_with_help(
            options, "Start time (s)",
            "Optional start position in seconds. Leave blank to start at the beginning. Applies to videos and animations.",
        ).grid(row=4, column=0, sticky="w", pady=4)
        ttk.Entry(options, textvariable=self.start_time, width=12).grid(
            row=4, column=1, sticky="w", padx=8, pady=4,
        )
        self._label_with_help(
            options, "Duration (s)",
            "Optional clip length in seconds for videos and animations. For a still image exported as WebP, this sets its display time (default: 1 second).",
        ).grid(row=4, column=2, sticky="w", pady=4)
        ttk.Entry(options, textvariable=self.duration, width=12).grid(
            row=4, column=3, sticky="w", padx=8, pady=4,
        )

        self._label_with_help(
            options, "Output format",
            "Choose GIF or Animated WebP. Click Formats & methods for a comparison and explanation.",
        ).grid(row=5, column=0, sticky="w", pady=4)
        self.format_box = ttk.Combobox(
            options,
            textvariable=self.output_format,
            values=("GIF", "Animated WebP"),
            state="readonly",
            width=18,
        )
        self.format_box.grid(row=5, column=1, sticky="w", padx=8, pady=4)
        self.format_box.bind("<<ComboboxSelected>>", self._update_format_controls)
        ttk.Button(
            options, text="Formats & methods...", command=self._show_conversion_info,
        ).grid(row=5, column=2, sticky="w", padx=8, pady=4)

        self._label_with_help(
            options, "WebP method",
            "Quality-based keeps full-color detail. Palette optimized applies the selected color limit and dithering before WebP encoding.",
        ).grid(row=6, column=0, sticky="w", pady=4)
        self.webp_method_box = ttk.Combobox(
            options,
            textvariable=self.webp_method,
            values=("Quality-based", "Palette optimized"),
            state="readonly",
            width=18,
        )
        self.webp_method_box.grid(row=6, column=1, sticky="w", padx=8, pady=4)
        self.webp_method_box.bind("<<ComboboxSelected>>", self._update_format_controls)
        self.webp_quality_label = self._label_with_help(
            options, "WebP encoder quality (0-100)",
            "Higher values preserve more detail and create larger files. In palette mode, quality is applied after color reduction; it cannot restore colors removed by the palette.",
        )
        self.webp_quality_label.grid(row=6, column=2, sticky="w", pady=4)
        self.webp_quality_entry = ttk.Entry(options, textvariable=self.webp_quality, width=12)
        self.webp_quality_entry.grid(row=6, column=3, sticky="w", padx=8, pady=4)

        overwrite_group = ttk.Frame(options)
        overwrite_group.grid(row=7, column=0, columnspan=4, sticky="w", pady=(8, 2))
        ttk.Checkbutton(
            overwrite_group, text="Overwrite existing files (otherwise skip)",
            variable=self.overwrite,
        ).pack(side="left")
        self._add_help(
            overwrite_group,
            "If unchecked, existing files are left untouched and skipped. If checked, they are replaced after a successful conversion.",
        ).pack(side="left", padx=(3, 0))
        ttk.Label(
            options,
            text="Supported input formats depend on your FFmpeg build.",
            foreground="#555555",
        ).grid(row=8, column=0, columnspan=5, sticky="w", pady=(6, 0))

        bottom = ttk.Frame(self.root, padding=(12, 6, 12, 12))
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Label(bottom, textvariable=self.status).grid(row=1, column=0, sticky="w")
        self.start_button = ttk.Button(bottom, text="Start conversion", command=self._start)
        self.start_button.grid(row=1, column=1, padx=(8, 0))
        self.cancel_button = ttk.Button(
            bottom, text="Cancel", command=self._cancel, state="disabled",
        )
        self.cancel_button.grid(row=1, column=2, padx=(6, 0))

        log_frame = ttk.LabelFrame(self.root, text="Progress and log", padding=8)
        log_frame.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 12))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.root.rowconfigure(3, weight=1)
        self.log = tk.Text(log_frame, height=7, wrap="word", state="disabled")
        self.log.grid(row=0, column=0, sticky="nsew")
        log_scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        log_scrollbar.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=log_scrollbar.set)
        self._update_format_controls()

    def _update_format_controls(self, _event: tk.Event | None = None) -> None:
        is_gif = self.output_format.get() == "GIF"
        is_webp = self.output_format.get() == "Animated WebP"
        uses_palette = is_gif or (
            is_webp and self.webp_method.get() == "Palette optimized"
        )
        palette_state = "normal" if uses_palette else "disabled"
        self.colors_entry.configure(state=palette_state)
        self.dither_box.configure(state="readonly" if uses_palette else "disabled")
        for label in (self.colors_label, self.dither_label):
            for child in label.winfo_children():
                child.configure(state=palette_state)
        self.webp_method_box.configure(state="readonly" if is_webp else "disabled")
        self.webp_quality_entry.configure(state="normal" if is_webp else "disabled")
        for child in self.webp_quality_label.winfo_children():
            child.configure(state="normal" if is_webp else "disabled")

    def _show_conversion_info(self) -> None:
        messagebox.showinfo(
            "Formats and conversion methods",
            "GIF\n"
            "Uses a two-pass palette conversion to preserve colors as effectively as GIF allows. "
            "GIF is widely supported, including on older platforms, but is limited to 256 colors.\n\n"
            "Animated WebP - Quality-based\n"
            "Encodes full-color frames with libwebp. Increase quality for more detail and larger files. "
            "WebP is often smaller than GIF and can be a good choice for Discord, depending on where it is shared.\n\n"
            "Animated WebP - Palette optimized\n"
            "Generates a palette first, then applies your color and dithering settings before WebP encoding. "
            "The WebP quality setting still applies to encoding the reduced-color frames: higher values can preserve "
            "those palette colors better, but cannot restore colors removed by the palette. Limiting colors may introduce banding.",
            parent=self.root,
        )

    def _add_help(self, parent: tk.Widget, text: str) -> ttk.Label:
        help_label = ttk.Label(parent, text="[?]", cursor="question_arrow", foreground="#175ea8")
        help_label.bind("<Enter>", lambda event: self._show_tooltip(event.widget, text))
        help_label.bind("<Leave>", self._hide_tooltip)
        return help_label

    def _label_with_help(
        self, parent: tk.Widget, label: str, help_text: str,
    ) -> ttk.Frame:
        group = ttk.Frame(parent)
        ttk.Label(group, text=label).pack(side="left")
        self._add_help(group, help_text).pack(side="left", padx=(3, 0))
        return group

    def _show_tooltip(self, widget: tk.Widget, text: str) -> None:
        self._hide_tooltip()
        tooltip = tk.Toplevel(self.root)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{widget.winfo_rootx() + 16}+{widget.winfo_rooty() + 18}")
        label = tk.Label(
            tooltip,
            text=text,
            justify="left",
            wraplength=320,
            background="#fffbe6",
            foreground="#222222",
            relief="solid",
            borderwidth=1,
            padx=8,
            pady=5,
        )
        label.pack()
        self.tooltip = tooltip

    def _hide_tooltip(self, _event: tk.Event | None = None) -> None:
        tooltip = getattr(self, "tooltip", None)
        if tooltip is not None:
            tooltip.destroy()
            self.tooltip = None

    def _add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select files to convert",
            filetypes=(
                ("Media files", " ".join(f"*{ext}" for ext in sorted(MEDIA_EXTENSIONS))),
                ("All files", "*"),
            ),
        )
        self._append_paths(Path(path) for path in paths)

    def _handle_drop(self, event: tk.Event) -> str:
        try:
            paths = self.root.tk.splitlist(event.data)
        except tk.TclError as exc:
            messagebox.showerror("Could not read dropped files", str(exc))
            return "break"

        if not self._append_paths(Path(path) for path in paths):
            self.status.set("No new files were added. Drop media files or use Add files...")
        return "break"

    def _add_folder(self) -> None:
        selected = filedialog.askdirectory(title="Select a folder")
        if not selected:
            return
        folder = Path(selected)
        output = Path(self.output_dir.get()).expanduser()
        try:
            output_resolved = output.resolve()
        except OSError:
            output_resolved = None

        found: list[Path] = []
        if self.recursive.get():
            try:
                for current, dirs, filenames in os.walk(folder, onerror=self._raise_walk_error):
                    current_path = Path(current)
                    if output_resolved is not None:
                        dirs[:] = [
                            name for name in dirs
                            if not self._is_inside(current_path / name, output_resolved)
                        ]
                    found.extend(
                        current_path / name for name in filenames
                        if (current_path / name).suffix.lower() in MEDIA_EXTENSIONS
                    )
            except OSError as exc:
                messagebox.showerror("Could not read folder", str(exc))
                return
        else:
            try:
                found = [
                    path for path in folder.iterdir()
                    if path.is_file() and path.suffix.lower() in MEDIA_EXTENSIONS
                ]
            except OSError as exc:
                messagebox.showerror("Could not read folder", str(exc))
                return

        added = self._append_paths(sorted(found, key=lambda path: str(path).lower()))
        if not added:
            self.status.set("No new supported files were found in the selected folder.")

    @staticmethod
    def _is_inside(path: Path, parent: Path) -> bool:
        try:
            path.resolve().relative_to(parent)
            return True
        except (OSError, ValueError):
            return False

    def _append_paths(self, paths) -> int:
        added = 0
        known = {self._path_key(path) for path in self.input_paths}
        for path in paths:
            try:
                resolved = path.expanduser().resolve()
            except OSError:
                resolved = path.expanduser().absolute()
            key = self._path_key(resolved)
            if resolved.is_file() and key not in known:
                self.input_paths.append(resolved)
                self.file_list.insert(tk.END, str(resolved))
                known.add(key)
                added += 1
        self._update_count()
        if added:
            self.status.set(f"Added {added} file(s).")
        return added

    @staticmethod
    def _raise_walk_error(error: OSError) -> None:
        raise error

    @staticmethod
    def _path_key(path: Path) -> str:
        return os.path.normcase(str(path))

    def _remove_selected(self) -> None:
        for index in reversed(self.file_list.curselection()):
            del self.input_paths[index]
            self.file_list.delete(index)
        self._update_count()

    def _clear_inputs(self) -> None:
        self.input_paths.clear()
        self.file_list.delete(0, tk.END)
        self._update_count()

    def _update_count(self) -> None:
        count = len(self.input_paths)
        self.count_label.configure(text=f"Files: {count}")

    def _choose_output(self) -> None:
        selected = filedialog.askdirectory(
            title="Select the output folder",
            initialdir=self.output_dir.get() or str(Path.cwd()),
            mustexist=False,
        )
        if selected:
            self.output_dir.set(selected)

    def _validate_options(self) -> dict:
        output_format = self.output_format.get()
        if output_format not in ("GIF", "Animated WebP"):
            raise ValueError("Choose GIF or Animated WebP as the output format.")
        webp_method = self.webp_method.get()
        if webp_method not in ("Quality-based", "Palette optimized"):
            raise ValueError("Choose a WebP conversion method.")
        uses_palette = output_format == "GIF" or (
            output_format == "Animated WebP" and webp_method == "Palette optimized"
        )

        try:
            width = int(self.width.get())
            fps = int(self.fps.get())
            colors = int(self.colors.get()) if uses_palette else 256
            webp_quality = int(self.webp_quality.get()) if output_format == "Animated WebP" else 90
            height_text = self.height.get().strip()
            height = int(height_text) if height_text else None
            start_text = self.start_time.get().strip()
            duration_text = self.duration.get().strip()
            start = float(start_text) if start_text else None
            duration = float(duration_text) if duration_text else None
        except ValueError as exc:
            raise ValueError("Enter valid numbers for all numeric settings.") from exc

        if not 16 <= width <= 4096:
            raise ValueError("Width must be between 16 and 4096 pixels.")
        if height is not None and not 16 <= height <= 4096:
            raise ValueError("Height must be blank or between 16 and 4096 pixels.")
        if not 1 <= fps <= 60:
            raise ValueError("Frame rate must be between 1 and 60 FPS.")
        if uses_palette and not 2 <= colors <= 256:
            raise ValueError("Color count must be between 2 and 256.")
        if output_format == "Animated WebP" and not 0 <= webp_quality <= 100:
            raise ValueError("WebP quality must be between 0 and 100.")
        if start is not None and (not math.isfinite(start) or start < 0):
            raise ValueError("Start time cannot be negative.")
        if duration is not None and (not math.isfinite(duration) or duration <= 0):
            raise ValueError("Duration must be greater than zero.")

        output_text = self.output_dir.get().strip()
        if not output_text:
            raise ValueError("Select an output folder.")
        output = Path(output_text).expanduser()
        return {
            "width": width,
            "height": height,
            "format": output_format,
            "webp_method": webp_method,
            "webp_quality": webp_quality,
            "fps": fps,
            "colors": colors,
            "dither": self.dither.get(),
            "infinite_loop": self.infinite_loop.get(),
            "start": start,
            "duration": duration,
            "output": output,
            "overwrite": self.overwrite.get(),
        }

    def _start(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        if not self.input_paths:
            messagebox.showinfo("No input files", "Add at least one file before starting.")
            return

        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            messagebox.showerror(
                "FFmpeg not found",
                "Install FFmpeg and make sure the ffmpeg command is available in your system PATH.",
            )
            return
        try:
            options = self._validate_options()
        except ValueError as exc:
            messagebox.showerror("Invalid settings", str(exc))
            return

        self.cancel_event.clear()
        self.progress.configure(value=0)
        self._set_running(True)
        files = list(self.input_paths)
        self.worker = threading.Thread(
            target=self._convert_batch,
            args=(ffmpeg, files, options),
            daemon=True,
        )
        self.worker.start()

    def _cancel(self) -> None:
        self.cancel_event.set()
        self.cancel_button.configure(state="disabled")
        self.status.set("Cancelling conversion...")

    def _set_running(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        for button in (
            self.add_files_button,
            self.add_folder_button,
            self.remove_button,
            self.clear_button,
            self.browse_output_button,
            self.start_button,
        ):
            button.configure(state=state)
        self.cancel_button.configure(state="normal" if running else "disabled")

    def _convert_batch(self, ffmpeg: str, files: list[Path], options: dict) -> None:
        output_dir: Path = options["output"]
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            output_dir = output_dir.resolve()
        except OSError as exc:
            self.events.put((
                "done", 0, 0, len(files), False,
                f"Could not create the output folder: {exc}",
            ))
            return

        success = 0
        skipped = 0
        failed = 0
        used_names: set[str] = set()
        total = len(files)
        extension = ".gif" if options["format"] == "GIF" else ".webp"
        for index, source in enumerate(files, start=1):
            if self.cancel_event.is_set():
                break

            stem = source.stem
            suffix = 2
            output = output_dir / f"{stem}{extension}"
            while self._path_key(output) in used_names:
                output = output_dir / f"{stem}-{suffix}{extension}"
                suffix += 1
            used_names.add(self._path_key(output))

            if output.exists() and not options["overwrite"]:
                skipped += 1
                self.events.put(("log", f"Skipped (output already exists): {output.name}"))
                self.events.put(("progress", int(index / total * 100), f"Skipped {index}/{total}"))
                continue

            self.events.put(("status", f"Converting {index}/{total}: {source.name}"))
            self.events.put(("log", f"Processing: {source}"))
            try:
                published = False
                with tempfile.TemporaryDirectory(
                    prefix=".media-converter-", dir=output_dir,
                ) as temp_dir:
                    temporary_output = Path(temp_dir) / f"converted{extension}"
                    if options["format"] == "Animated WebP":
                        if options["webp_method"] == "Palette optimized":
                            palette = Path(temp_dir) / "palette.png"
                            commands = [
                                self._palette_command(ffmpeg, source, palette, options),
                                self._webp_palette_command(
                                    ffmpeg, source, palette, temporary_output, options,
                                ),
                            ]
                            stages = ("Generating palette", "Creating palette-optimized WebP")
                        else:
                            commands = [
                                self._webp_command(ffmpeg, source, temporary_output, options),
                            ]
                            stages = ("Creating animated WebP",)
                    else:
                        commands = self._gif_commands(
                            ffmpeg, source, temporary_output, temp_dir, options,
                        )
                        stages = ("Generating palette", "Creating GIF")
                    for stage_index, (command, stage) in enumerate(zip(commands, stages)):
                        self.events.put((
                            "status", f"{stage} {index}/{total}: {source.name}",
                        ))
                        if not self._run_ffmpeg(
                            command,
                            index,
                            total,
                            75 if stage_index == len(commands) - 1 else 25,
                        ):
                            break
                    if self.cancel_event.is_set():
                        break
                    if not options["overwrite"] and output.exists():
                        skipped += 1
                        self.events.put((
                            "log", f"Skipped (output already exists): {output.name}",
                        ))
                    else:
                        os.replace(temporary_output, output)
                        published = True
                if not published:
                    self.events.put((
                        "progress", int(index / total * 100), f"Skipped {index}/{total}",
                    ))
                    continue
                success += 1
                self.events.put(("log", f"Done: {output}"))
            except (OSError, RuntimeError) as exc:
                failed += 1
                self.events.put(("log", f"ERROR converting {source.name}: {exc}"))
            self.events.put(("progress", int(index / total * 100), f"Completed {index}/{total}"))

        cancelled = self.cancel_event.is_set()
        summary = f"Done: {success}, skipped: {skipped}, failed: {failed}"
        if cancelled:
            summary = f"Conversion cancelled. {summary}"
        self.events.put(("done", success, skipped, failed, cancelled, summary))

    def _timing_args(self, source: Path, options: dict) -> list[str]:
        is_still_image = self._is_still_image(source)
        args: list[str] = []
        if not is_still_image and options["start"] is not None:
            args.extend(("-ss", str(options["start"])))
        args.extend(("-i", str(source)))
        if not is_still_image and options["duration"] is not None:
            args.extend(("-t", str(options["duration"])))
        return args

    def _scale_filter(self, options: dict) -> str:
        height = str(options["height"]) if options["height"] is not None else "-1"
        return f"scale={options['width']}:{height}:flags=lanczos"

    @staticmethod
    def _is_still_image(source: Path) -> bool:
        if source.suffix.lower() not in STILL_IMAGE_EXTENSIONS:
            return False
        if source.suffix.lower() != ".webp":
            return True

        with source.open("rb") as webp_file:
            if webp_file.read(12)[8:12] != b"WEBP":
                return True
            while True:
                chunk_header = webp_file.read(8)
                if len(chunk_header) < 8:
                    return True
                chunk_type = chunk_header[:4]
                chunk_size = int.from_bytes(chunk_header[4:], "little")
                if chunk_type == b"ANIM":
                    return False
                webp_file.seek(chunk_size + chunk_size % 2, os.SEEK_CUR)

    def _fps_filter(self, source: Path, fps: int) -> str:
        return "" if self._is_still_image(source) else f"fps={fps},"

    def _palette_command(
        self, ffmpeg: str, source: Path, palette: Path, options: dict,
    ) -> list[str]:
        video_filter = (
            f"{self._fps_filter(source, options['fps'])}{self._scale_filter(options)},"
            f"palettegen=max_colors={options['colors']}:stats_mode=full"
        )
        return [
            ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostats", "-y",
            *self._timing_args(source, options), "-vf", video_filter, str(palette),
        ]

    def _gif_commands(
        self, ffmpeg: str, source: Path, output: Path, temp_dir: str, options: dict,
    ) -> list[list[str]]:
        palette = Path(temp_dir) / "palette.png"
        filters = (
            f"[0:v]{self._fps_filter(source, options['fps'])}"
            f"{self._scale_filter(options)}[video];"
            f"[video][1:v]paletteuse=dither={options['dither']}"
        )
        return [
            self._palette_command(ffmpeg, source, palette, options),
            [
                ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostats",
                "-y" if options["overwrite"] else "-n",
                *self._timing_args(source, options),
                "-i", str(palette), "-filter_complex", filters,
                "-loop", "0" if options["infinite_loop"] else "-1",
                str(output),
            ],
        ]

    def _webp_command(
        self, ffmpeg: str, source: Path, output: Path, options: dict,
    ) -> list[str]:
        is_still_image = self._is_still_image(source)
        if is_still_image:
            input_args = [
                *self._timing_args(source, options),
                "-t", str(options["duration"] or 1),
            ]
            video_filter = (
                f"loop=loop=-1:size=1:start=0,fps={options['fps']},"
                f"{self._scale_filter(options)}"
            )
        else:
            input_args = self._timing_args(source, options)
            video_filter = (
                f"{self._fps_filter(source, options['fps'])}{self._scale_filter(options)}"
            )
        return [
            ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostats",
            "-y" if options["overwrite"] else "-n",
            *input_args,
            "-vf", video_filter,
            "-c:v", "libwebp", "-quality", str(options["webp_quality"]), "-an",
            "-loop", "0" if options["infinite_loop"] else "1",
            str(output),
        ]

    def _webp_palette_command(
        self, ffmpeg: str, source: Path, palette: Path, output: Path, options: dict,
    ) -> list[str]:
        is_still_image = self._is_still_image(source)
        input_args: list[str] = []
        if not is_still_image and options["start"] is not None:
            input_args.extend(("-ss", str(options["start"])))
        input_args.extend(("-i", str(source), "-i", str(palette)))

        if is_still_image:
            video_filter = (
                f"loop=loop=-1:size=1:start=0,fps={options['fps']},"
                f"{self._scale_filter(options)}"
            )
        else:
            video_filter = (
                f"{self._fps_filter(source, options['fps'])}{self._scale_filter(options)}"
            )
        filters = (
            f"[0:v]{video_filter}[video];"
            f"[video][1:v]paletteuse=dither={options['dither']}[output]"
        )
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostats",
            "-y" if options["overwrite"] else "-n",
            *input_args, "-filter_complex", filters, "-map", "[output]",
            "-c:v", "libwebp", "-quality", str(options["webp_quality"]), "-an",
            "-loop", "0" if options["infinite_loop"] else "1",
        ]
        if is_still_image:
            command.extend(("-t", str(options["duration"] or 1)))
        elif options["duration"] is not None:
            command.extend(("-t", str(options["duration"])))
        command.append(str(output))
        return command

    def _run_ffmpeg(
        self,
        command: list[str],
        index: int,
        total: int,
        stage_progress: int,
    ) -> bool:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
            )
        except OSError as exc:
            raise RuntimeError(f"Could not start FFmpeg: {exc}") from exc

        stderr_lines: list[str] = []

        def read_stderr() -> None:
            if process.stderr is None:
                return
            for line in process.stderr:
                stderr_lines.append(line.rstrip())

        reader = threading.Thread(target=read_stderr, daemon=True)
        reader.start()
        while process.poll() is None:
            if self.cancel_event.wait(0.1):
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                reader.join(timeout=1)
                return False
            overall = int(((index - 1) + stage_progress / 100) / total * 100)
            self.events.put(("progress", overall))

        reader.join()
        if process.returncode != 0:
            details = "\n".join(stderr_lines[-12:]).strip()
            raise RuntimeError(details or f"FFmpeg exited with code {process.returncode}.")
        return True

    def _process_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "log":
                    self._append_log(event[1])
                elif kind == "status":
                    self.status.set(event[1])
                elif kind == "progress":
                    self.progress.configure(value=event[1])
                    if len(event) > 2:
                        self.status.set(event[2])
                elif kind == "done":
                    success, skipped, failed, cancelled, summary = event[1:]
                    self._set_running(False)
                    self.status.set(summary)
                    self._append_log(summary)
                    if not cancelled and failed == 0:
                        self.progress.configure(value=100)
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)

    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert(tk.END, text + "\n")
        self.log.see(tk.END)
        self.log.configure(state="disabled")


def main() -> None:
    root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    GifConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
