#!/usr/bin/env python3
"""Write the logo, a halftone dotted spiral: docs site SVGs in docs/public (ADR-021), Authelia logo.png + favicon.ico.

  scripts/gen-logo.py
"""
import math
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "docs/public"
ASSETS = ROOT / "ansible/roles/authelia/files/assets"
S, C, STEP, R = 512, 256, 8, 220
B, A0 = 0.26, 10
THEMES = {
    "dark": ("#2A3444", ["#2E9E99", "#45C8C2", "#8FE0DA", "#D8FFFB"]),
    "light": ("#E8F7F6", ["#45C8C2", "#2E9E99", "#0E6F6A", "#094F4B"]),
}


def armdist(r, th, off):
    base = math.log(r / A0) / B
    best = 9
    for n in range(-5, 6):
        d = (th - (base + 2 * math.pi * n + off)) % (2 * math.pi)
        best = min(best, d, 2 * math.pi - d)
    return best


def dots():
    random.seed(7)
    circ = []
    for gy in range(0, S, STEP):
        for gx in range(0, S, STEP):
            x, y = gx + STEP / 2 - C, gy + STEP / 2 - C
            r = math.hypot(x, y)
            if r > R or r < 4:
                continue
            th = math.atan2(y, x)
            v = 0
            for off in (0, math.pi):
                v = max(v, 1 - armdist(r, th, off) / (0.42 + 0.30 * r / R))
                v = max(v, 0.6 * (1 - armdist(r, th, off + 0.95) / (0.16 + 0.10 * r / R)))
            core = math.exp(-((r / 38) ** 2))
            v = max(v, core)
            v *= 1 - max(0, (r - 150) / (R - 150)) ** 1.5
            v += random.uniform(-0.08, 0.08)
            if v > 0.12:
                circ.append((x + C, y + C, 0.7 + v * 3.0, min(3, int(v * 3.2 + core * 1.5))))
    for _ in range(28):
        a, r = random.uniform(0, 2 * math.pi), random.uniform(60, 225)
        circ.append((C + r * math.cos(a), C + r * math.sin(a), random.uniform(0.6, 1.4), 2))
    return circ


def rgb(hexcol):
    return [int(hexcol[k : k + 2], 16) / 255 for k in (1, 3, 5)]


def raster(circ, bg, cols, n, ss=4):
    """The SVG drawn at n x n px with ss x ss samples per pixel; returns 8-bit RGBA."""
    k = S / n
    subs = [(i + 0.5) / ss for i in range(ss)]
    px = [[0.0, 0.0, 0.0, 0.0] for _ in range(n * n)]

    def paint(x0, y0, x1, y1, inside, col):
        for py in range(max(0, y0), min(n, y1)):
            for pxi in range(max(0, x0), min(n, x1)):
                hit = sum(inside((pxi + sx) * k, (py + sy) * k) for sx in subs for sy in subs)
                if hit:
                    c, p = hit / ss**2, px[py * n + pxi]
                    for j in range(3):
                        p[j] = col[j] * c + p[j] * (1 - c)
                    p[3] = c + p[3] * (1 - c)

    def tile(x, y):
        dx, dy = max(112 - x, 0, x - (S - 112)), max(112 - y, 0, y - (S - 112))
        return dx * dx + dy * dy <= 112 * 112

    paint(0, 0, n, n, tile, rgb(bg))
    for cx, cy, r, i in circ:
        inside = lambda x, y, cx=cx, cy=cy, r=r: (x - cx) ** 2 + (y - cy) ** 2 <= r * r
        paint(int((cx - r) / k), int((cy - r) / k), int((cx + r) / k) + 2, int((cy + r) / k) + 2, inside, rgb(cols[i]))
    out = bytearray()
    for r_, g, b, a in px:
        out += bytes([round(v / a * 255) if a else 0 for v in (r_, g, b)] + [round(a * 255)])
    return bytes(out)


def png(n, rgba):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    rows = b"".join(b"\0" + rgba[y * n * 4 : (y + 1) * n * 4] for y in range(n))
    ihdr = struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def ico(images):
    """ICO with PNG entries (sizes up to 255 px)."""
    out, offset = struct.pack("<HHH", 0, 1, len(images)), 6 + 16 * len(images)
    for n, data in images:
        out += struct.pack("<BBBBHHII", n, n, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return out + b"".join(data for _, data in images)


def main():
    circ = dots()
    for name, (bg, cols) in THEMES.items():
        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">',
            f'<rect width="{S}" height="{S}" rx="112" fill="{bg}"/>',
        ]
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s:.2f}" fill="{cols[i]}"/>' for x, y, s, i in circ]
        out.append("</svg>")
        (PUBLIC / f"logo-{name}.svg").write_text("\n".join(out) + "\n")
    bg, cols = THEMES["dark"]
    (ASSETS / "logo.png").write_bytes(png(256, raster(circ, bg, cols, 256)))
    (ASSETS / "favicon.ico").write_bytes(ico([(n, png(n, raster(circ, bg, cols, n))) for n in (16, 32, 48)]))


if __name__ == "__main__":
    main()
