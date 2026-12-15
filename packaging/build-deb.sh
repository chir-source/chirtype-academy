#!/bin/bash
# Build the .deb for ChirType Academy (package id stays
# linux-typing-academy so existing installs upgrade in place).
# Usage: packaging/build-deb.sh [OUT_DIR]
# Installs app under /usr/lib/linux-typing-academy, launcher
# /usr/bin/typing-academy, desktop file, icons and docs.
# PySide6 is vendored trimmed (Mint 22 ships no python3-pyside6 apt
# package); see packaging/vendor-pyside6.sh. Fully offline at runtime.
set -e
cd "$(dirname "$0")/.."
PROJECT_ROOT="$PWD"
VERSION="0.4.0"
OUT_DIR="${1:-$PROJECT_ROOT/packaging}"
STAGE="$PROJECT_ROOT/packaging/deb-root"
LIBDIR="$STAGE/usr/lib/linux-typing-academy"

rm -rf "$STAGE"
mkdir -p "$STAGE/DEBIAN" "$LIBDIR" "$STAGE/usr/bin" \
         "$STAGE/usr/share/applications" \
         "$STAGE/usr/share/doc/linux-typing-academy"

# App code (no caches).
cp -r app "$LIBDIR/app"
find "$LIBDIR/app" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
find "$LIBDIR/app" -name "*.pyc" -delete

# Vendored PySide6 (QtCore/QtGui/QtWidgets only).
bash packaging/vendor-pyside6.sh >/dev/null
cp -r packaging/vendor "$LIBDIR/vendor"
find "$LIBDIR/vendor" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
find "$LIBDIR/vendor" -name "*.pyc" -delete

# Launcher.
cat > "$STAGE/usr/bin/typing-academy" <<'EOF'
#!/bin/sh
# ChirType Academy — installed launcher.
# Fixed PYTHONPATH only (never inherit the caller's) and -P so the
# current directory cannot shadow app/PySide6 modules.
PYTHONPATH=/usr/lib/linux-typing-academy/vendor:/usr/lib/linux-typing-academy
export PYTHONPATH
exec /usr/bin/python3 -P -m app.main "$@"
EOF
chmod 755 "$STAGE/usr/bin/typing-academy"
ln -sf typing-academy "$STAGE/usr/bin/chirtype-academy"

# Desktop file and icons.
if [ ! -f packaging/icons/256x256.png ]; then
    bash packaging/render-icons.sh
fi
cp packaging/linux-typing-academy.desktop "$STAGE/usr/share/applications/"
for size in 16 32 48 64 128 256; do
    dest="$STAGE/usr/share/icons/hicolor/${size}x${size}/apps"
    mkdir -p "$dest"
    cp "packaging/icons/${size}x${size}.png" "$dest/linux-typing-academy.png"
done

# Docs.
cp README.md USER_MANUAL.md "$STAGE/usr/share/doc/linux-typing-academy/"
cp LICENSE "$STAGE/usr/share/doc/linux-typing-academy/copyright"
gzip -9 -c packaging/debian-changelog \
    > "$STAGE/usr/share/doc/linux-typing-academy/changelog.gz"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: linux-typing-academy
Version: $VERSION
Section: education
Priority: optional
Architecture: amd64
Maintainer: Sathi Patra
Depends: python3 (>= 3.11), libc6, libstdc++6, libgcc-s1, libxcb1, libxcb-render0, libxcb-shm0, zlib1g, libzstd1, libgssapi-krb5-2, libgl1, libglx-mesa0, libglvnd0, libegl1, libfontconfig1, libfreetype6, libglib2.0-0, libdbus-1-3, libx11-6, libx11-xcb1, libxau6, libxdmcp6, libxkbcommon0, libxkbcommon-x11-0, libpng16-16, libcap2, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-util1, libxcb-xkb1, libxcb-randr0, libxcb-shape0, libxcb-sync1, libxcb-xfixes0, libxcb-xinerama0
Recommends: fonts-noto, fonts-noto-core
Description: Professional offline typing tutor for English and Bengali
 ChirType Academy (formerly Linux Typing Academy) is a free,
 offline English and Bengali typing tutor: structured
 5-level English curriculum and Bengali course, real-time practice with
 a finger-guided virtual keyboard, timed tests, adaptive accuracy
 training, statistics with charts and CSV/PDF reports, typing games,
 custom practice and multiple local profiles. Fully offline; all data
 stays on the user's computer.
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
exit 0
EOF
chmod 755 "$STAGE/DEBIAN/postinst"

find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/usr/bin/typing-academy" "$STAGE/DEBIAN/postinst"
ln -sf typing-academy "$STAGE/usr/bin/chirtype-academy"

mkdir -p "$OUT_DIR"
DEB="$OUT_DIR/ChirType-Academy-${VERSION}-Linux-amd64.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$DEB"
echo "Built $DEB ($(du -h "$DEB" | cut -f1))"
