"""
Main Application Window
Unified CK3 Character Manager with Gallery and DNA Duplicator.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageGrab
import os
import sys
import subprocess
import shutil
import webbrowser

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import GalleryManager, duplicate_dna, validate_dna, DatabaseManager, CoAManager
from utils import (
    copy_to_clipboard, crop_image, save_full_image,
    get_config, get_i18n, t, 
    setup_logging, get_logger
)
from utils.theme_manager import ThemeManager
from utils import media
from core.dna_codec import decode_dna, encode_dna
from utils.auto_backup import AutoBackupManager
from ui.image_cropper import ImageCropper
from ui.tag_autocomplete import TagAutocomplete
from utils.i18n import t
from paths import DEFAULT_DB_DIR
from ui.database_dialogs import (
    CreateDatabaseDialog, SelectDatabaseDialog, 
    MoveItemsDialog, DatabaseInfoDialog
)
from ui.credits_dialog import CreditsDialog
from . import style as S
from .style import ui_font, style_window

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Default database folder: "databases" next to the application
PROJECT_DB_DIR = str(DEFAULT_DB_DIR)


BUG_REPORT_URL = "https://github.com/Alfarojo25/CK3-Character-App/issues"
REDDIT_URL = "https://www.reddit.com/user/Different-Sky-3325/"
DNA_SEARCH_URL = "https://www.reddit.com/r/CKTinder/"
AUTOSAVE_DELAY_MS = 1200  # save this long after the last change


class CK3CharacterApp(tk.Tk):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        
        logger.info("Initializing CK3 Character Manager")
        
        # Setup Tkinter error reporting
        self.report_callback_exception = self.handle_tk_exception
        
        # Initialize configuration and i18n first
        self.app_config = get_config()
        self.i18n = get_i18n()
        
        # Initialize theme manager
        theme_name = self.app_config.get("theme", "dark")
        self.theme_manager = ThemeManager(theme_name)
        S.apply(theme_name)
        logger.info(f"Theme set to: {theme_name}")
        
        # Set language from config
        lang_code = self.app_config.get("language", "en")
        if lang_code in [lang['code'] for lang in self.i18n.get_available_languages()]:
            self.i18n.set_language(lang_code)
            logger.info(f"Language set to: {lang_code}")
        else:
            logger.warning(f"Language {lang_code} not available, using default")
        
        # Set window title using translation
        self.title(self.i18n.t("app_title"))
        self.geometry("1600x900")
        self.after(200, self._dark_title_bar)
        self.minsize(1180, 760)
        
        # Apply theme colors (see _apply_style_config)
        self._apply_style_config()

        self.option_add("*Menu.borderWidth", 0)
        
        # Fonts: one family for the whole interface
        from tkinter import font as tkfont
        families = set(tkfont.families(self))
        self.ui_family = next((f for f in ["Segoe UI", "Noto Sans", "Ubuntu", "Cantarell",
                                           "DejaVu Sans", "Helvetica", "Arial"] if f in families), "Helvetica")
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                     "TkCaptionFont", "TkSmallCaptionFont", "TkTooltipFont"):
            tkfont.nametofont(name).configure(family=self.ui_family, size=10)
        mono = next((f for f in ["Consolas", "DejaVu Sans Mono", "Liberation Mono", "Courier New"]
                     if f in families), None)
        if mono:
            tkfont.nametofont("TkFixedFont").configure(family=mono, size=10)
        
        # Get database directory from config or ask
        # If the configured folder is missing, use the project's own databases folder.
        # The change is made without a dialog, so the window never closes at startup.
        db_dir = self.app_config.get("database_directory", PROJECT_DB_DIR)
        if not os.path.isdir(db_dir):
            logger.info(f"Configured database folder not found, using {PROJECT_DB_DIR}")
            db_dir = PROJECT_DB_DIR
            self.app_config.set("database_directory", db_dir)
        
        logger.info(f"Using database directory: {db_dir}")
        
        # Initialize database manager first
        self.db_manager = DatabaseManager(base_dir=db_dir)
        
        # Get current database name from config or use db_manager's current
        db_name = self.app_config.get("current_database_name")
        if not db_name:
            # Fallback to db_manager's current database
            db_name = self.db_manager.get_current_database("character")
        
        # Initialize managers with current database name
        self.current_db_name = db_name
        self.gallery_manager = GalleryManager(base_dir=db_dir, db_name=db_name)
        self.coa_manager = CoAManager(base_dir=db_dir, db_name=db_name)
        
        # Save current database name to config
        self.app_config.set("current_database_name", db_name)
        
        # Initialize auto backup manager
        backup_dir = os.path.join(db_dir, "backups")
        auto_backup_enabled = self.app_config.get("auto_backup_enabled", True)
        auto_backup_interval = self.app_config.get("auto_backup_interval", "10min")
        auto_backup_max = self.app_config.get("auto_backup_max_count", 10)
        
        # Backup the entire database folder (Database_Default) which contains both character_data and coa_data
        backup_source_dir = self.gallery_manager.db_folder
        
        self.auto_backup_manager = AutoBackupManager(
            db_directory=backup_source_dir,
            backup_directory=backup_dir,
            interval=auto_backup_interval if auto_backup_enabled else "disabled",
            max_backups=auto_backup_max,
            db_name=db_name
        )
        
        # Start auto backup if enabled
        if auto_backup_enabled:
            self.auto_backup_manager.start()
            logger.info("Auto backup started")
        
        # Current state
        self.current_mode = "character"  # "character" or "coa"
        self.current_gallery_name = None
        self.current_character = None
        self.current_coa = None
        self.dirty = False
        self._autosave_job = None
        
        # UI components
        self.portrait_photo = None
        self.portrait_image_id = None
        
        # Create all widgets (menu bar and panels)
        self._build_interface()
        
        # Load first gallery
        galleries = self.gallery_manager.get_gallery_names()
        if galleries:
            self.current_gallery_name = galleries[0]
            self.gallery_var.set(galleries[0])
            self.load_gallery(galleries[0])
        
        # Setup hotkeys
        self.setup_hotkeys()
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def _build_interface(self):
        """Create every widget (menu bar and panels). Used at start and after a language change."""
        self.setup_menu_bar()
        self.setup_ui()
        mode_name = "Character" if self.current_mode == "character" else "CoA"
        self.title(t("mw_window_title", mode=mode_name, db=self.current_db_name))

    def _rebuild_interface(self):
        """Rebuild the window in the current language, keeping the open gallery and item."""
        self._flush_autosave()
        mode = self.current_mode
        gallery = self.current_gallery_name
        if mode == "character":
            item_name = (self.current_character or {}).get("name")
        else:
            item_name = (self.current_coa or {}).get("id")
        for widget in self.winfo_children():
            widget.destroy()
        self.portrait_photo = None
        self.portrait_image_id = None
        self._build_interface()
        if not gallery:
            return
        names = (self.gallery_manager.get_gallery_names() if mode == "character"
                 else self.coa_manager.get_gallery_names())
        if gallery not in names:
            return
        self.gallery_var.set(gallery)
        self.load_gallery(gallery)
        if item_name:
            for index in range(self.char_listbox.size()):
                if self._row_name(index) == item_name:
                    self.char_listbox.selection_clear(0, tk.END)
                    self.char_listbox.selection_set(index)
                    self.char_listbox.see(index)
                    self.on_character_select()
                    break

    def switch_database_directory(self, new_dir: str):
        """Use another database folder now, without restarting."""
        self._flush_autosave()
        self.auto_backup_manager.stop()
        db_manager = DatabaseManager(base_dir=new_dir)
        db_name = self.app_config.get("current_database_name")
        if not db_name or db_name not in db_manager.config.get("databases", {}):
            db_name = db_manager.get_current_database("character")
        self.db_manager = db_manager
        self.current_db_name = db_name
        self.gallery_manager = GalleryManager(base_dir=new_dir, db_name=db_name)
        self.coa_manager = CoAManager(base_dir=new_dir, db_name=db_name)
        self.app_config.set("database_directory", new_dir)
        self.app_config.set("current_database_name", db_name)
        self.app_config.save()
        enabled = self.app_config.get("auto_backup_enabled", True)
        self.auto_backup_manager = AutoBackupManager(
            db_directory=self.gallery_manager.db_folder,
            backup_directory=os.path.join(new_dir, "backups"),
            interval=self.app_config.get("auto_backup_interval", "10min") if enabled else "disabled",
            max_backups=self.app_config.get("auto_backup_max_count", 10),
            db_name=db_name)
        if enabled:
            self.auto_backup_manager.start()
        self.current_gallery_name = None
        self.current_character = None
        self.current_coa = None
        self.dirty = False
        self._rebuild_interface()
        galleries = (self.gallery_manager.get_gallery_names() if self.current_mode == "character"
                     else self.coa_manager.get_gallery_names())
        if galleries and not self.current_gallery_name:
            self.current_gallery_name = galleries[0]
            self.gallery_var.set(galleries[0])
            self.load_gallery(galleries[0])
        logger.info(f"Database folder changed to: {new_dir}")

    def switch_theme(self, theme_name: str):
        """Change the theme now: every open window is recoloured, no restart needed."""
        old = {k: getattr(S, k) for k in S.DARK}
        self.theme_manager.set_theme(theme_name)
        S.apply(theme_name)
        new = {k: getattr(S, k) for k in S.DARK}
        mapping = {old[k].lower(): new[k] for k in old}
        self._apply_style_config()
        self._recolor_widgets(self, mapping)
        self.update_idletasks()

    def _recolor_widgets(self, widget, mapping: dict):
        """Replace old palette colours by the new ones in a widget and all its children."""
        colour_options = ("background", "foreground", "activebackground", "activeforeground",
                          "highlightbackground", "highlightcolor", "insertbackground",
                          "selectbackground", "selectforeground", "disabledforeground",
                          "readonlybackground", "selectcolor", "troughcolor")
        for option in colour_options:
            try:
                value = str(widget.cget(option)).lower()
            except tk.TclError:
                continue  # this widget has no such option (for example ttk widgets)
            if value in mapping:
                try:
                    widget.configure(**{option: mapping[value]})
                except tk.TclError:
                    pass
        for child in widget.winfo_children():
            self._recolor_widgets(child, mapping)

    def _apply_style_config(self):
        """Apply the current theme to ttk styles, plain Tk widgets and the window."""
        # Apply theme colors
        theme = self.theme_manager.get_theme()
        self.configure(bg=theme.get_color("bg_secondary"))
        
        # Menus and the dropdown lists use the theme colours too
        menu_opts = {
            "*Menu.background": "menu_bg", "*Menu.foreground": "menu_fg",
            "*Menu.activeBackground": "menu_select_bg", "*Menu.activeForeground": "menu_select_fg",
            "*TCombobox*Listbox.background": "entry_bg", "*TCombobox*Listbox.foreground": "entry_fg",
            "*TCombobox*Listbox.selectBackground": "listbox_select_bg",
            "*TCombobox*Listbox.selectForeground": "listbox_select_fg",
        }
        # Plain widgets (text boxes, lists) get the same soft border colour and accent focus
        self.option_add("*Text.highlightBackground", theme.get_color("border"))
        self.option_add("*Text.highlightColor", theme.get_color("accent_primary"))
        self.option_add("*Listbox.highlightBackground", theme.get_color("border"))
        self.option_add("*Listbox.highlightColor", theme.get_color("accent_primary"))
        for option, color in menu_opts.items():
            self.option_add(option, theme.get_color(color))
        # Plain Tk widgets (labels, buttons, entries...) take the palette too, so light and dark both work
        plain_opts = {
            "*Label.background": S.PANEL, "*Label.foreground": S.TEXT,
            "*Frame.background": S.PANEL,
            "*Button.background": S.BUTTON, "*Button.foreground": S.TEXT,
            "*Button.activeBackground": S.BUTTON_HOVER, "*Button.activeForeground": S.TEXT,
            "*Radiobutton.background": S.PANEL, "*Radiobutton.foreground": S.TEXT,
            "*Radiobutton.activeBackground": S.PANEL, "*Radiobutton.selectColor": S.DEEP,
            "*Menubutton.background": S.BUTTON, "*Menubutton.foreground": S.TEXT,
            "*Entry.background": S.DEEP, "*Entry.foreground": S.TEXT, "*Entry.insertBackground": S.TEXT,
            "*Listbox.background": S.DEEP, "*Listbox.foreground": S.TEXT,
            "*Text.background": S.DEEP, "*Text.foreground": S.TEXT, "*Text.insertBackground": S.TEXT,
        }
        for option, value in plain_opts.items():
            self.option_add(option, value)

        # Configure ttk styles
        style = ttk.Style(self)
        style.theme_use("clam")  # clam honours the colours below on Windows and Linux
        style_config = self.theme_manager.get_style_config()
        for widget_style, config in style_config.items():
            if "configure" in config:
                style.configure(widget_style, **config["configure"])
            if "map" in config:
                style.map(widget_style, **config["map"])
        
        self._dark_title_bar()

    def handle_tk_exception(self, exc_type, exc_value, exc_traceback):
        """Handle Tkinter exceptions and log them."""
        import traceback
        logger.error("Tkinter exception occurred:")
        logger.error(''.join(traceback.format_exception(exc_type, exc_value, exc_traceback)))
        
        # Show error to user
        error_msg = f"{exc_type.__name__}: {exc_value}"
        messagebox.showerror(t("error"), t("mw_error_generic", error=error_msg))
    
    def _dark_title_bar(self):
        """Windows only: paint the title bar dark to match the app."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            dark = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
            color = ctypes.c_int(0x001C1816)  # BGR of #16181c
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
        except Exception:
            pass

    def _add_menu_button(self, bar, label, menu):
        """Add a dark menu-bar button that opens the given dropdown menu under it."""
        colors = self.theme_manager.get_theme()
        btn = tk.Button(
            bar, text=label, bd=0, relief="flat", padx=10, pady=4, cursor="hand2",
            bg=colors.get_color("bg_secondary"), fg=colors.get_color("fg_primary"),
            activebackground=colors.get_color("bg_tertiary"),
            activeforeground=colors.get_color("fg_primary"),
            font=ui_font(10),
            command=lambda: self._post_menu(btn, menu),
        )
        btn.pack(side="left")
        return btn

    def _ask_text(self, title, prompt, initialvalue="", parent=None):
        """Dark text dialog (replaces the light default Tk dialog). Returns the text or None."""
        top = tk.Toplevel(self)
        style_window(top)
        top.title(title)
        top.transient(self)
        top.resizable(False, False)
        result = {"value": None}
        frame = ttk.Frame(top, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=prompt, font=ui_font(10)).pack(anchor="w")
        var = tk.StringVar(value=initialvalue)
        entry = ttk.Entry(frame, textvariable=var, width=38, font=ui_font(10))
        entry.pack(fill="x", pady=(10, 14))
        entry.focus_set()
        entry.select_range(0, tk.END)
        def ok(event=None):
            result["value"] = var.get()
            top.destroy()
        def cancel(event=None):
            top.destroy()
        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Button(row, text="OK", command=ok).pack(side="right")
        ttk.Button(row, text=self.i18n.t("cancel"), command=cancel).pack(side="right", padx=(0, 8))
        top.bind("<Return>", ok)
        top.bind("<Escape>", cancel)
        top.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - top.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - top.winfo_reqheight()) // 3
        top.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        top.grab_set()
        self.wait_window(top)
        return result["value"]

    def _post_menu(self, button, menu):
        """Show the dropdown menu just below the button."""
        x = button.winfo_rootx()
        y = button.winfo_rooty() + button.winfo_height()
        # Tk keeps the menu grabbed, so a click outside closes it (no grab_release here)
        menu.tk_popup(x, y)

    def setup_menu_bar(self):
        """Setup the menu bar."""
        # Dark custom bar: the native Windows menu bar cannot be colored.
        menubar = tk.Frame(self, bg=self.theme_manager.get_theme().get_color("bg_secondary"))
        menubar.pack(side="top", fill="x")

        
        # Database Menu
        db_menu = tk.Menu(menubar, tearoff=0)
        self._add_menu_button(menubar, self.i18n.t("menu_database"), db_menu)
        
        db_menu.add_command(label=self.i18n.t("menu_database_create"), command=self.create_database)
        db_menu.add_command(label=self.i18n.t("menu_database_switch"), command=self.switch_database)
        db_menu.add_separator()
        db_menu.add_command(label=self.i18n.t("menu_database_backup"), command=self.backup_database)
        db_menu.add_command(label=self.i18n.t("menu_database_manage"), command=self.manage_databases)
        db_menu.add_separator()
        db_menu.add_command(label=self.i18n.t("menu_database_move"), command=self.move_items)
        
        # View Menu
        view_menu = tk.Menu(menubar, tearoff=0)
        self._add_menu_button(menubar, self.i18n.t("menu_view"), view_menu)
        
        self.view_mode_var = tk.StringVar(value="character")
        view_menu.add_radiobutton(
            label=self.i18n.t("menu_view_character"), 
            variable=self.view_mode_var, 
            value="character",
            command=lambda: self.switch_mode("character")
        )
        view_menu.add_radiobutton(
            label=self.i18n.t("menu_view_coa"), 
            variable=self.view_mode_var, 
            value="coa",
            command=lambda: self.switch_mode("coa")
        )
        
        view_menu.add_separator()
        
        # Theme submenu
        theme_menu = tk.Menu(view_menu, tearoff=0)
        view_menu.add_cascade(label=self.i18n.t("menu_view_theme"), menu=theme_menu)
        
        self.theme_var = tk.StringVar(value=self.app_config.get("theme", "dark"))
        theme_menu.add_radiobutton(
            label=self.i18n.t("menu_view_theme_dark"),
            variable=self.theme_var,
            value="dark",
            command=lambda: self.change_theme("dark")
        )
        theme_menu.add_radiobutton(
            label=self.i18n.t("menu_view_theme_light"),
            variable=self.theme_var,
            value="light",
            command=lambda: self.change_theme("light")
        )
        
        view_menu.add_separator()
        view_menu.add_command(label=self.i18n.t("menu_view_statistics"), command=self.show_statistics)
        view_menu.add_command(label=self.i18n.t("menu_view_compare"), command=self.compare_characters)
        
        # Language Menu
        lang_menu = tk.Menu(menubar, tearoff=0)
        self._add_menu_button(menubar, self.i18n.t("menu_language"), lang_menu)
        
        # Add languages dynamically
        self.current_lang_var = tk.StringVar(value=self.i18n.current_lang)
        for lang in self.i18n.get_available_languages():
            lang_menu.add_radiobutton(
                label=f"{lang['native']} - {lang['name']}",
                variable=self.current_lang_var,
                value=lang['code'],
                command=lambda code=lang['code']: self.change_language(code)
            )
        
        # Help Menu
        help_menu = tk.Menu(menubar, tearoff=0)
        self._add_menu_button(menubar, self.i18n.t("menu_help"), help_menu)
        
        help_menu.add_command(label=self.i18n.t("menu_help_shortcuts"), command=self.show_shortcuts)
        help_menu.add_command(label=self.i18n.t("menu_help_settings"), command=self.show_settings)
        help_menu.add_separator()
        help_menu.add_command(label=self.i18n.t("menu_help_credits"), command=self.show_credits)
        help_menu.add_command(label=self.i18n.t("menu_help_about"), command=self.show_about)
        help_menu.add_separator()
        help_menu.add_command(label=self.i18n.t("menu_help_bugs"),
                              command=lambda: webbrowser.open(BUG_REPORT_URL))
        help_menu.add_command(label=self.i18n.t("menu_help_reddit"),
                              command=lambda: webbrowser.open(REDDIT_URL))
        help_menu.add_command(label=self.i18n.t("menu_help_dna_search"),
                              command=lambda: webbrowser.open(DNA_SEARCH_URL))
    
    def setup_ui(self):
        """Setup the user interface."""
        main_frame = tk.Frame(self, bg=S.PANEL)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # LEFT PANEL: Gallery List
        self.setup_left_panel(main_frame)
        
        # MIDDLE PANEL: Portrait and Tags
        self.setup_middle_panel(main_frame)
        
        # RIGHT PANEL: DNA Editor
        self.setup_right_panel(main_frame)
        
        # Status bar at bottom
        self.status_label = tk.Label(
            self, text=self.i18n.t("status_ready"), bg=S.PANEL, fg=S.MUTED,
            font="TkDefaultFont"
        )
        self.status_label.pack(side="bottom", fill="x", padx=5, pady=1)
    
    def setup_left_panel(self, parent):
        """Setup left panel with gallery selection and character list."""
        list_frame = tk.Frame(parent, bg=S.CARD, width=250)
        list_frame.pack(side="left", fill="y", padx=(0, 10))
        list_frame.pack_propagate(False)
        
        # Gallery selector with menu
        top_frame = tk.Frame(list_frame, bg=S.CARD)
        top_frame.pack(fill="x", pady=(5, 2))
        
        self.gallery_var = tk.StringVar()
        self.gallery_box = ttk.Combobox(
            top_frame, textvariable=self.gallery_var,
            values=self.gallery_manager.get_gallery_names() + [self._new_gallery_label()],
            state="readonly"
        )
        self.gallery_box.pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.gallery_box.bind("<<ComboboxSelected>>", self.on_gallery_change)
        
        # Gallery menu button
        menu_btn = ttk.Menubutton(top_frame, text="⋮", width=3)
        menu = tk.Menu(menu_btn, tearoff=False)
        menu.add_command(label=self.i18n.t("rename_gallery"), command=self.rename_gallery)
        menu.add_command(label=self.i18n.t("delete_gallery"), command=self.delete_gallery)
        menu.add_separator()
        menu.add_command(label=self.i18n.t("export_gallery"), command=self.export_gallery)
        menu.add_command(label=self.i18n.t("import_gallery"), command=self.import_gallery)
        menu_btn["menu"] = menu
        menu_btn.pack(side="left", padx=(2, 5))
        
        # Search section
        search_section = tk.Frame(list_frame, bg=S.CARD)
        search_section.pack(fill="x", padx=5, pady=(5, 5))
        
        # Search label
        ttk.Label(search_section, text=f"{self.i18n.t('search')}:", background=S.CARD).pack(fill="x")
        
        # Search type selector
        self.search_type_var = tk.StringVar(value="name")
        search_type_frame = tk.Frame(search_section, bg=S.CARD)
        search_type_frame.pack(fill="x", pady=(5, 5))
        ttk.Radiobutton(search_type_frame, text=self.i18n.t("by_name"), variable=self.search_type_var, 
                       value="name", command=self.on_search_type_change).pack(side="left", padx=(0, 10))
        ttk.Radiobutton(search_type_frame, text=self.i18n.t("by_tag"), variable=self.search_type_var, 
                       value="tag", command=self.on_search_type_change).pack(side="left")
        
        # Search box with clear button
        search_box_frame = tk.Frame(search_section, bg=S.CARD)
        search_box_frame.pack(fill="x")
        self.fav_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(search_section, text=self.i18n.t("fav_only"), variable=self.fav_only_var,
                        command=self.filter_characters).pack(anchor="w", pady=(6, 0))
        
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.filter_characters())
        self.search_combobox = ttk.Combobox(search_box_frame, textvariable=self.search_var)
        self.search_combobox.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search_combobox.bind('<Return>', lambda e: self.filter_characters())
        self.search_entry = self.search_combobox  # Mantener compatibilidad con código existente
        
        ttk.Button(search_box_frame, text="✕", command=self.clear_search, width=2).pack(side="left")
        
        # Character listbox
        list_container = tk.Frame(list_frame, bg=S.CARD)
        list_container.pack(fill="both", expand=True, padx=5)
        
        scrollbar = ttk.Scrollbar(list_container)
        scrollbar.pack(side="right", fill="y")
        
        self.char_listbox = tk.Listbox(
            list_container, bg=S.DEEP, fg=S.TEXT,
            font=ui_font(10), selectmode="single",
            yscrollcommand=scrollbar.set, highlightthickness=0
        )
        self.char_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.char_listbox.yview)
        self.char_listbox.bind("<<ListboxSelect>>", self.on_character_select)
        self.char_listbox.bind("<Button-1>", self._on_list_click)
        self.char_listbox.bind("<Motion>", self._on_list_motion)
        self.char_listbox.bind("<Leave>", self._on_list_leave)
        
        # Character buttons
        btn_frame = tk.Frame(list_frame, bg=S.CARD)
        btn_frame.pack(fill="x", pady=10, padx=8)
        
        # Actions in a 2x2 grid
        btn_grid = tk.Frame(btn_frame, bg=S.CARD)
        btn_grid.pack(fill="x")
        
        self._button_grid(btn_grid, [
            [(self.i18n.t('new'), self.new_character), (self.i18n.t('copy'), self.copy_character)],
            [(self.i18n.t('quick_add'), self.quick_add_from_clipboard)],
            [(self.i18n.t('delete'), self.delete_character)],
            [(self.i18n.t('refresh'), self.refresh_current_view)],
        ], bg=S.CARD)
    
    def setup_middle_panel(self, parent):
        """Setup middle panel with portrait and tags."""
        portrait_frame = tk.Frame(parent, bg=S.PANEL, width=525)
        portrait_frame.pack(side="left", fill="y", padx=10)
        portrait_frame.pack_propagate(False)
        
        ttk.Label(portrait_frame, text=self.i18n.t("character_portrait"), font=ui_font(12, "bold")).pack(pady=5)
        
        # Portrait canvas
        # Fixed-size slot: the picture can change shape inside it without moving the rest of the window
        portrait_slot = tk.Frame(portrait_frame, width=460, height=460, bg=S.PANEL)
        portrait_slot.pack_propagate(False)
        portrait_slot.pack(pady=(0, 10))
        self.portrait_canvas = tk.Canvas(
            portrait_slot, width=450, height=450,
            bg=S.DEEP, highlightthickness=2, highlightbackground=S.BORDER
        )
        self.portrait_canvas.place(relx=0.5, rely=0.5, anchor="center")
        self.portrait_canvas.bind("<Button-1>", lambda e: self.change_portrait())
        
        # Portrait buttons
        portrait_btn_frame = tk.Frame(portrait_frame, bg=S.PANEL)
        portrait_btn_frame.pack(pady=5)
        ttk.Button(portrait_btn_frame, text=f"{self.i18n.t('change_portrait')}", command=self.change_portrait).pack(side="left", padx=2)
        ttk.Button(portrait_btn_frame, text=f"{self.i18n.t('paste_from_clipboard')}", command=self.paste_portrait).pack(side="left", padx=2)
        
        # Character name
        ttk.Label(portrait_frame, text=self.i18n.t("character_name"), font=ui_font(10, "bold")).pack(pady=(15, 5))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(portrait_frame, textvariable=self.name_var, font=ui_font(11))
        self.name_entry.pack(fill="x", padx=10)
        self.name_var.trace_add("write", lambda *args: self.on_data_change())
        
        # Tags section
        ttk.Label(portrait_frame, text=self.i18n.t("tags_comma_separated"), font=ui_font(10, "bold")).pack(pady=(15, 5))
        self.tags_text = tk.Text(
            portrait_frame, wrap="word", bg=S.DEEP, fg=S.TEXT,
            font=ui_font(10), insertbackground=S.TEXT, height=3
        )
        self.tags_text.pack(fill="x", padx=10, pady=5)
        self.tags_text.bind("<KeyRelease>", lambda e: self.on_data_change())
        self.tag_autocomplete = TagAutocomplete(self.tags_text, self._known_tags)
    
    def setup_right_panel(self, parent):
        """Setup right panel with DNA editor and duplicator."""
        dna_frame = tk.Frame(parent, bg=S.PANEL)
        dna_frame.pack(side="right", fill="both", expand=True)
        
        ttk.Label(dna_frame, text=self.i18n.t("character_dna"), font=ui_font(12, "bold")).pack(pady=5)
        
        # DNA text editor
        text_container = tk.Frame(dna_frame, bg=S.PANEL)
        text_container.pack(fill="both", expand=True)
        
        # Two tabs: the DNA as pasted, and its persistent (heritable) version
        self.dna_notebook = ttk.Notebook(text_container)
        self.dna_notebook.pack(fill="both", expand=True)
        
        self.dna_default_frame = tk.Frame(self.dna_notebook, bg=S.PANEL)
        self.dna_persist_frame = tk.Frame(self.dna_notebook, bg=S.PANEL)
        self.dna_b64_frame = tk.Frame(self.dna_notebook, bg=S.PANEL)
        self.dna_notebook.add(self.dna_default_frame, text=self.i18n.t("dna_tab_default"))
        self.dna_notebook.add(self.dna_persist_frame, text=self.i18n.t("dna_tab_persistent"))
        self.dna_notebook.add(self.dna_b64_frame, text=self.i18n.t("dna_tab_base64"))
        
        self.dna_text = self._make_dna_text(self.dna_default_frame)
        self.dna_text.bind("<KeyRelease>", lambda e: self._on_default_dna_changed())
        self.dna_text.bind("<<Paste>>", lambda e: self.after_idle(self._on_default_paste))
        
        self.dna_persist_text = self._make_dna_text(self.dna_persist_frame)
        self.dna_persist_text.bind("<KeyRelease>", lambda e: self.on_data_change())

        self.dna_b64_text = self._make_dna_text(self.dna_b64_frame)
        self.dna_b64_text.configure(wrap="char")  # Base64 is one long line: wrap it inside the box
        self.dna_b64_text.bind("<KeyRelease>", lambda e: self._on_b64_changed())
        self.dna_b64_text.bind("<<Paste>>", lambda e: self.after_idle(self._on_b64_changed))
        
        # DNA action buttons
        btn_frame = tk.Frame(dna_frame, bg=S.PANEL)
        btn_frame.pack(fill="x", pady=10, padx=8)
        
        self._button_grid(btn_frame, [
            [(f"✓ {self.i18n.t('validate_dna')}", self.validate_dna_action),
             (self.i18n.t('clear'), lambda: self._active_dna_text().delete("1.0", tk.END))],
            [(self.i18n.t('copy_dna'), self.copy_dna), (self.i18n.t('save'), self.save_character)],
            [(self.i18n.t('dna_export'), self.export_dna_file), (self.i18n.t('dna_import'), self.import_dna_file)],
        ], bg=S.PANEL)
    
    def _button_grid(self, parent, rows, bg):
        """Two equal columns with the same gap everywhere; a single button spans both."""
        grid = tk.Frame(parent, bg=bg)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="actions")
        grid.columnconfigure(1, weight=1, uniform="actions")
        for r, row in enumerate(rows):
            for c, (text, command) in enumerate(row):
                span = 2 if len(row) == 1 else 1
                ttk.Button(grid, text=text, command=command).grid(
                    row=r, column=0 if span == 2 else c, columnspan=span,
                    sticky="ew", padx=4, pady=4, ipady=2)
        return grid
    
    def _new_gallery_label(self) -> str:
        """Text of the 'new gallery' entry in the gallery list (translated)."""
        return f"+ {self.i18n.t('new_gallery')}"
    
    def _is_typing(self) -> bool:
        """True when keyboard focus is in a text field."""
        try:
            widget = self.focus_get()
        except (KeyError, tk.TclError):
            return False
        return isinstance(widget, (tk.Entry, tk.Text, tk.Spinbox, ttk.Entry, ttk.Combobox))

    def _mgr(self):
        """Return the data manager for the current mode (characters or CoAs)."""
        return self.gallery_manager if self.current_mode == "character" else self.coa_manager

    def _has_selection(self) -> bool:
        """True when a character (or a CoA in CoA mode) is selected."""
        if self.current_mode == "coa":
            return self.current_coa is not None
        return self.current_character is not None

    def _row_name(self, index: int) -> str:
        """Name of a list row, without the favorite star."""
        text = self.char_listbox.get(index)
        if self.current_mode == "character" and text[:2] in ("★ ", "☆ "):
            return text[2:]
        return text

    def _on_list_click(self, event):
        """A click on the star (left edge of a character row) toggles its favorite flag."""
        if self.current_mode != "character" or event.x > 24:
            return None
        idx = self.char_listbox.nearest(event.y)
        bbox = self.char_listbox.bbox(idx)
        listed = getattr(self, "_listed", [])
        if not bbox or not (bbox[1] <= event.y < bbox[1] + bbox[3]) or idx >= len(listed):
            return None
        char = listed[idx]
        char["favorite"] = not char.get("favorite", False)
        self.gallery_manager.set_favorite(self.current_gallery_name, char["id"], char["favorite"])
        keep = self.current_character is not None and self.current_character.get("id") == char["id"]
        self.filter_characters()
        if keep:
            self._select_in_list(char.get("name", ""))
        return "break"

    def _over_name_text(self, event) -> int:
        """Index of the character whose name is under the pointer, or -1 (empty area, star, gap)."""
        lb = self.char_listbox
        if self.current_mode != "character" or lb.size() == 0:
            return -1
        idx = lb.nearest(event.y)
        bbox = lb.bbox(idx)
        if not bbox or not (bbox[1] <= event.y < bbox[1] + bbox[3]):
            return -1
        name = self._row_name(idx)
        text_left = 24  # the star occupies the first columns
        text_width = tkfont.Font(font=lb.cget("font")).measure(name)
        if text_left <= event.x <= text_left + text_width:
            return idx
        return -1

    def _on_list_motion(self, event):
        """Hovering over a character's name shows its portrait after a short pause."""
        idx = self._over_name_text(event)
        if idx == getattr(self, "_hover_idx", None):
            return
        self._hover_idx = idx
        self._hide_preview()
        if idx >= 0:
            self._preview_job = self.after(350, lambda: self._show_preview(idx))

    def _show_preview(self, idx: int):
        """Show the portrait to the right of the names list. Called only while the mouse is over a name."""
        self._preview_job = None
        listed = getattr(self, "_listed", [])
        if idx is None or idx < 0 or idx >= len(listed):
            return
        path = listed[idx].get("image")
        if not path or not os.path.exists(path):
            return
        result = self._load_media_frames(path, 300)
        if not result:
            return
        photos, durations, _ = result
        lb = self.char_listbox
        bbox = lb.bbox(idx)
        row_y = bbox[1] if bbox else 0
        top = tk.Toplevel(self)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg=S.BORDER)
        label = tk.Label(top, bg=S.DEEP, bd=0)
        label.pack(padx=2, pady=2)
        label._frames = photos
        media.start_animation(label, photos, durations, lambda p: label.configure(image=p))
        x = lb.winfo_rootx() + lb.winfo_width() + 10
        y = lb.winfo_rooty() + max(0, row_y)
        top.geometry(f"+{x}+{y}")
        self._preview_win = top
        self._preview_label = label

    def _on_list_leave(self, event=None):
        """The mouse left the names list: hide the preview."""
        self._hover_idx = None
        self._hide_preview()

    def _hide_preview(self):
        watch = getattr(self, "_watch_job", None)
        if watch:
            try:
                self.after_cancel(watch)
            except Exception:
                pass
        self._watch_job = None
        job = getattr(self, "_preview_job", None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._preview_job = None
        win = getattr(self, "_preview_win", None)
        if win is not None:
            label = getattr(self, "_preview_label", None)
            if label is not None:
                media.stop_animation(label)
            try:
                win.destroy()
            except Exception:
                pass
        self._preview_win = None
        self._preview_label = None

    def _load_media_frames(self, path: str, box: int):
        """(photos, durations, size) for a portrait file, or None when it cannot be shown."""
        try:
            if media.is_webm(path):
                poster = media.webm_poster(path, os.path.join(self._mgr().data_dir, "previews"))
                if not poster:
                    return None
                return media.prepare_frames(Image.open(poster), box)
            return media.prepare_frames(Image.open(path), box)
        except Exception:
            return None

    def _select_in_list(self, name: str):
        """Select an entry of the list by its text and show it."""
        for i in range(self.char_listbox.size()):
            if self._row_name(i) == name:
                self.char_listbox.selection_clear(0, tk.END)
                self.char_listbox.selection_set(i)
                self.char_listbox.see(i)
                self.on_character_select()
                break

    def setup_hotkeys(self):
        """Setup keyboard shortcuts."""
        self.bind_all("<Control-s>", lambda e: self.save_character())
        self.bind_all("<Control-n>", lambda e: self.new_character())
        self.bind_all("<Control-d>", lambda e: self.duplicate_dna_action() if self.current_mode == "character" else None)
        # Ctrl+Alt+V to paste portrait image from clipboard
        self.bind_all("<Control-Alt-v>", lambda e: self.paste_portrait())
        self.bind_all("<Control-f>", lambda e: self.search_entry.focus_set())
        # Ctrl+C and Delete must keep their normal meaning inside text fields
        self.bind_all("<Control-c>", lambda e: None if self._is_typing() else self.copy_character())
        self.bind_all("<Delete>", lambda e: None if self._is_typing() else self.delete_character())

    def set_status(self, message: str, color: str = S.SUCCESS):
        """Set status bar message."""
        self.status_label.config(text=message, fg=color)
        self.after(5000, lambda: self.status_label.config(text="Ready", fg=S.MUTED))
    
    def on_close(self):
        """Handle window close event."""
        if self.dirty:
            response = messagebox.askyesnocancel(
                self.i18n.t("unsaved_changes"),
                self.i18n.t("unsaved_changes_message")
            )
            if response is None:  # Cancel
                return
            if response:  # Yes
                self.save_character()
        
        # Stop auto backup
        if hasattr(self, 'auto_backup_manager'):
            self.auto_backup_manager.stop()
            logger.info("Auto backup stopped")
        
        self.destroy()
    
    # Gallery Management Methods
    
    def on_gallery_change(self, event=None):
        """Handle gallery selection change."""
        name = self.gallery_var.get()
        if name == self._new_gallery_label():
            self.create_new_gallery()
        else:
            self.load_gallery(name)
    
    def create_new_gallery(self):
        """Create a new gallery in the current mode."""
        name = self._ask_text(t("mw_gallery_new_title"), t("mw_gallery_new_prompt"), parent=self)
        if name:
            if self._mgr().create_gallery(name):
                self.gallery_box["values"] = self._mgr().get_gallery_names() + [self._new_gallery_label()]
                self.gallery_var.set(name)
                self.load_gallery(name)
                self.set_status(self.i18n.t("gallery_created", name=name))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("gallery_name_exists"))
        else:
            # Reset to current gallery if cancelled
            if self.current_gallery_name:
                self.gallery_var.set(self.current_gallery_name)

    def rename_gallery(self):
        """Rename current gallery in the current mode."""
        if not self.current_gallery_name:
            return
        new_name = self._ask_text(self.i18n.t("rename_gallery"),
                                         self.i18n.t("enter_new_name", name=self.current_gallery_name),
                                         parent=self)
        if new_name:
            if self._mgr().rename_gallery(self.current_gallery_name, new_name):
                self.current_gallery_name = new_name
                self.gallery_box["values"] = self._mgr().get_gallery_names() + [self._new_gallery_label()]
                self.gallery_var.set(new_name)
                self.set_status(self.i18n.t("gallery_renamed", name=new_name))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("gallery_name_exists"))

    def delete_gallery(self):
        """Delete current gallery in the current mode."""
        if not self.current_gallery_name:
            return
        if messagebox.askyesno(self.i18n.t("delete_gallery"),
                              self.i18n.t("delete_gallery_confirm", name=self.current_gallery_name)):
            if self._mgr().delete_gallery(self.current_gallery_name):
                galleries = self._mgr().get_gallery_names()
                self.gallery_box["values"] = galleries + [self._new_gallery_label()]
                if galleries:
                    self.current_gallery_name = galleries[0]
                    self.gallery_var.set(galleries[0])
                    self.load_gallery(galleries[0])
                self.set_status(self.i18n.t("gallery_deleted"))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("cannot_delete_last_gallery"))

    def export_gallery(self):
        """Export current gallery (characters or CoAs)."""
        if not self.current_gallery_name:
            return
        databases_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "databases")
        folder = filedialog.askdirectory(title=self.i18n.t("select_export_folder"), initialdir=databases_dir)
        if folder:
            if self._mgr().export_gallery(self.current_gallery_name, folder):
                messagebox.showinfo(self.i18n.t("success"), self.i18n.t("gallery_exported_to", folder=folder))
                self.set_status(self.i18n.t("gallery_exported"))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_export_gallery"))

    def import_gallery(self):
        """Import a gallery folder (characters or CoAs) in the current mode."""
        databases_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "databases")
        folder = filedialog.askdirectory(title=self.i18n.t("select_gallery_folder"), initialdir=databases_dir)
        if not folder:
            return
        name = self._ask_text(self.i18n.t("import_gallery"), self.i18n.t("enter_gallery_name"), parent=self)
        if not name:
            return
        if self._mgr().import_gallery(folder, name.strip()):
            self.gallery_box["values"] = self._mgr().get_gallery_names() + [self._new_gallery_label()]
            self.gallery_var.set(name.strip())
            self.load_gallery(name.strip())
            messagebox.showinfo(self.i18n.t("success"), self.i18n.t("gallery_imported", name=name.strip()))
            self.set_status(self.i18n.t("gallery_imported_status"))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_import_gallery"))

    def load_gallery(self, name: str):
        """Load a gallery and refresh character list."""
        self.current_gallery_name = name
        self.current_character = None
        self.current_coa = None
        self.update_tag_autocomplete()
        self.filter_characters()
        self.clear_character_display()
    
    def _known_tags(self) -> list:
        """All tags already used in the current mode (any gallery of the database)."""
        manager = self.gallery_manager if self.current_mode == "character" else self.coa_manager
        key = "characters" if self.current_mode == "character" else "coats_of_arms"
        tags = set()
        for gallery in manager.galleries:
            for item in gallery.get(key, []):
                tags.update(t for t in item.get("tags", []) if t)
        return sorted(tags, key=str.lower)
    
    def update_tag_autocomplete(self):
        """Update the autocomplete list based on search type."""
        if not self.current_gallery_name:
            return
        
        if self.current_mode == "character":
            gallery = self.gallery_manager.get_gallery(self.current_gallery_name)
            if not gallery:
                return
            
            if self.search_type_var.get() == "tag":
                # Collect all unique tags
                all_tags = set()
                for char in gallery["characters"]:
                    tags = char.get("tags", [])
                    for tag in tags:
                        if tag.strip():
                            all_tags.add(tag.strip())
                
                # Update combobox values with sorted tags
                tag_list = sorted(list(all_tags))
                self.search_combobox["values"] = tag_list
            else:
                # For name search, show all character names
                names = sorted([char.get("name", "") for char in gallery["characters"]])
                self.search_combobox["values"] = names
        else:
            # CoA mode
            gallery = self.coa_manager.load_gallery(self.current_gallery_name)
            if not gallery:
                return
            
            if self.search_type_var.get() == "tag":
                # Collect all unique tags from CoAs
                all_tags = set()
                for coa in gallery.get("coats_of_arms", []):
                    tags = coa.get("tags", [])
                    for tag in tags:
                        if tag.strip():
                            all_tags.add(tag.strip())
                
                tag_list = sorted(list(all_tags))
                self.search_combobox["values"] = tag_list
            else:
                # For name search, show all CoA names/IDs
                names = sorted([coa.get("id", "") for coa in gallery.get("coats_of_arms", [])])
                self.search_combobox["values"] = names
    
    def clear_search(self):
        """Clear the search box and show all characters."""
        self.search_var.set("")
        self.filter_characters()
    
    def on_search_type_change(self):
        """Handle search type change (name/tag)."""
        # Update autocomplete based on search type
        self.update_tag_autocomplete()
        
        # Clear current search and refilter
        self.search_var.set("")
        self.filter_characters()
    
    def filter_characters(self):
        """Filter and display characters/CoAs based on search term and search type."""
        if not self.current_gallery_name:
            return
        
        self.char_listbox.delete(0, tk.END)
        self._listed = []
        
        if self.current_mode == "character":
            # Character mode
            gallery = self.gallery_manager.get_gallery(self.current_gallery_name)
            if not gallery:
                return
            
            search_term = self.search_var.get().lower().strip()
            search_type = self.search_type_var.get()
            
            # Get sort preferences
            sort_by = self.app_config.get("sort_by", "name")
            sort_order = self.app_config.get("sort_order", "asc")
            
            # Filter characters
            filtered_chars = []
            
            for char in gallery["characters"]:
                name = char.get("name", "")
                tags = char.get("tags", [])
                if getattr(self, "fav_only_var", None) and self.fav_only_var.get() and not char.get("favorite"):
                    continue
                
                # If no search term, show all
                if not search_term:
                    filtered_chars.append(char)
                    continue
                
                # Search based on selected type
                if search_type == "name":
                    # Search only in name
                    if search_term in name.lower():
                        filtered_chars.append(char)
                else:  # search_type == "tag"
                    # Search only in tags
                    if any(search_term in tag.lower() for tag in tags):
                        filtered_chars.append(char)
            
            # Sort characters
            filtered_chars = self.sort_characters(filtered_chars, sort_by, sort_order)
            
            # Display sorted characters (star = favorite)
            self._listed = filtered_chars
            for char in filtered_chars:
                star = "★ " if char.get("favorite") else "☆ "
                self.char_listbox.insert(tk.END, star + char.get("name", ""))
        else:
            # CoA mode
            gallery = self.coa_manager.get_gallery(self.current_gallery_name)
            if not gallery:
                return
            
            search_term = self.search_var.get().lower().strip()
            search_type = self.search_type_var.get()
            
            # Filter CoAs
            filtered_coas = []
            
            for coa in gallery.get("coats_of_arms", []):
                coa_id = coa.get("id", "")
                tags = coa.get("tags", [])
                
                # If no search term, show all
                if not search_term:
                    filtered_coas.append(coa)
                    continue
                
                # Search based on selected type
                if search_type == "name":
                    # Search in ID
                    if search_term in coa_id.lower():
                        filtered_coas.append(coa)
                else:  # search_type == "tag"
                    # Search in tags
                    if any(search_term in tag.lower() for tag in tags):
                        filtered_coas.append(coa)
            
            # Display CoAs
            for coa in filtered_coas:
                self.char_listbox.insert(tk.END, coa.get("id", ""))
    
    def sort_characters(self, characters: list, sort_by: str, sort_order: str) -> list:
        """
        Sort characters based on criteria.
        
        Args:
            characters: List of character dictionaries
            sort_by: Sort criteria ("name", "created", "modified", "tags")
            sort_order: Sort order ("asc" or "desc")
            
        Returns:
            Sorted list of characters
        """
        reverse = (sort_order == "desc")
        
        if sort_by == "name":
            return sorted(characters, key=lambda c: c.get("name", "").lower(), reverse=reverse)
        elif sort_by == "created":
            return sorted(characters, key=lambda c: c.get("created", 0), reverse=reverse)
        elif sort_by == "modified":
            return sorted(characters, key=lambda c: c.get("modified", 0), reverse=reverse)
        elif sort_by == "tags":
            return sorted(characters, key=lambda c: len(c.get("tags", [])), reverse=reverse)
        else:
            return characters
    
    # Character Management Methods
    
    def on_character_select(self, event=None):
        self._flush_autosave()
        """Handle character/CoA selection from list."""
        selection = self.char_listbox.curselection()
        if not selection:
            return
        
        idx = selection[0]
        selected_name = self._row_name(idx)
        
        if self.current_mode == "character":
            gallery = self.gallery_manager.get_gallery(self.current_gallery_name)
            if gallery:
                for char in gallery["characters"]:
                    if char["name"] == selected_name:
                        self.current_character = char
                        self.load_character(char)
                        break
        else:
            # CoA mode
            gallery = self.coa_manager.get_gallery(self.current_gallery_name)
            if gallery:
                for coa in gallery.get("coats_of_arms", []):
                    if coa["id"] == selected_name:
                        self.current_coa = coa
                        self.load_coa(coa)
                        break
    
    def load_character(self, char: dict):
        """Load character data into UI."""
        # Load name
        self.name_var.set(char.get("name", ""))
        
        # Load portrait
        img_path = char.get("image")
        if img_path and os.path.exists(img_path):
            try:
                self._show_portrait_file(img_path)
            except Exception:
                self.clear_portrait()
        else:
            self.clear_portrait()
        
        # Load DNA (both tabs)
        self._set_text(self.dna_text, char.get("dna", ""))
        if "dna_persistent" in char:
            self._set_text(self.dna_persist_text, char.get("dna_persistent", ""))
        else:
            self._sync_persistent_dna()
        self.dna_notebook.tab(self.dna_persist_frame, state="normal")
        self.dna_notebook.tab(self.dna_b64_frame, state="normal")
        self._sync_base64()
        
        # Load tags
        self.tags_text.delete("1.0", tk.END)
        tags = char.get("tags", [])
        self.tags_text.insert("1.0", ", ".join(tags))
        
        self.dirty = False
    
    def clear_character_display(self):
        """Clear all character data from UI."""
        self.name_var.set("")
        self.clear_portrait()
        self._set_text(self.dna_text, "")
        self._set_text(self.dna_persist_text, "")
        self._set_text(self.dna_b64_text, "")
        self.tags_text.delete("1.0", tk.END)
        self.dirty = False
    
    def load_coa(self, coa: dict):
        """Load coat of arms data into UI."""
        # Load ID as name
        self.name_var.set(coa.get("id", ""))
        
        # Load CoA code into DNA field (CoAs have no persistent tab)
        self._set_text(self.dna_text, coa.get("code", ""))
        self._set_text(self.dna_persist_text, "")
        self._set_text(self.dna_b64_text, "")
        self.dna_notebook.select(self.dna_default_frame)
        self.dna_notebook.tab(self.dna_persist_frame, state="hidden")
        self.dna_notebook.tab(self.dna_b64_frame, state="hidden")
        
        # Load tags
        self.tags_text.delete("1.0", tk.END)
        tags = coa.get("tags", [])
        self.tags_text.insert("1.0", ", ".join(tags))
        
        # Load CoA image if available
        if coa.get("has_image"):
            img_path = self.coa_manager.get_image_file(coa.get("id", ""))
            if os.path.exists(img_path):
                try:
                    self._show_portrait_image(Image.open(img_path))
                except Exception:
                    self.clear_portrait()
            else:
                self.clear_portrait()
        else:
            self.clear_portrait()
        
        self.dirty = False
    
    def _show_portrait_image(self, img):
        """Show a picture at its own proportions (square, wide or tall), inside the 450 x 450 slot."""
        media.stop_animation(self.portrait_canvas)
        img = img.convert("RGBA")
        scale = min(450 / img.width, 450 / img.height)
        w, h = max(1, round(img.width * scale)), max(1, round(img.height * scale))
        photo_img = img.resize((w, h), Image.Resampling.LANCZOS)
        self.portrait_photo = ImageTk.PhotoImage(photo_img)
        self.portrait_canvas.configure(width=w, height=h)
        if self.portrait_image_id:
            self.portrait_canvas.delete(self.portrait_image_id)
        self.portrait_image_id = self.portrait_canvas.create_image(w // 2, h // 2, image=self.portrait_photo)
    
    def _show_portrait_file(self, path: str):
        """Show a saved portrait: still image, animated GIF, or WebM (first frame when ffmpeg is installed)."""
        media.stop_animation(self.portrait_canvas)
        if media.is_webm(path):
            poster = media.webm_poster(path, os.path.join(self._mgr().data_dir, "previews"))
            if poster:
                self._show_portrait_image(Image.open(poster))
            else:
                self._show_portrait_placeholder(self.i18n.t("mw_webm_no_preview"))
            return
        img = Image.open(path)
        if getattr(img, "n_frames", 1) <= 1:
            self._show_portrait_image(img)
            return
        photos, durations, (w, h) = media.prepare_frames(img, 450)
        self.portrait_frames = photos
        self.portrait_canvas.configure(width=w, height=h)
        if self.portrait_image_id:
            self.portrait_canvas.delete(self.portrait_image_id)
        self.portrait_photo = photos[0]
        self.portrait_image_id = self.portrait_canvas.create_image(w // 2, h // 2, image=photos[0])
        media.start_animation(self.portrait_canvas, photos, durations,
                              lambda p: self.portrait_canvas.itemconfigure(self.portrait_image_id, image=p))

    def _show_portrait_placeholder(self, text: str):
        """Show a text instead of a picture (used when a file cannot be previewed)."""
        self.clear_portrait()
        self.portrait_image_id = self.portrait_canvas.create_text(
            225, 225, text=text, fill=S.MUTED, font=ui_font(11), width=400, justify="center")

    def clear_portrait(self):
        """Clear the portrait display."""
        media.stop_animation(self.portrait_canvas)
        if self.portrait_image_id:
            self.portrait_canvas.delete(self.portrait_image_id)
        self.portrait_image_id = None
        self.portrait_photo = None
        self.portrait_canvas.configure(width=450, height=450)
    
    def quick_add_from_clipboard(self):
        """Create a character from DNA in the clipboard (plain or Base64), e.g. copied from CK3."""
        if self.current_mode == "coa":
            messagebox.showinfo(self.i18n.t("info"), self.i18n.t("quick_add_coa_only"))
            return
        if not self.current_gallery_name:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_gallery_first"))
            return
        try:
            raw = self.clipboard_get().strip()
        except tk.TclError:
            raw = ""
        dna = decode_dna(raw)
        if not raw or not validate_dna(dna)[0]:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("quick_add_invalid"))
            return
        name = self._ask_text(self.i18n.t("quick_add"), self.i18n.t("enter_character_name"), parent=self)
        if not name:
            return
        persistent = duplicate_dna(dna)
        if persistent.startswith("Error:"):
            persistent = ""
        char_id = self.gallery_manager.add_character(self.current_gallery_name, name, dna=dna,
                                                     dna_persistent=persistent)
        if char_id:
            self.update_tag_autocomplete()
            self.filter_characters()
            self._select_in_list(name)
            self.set_status(self.i18n.t("character_created", name=name))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_create_character"))

    def new_character(self):
        """Create a new character (or a new CoA in CoA mode)."""
        if self.current_mode == "coa":
            self.new_coa()
            return
        if not self.current_gallery_name:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_gallery_first"))
            return
        
        name = self._ask_text(self.i18n.t("new_character"), self.i18n.t("enter_character_name"), parent=self)
        if name:
            logger.info(f"Creating new character: {name} in gallery: {self.current_gallery_name}")
            char_id = self.gallery_manager.add_character(self.current_gallery_name, name)
            if char_id:
                self.update_tag_autocomplete()
                self.filter_characters()
                self._select_in_list(name)
                self.set_status(self.i18n.t("character_created", name=name))
                logger.info(f"Character created successfully: {name} (ID: {char_id})")
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_create_character"))
                logger.error(f"Failed to create character: {name}")
    
    def new_coa(self):
        """Add a new coat of arms to the current gallery."""
        if not self.current_gallery_name:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_gallery_first"))
            return
        name = self._ask_text(self.i18n.t("coa_title_new"), self.i18n.t("coa_enter_name"), parent=self)
        if not name or not name.strip():
            return
        name = name.strip()
        code = (self._ask_text(self.i18n.t("coa_title_new"), self.i18n.t("coa_enter_code"), parent=self) or "").strip()
        if not self.coa_manager.add_coa(self.current_gallery_name, name, code):
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("coa_name_exists"))
            return
        self.update_tag_autocomplete()
        self.filter_characters()
        self._select_in_list(name)
        self.set_status(self.i18n.t("coa_created", name=name))

    def delete_character(self):
        """Delete current character (or current CoA in CoA mode)."""
        if self.current_mode == "coa":
            self.delete_coa_action()
            return
        if not self.current_character:
            return
        
        name = self.current_character.get("name", "")
        if messagebox.askyesno(self.i18n.t("delete_character"), self.i18n.t("delete_character_confirm", name=name)):
            char_id = self.current_character.get("id")
            logger.info(f"Deleting character: {name} (ID: {char_id}) from gallery: {self.current_gallery_name}")
            if self.gallery_manager.delete_character(self.current_gallery_name, char_id):
                self.update_tag_autocomplete()
                self.filter_characters()
                self.clear_character_display()
                self.current_character = None
                self.set_status(self.i18n.t("character_deleted", name=name))
                logger.info(f"Character deleted successfully: {name}")
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_delete_character"))
                logger.error(f"Failed to delete character: {name}")
    
    def delete_coa_action(self):
        """Delete the selected CoA."""
        if not self.current_coa:
            return
        coa_id = self.current_coa.get("id", "")
        if messagebox.askyesno(self.i18n.t("delete_character"), self.i18n.t("delete_character_confirm", name=coa_id)):
            if self.coa_manager.delete_coa(self.current_gallery_name, coa_id):
                self.current_coa = None
                self.update_tag_autocomplete()
                self.filter_characters()
                self.clear_character_display()
                self.set_status(self.i18n.t("coa_deleted", name=coa_id))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_delete_character"))

    def copy_character(self):
        """Duplicate/Copy current character (not available in CoA mode)."""
        if self.current_mode == "coa":
            return
        if not self.current_character:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_character_to_copy"))
            return
        
        original_name = self.current_character.get("name", "")
        new_name = self._ask_text(self.i18n.t("copy_character"),
                                          self.i18n.t("enter_copy_name", name=original_name),
                                          initialvalue=self.i18n.t("copy_name_default", name=original_name),
                                          parent=self)
        
        if not new_name:
            return
        
        dna = self.current_character.get("dna", "")
        dna_persistent = self.current_character.get("dna_persistent", "")
        tags = self.current_character.get("tags", []).copy()
        image_path = self.current_character.get("image")
        
        char_id = self.gallery_manager.add_character(self.current_gallery_name, new_name, dna, tags, image_path, dna_persistent)
        
        if char_id:
            self.update_tag_autocomplete()
            self.filter_characters()
            self._select_in_list(new_name)
            self.set_status(self.i18n.t("character_copied", original=original_name, new=new_name))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_copy_character"))

    def save_character(self, silent=False):
        """Save current character data (or current CoA in CoA mode).
        silent=True is used by autosave: no pop-ups, and nothing is written if nothing changed."""
        if self.current_mode == "coa":
            if not silent:
                self.save_coa()
            return
        if not self.current_character:
            return
        
        name = self.name_var.get().strip()
        dna = self.dna_text.get("1.0", tk.END).strip()
        dna_persistent = self.dna_persist_text.get("1.0", tk.END).strip()
        tags_str = self.tags_text.get("1.0", tk.END).strip()
        tags = [t.strip() for t in tags_str.split(",") if t.strip()]
        
        if silent:
            if not name:
                return
            unchanged = (name == self.current_character.get("name")
                         and dna == self.current_character.get("dna", "")
                         and dna_persistent == self.current_character.get("dna_persistent", "")
                         and tags == self.current_character.get("tags", []))
            if unchanged:
                self.dirty = False
                return
        
        if not name:
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("character_name_empty"))
            logger.warning("Attempted to save character without name")
            return
        
        char_id = self.current_character.get("id")
        name_changed = name != self.current_character.get("name")
        logger.info(f"Saving character: {name} (ID: {char_id}) in gallery: {self.current_gallery_name}")
        if self.gallery_manager.update_character(self.current_gallery_name, char_id, name, dna, tags, dna_persistent):
            self.current_character["name"] = name
            self.current_character["dna"] = dna
            self.current_character["dna_persistent"] = dna_persistent
            self.current_character["tags"] = tags
            self.update_tag_autocomplete()
            if name_changed:
                self.filter_characters()
            self.dirty = False
            if not silent:
                self.set_status(self.i18n.t("character_saved"))
            logger.info(f"Character saved successfully: {name}")
        elif not silent:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_save_character"))
            logger.error(f"Failed to save character: {name}")
        else:
            logger.error(f"Autosave failed for character: {name}")
    
    def save_coa(self):
        """Save code and tags of the selected CoA."""
        if not self.current_coa:
            return
        coa_id = self.current_coa.get("id", "")
        new_name = self.name_var.get().strip()
        if new_name != coa_id and not self.coa_manager.rename_coa(self.current_gallery_name, coa_id, new_name):
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("coa_name_invalid"))
            self.name_var.set(coa_id)
            return
        coa_id = new_name or coa_id
        code = self.dna_text.get("1.0", tk.END).strip()
        tags = [t.strip() for t in self.tags_text.get("1.0", tk.END).split(",") if t.strip()]
        if self.coa_manager.update_coa(self.current_gallery_name, coa_id, coa_code=code, tags=tags):
            self.current_coa["code"] = code
            self.current_coa["tags"] = tags
            self.update_tag_autocomplete()
            self.filter_characters()
            self.dirty = False
            self.set_status(self.i18n.t("character_saved"))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_save_character"))

    def on_data_change(self):
        """Mark data as changed and save automatically shortly after the last change."""
        self.dirty = True
        if self._autosave_job:
            self.after_cancel(self._autosave_job)
        self._autosave_job = self.after(AUTOSAVE_DELAY_MS, self._autosave)

    def _autosave(self):
        self._autosave_job = None
        if self.dirty and self.current_mode == "character" and self.current_character:
            self.save_character(silent=True)

    def _flush_autosave(self):
        """Save any pending change now (before switching characters or closing)."""
        if self._autosave_job:
            self.after_cancel(self._autosave_job)
            self._autosave_job = None
        if self.dirty and self.current_mode == "character" and self.current_character:
            self.save_character(silent=True)
    
    # Portrait Management Methods
    
    def change_portrait(self):
        """Change the portrait of the selected character or CoA."""
        if not self._has_selection():
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_character_first"))
            return
        
        file_path = filedialog.askopenfilename(
            title=self.i18n.t("select_portrait_image"),
            filetypes=[(self.i18n.t("image_files"), "*.png *.jpg *.jpeg *.bmp *.gif *.webp *.webm"), (self.i18n.t("all_files"), "*.*")]
        )
        
        if file_path:
            self._process_portrait_image(file_path)

    def paste_portrait(self):
        """Paste portrait from clipboard."""
        if not self._has_selection():
            messagebox.showwarning(self.i18n.t("warning"), self.i18n.t("select_character_first"))
            return
        
        try:
            result = ImageGrab.grabclipboard()
            temp_path = None
            
            if isinstance(result, Image.Image):
                temp_path = os.path.join(self._mgr().data_dir, "temp_clipboard.png")
                result.save(temp_path)
            elif isinstance(result, list) and result:
                file_path = result[0]
                ext = os.path.splitext(file_path)[1].lower()
                if ext in [".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".webm"]:
                    temp_path = file_path
            
            if temp_path:
                self._process_portrait_image(temp_path)
                if temp_path.endswith("temp_clipboard.png"):
                    try:
                        os.remove(temp_path)
                    except Exception:
                        pass
            else:
                messagebox.showinfo(t("info"), t("mw_no_clipboard_image"))
        except Exception as e:
            messagebox.showerror(t("error"), t("mw_paste_failed", error=str(e)))

    def _save_portrait(self, image_path: str, dest_path: str, choice) -> bool:
        """Save the portrait: the cropped square, or the whole picture when the user chose it."""
        if choice == "full":
            return save_full_image(image_path, dest_path)
        return crop_image(image_path, dest_path, choice, (450, 450))

    def _save_animated_portrait(self, image_path: str, ext: str):
        """Copy a GIF or WebM portrait unchanged into the image folder (the animation is kept)."""
        char_name = self.current_character.get("name", "")
        old_image = self.current_character.get("image")
        dest_path = self.gallery_manager._unique_image_path(
            self.gallery_manager._sanitize_filename(char_name) or self.current_character.get("id"),
            exclude=old_image, ext=ext)
        try:
            shutil.copyfile(image_path, dest_path)
        except OSError:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_process_image"))
            return
        if old_image and os.path.exists(old_image) and old_image != dest_path:
            try:
                os.remove(old_image)
            except OSError:
                pass
        self.current_character["image"] = dest_path
        self.gallery_manager.save_galleries()
        self.load_character(self.current_character)
        self.set_status(self.i18n.t("portrait_updated"))

    def _process_portrait_image(self, image_path: str):
        """Crop the image and save it as the portrait of the selected character or CoA.
        GIF and WebM portraits of characters are stored as they are (no crop, animation kept)."""
        ext = os.path.splitext(image_path)[1].lower()
        if self.current_mode == "character" and ext in (".gif", ".webm"):
            self._save_animated_portrait(image_path, ext)
            return
        if ext == ".webm":
            messagebox.showinfo(self.i18n.t("info"), self.i18n.t("mw_webm_coa_only"))
            return
        cropper = ImageCropper(self, image_path)
        self.wait_window(cropper)
        if not cropper.result:
            return
        
        if self.current_mode == "coa":
            coa_id = self.current_coa.get("id", "")
            dest_path = self.coa_manager.get_image_file(coa_id)
            if self._save_portrait(image_path, dest_path, cropper.result) and \
                    self.coa_manager.update_coa(self.current_gallery_name, coa_id, has_image=True):
                self.load_coa(self.current_coa)
                self.set_status(self.i18n.t("portrait_updated"))
            else:
                messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_process_image"))
            return
        
        char_name = self.current_character.get("name", "")
        old_image = self.current_character.get("image")
        dest_path = self.gallery_manager._unique_image_path(
            self.gallery_manager._sanitize_filename(char_name) or self.current_character.get("id"),
            exclude=old_image)
        
        if self._save_portrait(image_path, dest_path, cropper.result):
            if old_image and os.path.exists(old_image) and old_image != dest_path:
                try:
                    os.remove(old_image)
                except OSError:
                    pass
            
            self.current_character["image"] = dest_path
            self.gallery_manager.save_galleries()
            self.load_character(self.current_character)
            self.set_status(self.i18n.t("portrait_updated"))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_process_image"))

    # DNA Operations
    
    def duplicate_dna_action(self):
        """Regenerate the persistent (heritable) DNA from the default DNA (used on paste/edit)."""
        dna = self.dna_text.get("1.0", tk.END).strip()
        
        if not dna:
            messagebox.showinfo(self.i18n.t("info"), self.i18n.t("no_dna_to_duplicate"))
            return
        
        result = duplicate_dna(dna)
        
        if result.startswith("Error:"):
            messagebox.showerror(self.i18n.t("error"), result)
        else:
            self._set_text(self.dna_persist_text, result)
            self.dirty = True
    
    # DNA tab helpers
    
    def _make_dna_text(self, parent) -> tk.Text:
        """Create a DNA text box with its scrollbar inside a tab."""
        text = tk.Text(
            parent, wrap="none", bg=S.DEEP, fg=S.TEXT,
            font="TkFixedFont", insertbackground=S.TEXT,
            undo=True, maxundo=-1
        )
        text.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(parent, orient="vertical", command=text.yview)
        scroll.pack(side="right", fill="y")
        text.config(yscrollcommand=scroll.set)
        return text
    
    @staticmethod
    def _set_text(widget: tk.Text, value: str):
        widget.delete("1.0", tk.END)
        widget.insert("1.0", value or "")
    
    def _active_dna_text(self) -> tk.Text:
        """The text box of the tab that is currently open."""
        if self.dna_notebook.select() == str(self.dna_persist_frame):
            return self.dna_persist_text
        return self.dna_text
    
    def _sync_persistent_dna(self):
        """Fill the persistent tab with the heritable version of the default DNA."""
        source = self.dna_text.get("1.0", tk.END).strip()
        result = duplicate_dna(source) if source else ""
        if result.startswith("Error:"):
            result = ""
        self._set_text(self.dna_persist_text, result)
    
    def _sync_base64(self):
        """Fill the Base64 tab with the Base64 version of the default DNA."""
        source = self.dna_text.get("1.0", tk.END).strip()
        self._set_text(self.dna_b64_text, encode_dna(source))

    def _on_default_paste(self):
        """Pasted text may be Base64 DNA: decode it into the default tab."""
        raw = self.dna_text.get("1.0", tk.END).strip()
        dna = decode_dna(raw)
        if dna != raw:
            self._set_text(self.dna_text, dna)
        self._on_default_dna_changed()

    def _on_b64_changed(self):
        """Typing or pasting Base64 in its tab: valid Base64 DNA is decoded into the default tab."""
        raw = self.dna_b64_text.get("1.0", tk.END).strip()
        dna = decode_dna(raw)
        if dna != raw:
            self._set_text(self.dna_text, dna)
            self._on_default_dna_changed()

    def _on_default_dna_changed(self):
        """Called when the default DNA is edited or pasted: update the persistent tab too."""
        self._sync_persistent_dna()
        self._sync_base64()
        self.on_data_change()
    
    def validate_dna_action(self):
        """Validate DNA format."""
        dna = self._active_dna_text().get("1.0", tk.END).strip()
        
        if not dna:
            messagebox.showinfo(self.i18n.t("info"), self.i18n.t("no_dna_to_validate"))
            return
        
        is_valid, error_msg = validate_dna(dna)
        
        if is_valid:
            messagebox.showinfo(self.i18n.t("validation"), self.i18n.t("dna_valid"))
            self.set_status(self.i18n.t("dna_is_valid"))
        else:
            messagebox.showerror(self.i18n.t("validation_error"), f"✗ {error_msg}")
            self.set_status(self.i18n.t("dna_validation_failed"), S.ERROR)
    
    def export_dna_file(self):
        """Save the DNA of the open tab to a .txt file."""
        dna = self._active_dna_text().get("1.0", tk.END).strip()
        if not dna:
            messagebox.showinfo(t("info"), t("dna_nothing_to_export"))
            return
        path = filedialog.asksaveasfilename(
            title=t("dna_file_export_title"), defaultextension=".txt",
            filetypes=[("TXT", "*.txt"), (t("mw_filetype_all"), "*.*")],
            initialfile="dna.txt")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(dna + "\n")
            self.set_status(t("dna_exported", name=os.path.basename(path)))
        except OSError as e:
            messagebox.showerror(t("error"), t("dna_import_error", error=str(e)))

    def import_dna_file(self):
        """Load a .txt file into the open DNA tab."""
        path = filedialog.askopenfilename(
            title=t("dna_file_import_title"),
            filetypes=[("TXT", "*.txt"), (t("mw_filetype_all"), "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                content = decode_dna(f.read().strip())
        except (OSError, UnicodeDecodeError) as e:
            messagebox.showerror(t("error"), t("dna_import_error", error=str(e)))
            return
        text = self._active_dna_text()
        text.delete("1.0", tk.END)
        text.insert("1.0", content + "\n")
        self._on_default_dna_changed()
        self.set_status(t("dna_imported", name=os.path.basename(path)))

    def copy_dna(self):
        """Copy the DNA of the open tab to clipboard."""
        dna = self._active_dna_text().get("1.0", tk.END).strip()
        
        if not dna:
            messagebox.showinfo(self.i18n.t("info"), self.i18n.t("no_dna_to_copy"))
            return
        
        if copy_to_clipboard(dna):
            self.set_status(self.i18n.t("dna_copied_to_clipboard"))
        else:
            messagebox.showerror(self.i18n.t("error"), self.i18n.t("failed_copy_to_clipboard"))
    
    # Database Management Methods
    
    def create_database(self):
        """Create a new database."""
        existing = [db["name"] for db in self.db_manager.get_database_list()]
        dialog = CreateDatabaseDialog(self, existing)
        self.wait_window(dialog)
        
        if dialog.result:
            if self.db_manager.create_database(**dialog.result):
                messagebox.showinfo(t("success"), t("mw_db_created", name=dialog.result["name"]))
                self.set_status(t("mw_status_db_created", name=dialog.result["name"]))
            else:
                messagebox.showerror(t("error"), t("mw_db_create_failed"))
    
    def switch_database(self):
        """Switch to a different database."""
        databases = self.db_manager.get_database_list()
        current_db = self.db_manager.get_current_database(
            "character" if self.current_mode == "character" else "coa"
        )
        
        dialog = SelectDatabaseDialog(self, databases, current_db, 
                                      "character" if self.current_mode == "character" else "coa")
        self.wait_window(dialog)
        
        if dialog.result and dialog.result != current_db:
            logger.info(f"Switching database from '{current_db}' to '{dialog.result}' (mode: {self.current_mode})")
            if self.db_manager.set_current_database(dialog.result, 
                                                     "character" if self.current_mode == "character" else "coa"):
                # Update current database name
                self.current_db_name = dialog.result
                self.app_config.set("current_database_name", dialog.result)
                
                # Reinitialize managers with new database
                db_dir = self.app_config.get("database_directory", PROJECT_DB_DIR)
                self.gallery_manager = GalleryManager(base_dir=db_dir, db_name=dialog.result)
                self.coa_manager = CoAManager(base_dir=db_dir, db_name=dialog.result)
                
                # Reinitialize auto backup manager with new database
                backup_dir = os.path.join(db_dir, "backups")
                auto_backup_enabled = self.app_config.get("auto_backup_enabled", True)
                auto_backup_interval = self.app_config.get("auto_backup_interval", "10min")
                auto_backup_max = self.app_config.get("auto_backup_max_count", 10)
                
                # Stop old backup manager
                if hasattr(self, 'auto_backup_manager'):
                    self.auto_backup_manager.stop()
                
                # Create new backup manager for new database
                backup_source_dir = self.gallery_manager.db_folder
                self.auto_backup_manager = AutoBackupManager(
                    db_directory=backup_source_dir,
                    backup_directory=backup_dir,
                    interval=auto_backup_interval if auto_backup_enabled else "disabled",
                    max_backups=auto_backup_max,
                    db_name=dialog.result
                )
                
                # Start auto backup if enabled
                if auto_backup_enabled:
                    self.auto_backup_manager.start()
                
                # Clear current view
                self.char_listbox.delete(0, tk.END)
                self.clear_character_display()
                self.current_character = None
                self.current_gallery_name = None
                
                # Update window title to show active database
                mode_name = "Character" if self.current_mode == "character" else "CoA"
                self.title(f"CK3 Manager - {mode_name} - Database: {dialog.result}")
                
                # Reload UI with new database
                self.refresh_gallery_list()
                messagebox.showinfo(t("success"), t("mw_db_switched", name=dialog.result))
                self.set_status(t("mw_status_db_active", name=dialog.result))
                logger.info(f"Database switched successfully to '{dialog.result}'")
            else:
                messagebox.showerror(t("error"), t("mw_db_switch_failed"))
                logger.error(f"Failed to switch database to '{dialog.result}'")
    
    def backup_database(self):
        """Backup the current database with file location selector."""
        # Ask user to select backup location
        from datetime import datetime
        import zipfile
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        db_name = self.current_db_name
        # New format: Database_YYYYMMDD_HHMMSS_CK3_Character_App_NombreDB.zip
        default_filename = f"Database_{timestamp}_CK3_Character_App_{db_name}.zip"
        
        backup_path = filedialog.asksaveasfilename(
            title=t("mw_backup_folder_title"),
            defaultextension=".zip",
            initialfile=default_filename,
            filetypes=[(t("mw_filetype_zip"), "*.zip"), (t("mw_filetype_all"), "*.*")]
        )
        
        if backup_path:
            try:
                # Backup the entire database folder (Database_Default)
                source_dir = self.gallery_manager.db_folder  # databases/Database_Default
                
                # Folder name inside the ZIP (same as filename without .zip)
                zip_folder_name = os.path.basename(backup_path).replace(".zip", "")
                
                # Create zip file
                with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for root, dirs, files in os.walk(source_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            # Calculate relative path from source_dir
                            arcname = os.path.relpath(file_path, source_dir)
                            # Add to ZIP inside the folder structure
                            zipf.write(file_path, os.path.join(zip_folder_name, arcname))
                
                backup_size = os.path.getsize(backup_path) / (1024 * 1024)  # MB
                messagebox.showinfo(t("success"), t("mw_backup_done", path=backup_path, size=f"{backup_size:.2f}"))
                self.set_status(t("mw_backup_status_ok"))
            except Exception as e:
                messagebox.showerror(t("error"), t("mw_backup_failed", error=str(e)))
    
    def manage_databases(self):
        """Open database management dialog."""
        dialog = DatabaseInfoDialog(self, self.db_manager, self.on_database_deleted)
        self.wait_window(dialog)
        
        # Check if user selected a database to switch to
        if dialog.result:
            self.switch_database(dialog.result)
    
    def on_database_deleted(self):
        """Callback when a database is deleted."""
        # Reload current database info
        self.refresh_gallery_list()
    
    def move_items(self):
        """Move the items of the current gallery to another database."""
        if not self.current_gallery_name:
            return
        is_char = self.current_mode == "character"
        key = "characters" if is_char else "coats_of_arms"
        label_key = "name" if is_char else "id"
        gallery = self._mgr().get_gallery(self.current_gallery_name)
        entries = gallery.get(key, []) if gallery else []
        if not entries:
            messagebox.showinfo(t("info"), t("mw_no_items_move"))
            return
        
        # Labels shown in the dialog; duplicated names get a short id suffix
        raw_names = [e.get(label_key, "") for e in entries]
        labels, label_to_id = [], {}
        for e, name in zip(entries, raw_names):
            label = f"{name} [{e['id'][:8]}]" if raw_names.count(name) > 1 else name
            labels.append(label)
            label_to_id[label] = e["id"]
        
        db_type = "character" if is_char else "coa"
        current_db = self.db_manager.get_current_database(db_type)
        dialog = MoveItemsDialog(self, labels, self.db_manager.get_database_list(), current_db, db_type)
        self.wait_window(dialog)
        if not dialog.result:
            return
        
        target = dialog.result["target"]
        selected = dialog.result["items"]
        moved = 0
        for label in selected:
            if self.db_manager.move_item(label_to_id[label], current_db, target, db_type,
                                         self.current_gallery_name):
                moved += 1
        
        # The moves were written by separate manager objects: reload our copy
        self.gallery_manager.reload_from_disk()
        self.coa_manager.reload_from_disk()
        self.current_character = None
        self.current_coa = None
        self.load_gallery(self.current_gallery_name)
        messagebox.showinfo(t("success"), self.i18n.t("items_moved", moved=moved, total=len(selected)))
        self.set_status(f"Moved {moved} items")

    def switch_mode(self, mode: str):
        """Switch between character and CoA mode."""
        if mode == self.current_mode:
            return
        
        # Check for unsaved changes
        if self.dirty:
            response = messagebox.askyesnocancel(
                t("mw_unsaved_title"),
                t("mw_unsaved_msg")
            )
            if response is None:  # Cancel
                self.view_mode_var.set(self.current_mode)
                return
            elif response:  # Yes
                self.save_character()
        
        self.current_mode = mode
        
        # Update title with database name
        mode_name = t("mw_mode_characters") if mode == "character" else t("mw_mode_coas")
        self.title(t("mw_window_title", mode=mode_name, db=self.current_db_name))
        
        # Hide/Show DNA panel
        if mode == "coa":
            # Hide DNA editor in CoA mode
            if hasattr(self, 'dna_panel'):
                self.dna_panel.pack_forget()
        else:
            # Show DNA editor in character mode
            if hasattr(self, 'dna_panel'):
                self.dna_panel.pack(side="right", fill="both", expand=True)
        
        # Reload galleries for the current mode
        self.refresh_gallery_list()
        self.set_status(f"Switched to {mode_name} mode")
    
    def refresh_gallery_list(self):
        """Refresh the gallery list based on current mode."""
        if self.current_mode == "character":
            galleries = self.gallery_manager.get_gallery_names()
        else:
            # Ensure CoA manager data is reloaded from disk
            self.coa_manager.reload_from_disk()
            galleries = self.coa_manager.get_gallery_names()
        
        self.gallery_box['values'] = galleries + [self._new_gallery_label()]
        
        if galleries:
            self.gallery_var.set(galleries[0])
            self.load_gallery(galleries[0])
        else:
            self.char_listbox.delete(0, tk.END)
            self.clear_character_data()
    
    def refresh_current_view(self):
        """Refresh the current gallery view and reload data from database."""
        # Reload data from disk based on current mode
        if self.current_mode == "character":
            self.gallery_manager.reload_from_disk()
            # Rename images to match character names
            self._update_image_names()
        else:
            self.coa_manager.reload_from_disk()
        
        # Refresh the view
        if self.current_gallery_name:
            self.load_gallery(self.current_gallery_name)
            self.set_status(self.i18n.t("view_refreshed"))
        else:
            self.refresh_gallery_list()
            self.set_status(self.i18n.t("view_refreshed"))
    
    def _update_image_names(self):
        """Update image filenames to match character names."""
        try:
            for gallery in self.gallery_manager.galleries:
                for char in gallery.get("characters", []):
                    old_image = char.get("image")
                    if old_image and os.path.exists(old_image):
                        # Check if image has UUID name
                        old_filename = os.path.basename(old_image)
                        if len(old_filename) == 40:  # UUID format (36 chars + .png = 40)
                            # Generate new name based on character name
                            char_name = char.get("name", "")
                            if char_name:
                                safe_name = self.gallery_manager._sanitize_filename(char_name)
                                base_name = safe_name
                                counter = 1
                                new_image_path = os.path.join(self.gallery_manager.images_dir, f"{base_name}.png")
                                
                                # Find available filename
                                while os.path.exists(new_image_path) and new_image_path != old_image:
                                    new_image_path = os.path.join(self.gallery_manager.images_dir, f"{base_name}_{counter}.png")
                                    counter += 1
                                
                                # Rename file
                                if new_image_path != old_image:
                                    try:
                                        os.rename(old_image, new_image_path)
                                        char["image"] = new_image_path
                                    except OSError as e:
                                        logger.warning(f"Failed to rename {old_image}: {e}")
            
            # Save updated galleries
            self.gallery_manager.save_galleries()
        except Exception as e:
            logger.error(f"Error updating image names: {e}")
    
    def show_shortcuts(self):
        """Show keyboard shortcuts help."""
        shortcuts = t("mw_shortcuts_body")
        messagebox.showinfo(t("mw_shortcuts_title"), shortcuts)
    
    def show_settings(self):
        """Show settings dialog."""
        from ui.settings_dialog import SettingsDialog
        SettingsDialog(self, self.app_config, self.auto_backup_manager, self.i18n)
    
    def show_about(self):
        """Show about dialog."""
        about_text = """
CK3 Character & CoA Manager
Version 2.0

A unified tool for managing Crusader Kings III characters and coats of arms.

Features:
• Character DNA management with duplication
• Coat of Arms gallery system
• Multiple database support
• Import/Export capabilities
• Cross-database item movement
• Multi-language support

Created for the CK3 modding community.
        """
        messagebox.showinfo("About", about_text)
    
    def show_credits(self):
        """Show credits dialog with links."""
        dialog = CreditsDialog(self)
        self.wait_window(dialog)
    
    def change_language(self, lang_code: str):
        """Change the application language now, without restarting."""
        if not self.i18n.set_language(lang_code):
            return
        self.app_config.set("language", lang_code)
        self.app_config.save()
        self.current_lang_var.set(lang_code)
        logger.info(f"Language changed to: {lang_code}")
        self._rebuild_interface()
    
    def restart_application(self):
        """Restart the application."""
        logger.info("Restarting application...")
        
        # Save current state
        self.app_config.save()
        
        # Close current window
        self.destroy()
        
        # Restart using subprocess
        subprocess.Popen([sys.executable] + sys.argv)
        
        # Exit current process
        sys.exit(0)
    
    def change_theme(self, theme_name: str):
        """Change application theme now, without restarting."""
        if self.theme_manager.get_theme_name() == theme_name:
            return
        self.switch_theme(theme_name)
        self.app_config.set("theme", theme_name)
        self.app_config.save()
        self.theme_var.set(theme_name)
        logger.info(f"Theme changed to: {theme_name}")
    
    def show_statistics(self):
        """Show gallery statistics dialog."""
        from ui.statistics_dialog import StatisticsDialog
        StatisticsDialog(self, self.gallery_manager, self.current_gallery_name, self.i18n)
    
    def compare_characters(self):
        """Show character comparison dialog."""
        if not self.current_gallery_name:
            messagebox.showwarning(
                self.i18n.t("warning"),
                self.i18n.t("select_gallery_first")
            )
            return
        
        from ui.compare_dialog import CompareCharactersDialog
        CompareCharactersDialog(self, self.gallery_manager, self.current_gallery_name, self.i18n)


def main():
    """Main entry point."""
    app = CK3CharacterApp()
    app.mainloop()


if __name__ == "__main__":
    main()
