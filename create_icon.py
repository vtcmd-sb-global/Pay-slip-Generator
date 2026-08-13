#!/usr/bin/env python3
"""
Generate a simple application icon (app_icon.ico) for the
Payslip Generator – APTECH Gulshan Campus.

Uses Pillow if available; otherwise writes a minimal valid ICO
with pure Python so the build never fails for lack of an icon.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _make_png(size: int, rgba_pixels: bytes) -> bytes:
    """Build a minimal RGBA PNG from raw pixel data."""
    raw = b""
    stride = size * 4
    for y in range(size):
        raw += b"\x00" + rgba_pixels[y * stride : (y + 1) * stride]
    compressed = zlib.compress(raw, 9)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def _draw_icon(size: int) -> bytes:
    """Draw a blue rounded-rectangle with a white document / receipt glyph."""
    pixels = bytearray(size * size * 4)
    cx, cy = size // 2, size // 2
    r_outer = size // 2 - 2

    def set_px(x: int, y: int, r: int, g: int, b: int, a: int = 255):
        if 0 <= x < size and 0 <= y < size:
            i = (y * size + x) * 4
            pixels[i : i + 4] = bytes((r, g, b, a))

    # Background circle (Aptech-ish blue)
    for y in range(size):
        for x in range(size):
            dx, dy = x - cx, y - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= r_outer:
                alpha = 255 if dist < r_outer - 1.5 else int(255 * (r_outer - dist) / 1.5)
                set_px(x, y, 13, 71, 161, alpha)  # #0d47a1

    # White document rectangle
    margin = size // 5
    doc_l, doc_t = margin, margin - 1
    doc_r, doc_b = size - margin, size - margin + 1
    for y in range(doc_t, doc_b):
        for x in range(doc_l, doc_r):
            set_px(x, y, 255, 255, 255, 255)

    # Folded corner
    fold = size // 8
    for y in range(doc_t, doc_t + fold):
        for x in range(doc_r - fold + (y - doc_t), doc_r):
            set_px(x, y, 13, 71, 161, 255)
        fx = doc_r - fold + (y - doc_t)
        if doc_l <= fx < doc_r:
            set_px(fx, y, 200, 220, 240, 255)

    # Horizontal lines (text lines on the document)
    line_color = (13, 71, 161, 200)
    for i, ly in enumerate(range(doc_t + size // 5, doc_b - size // 10, max(2, size // 12))):
        if i >= 4:
            break
        for x in range(doc_l + 3, doc_r - 3):
            set_px(x, ly, *line_color[:3], line_color[3])

    return bytes(pixels)


def create_ico(path: Path, sizes=(16, 32, 48, 64, 256)):
    """Write a multi-resolution ICO file."""
    images = []
    for s in sizes:
        rgba = _draw_icon(s)
        png = _make_png(s, rgba)
        images.append((s, png))

    num = len(images)
    header = struct.pack("<HHH", 0, 1, num)

    dir_entries = []
    offset = 6 + 16 * num
    data_blobs = []
    for s, png in images:
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        entry = struct.pack(
            "<BBBBHHII",
            w, h, 0, 0,
            1, 32,
            len(png),
            offset,
        )
        dir_entries.append(entry)
        data_blobs.append(png)
        offset += len(png)

    with open(path, "wb") as f:
        f.write(header)
        for e in dir_entries:
            f.write(e)
        for blob in data_blobs:
            f.write(blob)

    print(f"Created {path} ({path.stat().st_size} bytes)")


def main():
    out = Path(__file__).parent / "app_icon.ico"
    try:
        from PIL import Image, ImageDraw

        sizes = [16, 32, 48, 64, 128, 256]
        images = []
        for s in sizes:
            img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            margin = max(1, s // 16)
            draw.ellipse(
                [margin, margin, s - margin - 1, s - margin - 1],
                fill=(13, 71, 161, 255),
            )
            m = s // 5
            draw.rectangle([m, m - 1, s - m, s - m + 1], fill=(255, 255, 255, 255))
            fold = s // 8
            draw.polygon(
                [(s - m - fold, m - 1), (s - m, m - 1), (s - m, m - 1 + fold)],
                fill=(13, 71, 161, 255),
            )
            for i in range(4):
                y = m + s // 5 + i * max(2, s // 12)
                if y < s - m - 2:
                    draw.line([(m + 3, y), (s - m - 3, y)], fill=(13, 71, 161, 200), width=max(1, s // 64))
            images.append(img)

        images[0].save(
            out,
            format="ICO",
            sizes=[(s, s) for s in sizes],
            append_images=images[1:],
        )
        print(f"Created {out} with Pillow ({out.stat().st_size} bytes)")
    except ImportError:
        create_ico(out)


if __name__ == "__main__":
    main()
