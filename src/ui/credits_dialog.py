"""
Credits Dialog
Shows credits and links to original projects and authors.
"""

import tkinter as tk
import tkinter.font as tkfont
import webbrowser

from version import __version__
from .style import ui_font, style_window

# Dark palette (same as the main window)
BG = "#1f2227"        # dialog background
CARD = "#2a2e36"      # section cards
BORDER = "#3a3f49"
TEXT = "#e6e9ef"
MUTED = "#8b94a3"
ACCENT = "#4f8cff"
LINK = "#7fb0ff"
LINK_HOVER = "#b5d1ff"


class CreditsDialog(tk.Toplevel):
    """Dialog showing credits and project links."""

    def __init__(self, parent):
        super().__init__(parent)
        style_window(self)
        self.configure(bg=BG)

        self.title("Credits")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.setup_ui()

        # Size to content, then center on parent
        self.update_idletasks()
        width = max(self.winfo_reqwidth(), 560)
        height = self.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

        self.bind("<Escape>", lambda e: self.destroy())

    # Layout helpers

    def _card(self, title: str) -> tk.Frame:
        """A rounded-looking section: accent title on a card background."""
        outer = tk.Frame(self.body, bg=BG)
        outer.pack(fill="x", pady=(0, 12))
        card = tk.Frame(outer, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x")
        tk.Label(card, text=title, bg=CARD, fg=ACCENT,
                 font=(self.family, 10, "bold"), anchor="w").pack(fill="x", padx=16, pady=(12, 4))
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=16, pady=(0, 14))
        return inner

    def _text(self, parent, text: str, muted: bool = False, italic: bool = False, size: int = 10):
        style = "italic" if italic else "normal"
        tk.Label(parent, text=text, bg=parent.cget("bg"), fg=MUTED if muted else TEXT,
                 font=(self.family, size, style), anchor="w", justify="left",
                 wraplength=500).pack(fill="x", pady=1)

    def create_link(self, parent, text, url):
        """Create a clickable link label."""
        link = tk.Label(parent, text=text, bg=parent.cget("bg"), fg=LINK,
                        cursor="hand2", font=(self.family, 10, "underline"), anchor="w")
        link.pack(fill="x", pady=2)
        link.bind("<Button-1>", lambda e: webbrowser.open(url))
        link.bind("<Enter>", lambda e: link.config(fg=LINK_HOVER))
        link.bind("<Leave>", lambda e: link.config(fg=LINK))

    # UI

    def setup_ui(self):
        """Setup UI components."""
        # Real font family of the app (Tk font tuples need a family name, not a named font)
        self.family = tkfont.nametofont("TkDefaultFont").actual("family")

        self.body = tk.Frame(self, bg=BG, padx=24, pady=20)
        self.body.pack(fill="both", expand=True)

        # Header
        header = tk.Frame(self.body, bg=BG)
        header.pack(fill="x", pady=(0, 18))
        tk.Frame(header, bg=ACCENT, width=4).pack(side="left", fill="y", padx=(0, 12))
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left", fill="x")
        tk.Label(titles, text="CK3 Character & CoA Manager", bg=BG, fg=TEXT,
                 font=(self.family, 16, "bold"), anchor="w").pack(fill="x")
        tk.Label(titles, text=f"Version {__version__}", bg=BG, fg=MUTED,
                 font=(self.family, 10), anchor="w").pack(fill="x")

        # Developed by
        dev = self._card("Developed by")
        self._text(dev, "Alfarojo", size=11)
        self.create_link(dev, "GitHub: https://github.com/Alfarojo25",
                         "https://github.com/Alfarojo25")

        # Based on: CK3-Character-Gallery
        gallery = self._card("Based on: CK3-Character-Gallery")
        self._text(gallery, "by huangfanglong", muted=True, italic=True)
        self._text(gallery, "Character gallery management system and portrait handling")
        self.create_link(gallery, "GitHub: https://github.com/huangfanglong/CK3-Character-Gallery",
                         "https://github.com/huangfanglong/CK3-Character-Gallery")
        self.create_link(gallery, "Reddit: CK3 local character warehouse",
                         "https://www.reddit.com/r/CKTinder/comments/1offc3u/ck3_local_character_warehouse/")

        # Based on: CK3-DNA-Duplicator
        dna = self._card("Based on: CK3-DNA-Duplicator")
        self._text(dna, "by Deticaru", muted=True, italic=True)
        self._text(dna, "DNA duplication functionality and validation system")
        self.create_link(dna, "GitHub: https://github.com/Deticaru/CK3-DNA-Duplicator",
                         "https://github.com/Deticaru/CK3-DNA-Duplicator")
        self.create_link(dna, "Reddit: For DNA enthusiasts",
                         "https://www.reddit.com/r/CKTinder/comments/1ob8yzr/for_dna_enthusiasts/")

        # What this project adds
        adds = self._card("This project adds")
        for feature in [
            "Unified application combining both tools",
            "Multiple database system",
            "Coat of Arms support",
            "Cross-database item movement",
            "Menu system and improved UI",
            "Multi-language support (12 languages)",
            "Improved workflows and features",
        ]:
            self._text(adds, f"\u2713  {feature}")

        # Thanks + close
        tk.Label(self.body, text="Special thanks to the original creators\nand the CK3 modding community!",
                 bg=BG, fg=MUTED, font=(self.family, 9, "italic"), justify="center").pack(pady=(4, 16))

        footer = tk.Frame(self.body, bg=BG)
        footer.pack(fill="x")
        close = tk.Button(footer, text="Close", command=self.destroy, bg=ACCENT, fg="#ffffff",
                          activebackground="#3a74e0", activeforeground="#ffffff",
                          relief="flat", bd=0, padx=28, pady=7, cursor="hand2",
                          font=(self.family, 10, "bold"))
        close.pack(side="right")
