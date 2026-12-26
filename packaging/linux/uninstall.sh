#!/usr/bin/env bash
# Removes the program. Your data folder is NOT removed.
set -e
APP_DIR="$HOME/.local/opt/CK3CharacterManager"
rm -f "$HOME/.local/bin/CK3CharacterManager"
rm -f "$HOME/.local/share/applications/ck3manager.desktop"
rm -f "$HOME/.local/share/icons/hicolor/256x256/apps/ck3manager.png"
rm -rf "$APP_DIR"
echo "CK3 Character Manager removed. Your data folder was kept."
