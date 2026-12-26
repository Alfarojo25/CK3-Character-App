"""
Shared look for all windows: palette, fonts and window background.
Every color used by the interface comes from here, so the dark and light
themes change the whole app. Call apply(theme_name) once, before any window.
Widgets created before apply() keep their colors until the app restarts.
"""

import tkinter.font as tkfont

DARK = {
    "PANEL": "#1f2227",        # window and panel background
    "DEEP": "#16181c",         # text boxes, lists
    "CARD": "#2a2e36",         # cards and frames inside windows
    "BUTTON": "#363c48",
    "BUTTON_HOVER": "#434b5c",
    "BORDER": "#3a3f49",
    "TEXT": "#e6e9ef",
    "TEXT_2": "#b8bfcc",       # secondary text
    "MUTED": "#8b94a3",
    "ACCENT": "#4f8cff",
    "ACCENT_HOVER": "#3a74e0",
    "SELECT": "#2d4a7a",
    "LINK": "#7fb0ff",
    "LINK_HOVER": "#b5d1ff",
    "ERROR": "#ef5350",
    "SUCCESS": "#66bb6a",
    "ON_ACCENT": "#ffffff",    # text on blue buttons
}

LIGHT = {
    "PANEL": "#dfe3ea",
    "DEEP": "#f3f5f8",
    "CARD": "#e8ebf0",
    "BUTTON": "#c9ced8",
    "BUTTON_HOVER": "#b7beca",
    "BORDER": "#a9b0bd",
    "TEXT": "#1b1e24",
    "TEXT_2": "#3d4452",
    "MUTED": "#566071",
    "ACCENT": "#2f6fe0",
    "ACCENT_HOVER": "#1f5bc4",
    "SELECT": "#c4d8f7",
    "LINK": "#1a5fc8",
    "LINK_HOVER": "#0f4aa6",
    "ERROR": "#c62828",
    "SUCCESS": "#2e7d32",
    "ON_ACCENT": "#ffffff",
}

# Current palette (module attributes: code reads style.PANEL, etc. at call time)
PANEL = DARK["PANEL"]
DEEP = DARK["DEEP"]
CARD = DARK["CARD"]
BUTTON = DARK["BUTTON"]
BUTTON_HOVER = DARK["BUTTON_HOVER"]
BORDER = DARK["BORDER"]
TEXT = DARK["TEXT"]
TEXT_2 = DARK["TEXT_2"]
MUTED = DARK["MUTED"]
ACCENT = DARK["ACCENT"]
ACCENT_HOVER = DARK["ACCENT_HOVER"]
SELECT = DARK["SELECT"]
LINK = DARK["LINK"]
LINK_HOVER = DARK["LINK_HOVER"]
ERROR = DARK["ERROR"]
SUCCESS = DARK["SUCCESS"]
ON_ACCENT = DARK["ON_ACCENT"]


def apply(theme_name: str = "dark") -> None:
    """Switch the palette to 'dark' or 'light'. Call before creating windows."""
    palette = LIGHT if theme_name == "light" else DARK
    globals().update({k: v for k, v in palette.items()})


def ui_font(size: int = 10, style: str = None) -> tuple:
    """Font tuple using the app's font family (no fixed font names)."""
    family = tkfont.nametofont("TkDefaultFont").actual("family")
    return (family, size, style) if style else (family, size)


def style_window(window, bg: str = None):
    """Apply the theme background to a window (Toplevel)."""
    window.configure(bg=bg or PANEL)
