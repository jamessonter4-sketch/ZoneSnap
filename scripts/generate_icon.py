"""Generate ZoneSnap application icon (assets/zonesnap.ico).

Standalone script — uses PySide6 QPainter to render the Z-logo at
multiple sizes and packs them into a Windows ICO file.

Usage:
    python scripts/generate_icon.py
"""

from __future__ import annotations

import struct
import sys
from io import BytesIO
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QApplication


def render_icon(size: int) -> QImage:
    """Render the Z-logo at the given pixel size."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(QColor(30, 30, 50))

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    # Border
    pen_width = max(1, size // 20)
    painter.setPen(QPen(QColor(120, 160, 255), pen_width))
    margin = pen_width
    painter.drawRect(margin, margin, size - 2 * margin - 1, size - 2 * margin - 1)

    # Letter Z
    painter.setPen(QColor(200, 200, 220))
    font = painter.font()
    font.setPixelSize(int(size * 0.6))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(img.rect(), int(Qt.AlignmentFlag.AlignCenter), "Z")

    painter.end()
    return img


def image_to_png_bytes(img: QImage) -> bytes:
    """Convert a QImage to PNG bytes."""
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def build_ico(sizes: list[int]) -> bytes:
    """Build an ICO file containing multiple sizes."""
    images: list[bytes] = []
    for size in sizes:
        img = render_icon(size)
        images.append(image_to_png_bytes(img))

    # ICO header: reserved(2) + type(2) + count(2)
    header = struct.pack("<HHH", 0, 1, len(sizes))

    # Calculate offsets: header(6) + entries(16 each) + image data
    entries_size = 16 * len(sizes)
    offset = 6 + entries_size

    entries = BytesIO()
    data = BytesIO()

    for i, size in enumerate(sizes):
        png_data = images[i]
        w = 0 if size >= 256 else size  # 0 means 256 in ICO
        h = w
        entries.write(
            struct.pack(
                "<BBBBHHII",
                w,  # width
                h,  # height
                0,  # color palette
                0,  # reserved
                1,  # color planes
                32,  # bits per pixel
                len(png_data),  # size of image data
                offset,  # offset to image data
            )
        )
        data.write(png_data)
        offset += len(png_data)

    return header + entries.getvalue() + data.getvalue()


def main() -> None:
    """Generate the icon file."""
    app = QApplication(sys.argv)  # noqa: F841

    sizes = [16, 24, 32, 48, 64, 128, 256]
    ico_bytes = build_ico(sizes)

    out_path = Path(__file__).resolve().parent.parent / "assets" / "zonesnap.ico"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(ico_bytes)
    print(f"Generated {out_path} ({len(ico_bytes)} bytes, {len(sizes)} sizes)")


if __name__ == "__main__":
    main()
