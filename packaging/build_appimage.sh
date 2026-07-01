#!/usr/bin/env bash
#
# Build a self-contained AppImage for garmin-hr-to-subsurface.
#
# Produces ./dist/garmin-hr-to-subsurface-x86_64.AppImage
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

APP=garmin-hr-to-subsurface
ARCH="${ARCH:-x86_64}"

# Optional version (e.g. a release tag) embedded in the output filename.
# When set, the AppImage is named "$APP-$VERSION-$ARCH.AppImage".
VERSION="${VERSION:-}"

# Interpreter used to freeze the app. Override with PYTHON=... when building
# inside an old-glibc container (e.g. manylinux2014's /opt/python/cp311-cp311)
# so the resulting binary links against glibc 2.17 and runs on older systems.
PYTHON="${PYTHON:-python}"

# 1. Freeze the application into a single binary with PyInstaller.
"$PYTHON" -m pip install --upgrade pyinstaller
"$PYTHON" -m pip install -e .
"$PYTHON" -m PyInstaller \
  --noconfirm --clean --onefile \
  --name "$APP" \
  --collect-submodules fitparse \
  packaging/main.py

# 2. Lay out an AppDir.
APPDIR="build/${APP}.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp "dist/$APP" "$APPDIR/usr/bin/$APP"
cp "packaging/$APP.desktop" "$APPDIR/$APP.desktop"

# Minimal placeholder icon (AppImage requires one to exist).
ICON="$APPDIR/$APP.png"
if command -v convert >/dev/null 2>&1; then
  convert -size 64x64 xc:steelblue "$ICON"
else
  # 1x1 transparent PNG fallback.
  printf '\x89PNG\r\n\x1a\n' > "$ICON"
  base64 -d >> "$ICON" <<'EOF'
AAAADUlIRFIAAAABAAAAAQgGAAAAH3RhTQAAAApJREFUeJxjYAAAAAIAAeIhvDMAAAAASUVORK5CYII=
EOF
fi

cat > "$APPDIR/AppRun" <<EOF
#!/bin/sh
HERE="\$(dirname "\$(readlink -f "\$0")")"
exec "\$HERE/usr/bin/$APP" "\$@"
EOF
chmod +x "$APPDIR/AppRun"

# 3. Package with appimagetool.
TOOL="build/appimagetool-${ARCH}.AppImage"
if [ ! -x "$TOOL" ]; then
  curl -fsSL -o "$TOOL" \
    "https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-${ARCH}.AppImage"
  chmod +x "$TOOL"
fi

mkdir -p dist
if [ -n "$VERSION" ]; then
  OUT="dist/${APP}-${VERSION}-${ARCH}.AppImage"
else
  OUT="dist/${APP}-${ARCH}.AppImage"
fi
ARCH="$ARCH" "$TOOL" --appimage-extract-and-run "$APPDIR" "$OUT"

echo "Built $OUT"
