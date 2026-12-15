#!/bin/bash
# Build the portable tarball for Linux Typing Academy (any x86_64 Linux
# distro; no installation, no root, extract and run).
#
# Usage: packaging/build-portable.sh [OUT_DIR]
# Output: linux-typing-academy-<version>-linux-x86_64.tar.gz
#
# Bundles the app + trimmed vendored PySide6. Host must provide
# python3 >= 3.11 and common desktop libraries (libGL/libEGL,
# fontconfig, libxcb, libxkbcommon). Bundled Qt needs glibc >= 2.28.
set -e
cd "$(dirname "$0")/.."
PROJECT_ROOT="$PWD"
VERSION="0.2.0"
OUT_DIR="${1:-$PROJECT_ROOT/packaging}"
NAME="linux-typing-academy-${VERSION}"
STAGE="$PROJECT_ROOT/packaging/portable-root/$NAME"

bash packaging/vendor-pyside6.sh >/dev/null
rm -rf "$PROJECT_ROOT/packaging/portable-root"
mkdir -p "$STAGE"
cp -r app "$STAGE/app"
cp -r packaging/vendor "$STAGE/vendor"
find "$STAGE" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
find "$STAGE" -name "*.pyc" -delete
cp README.md USER_MANUAL.md LICENSE "$STAGE/"
cp packaging/linux-typing-academy.desktop "$STAGE/"
mkdir -p "$STAGE/icons"
cp packaging/icons/*.png "$STAGE/icons/"

cat > "$STAGE/typing-academy" <<'EOF'
#!/bin/sh
# Linux Typing Academy — portable launcher.
HERE="$(dirname "$(readlink -f "$0")")"
PYTHONPATH="$HERE/vendor:$HERE"
export PYTHONPATH
exec /usr/bin/python3 -P -m app.main "$@"
EOF
chmod 755 "$STAGE/typing-academy"

cat > "$STAGE/README-INSTALL.md" <<EOF
# Linux Typing Academy $VERSION — portable edition

Works on any x86_64 Linux distribution. No installation, no root.

## Run

\`\`\`bash
tar -xzf linux-typing-academy-${VERSION}-linux-x86_64.tar.gz
cd $NAME
./typing-academy
\`\`\`

## Requirements

- \`python3\` 3.11 or newer at \`/usr/bin/python3\`
  (Fedora 38+, Arch, openSUSE Leap 15.6+/Tumbleweed, Debian 12+,
  Ubuntu 23.04+, Linux Mint 22+ all qualify)
- Common desktop libraries: libGL/libEGL, fontconfig, libxcb,
  libxkbcommon (present on normal desktop installs)
- glibc 2.28 or newer; x86_64 CPU
- Recommended fonts: Noto Sans + Noto Sans Bengali

Your profiles and progress are stored in
\`~/.local/share/linux-typing-academy/\` — deleting this folder does
not delete your data, and the same data is used by the .deb/AppImage.

Fully offline. MIT licence (see LICENSE). See USER_MANUAL.md.
EOF

find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/typing-academy"

mkdir -p "$OUT_DIR"
OUT="$OUT_DIR/linux-typing-academy-${VERSION}-linux-x86_64.tar.gz"
rm -f "$OUT"
tar -czf "$OUT" -C "$PROJECT_ROOT/packaging/portable-root" "$NAME"
echo "Built: $OUT ($(du -h "$OUT" | cut -f1))"
