"""
Tag autocomplete
Shows a small list of already used tags while typing in a comma-separated tag box.
"""

import tkinter as tk
from . import style as S
from typing import Callable, List


class TagAutocomplete:
    """Suggests previously used tags for a tk.Text box that holds comma-separated tags."""

    MAX_SUGGESTIONS = 8

    def __init__(self, text_widget: tk.Text, get_known_tags: Callable[[], List[str]],
                 bg: str = S.DEEP, fg: str = S.TEXT, select_bg: str = S.SELECT):
        self.text = text_widget
        self.get_known_tags = get_known_tags
        self.colors = (bg, fg, select_bg)
        self.popup = None
        self.listbox = None
        self.matches: List[str] = []

        self.text.bind("<KeyRelease>", self._on_key_release, add="+")
        self.text.bind("<Down>", lambda e: self._move(1))
        self.text.bind("<Up>", lambda e: self._move(-1))
        self.text.bind("<Return>", self._on_accept_key)
        self.text.bind("<Tab>", self._on_accept_key)
        self.text.bind("<Escape>", lambda e: self._on_escape())
        self.text.bind("<FocusOut>", lambda e: self.text.after(150, self.hide))

    # Events

    def _on_key_release(self, event):
        if event.keysym in ("Up", "Down", "Return", "Tab", "Escape", "Left", "Right", "Shift_L", "Shift_R"):
            return
        self._update_matches()

    def _on_accept_key(self, event):
        if self.popup is None or not self.matches:
            return None
        index = self.listbox.curselection()
        choice = self.matches[index[0]] if index else self.matches[0]
        self.accept(choice)
        return "break"

    def _on_escape(self):
        if self.popup is not None:
            self.hide()
            return "break"
        return None

    # Logic

    def current_token(self) -> str:
        """Text typed after the last comma, before the cursor."""
        before = self.text.get("1.0", "insert")
        return before.split(",")[-1].lstrip()

    def _update_matches(self):
        token = self.current_token()
        if not token:
            self.hide()
            return
        known = sorted({t.strip() for t in self.get_known_tags() if t and t.strip()}, key=str.lower)
        already = {t.strip().lower() for t in self.text.get("1.0", "insert").split(",")[:-1]}
        lowered = token.lower()
        self.matches = [t for t in known
                        if t.lower().startswith(lowered) and t.lower() != lowered and t.lower() not in already
                        ][:self.MAX_SUGGESTIONS]
        if self.matches:
            self._show()
        else:
            self.hide()

    def accept(self, tag: str):
        """Replace the token being typed by the chosen tag."""
        token = self.current_token()
        start = self.text.index(f"insert-{len(token)}c")  # absolute position, fixed before deleting
        self.text.delete(start, "insert")
        self.text.insert(start, tag + ", ")
        self.hide()

    def _move(self, step: int):
        if self.popup is None or not self.matches:
            return None
        current = self.listbox.curselection()
        index = (current[0] + step) if current else (0 if step > 0 else len(self.matches) - 1)
        index = max(0, min(index, len(self.matches) - 1))
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        return "break"

    # Popup

    def _show(self):
        if self.popup is None:
            self.popup = tk.Toplevel(self.text)
            self.popup.wm_overrideredirect(True)
            bg, fg, sel = self.colors
            self.listbox = tk.Listbox(self.popup, bg=bg, fg=fg, selectbackground=sel,
                                      selectforeground=S.ON_ACCENT, activestyle="none",
                                      highlightthickness=1, highlightbackground=S.BORDER,
                                      borderwidth=0, exportselection=False)
            self.listbox.pack(fill="both", expand=True)
            self.listbox.bind("<ButtonRelease-1>", self._on_click)
        self.listbox.delete(0, tk.END)
        for tag in self.matches:
            self.listbox.insert(tk.END, tag)
        self.listbox.selection_set(0)
        self.listbox.config(height=len(self.matches))

        x = self.text.winfo_rootx()
        y = self.text.winfo_rooty() + self.text.winfo_height() + 2
        self.popup.wm_geometry(f"{self.text.winfo_width()}x{len(self.matches) * 22 + 4}+{x}+{y}")
        self.popup.deiconify()
        self.popup.lift()

    def _on_click(self, event):
        index = self.listbox.nearest(event.y)
        if 0 <= index < len(self.matches):
            self.accept(self.matches[index])
            self.text.focus_set()

    def hide(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None
            self.listbox = None
            self.matches = []
