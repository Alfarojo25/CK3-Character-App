#!/usr/bin/env bash
# CK3 Character & CoA Manager - Linux installer (x86_64).
# Asks where to install the program and where to store your data, like the Windows installer.
# Uses windows (zenity) when a graphical session is available, otherwise asks in the terminal.
set -e

APP_NAME="CK3 Character & CoA Manager"
VERSION="__VERSION__"
INSTALL_DIR_DEFAULT="$HOME/.local/opt/CK3CharacterManager"
DATA_DIR_DEFAULT="$(xdg-user-dir DOCUMENTS 2>/dev/null || echo "$HOME/Documents")/CK3CharacterManager"

GUI=0
if [ -n "$DISPLAY$WAYLAND_DISPLAY" ] && command -v zenity >/dev/null 2>&1; then GUI=1; fi

say() {   # show a message
    if [ "$GUI" = 1 ]; then zenity --info --title="$APP_NAME" --text="$1" 2>/dev/null || true
    else echo "$1"; fi
}
ask_yes_no() {
    if [ "$GUI" = 1 ]; then zenity --question --title="$APP_NAME" --text="$1" --ok-label="Install" --cancel-label="Cancel" 2>/dev/null
    else read -r -p "$1 [y/N] " a; [[ "$a" =~ ^[YySs]$ ]]; fi
}
ask_folder() {   # $1 = question, $2 = default
    if [ "$GUI" = 1 ]; then
        zenity --entry --title="$APP_NAME" --text="$1" --entry-text="$2" 2>/dev/null
    else
        read -r -p "$1 [$2]: " a; echo "${a:-$2}"
    fi
}

echo "$APP_NAME $VERSION - installer"
ask_yes_no "Install $APP_NAME $VERSION for this user?" || { echo "Cancelled."; exit 0; }

INSTALL_DIR="$(ask_folder "Folder where the program will be installed:" "$INSTALL_DIR_DEFAULT")"
[ -n "$INSTALL_DIR" ] || { echo "Cancelled."; exit 0; }
DATA_DIR="$(ask_folder "Folder where your data (characters, portraits, backups) will be stored:" "$DATA_DIR_DEFAULT")"
[ -n "$DATA_DIR" ] || { echo "Cancelled."; exit 0; }

# Extract the payload that is appended after the marker line below
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PAYLOAD_LINE=$(awk '/^__PAYLOAD_BELOW__$/ {print NR + 1; exit}' "$0")
tail -n +"$PAYLOAD_LINE" "$0" | tar xz -C "$TMP"

mkdir -p "$INSTALL_DIR" "$DATA_DIR"
rm -rf "$INSTALL_DIR/CK3CharacterManager"
cp -r "$TMP/payload/CK3CharacterManager" "$INSTALL_DIR/"
cp "$TMP/payload/uninstall.sh" "$INSTALL_DIR/uninstall.sh"
chmod +x "$INSTALL_DIR/uninstall.sh" "$INSTALL_DIR/CK3CharacterManager/CK3CharacterManager"

# Tell the program where the data goes (same idea as the Windows installer)
echo "$DATA_DIR" > "$INSTALL_DIR/CK3CharacterManager/data_location.txt"

# Menu entry and command in the PATH
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
APPS_DIR="$HOME/.local/share/applications"
BIN_DIR="$HOME/.local/bin"
mkdir -p "$ICON_DIR" "$APPS_DIR" "$BIN_DIR"
cp "$TMP/payload/ck3manager.png" "$ICON_DIR/ck3manager.png"
ln -sf "$INSTALL_DIR/CK3CharacterManager/CK3CharacterManager" "$BIN_DIR/CK3CharacterManager"
sed "s|^Exec=.*|Exec=$INSTALL_DIR/CK3CharacterManager/CK3CharacterManager|" "$TMP/payload/ck3manager.desktop" > "$APPS_DIR/ck3manager.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" 2>/dev/null || true

say "$APP_NAME $VERSION was installed.

Program: $INSTALL_DIR
Data:    $DATA_DIR

Open it from your application menu, or run: CK3CharacterManager
To uninstall, run: $INSTALL_DIR/uninstall.sh (your data is kept)."
echo "Installed in $INSTALL_DIR. Data folder: $DATA_DIR"
exit 0
__PAYLOAD_BELOW__
