#!/usr/bin/env bash
# Builds the Linux (x86_64) packages from the project root:
#   1. Portable: .tar.gz, extract anywhere (data stays in its folder)
#   2. Installer: .run, asks install and data folders (like the Windows installer)
#   3. AppImage: single file, runs on most distributions
# Requirements: .venv with requirements and PyInstaller; appimagetool is downloaded if missing.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/version.py)"
OUT="$ROOT/installer_output"
PKG="$ROOT/packaging/linux"
PY="$ROOT/.venv/bin/python"
ARCH="x86_64"
mkdir -p "$OUT"

echo "== 1. Compiling with PyInstaller"
rm -rf build dist
"$ROOT/.venv/bin/pyinstaller" packaging/ck3manager.spec --noconfirm >/dev/null

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

echo "== 2. Portable package"
PORT="$WORK/CK3CharacterManager-portable"
mkdir -p "$PORT"
cp -r dist/CK3CharacterManager/. "$PORT/"
touch "$PORT/portable.txt"
cp "$PKG/ck3manager.png" "$PKG/ck3manager.desktop" "$PORT/"
tar -C "$WORK" -czf "$OUT/CK3CharacterManager-$VERSION-linux-$ARCH-portable.tar.gz" CK3CharacterManager-portable

echo "== 3. Installer (.run)"
PAY="$WORK/payload"
mkdir -p "$PAY"
cp -r dist/CK3CharacterManager "$PAY/"
cp "$PKG/uninstall.sh" "$PKG/ck3manager.png" "$PKG/ck3manager.desktop" "$PAY/"
tar -C "$WORK" -czf "$WORK/payload.tar.gz" payload
RUN="$OUT/CK3CharacterManager-$VERSION-linux-$ARCH-installer.run"
sed "s/__VERSION__/$VERSION/" "$PKG/install.sh" > "$RUN"
cat "$WORK/payload.tar.gz" >> "$RUN"
chmod +x "$RUN"

echo "== 4. AppImage"
TOOL="$WORK/appimagetool"
if command -v appimagetool >/dev/null 2>&1; then
    TOOL="$(command -v appimagetool)"
else
    wget -q -O "$TOOL" "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-$ARCH.AppImage"
    chmod +x "$TOOL"
fi
APPDIR="$WORK/CK3CharacterManager.AppDir"
mkdir -p "$APPDIR/usr/bin"
cp -r dist/CK3CharacterManager/. "$APPDIR/usr/bin/"
cp "$PKG/ck3manager.png" "$APPDIR/ck3manager.png"
cp "$PKG/ck3manager.desktop" "$APPDIR/ck3manager.desktop"
cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/CK3CharacterManager" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"
ARCH=$ARCH "$TOOL" --appimage-extract-and-run "$APPDIR" "$OUT/CK3CharacterManager-$VERSION-linux-$ARCH.AppImage" >/dev/null 2>&1 \
  || ARCH=$ARCH "$TOOL" "$APPDIR" "$OUT/CK3CharacterManager-$VERSION-linux-$ARCH.AppImage"

echo "== Done. Files in $OUT:"
ls -lh "$OUT" | grep -i linux
