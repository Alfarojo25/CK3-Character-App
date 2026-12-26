"""
Animated GIF and WebM portraits: frame loading, WebM preview (needs ffmpeg) and Tk animation.
"""

import hashlib
import os
import shutil
import subprocess

from PIL import Image, ImageSequence, ImageTk

MAX_FRAMES = 120


def is_gif(path: str) -> bool:
    return os.path.splitext(path)[1].lower() == ".gif"


def is_webm(path: str) -> bool:
    return os.path.splitext(path)[1].lower() == ".webm"


def webm_poster(path: str, cache_dir: str):
    """Return the path of a PNG with the first frame of a WebM, or None if ffmpeg is missing or fails."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha1(f"{os.path.abspath(path)}{os.path.getmtime(path)}".encode("utf-8")).hexdigest()
    out = os.path.join(cache_dir, key + ".png")
    if not os.path.exists(out):
        try:
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", path, "-frames:v", "1", out],
                           check=True, timeout=30, capture_output=True)
        except (subprocess.SubprocessError, OSError):
            return None
    return out if os.path.exists(out) else None


def prepare_frames(img: Image.Image, box: int):
    """
    Return (photos, durations_ms, (w, h)) for a still image or an animated GIF,
    scaled to fit a box x box square and keeping its proportions.
    """
    scale = min(box / img.width, box / img.height)
    w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
    photos, durations = [], []
    for frame in ImageSequence.Iterator(img):
        if len(photos) >= MAX_FRAMES:
            break
        rgba = frame.convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
        photos.append(ImageTk.PhotoImage(rgba))
        durations.append(max(20, int(frame.info.get("duration", 100))))
    return photos, durations, (w, h)


def start_animation(widget, photos, durations, show):
    """Cycle through the frames on a widget. show(photo) is called for each frame."""
    stop_animation(widget)
    if len(photos) < 2:
        show(photos[0])
        return
    state = {"i": 0, "job": None}
    widget._anim_state = state

    def step():
        try:
            if not widget.winfo_exists():
                return
            show(photos[state["i"]])
            delay = durations[state["i"]]
            state["i"] = (state["i"] + 1) % len(photos)
            state["job"] = widget.after(delay, step)
        except Exception:
            return

    step()


def stop_animation(widget):
    state = getattr(widget, "_anim_state", None)
    if state and state.get("job"):
        try:
            widget.after_cancel(state["job"])
        except Exception:
            pass
    widget._anim_state = None
