"""Build typing-academy.ico from the existing PNG icons.

Pure stdlib: an .ico may embed PNG images directly (Vista+), so no
Pillow is needed. Sizes: 16, 32, 48, 64, 128, 256.
Run from anywhere: python packaging/windows/make_ico.py
"""

import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZES = (16, 32, 48, 64, 128, 256)


def build_ico(out: Path | None = None) -> Path:
    images = []
    for size in SIZES:
        png = ROOT / "packaging" / "icons" / f"{size}x{size}.png"
        images.append((size, png.read_bytes()))
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    entries, blobs = b"", b""
    for size, data in images:
        entries += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32,
            len(data), offset)
        blobs += data
        offset += len(data)
    out = out or (ROOT / "packaging" / "windows" / "typing-academy.ico")
    out.write_bytes(header + entries + blobs)
    return out


if __name__ == "__main__":
    print(build_ico())
