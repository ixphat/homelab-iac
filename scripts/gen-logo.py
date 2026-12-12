#!/usr/bin/env python3
"""Write the docs site logo, a halftone dotted spiral, to docs/public/logo-dark.svg and logo-light.svg (ADR-021).

  scripts/gen-logo.py
"""
import math
import random
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "docs/public"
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


if __name__ == "__main__":
    main()
