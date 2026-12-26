# CK3 Character & CoA Manager

<div align="center">

![CK3 Manager](https://img.shields.io/badge/CK3-Character_&_CoA_Manager-blue)
![Python](https://img.shields.io/badge/Python-3.10+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

**Unified Manager for Characters & Coats of Arms in Crusader Kings III**

</div>

---

## Overview

CK3 Character & CoA Manager is a desktop application that manages character galleries and coat of arms collections for Crusader Kings III. It supports multiple databases, DNA duplication, moving data between databases, and 12 languages.

### Key Features

#### **Multiple Database System**

- Create and manage multiple databases (characters, CoAs, or both)
- Switch between databases on the fly
- Backup databases with timestamp
- Move characters/CoAs between databases
- Database statistics and management dialog

#### **Character Gallery Management**

- Create and manage multiple galleries (e.g., Male, Female, Historical)
- Add, edit, copy, and delete character entries
- Tag-based organization and search, with suggestions from tags already used
- Import/Export galleries for sharing
- Portrait management with crop and zoom tools

#### **Coat of Arms (CoA) Management**

- Dedicated CoA mode with gallery system
- Parse and store CK3 coat of arms codes
- Tag-based organization for CoAs
- Import/Export CoA collections
- Automatic mode switching

#### **DNA Duplicator** (Character Mode)

- Two DNA tabs per character: **Default** and **Persistent/Heritable**
- Pasting DNA in Default fills the Persistent tab automatically; both are saved with the character
- Validate DNA format
- Copy DNA to clipboard
- Export and import DNA as `.txt` files
- Integrated with character gallery

#### **Portrait Management**

- Drag-to-reposition and scroll-to-zoom crop tool
- Paste portrait from clipboard (Ctrl+Alt+V)
- Support for multiple image formats (PNG, JPG, BMP, GIF, WEBP)
- New portraits are saved as WebP (much smaller than PNG); older PNG portraits keep working

#### **Keyboard Shortcuts**

- `Ctrl+S`: Save current character/CoA
- `Ctrl+N`: New character/CoA
- `Ctrl+C`: Copy character (outside text fields)
- `Ctrl+D`: Create persistent heritable DNA (Character mode only)
- `Ctrl+Alt+V`: Paste portrait from clipboard
- `Ctrl+F`: Focus search box
- `Delete`: Delete selected character/CoA (outside text fields)

#### **Multi-Language Support**

- English (English)
- Spanish (Español)
- Chinese (中文) - AI-translated\*
- Japanese (日本語) - AI-translated\*
- Korean (한국어) - AI-translated\*
- French (Français) - AI-translated\*
- Portuguese (Português) - AI-translated\*
- German (Deutsch) - AI-translated\*
- Italian (Italiano) - AI-translated\*
- Russian (Русский) - AI-translated\*
- Ukrainian (Українська) - AI-translated\*
- Arabic (العربية) - AI-translated\*

_\*Non-English/Spanish translations were generated using AI assistance. Native speakers are welcome to contribute improvements via pull requests._

---

## Quick Start

### For Users (Easiest)

See **[QUICK_START.txt](QUICK_START.txt)** for detailed step-by-step instructions in English and Spanish:

1. Run `install_python.bat` (installs Python automatically)
2. Double-click `app.py` to launch the application
3. Follow the troubleshooting section if needed

### For Developers

1. **Clone this repository**:

   ```bash
   git clone https://github.com/Alfarojo25/CK3-Character-App.git
   cd CK3-Character-App
   ```

2. **Create a virtual environment** (recommended):

   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # On Windows
   source .venv/bin/activate  # On Linux/macOS
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:

   ```bash
   python app.py
   ```

---

## Installation

### Option 1: Run from Source (Developers)

1. **Requirements**:

   - Python 3.10 or higher
   - pip (Python package manager)

2. **Clone or download** this repository

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```bash
   python app.py
   ```

### Option 2: Use Compiled Executable (Recommended for Users)

Download the latest version from the [releases page](https://github.com/Alfarojo25/CK3-Character-App/releases):

- **Installer** (`CK3CharacterManager-Setup-x.y.z.exe`): asks where to store your data (by default `Documents\CK3CharacterManager`) and creates an uninstaller.
- **Portable** (`CK3CharacterManager-x.y.z-portable.zip`): extract it anywhere, including a USB drive, and run `CK3CharacterManager.exe`. All data is stored inside its `data` folder.

**Note**: Windows may show a warning on first run. Click "More info" → "Run anyway".

**Linux (x86_64: Intel and AMD 64-bit)**:

- **Installer** (`CK3CharacterManager-x.y.z-linux-x86_64-installer.run`): run `bash` on it or make it executable. It asks where to install the program and where to store your data, and adds the program to your application menu.
- **AppImage** (`CK3CharacterManager-x.y.z-linux-x86_64.AppImage`): make it executable and double-click it. No installation needed.
- **Portable** (`CK3CharacterManager-x.y.z-linux-x86_64-portable.tar.gz`): extract it anywhere and run `CK3CharacterManager`. Data stays in its `data` folder.

---

## Building Executable

On Windows, the easiest way is the script in `packaging/`:

```bat
packaging\build_windows.bat
```

It creates the virtual environment, installs the dependencies and runs PyInstaller. The program is created in `dist\CK3CharacterManager\`. If [Inno Setup](https://jrsoftware.org/isinfo.php) is installed, it also creates the installer in `installer_output\`.

To build the portable version, copy the `dist\CK3CharacterManager` folder, add an empty file named `portable.txt` next to the `.exe`, and zip it.

A GitHub Actions workflow (`.github/workflows/build-windows.yml`) builds the installer on Windows: open the **Actions** tab and run **Build Windows installer**.

---

## Usage Guide

### Creating a Character

1. Click **"New"** in the left panel
2. Enter character name
3. Add portrait image (click portrait area or use "Change Portrait")
4. Paste or type DNA in the right panel
5. Add tags (optional, comma-separated)
6. Click **"Save"** or press `Ctrl+S`

### Duplicating DNA

DNA in CK3 has two values for each gene. When you customize a character, children may inherit from either your edited version or the original base DNA, leading to inconsistent appearance.

**Solution**: Use the DNA Duplicator!

1. Paste DNA into the **Default** tab
2. The **Persistent/Heritable** tab fills in automatically (you can also press `Ctrl+D`)
3. The tool copies the first value to the second value
4. Both DNA versions are saved with the character when you click **Save**
5. Children will now consistently inherit your customizations

**Export / Import**: use **Export DNA** to save the open tab as a `.txt` file, and **Import DNA** to load one into the open tab.

**Example**:

```
Before: height_gene = { "tall" 5 "short" 2 }
After:  height_gene = { "tall" 5 "tall" 5 }
```

### Organizing with Galleries

- Create different galleries for organization (e.g., "Nobles", "Commoners", "Historical")
- Use the **⋮ menu** to rename, delete, import, or export galleries
- Export galleries to share with friends

### Managing Databases

Access the **Database** menu for advanced operations:

- **Create New Database**: Organize your characters and CoAs into separate databases
- **Switch Database**: Change to a different database instantly
- **Backup Database**: Create timestamped backups of your current database
- **Manage Databases**: View statistics and delete unused databases
- **Move Items**: Transfer characters or CoAs between databases

### Switching Between Character and CoA Mode

Use the **View** menu to toggle modes:

- **Character Mode**: Full DNA editor, portrait management, character galleries
- **CoA Mode**: CoA code editor, coat of arms galleries (DNA editor hidden)

### Working with Coats of Arms

1. Switch to **View > Coat of Arms Mode**
2. Click **"New"** to create a new CoA entry
3. Paste your CK3 coat of arms code
4. Add tags for organization (e.g., "dynasty", "kingdom", "custom")
5. Optionally add an image of the rendered CoA
6. Click **"Save"**

### Searching Characters

- **By Name**: Search characters by their name
- **By Tag**: Filter by tags (use the radio buttons to switch)
- Type in the search box with autocomplete suggestions
- Click **"✕ Clear"** to reset filters

---

## Project Structure

```
CK3-Character-App/
├── app.py                       # Application entry point
├── requirements.txt             # Python dependencies
├── requirements-build.txt       # Dependencies for building the executable
├── LICENSE                      # MIT License
├── README.md                    # This file
├── CHANGELOG.md                 # Version history
├── src/
│   ├── paths.py                 # Data and resource folders (source, installer, portable)
│   ├── version.py               # Program version
│   ├── core/                    # Core logic
│   │   ├── dna_duplicator.py    # DNA duplication and validation
│   │   ├── gallery_manager.py   # Character galleries and portraits
│   │   ├── coa_manager.py       # CoA galleries and images
│   │   └── database_manager.py  # Multi-database system
│   ├── ui/                      # User interface
│   │   ├── main_window.py       # Main window
│   │   ├── image_cropper.py     # Portrait crop dialog
│   │   ├── tag_autocomplete.py  # Tag suggestions
│   │   ├── database_dialogs.py  # Database dialogs
│   │   ├── style.py             # Shared colors and fonts
│   │   └── credits_dialog.py    # Credits window
│   └── utils/                   # Utilities (clipboard, config, i18n, theme, backups)
├── locales/                     # Translations (12 languages)
├── packaging/                   # Build files: PyInstaller spec, Inno Setup script, build scripts
├── .github/workflows/           # GitHub Actions: Windows build
└── databases/                   # Your data (not stored in Git)
```

---

## Data Storage

Where your data is stored depends on how you run the program:

| How you run it | Data folder |
|---|---|
| From source (`python app.py`) | `databases/` inside the project folder |
| Installer | The folder chosen during installation (default `Documents\CK3CharacterManager`) |
| Portable | `data\` inside the portable folder (used when `portable.txt` is next to the `.exe`) |

Inside the data folder:

- **Database config**: `db_config.json`
- **Each database**: its own folder `Database_<name>/`
- **Characters**: `character_data/characters.json`, with portraits in `character_data/images/` (WebP for new portraits, PNG for older ones)
- **CoA**: `coa_data/coats_of_arms.json`, with images in `coa_data/images/`
- **Backups**: `backups/` as ZIP files with timestamps
- **Log**: `log/log.txt` (up to 50 MB; one previous copy is kept)
- **Export**: use gallery export to share specific collections

---

## Troubleshooting

### "Failed to copy to clipboard"

- **Windows**: Built-in support, should work automatically
- **Linux**: Install `xclip` or `xsel`
  ```bash
  sudo apt install xclip
  ```

```

- **macOS**: Built-in support via `pbcopy`

### "Failed to paste from clipboard"

- Make sure you have an image copied (screenshot tool, snipping tool, etc.)
- Supported formats: PNG, JPG, BMP, GIF, WEBP

### "Cannot delete the last gallery"

- You must have at least one gallery
- Create a new gallery before deleting the last one

---

## Contributing

Contributions are welcome! Feel free to:

- Report bugs
- Suggest new features
- Submit pull requests

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Credits

This application combines, extends, and unifies features from two excellent tools:

### Original Projects

- **[CK3-Character-Gallery](https://github.com/huangfanglong/CK3-Character-Gallery)** by [huangfanglong](https://github.com/huangfanglong)

  - Character gallery management system
  - Portrait handling and organization
  - [Reddit Post](https://www.reddit.com/r/CKTinder/comments/1offc3u/ck3_local_character_warehouse/)

- **[CK3-DNA-Duplicator](https://github.com/Deticaru/CK3-DNA-Duplicator)** by [Deticaru](https://github.com/Deticaru)
  - DNA duplication functionality
  - DNA validation system
  - [Reddit Post](https://www.reddit.com/r/CKTinder/comments/1ob8yzr/for_dna_enthusiasts/)

### This Project

**Developed by [Alfarojo](https://github.com/Alfarojo25)**

- **Unified Application**: Combined both tools into a single, cohesive application
- **Multiple Database System**: Added support for managing multiple databases
- **Coat of Arms Support**: Extended functionality to include CoA management
- **Cross-Database Operations**: Implemented item movement between databases
- **Enhanced UI/UX**: Reorganized interface with menu system and improved workflows
- **Multi-Language Support**: Added support for 12 languages including English, Spanish, Chinese, Japanese, Korean, French, Portuguese, German, Italian, Russian, Ukrainian, and Arabic (non-English/Spanish translations generated with AI assistance)

_Special thanks to huangfanglong and Deticaru for their excellent original work, and to the CK3 modding community for inspiration and feedback._

---

## Support

For issues, questions, or suggestions:

- Open an issue on GitHub
- Check existing issues for solutions

---

<div align="center">

**Made with for the CK3 modding community**

</div>
```
