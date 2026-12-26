"""
Shared look for all windows: palette, fonts and window background.
Keeps every dialog on the same dark theme as the main window.
"""

import tkinter.font as tkfont

# Dark palette (same values as utils/theme_manager.py)
PANEL = "#1f2227"       # window and panel background
DEEP = "#16181c"        # text boxes, lists
CARD = "#2a2e36"        # cards and frames inside windows
BUTTON = "#363c48"
BUTTON_HOVER = "#434b5c"
BORDER = "#3a3f49"
TEXT = "#e6e9ef"
MUTED = "#8b94a3"
ACCENT = "#4f8cff"
ACCENT_HOVER = "#3a74e0"
SELECT = "#2d4a7a"
LINK = "#7fb0ff"
ERROR = "#ef5350"
SUCCESS = "#66bb6a"


def ui_font(size: int = 10, style: str = None) -> tuple:
    """Font tuple using the app's font family (no fixed font names)."""
    family = tkfont.nametofont("TkDefaultFont").actual("family")
    return (family, size, style) if style else (family, size)


def style_window(window, bg: str = PANEL):
    """Apply the dark background to a window (Toplevel)."""
    window.configure(bg=bg)
