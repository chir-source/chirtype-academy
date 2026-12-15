#!/bin/bash
# Build the AppImage for Linux Typing Academy (universal Linux format:
# Fedora, Arch, openSUSE, Debian, Ubuntu, Mint, ...).
#
# Usage: packaging/build-appimage.sh [OUT_DIR]
# Output: Linux-Typing-Academy-<version>-x86_64.AppImage
#
# The AppImage bundles the app and a trimmed vendored PySide6
# (QtCore/QtGui/QtWidgets). It does NOT bundle Python: the host must
# provide /usr/bin/python3 >= 3.11 plus common desktop libraries
# (libGL/libEGL, fontconfig, libxcb, libxkbcommon — present on any
# normal desktop install). Bundled Qt needs glibc >= 2.28.
#
# Needs appimagetool: set APPIMAGETOOL, or it is downloaded once to
# /tmp/appimagetool.AppImage from the AppImage project's GitHub.
set -e
cd "$(dirname "$0")/.."
PROJECT_ROOT="$PWD"
VERSION="0.2.0"
OUT_DIR="${1:-$PROJECT_ROOT/packaging}"
APPIMAGETOOL="${APPIMAGETOOL:-/tmp/appimagetool.AppImage}"

# --- stage AppDir -----------------------------------------------------------
bash packaging/vendor-pyside6.sh >/dev/null
APPDIR="$PROJECT_ROOT/packaging/AppDir"
LIBDIR="$APPDIR/usr/lib/linux-typing-academy"
rm -rf "$APPDIR"
mkdir -p "$LIBDIR" "$APPDIR/usr/share/doc/linux-typing-academy" \
         "$APPDIR/usr/share/applications"
cp -r app "$LIBDIR/app"
cp -r packaging/vendor "$LIBDIR/vendor"
find "$LIBDIR" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
find "$LIBDIR" -name "*.pyc" -delete
cp README.md USER_MANUAL.md LICENSE "$APPDIR/usr/share/doc/linux-typing-academy/"

# AppRun: everything relative to $APPDIR; fixed PYTHONPATH (never the
# caller's) and -P so the cwd cannot shadow app/PySide6 modules.
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
# Linux Typing Academy — AppImage entry point.
HERE="$(dirname "$(readlink -f "$0")")"
PYTHONPATH="$HERE/usr/lib/linux-typing-academy/vendor:$HERE/usr/lib/linux-typing-academy"
export PYTHONPATH
exec /usr/bin/python3 -P -m app.main "$@"
EOF
chmod 755 "$APPDIR/AppRun"

# Desktop file + icon at the AppDir root (appimagetool requirement).
# Exec/Icon must match the AppImage conventions.
sed -e 's/^Exec=.*/Exec=AppRun/' \
    packaging/linux-typing-academy.desktop \
    > "$APPDIR/linux-typing-academy.desktop"
cp "$APPDIR/linux-typing-academy.desktop" "$APPDIR/usr/share/applications/"
if [ ! -f packaging/icons/256x256.png ]; then
    bash packaging/render-icons.sh
fi
cp packaging/icons/256x256.png "$APPDIR/linux-typing-academy.png"
ln -sf linux-typing-academy.png "$APPDIR/.DirIcon"
find "$APPDIR" -type d -exec chmod 755 {} +
find "$APPDIR" -type f -exec chmod 644 {} +
chmod 755 "$APPDIR/AppRun"
chmod -R a+rX "$APPDIR"

# --- appimagetool ------------------------------------------------------------
if [ ! -x "$APPIMAGETOOL" ]; then
    echo "Downloading appimagetool..."
    curl -L --fail -o "$APPIMAGETOOL" \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$APPIMAGETOOL"
fi

mkdir -p "$OUT_DIR"
OUT="$OUT_DIR/Linux-Typing-Academy-${VERSION}-x86_64.AppImage"
rm -f "$OUT"
# --appimage-extract-and-run works without FUSE (containers/VMs).
ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APPDIR" "$OUT"
echo "Built: $OUT ($(du -h "$OUT" | cut -f1))"
