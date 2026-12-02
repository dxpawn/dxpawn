#!/usr/bin/env python3
"""Generate 8 high-res (74x35) Hybrid Rich ASCII & Braille 3D animated terminal hero SVGs:
  1. assets/hero-cosmos.svg         — Hybrid Rich 3D Solar System -> Milky Way Galaxy
  2. assets/hero-cosmos-braille.svg — Ultra-fine 148x140 Braille Dot Matrix 3D Cosmos
  3. assets/hero-koi.svg            — High-res 3D Koi Pond with 4 sinuous koi & lily pads
  4. assets/hero-jellyfish.svg      — Translucent Hybrid 3D Bioluminescent Jellyfish
  5. assets/hero-flower.svg         — Lush 22-petal 3D Blooming Flower + 6 green leaves
  6. assets/hero-polyhedra.svg      — Slow 3D Morphing Polyhedra + Icosahedron + Atom rings
  7. assets/hero-atom.svg           — Calm 3D Orbiting Atom with glowing comet electrons
  8. assets/hero-gura.svg           — High-res Animated Colored ASCII Gura Drumming
"""

from __future__ import annotations

import argparse
import math
import sys
from html import escape
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from themes import THEMES, TOKEN_TO_CLASS

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_WEBP = REPO_ROOT / "gura-drum.webp"
ASSETS_DIR = REPO_ROOT / "assets"

COLS = 74
ROWS = 35

# Curated 30-step Rich Classic ASCII luminance ramp (lightest -> densest in JetBrains Mono)
RICH_RAMP = " .`',:;~-_+<>!i|/()rcvxnuozmwqpdbkh#%&8BWM@"

# Braille sub-pixel bit mapping for (sub_x in 0..1, sub_y in 0..3)
BRAILLE_BITS = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)


# ---------------------------------------------------------------------------
# 3D Math Helpers
# ---------------------------------------------------------------------------

def rot_x(x: float, y: float, z: float, a: float) -> tuple[float, float, float]:
    ca, sa = math.cos(a), math.sin(a)
    return x, y * ca - z * sa, y * sa + z * ca


def rot_y(x: float, y: float, z: float, a: float) -> tuple[float, float, float]:
    ca, sa = math.cos(a), math.sin(a)
    return x * ca + z * sa, y, -x * sa + z * ca


def rot_z(x: float, y: float, z: float, a: float) -> tuple[float, float, float]:
    ca, sa = math.cos(a), math.sin(a)
    return x * ca - y * sa, x * sa + y * ca, z


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def shade_char(lum: float, ramp: str = RICH_RAMP) -> str:
    idx = min(len(ramp) - 1, max(1, int(lum * (len(ramp) - 1))))
    return ramp[idx]


def contour_char(nx: float, ny: float) -> str:
    """Pick a crisp organic ASCII contour character aligned to the 2D tangent of a 3D normal."""
    # Tangent is perpendicular to screen normal (nx, ny): (-ny, nx)
    ang = (math.degrees(math.atan2(nx, -ny)) + 180.0) % 180.0
    if ang < 18 or ang >= 162:
        return "~" if ny > 0 else "_"
    if ang < 58:
        return "/"
    if ang < 122:
        return "(" if nx < 0 else ")"
    return "\\"


# ---------------------------------------------------------------------------
# High-Res 74x35 Hybrid Rich ASCII 3D Canvas
# ---------------------------------------------------------------------------

class AsciiCanvas3D:
    def __init__(self, cols: int = COLS, rows: int = ROWS, cam_z: float = 4.9, focal: float = 68.0):
        self.cols = cols
        self.rows = rows
        self.cam_z = cam_z
        self.focal = focal
        self.char_aspect = 0.54
        self.zbuf = [[-1e9] * cols for _ in range(rows)]
        self.cbuf: list[list[tuple[str, str]]] = [[(" ", "")] * cols for _ in range(rows)]

    def project(self, x: float, y: float, z: float) -> tuple[int, int, float] | None:
        dz = self.cam_z - z
        if dz <= 0.35:
            return None
        inv = self.focal / dz
        col = int(round(self.cols * 0.5 + x * inv))
        row = int(round(self.rows * 0.5 - y * inv * self.char_aspect))
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return col, row, z
        return None

    def plot(self, x: float, y: float, z: float, ch: str, tok: str) -> None:
        proj = self.project(x, y, z)
        if proj is None:
            return
        col, row, depth = proj
        if depth > self.zbuf[row][col]:
            self.zbuf[row][col] = depth
            self.cbuf[row][col] = (ch, tok)

    def plot_glow(self, x: float, y: float, z: float, core_ch: str, core_tok: str, halo_tok: str) -> None:
        proj = self.project(x, y, z)
        if proj is None:
            return
        col, row, depth = proj
        for dr, dc, c_sub, t_sub, dz_off in (
            (0, 0, core_ch, core_tok, 0.0),
            (0, -1, "✧", halo_tok, -0.05),
            (0, 1, "✧", halo_tok, -0.05),
            (-1, 0, "·", halo_tok, -0.07),
            (1, 0, "·", halo_tok, -0.07),
        ):
            rr, cc = row + dr, col + dc
            if 0 <= rr < self.rows and 0 <= cc < self.cols and depth + dz_off > self.zbuf[rr][cc]:
                self.zbuf[rr][cc] = depth + dz_off
                self.cbuf[rr][cc] = (c_sub, t_sub)

    def draw_line(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        front_tok: str,
        back_tok: str,
        steps: int = 64,
        front_ch: str | None = None,
    ) -> None:
        x0, y0, z0 = p0
        x1, y1, z1 = p1
        pr0 = self.project(x0, y0, z0)
        pr1 = self.project(x1, y1, z1)
        if pr0 and pr1:
            dx = pr1[0] - pr0[0]
            dy = (pr1[1] - pr0[1]) * 1.85
            ang = (math.degrees(math.atan2(dy, dx)) + 180) % 180
            dir_ch = "─" if (ang < 20 or ang >= 160) else "\\" if ang < 68 else "│" if ang < 112 else "/"
        else:
            dir_ch = "⋆"

        for i in range(steps + 1):
            t = i / steps
            x, y, z = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
            if z > 0.25:
                ch, tok = (front_ch if front_ch else dir_ch), front_tok
            elif z > -0.40:
                ch, tok = (":" if front_ch is None else front_ch), front_tok
            else:
                ch, tok = "·", back_tok
            self.plot(x, y, z, ch, tok)

    def draw_sphere(
        self,
        cx: float,
        cy: float,
        cz: float,
        radius: float,
        bright_tok: str,
        mid_tok: str,
        dark_tok: str,
        light: tuple[float, float, float] = (0.45, 0.65, 0.62),
        n_lat: int = 18,
        n_lon: int = 30,
    ) -> None:
        lx, ly, lz = light
        for i in range(n_lat + 1):
            phi = -math.pi * 0.5 + math.pi * i / n_lat
            cphi, sphi = math.cos(phi), math.sin(phi)
            for j in range(n_lon):
                theta = 2 * math.pi * j / n_lon
                nx, ny, nz = cphi * math.cos(theta), sphi, cphi * math.sin(theta)
                if nz < -0.22:
                    continue
                lum = max(0.08, min(1.0, 0.14 + 0.86 * max(0.0, nx * lx + ny * ly + nz * lz)))
                ch = contour_char(nx, ny) if nz < 0.18 else shade_char(lum)
                tok = bright_tok if lum > 0.72 else mid_tok if lum > 0.36 else dark_tok
                self.plot(cx + nx * radius, cy + ny * radius, cz + nz * radius, ch, tok)


# ---------------------------------------------------------------------------
# Ultra-Fine Braille Dot Matrix 3D Canvas (148 x 140 virtual pixels!)
# ---------------------------------------------------------------------------

class BrailleCanvas3D:
    """2x4 sub-pixel Unicode Braille 3D renderer (148x140 dots inside 74x35 chars!)."""

    def __init__(self, cols: int = COLS, rows: int = ROWS, cam_z: float = 5.2, focal: float = 138.0):
        self.cols = cols
        self.rows = rows
        self.pw = cols * 2
        self.ph = rows * 4
        self.cam_z = cam_z
        self.focal = focal
        self.zbuf = [[-1e9] * cols for _ in range(rows)]
        self.bits = [[0] * cols for _ in range(rows)]
        self.toks = [[""] * cols for _ in range(rows)]
        self.override: list[list[tuple[str, str] | None]] = [[None] * cols for _ in range(rows)]

    def plot_dot(self, x: float, y: float, z: float, tok: str) -> None:
        dz = self.cam_z - z
        if dz <= 0.35:
            return
        inv = self.focal / dz
        px = int(round(self.pw * 0.5 + x * inv))
        py = int(round(self.ph * 0.5 - y * inv * 1.04))
        if 0 <= px < self.pw and 0 <= py < self.ph:
            col, row = px // 2, py // 4
            sx, sy = px % 2, py % 4
            self.bits[row][col] |= BRAILLE_BITS[sy][sx]
            if z > self.zbuf[row][col]:
                self.zbuf[row][col] = z
                self.toks[row][col] = tok

    def plot_star(self, x: float, y: float, z: float, ch: str, tok: str) -> None:
        dz = self.cam_z - z
        if dz <= 0.35:
            return
        inv = self.focal / dz
        col = int(round((self.pw * 0.5 + x * inv) / 2.0))
        row = int(round((self.ph * 0.5 - y * inv * 1.04) / 4.0))
        if 0 <= col < self.cols and 0 <= row < self.rows and z > self.zbuf[row][col]:
            self.zbuf[row][col] = z
            self.override[row][col] = (ch, tok)

    def to_grid(self) -> list[list[tuple[str, str]]]:
        grid = []
        for r in range(self.rows):
            line = []
            for c in range(self.cols):
                ov = self.override[r][c]
                if ov is not None:
                    line.append(ov)
                elif self.bits[r][c]:
                    line.append((chr(0x2800 + self.bits[r][c]), self.toks[r][c]))
                else:
                    line.append((" ", ""))
            grid.append(line)
        return grid


# ---------------------------------------------------------------------------
# 1. Hybrid Rich 3D Cosmos: Solar System -> Milky Way Galaxy
# ---------------------------------------------------------------------------

def generate_cosmos_frames(n_frames: int = 52) -> list[list[list[tuple[str, str]]]]:
    frames = []
    bg_stars = [
        (math.sin(i * 12.9898) * 2.45, math.cos(i * 78.233) * 1.65, -1.6 - (i % 5) * 0.25,
         ["white", "lavender", "sapphire", "yellow", "pink"][i % 5], i * 0.7)
        for i in range(56)
    ]

    galaxy_pts = []
    n_arms = 4
    arm_colors = ["lavender", "sapphire", "pink", "mauve"]
    for arm in range(n_arms):
        base_a = 2 * math.pi * arm / n_arms
        for k in range(105):
            u = (k + 1) / 105.0
            r = 0.16 + (u ** 0.84) * 2.28
            theta = base_a + u * 4.85
            jitter_a = 0.24 * math.sin(k * 9.7 + arm * 3.1) * (0.25 + u)
            jitter_r = 0.14 * math.cos(k * 5.3 + arm * 2.7) * (0.20 + u)
            jitter_z = 0.16 * math.sin(k * 13.1 + arm) * (1.0 - 0.65 * u)
            rr, aa = r + jitter_r, theta + jitter_a
            if u < 0.18:
                tok, ch = ("white" if u < 0.09 else "yellow"), ("▓" if u < 0.09 else "✦")
            elif u < 0.48:
                tok = "peach" if k % 4 == 0 else arm_colors[arm]
                ch = "▒" if k % 5 == 0 else "✦" if k % 3 == 0 else "✧" if k % 2 == 0 else "⋆"
            elif u < 0.78:
                tok = arm_colors[arm]
                ch = "░" if k % 5 == 0 else "✧" if k % 3 == 0 else "⋆" if k % 2 == 0 else "◦"
            else:
                tok = "sky" if k % 3 == 0 else "subtext0"
                ch = "⋆" if k % 4 == 0 else "·"
            galaxy_pts.append((rr, aa, jitter_z, ch, tok, u))

    planets = [
        (0.64, 0.11, 3.0, 0.4, "subtext1", "overlay0", "surface2", False),
        (1.02, 0.18, 2.0, 2.1, "white",    "blue",     "sapphire", False),
        (1.38, 0.14, 1.0, 4.3, "peach",    "red",      "maroon",   False),
        (1.88, 0.23, 1.0, 1.1, "yellow",   "peach",    "drum",     True),
        (2.28, 0.15, 1.0, 3.6, "sky",      "sapphire", "blue",     False),
    ]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        if t < 0.36:
            g = 0.0
        elif t < 0.52:
            g = smoothstep(0.36, 0.52, t)
        elif t < 0.84:
            g = 1.0
        else:
            g = 1.0 - smoothstep(0.84, 1.0, t)

        tilt_x = 0.52 + 0.44 * g + 0.05 * math.sin(tau)
        roll_z = 0.16 * math.sin(tau)
        canvas = AsciiCanvas3D(cam_z=5.2, focal=69.0)

        def space_xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            return rot_z(*rot_x(x, y, z, tilt_x), roll_z)

        # Twinkling deep-space stars using celestial Unicode glyphs
        for sx, sy, sz, stok, sph in bg_stars:
            tw = math.sin(tau * 2 + sph)
            if tw > -0.40:
                ch = "✦" if tw > 0.80 else "✧" if tw > 0.45 else "⋆" if tw > 0.0 else "·"
                canvas.plot(sx, sy, sz, ch, stok)

        if g < 0.96:
            ss_scale = 1.0 - 0.82 * g
            sun_r = 0.37 * ss_scale
            canvas.draw_sphere(0.0, 0.0, 0.0, max(0.10, sun_r), "white", "yellow", "peach", n_lat=14, n_lon=22)
            if ss_scale > 0.35:
                for k in range(16):
                    ca = 2 * math.pi * k / 16.0 + tau
                    rx, ry, rz = space_xf((sun_r + 0.11) * math.cos(ca), 0.0, (sun_r + 0.11) * math.sin(ca))
                    canvas.plot(rx, ry, rz, "✦" if k % 2 == 0 else "░", "yellow" if k % 2 == 0 else "peach")

            for orad, prad, spd, ph0, c_hi, c_mid, c_lo, has_rings in planets:
                r_s = orad * ss_scale
                for k in range(96):
                    if k % 2 == 0:
                        oa = 2 * math.pi * k / 96.0
                        ox, oy, oz = space_xf(r_s * math.cos(oa), 0.0, r_s * math.sin(oa))
                        canvas.plot(ox, oy, oz, "─" if oz > 0.35 else "·", "surface2" if oz > 0 else "surface1")

                pa = ph0 + spd * tau
                px, py, pz = space_xf(r_s * math.cos(pa), 0.0, r_s * math.sin(pa))
                pr_s = max(0.06, prad * ss_scale)
                if pr_s > 0.10:
                    canvas.draw_sphere(px, py, pz, pr_s, c_hi, c_mid, c_lo, n_lat=10, n_lon=16)
                else:
                    canvas.plot(px, py, pz + 0.05, "◈", c_hi)

                if has_rings and ss_scale > 0.40:
                    for rk in range(48):
                        ra = 2 * math.pi * rk / 48.0
                        for rr_m, rch, rtok in ((1.50, "▒", "yellow"), (1.82, "░", "peach"), (2.06, "~", "rosewater")):
                            rx0, ry0, rz0 = pr_s * rr_m * math.cos(ra), 0.0, pr_s * rr_m * math.sin(ra)
                            rx0, ry0, rz0 = rot_z(*rot_x(rx0, ry0, rz0, 0.45), 0.35)
                            wx, wy, wz = space_xf(r_s * math.cos(pa) + rx0, ry0, r_s * math.sin(pa) + rz0)
                            canvas.plot(wx, wy, wz, rch, rtok)

        if g > 0.04:
            gal_scale = 0.25 + 0.85 * g
            gal_spin = tau
            canvas.draw_sphere(0.0, 0.0, 0.0, 0.32 * gal_scale, "white", "yellow", "peach", n_lat=10, n_lon=16)
            for rr, aa, jz, ch, tok, u in galaxy_pts:
                if u > g * 1.15:
                    continue
                r_cur = rr * gal_scale
                a_cur = aa + gal_spin
                wx, wy, wz = space_xf(r_cur * math.cos(a_cur), jz * gal_scale, r_cur * math.sin(a_cur))
                canvas.plot(wx, wy, wz, ch, tok)

            if g > 0.55:
                ct = (t - 0.55) / 0.45
                cx0, cy0 = -2.0 + ct * 4.0, 1.10 - ct * 0.88
                for step in range(10):
                    canvas.plot(cx0 - step * 0.09, cy0 + step * 0.022, 0.45,
                                "✦" if step == 0 else "✧" if step < 3 else "─" if step < 7 else "·",
                                "white" if step == 0 else "sky" if step < 5 else "surface2")

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 2. Ultra-Fine 148x140 Braille Dot Matrix 3D Cosmos (Solar System -> Milky Way)
# ---------------------------------------------------------------------------

def generate_cosmos_braille_frames(n_frames: int = 52) -> list[list[list[tuple[str, str]]]]:
    frames = []
    # High-density logarithmic spiral galaxy (600 sub-pixel dots!)
    gal_dots = []
    arm_toks = ["lavender", "sapphire", "pink", "mauve"]
    for arm in range(4):
        ba = 2 * math.pi * arm / 4.0
        for k in range(150):
            u = (k + 1) / 150.0
            r = 0.10 + (u ** 0.82) * 2.25
            th = ba + u * 5.1
            ja = 0.25 * math.sin(k * 7.3 + arm * 2.9) * (0.2 + u)
            jr = 0.14 * math.cos(k * 4.7 + arm * 1.7) * (0.2 + u)
            jz = 0.14 * math.sin(k * 11.3 + arm) * (1.0 - 0.7 * u)
            tok = "white" if u < 0.12 else "yellow" if u < 0.24 else "peach" if (u < 0.42 and k % 3 == 0) else arm_toks[arm] if u < 0.82 else "sky"
            gal_dots.append((r + jr, th + ja, jz, tok, u))

    planets = [
        (0.65, 0.10, 3.0, 0.5, "subtext1", False),
        (1.04, 0.17, 2.0, 2.2, "blue",     False),
        (1.42, 0.13, 1.0, 4.4, "red",      False),
        (1.90, 0.22, 1.0, 1.0, "peach",    True),
        (2.30, 0.14, 1.0, 3.5, "sapphire", False),
    ]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        if t < 0.36:
            g = 0.0
        elif t < 0.52:
            g = smoothstep(0.36, 0.52, t)
        elif t < 0.84:
            g = 1.0
        else:
            g = 1.0 - smoothstep(0.84, 1.0, t)

        tilt_x = 0.54 + 0.42 * g + 0.05 * math.sin(tau)
        roll_z = 0.15 * math.sin(tau)
        bc = BrailleCanvas3D(cam_z=5.2, focal=138.0)

        def sxf(x: float, y: float, z: float) -> tuple[float, float, float]:
            return rot_z(*rot_x(x, y, z, tilt_x), roll_z)

        # Twinkling crisp stars
        for i in range(36):
            sx, sy, sz = math.sin(i * 12.9898) * 2.4, math.cos(i * 78.233) * 1.65, -1.6
            tw = math.sin(tau * 2 + i * 0.8)
            tok = ["white", "lavender", "sapphire", "yellow", "pink"][i % 5]
            if tw > 0.72:
                bc.plot_star(sx, sy, sz, "✦", tok)
            elif tw > -0.2:
                bc.plot_dot(sx, sy, sz, tok)

        # Solar system in silky Braille dots
        if g < 0.96:
            sc = 1.0 - 0.82 * g
            sr = 0.34 * sc
            for i in range(14):
                phi = -math.pi * 0.5 + math.pi * i / 13.0
                for j in range(28):
                    th = 2 * math.pi * j / 28.0
                    bc.plot_dot(sr * math.cos(phi) * math.cos(th), sr * math.sin(phi), sr * math.cos(phi) * math.sin(th),
                                "white" if abs(phi) < 0.6 else "yellow")

            for orad, prad, spd, ph0, ptok, has_rings in planets:
                rs = orad * sc
                for k in range(160):
                    oa = 2 * math.pi * k / 160.0
                    ox, oy, oz = sxf(rs * math.cos(oa), 0.0, rs * math.sin(oa))
                    bc.plot_dot(ox, oy, oz, "surface2" if oz > 0 else "surface1")
                pa = ph0 + spd * tau
                pr = max(0.06, prad * sc)
                cx, cy, cz = sxf(rs * math.cos(pa), 0.0, rs * math.sin(pa))
                for i in range(8):
                    phi = -math.pi * 0.5 + math.pi * i / 7.0
                    for j in range(14):
                        th = 2 * math.pi * j / 14.0
                        bc.plot_dot(cx + pr * math.cos(phi) * math.cos(th), cy + pr * math.sin(phi), cz + pr * math.cos(phi) * math.sin(th), ptok)
                if has_rings and sc > 0.4:
                    for rk in range(96):
                        ra = 2 * math.pi * rk / 96.0
                        for rm in (1.45, 1.72, 2.00):
                            rx0, ry0, rz0 = rot_z(*rot_x(pr * rm * math.cos(ra), 0.0, pr * rm * math.sin(ra), 0.45), 0.35)
                            wx, wy, wz = sxf(rs * math.cos(pa) + rx0, ry0, rs * math.sin(pa) + rz0)
                            bc.plot_dot(wx, wy, wz, "yellow" if rm < 1.8 else "peach")

        # Milky Way spiral galaxy in ultra-fine Braille dots!
        if g > 0.04:
            gs = 0.24 + 0.86 * g
            for rr, aa, jz, tok, u in gal_dots:
                if u > g * 1.15:
                    continue
                rc = rr * gs
                ac = aa + tau
                wx, wy, wz = sxf(rc * math.cos(ac), jz * gs, rc * math.sin(ac))
                bc.plot_dot(wx, wy, wz, tok)
            # Radiant core
            for i in range(10):
                phi = -math.pi * 0.5 + math.pi * i / 9.0
                for j in range(18):
                    th = 2 * math.pi * j / 18.0
                    cr = 0.28 * gs
                    bc.plot_dot(cr * math.cos(phi) * math.cos(th), cr * math.sin(phi) * 0.6, cr * math.cos(phi) * math.sin(th), "white" if i in (4, 5) else "yellow")

        frames.append(bc.to_grid())
    return frames


# ---------------------------------------------------------------------------
# 3. High-Res Hybrid 3D Koi Pond (4 Sinuous Koi + Lily Pads + Water Shades)
# ---------------------------------------------------------------------------

def generate_koi_frames(n_frames: int = 48) -> list[list[list[tuple[str, str]]]]:
    frames = []
    fish_specs = [
        ("kohaku",   1.06,  0.18, 0.00, 1.56, 0.94, 1, 2,  0.18, "kohaku"),
        ("yamabuki", 0.94, -0.05, 0.33, 1.48, 0.88, 2, 1, -0.28, "yamabuki"),
        ("showa",    0.85, -0.26, 0.67, 1.36, 0.98, 1, 1,  0.55, "showa"),
        ("asagi",    0.74, -0.44, 0.50, 1.62, 0.80, 1, 2, -0.62, "asagi"),
    ]
    lily_pads = [
        (-1.58,  0.90, 0.56, 0.60,  0.6, True),
        ( 1.64, -0.84, 0.56, 0.54, -2.2, False),
        ( 1.50,  0.98, 0.56, 0.38,  2.5, False),
    ]
    ripples = [(-0.35, -0.20, 0.00), (0.85, 0.30, 0.33), (-0.95, -0.65, 0.67)]

    def fish_pos(spec, u: float) -> tuple[float, float, float]:
        _, _, dz, ph, ax, ay, fx, fy, ang, _ = spec
        a = 2 * math.pi * ((u + ph) % 1.0)
        lx, ly = ax * math.sin(fx * a), ay * math.sin(fy * a + (0.6 if fx == fy else 0.0))
        ca, sa = math.cos(ang), math.sin(ang)
        return lx * ca - ly * sa, lx * sa + ly * ca, dz + 0.14 * math.sin(a * 2.0)

    def koi_color(pat: str, s: float, side: float) -> str:
        if pat == "kohaku":
            if s < 0.18:
                return "red" if abs(side) < 0.6 else "white"
            if 0.28 < s < 0.55:
                return "red" if side > -0.35 else "white"
            return "peach" if 0.66 < s < 0.80 else "white"
        if pat == "yamabuki":
            return "white" if s < 0.14 else "yellow" if s < 0.68 else "peach"
        if pat == "showa":
            if s < 0.22:
                return "red"
            if 0.35 < s < 0.55 and side < 0.2:
                return "surface2"
            return "white" if 0.55 < s < 0.78 else "pink"
        return "sapphire" if (abs(side) < 0.45 and s < 0.65) else "peach" if s < 0.80 else "lavender"

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        canvas = AsciiCanvas3D(cam_z=5.0, focal=70.0)

        def pond_xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            return rot_x(x, y, z, -0.42)

        # Gentle expanding translucent water ripples
        for rx, ry, rph in ripples:
            rt = (t + rph) % 1.0
            rad = 0.15 + rt * 1.18
            tok = "sapphire" if rt < 0.35 else "surface2" if rt < 0.72 else "surface1"
            ch = "~" if rt < 0.38 else "░" if rt < 0.68 else "·"
            n_pts = int(20 + rad * 26)
            for k in range(n_pts):
                if k % 2 == 0:
                    a = 2 * math.pi * k / n_pts
                    canvas.plot(*pond_xf(rx + rad * math.cos(a), ry + rad * math.sin(a), 0.44), ch, tok)

        # 4 High-Res Sinuous 3D Koi Fish
        for spec in fish_specs:
            _, scale, _, ph, _, _, _, _, _, pat = spec
            n_segs = 24
            spine = [fish_pos(spec, (t - (si / (n_segs - 1)) * 0.125 * scale) % 1.0) for si in range(n_segs)]

            for si in range(n_segs):
                s = si / (n_segs - 1)
                cx, cy, cz = spine[si]
                if si < n_segs - 1:
                    tx, ty = cx - spine[si + 1][0], cy - spine[si + 1][1]
                else:
                    tx, ty = spine[si - 1][0] - cx, spine[si - 1][1] - cy
                tlen = math.hypot(tx, ty) or 1.0
                tx, ty = tx / tlen, ty / tlen
                lx, ly = -ty, tx

                swish = (s ** 1.65) * 0.19 * scale * math.sin(tau * 3.0 - s * 5.2 + ph * 6.28)
                cx += lx * swish
                cy += ly * swish

                if s < 0.74:
                    body_w = 0.25 * scale * math.sin(math.pi * ((s / 0.76) ** 0.65))
                else:
                    body_w = (0.05 + 0.20 * ((s - 0.74) / 0.26)) * scale

                steps_w = max(3, int(body_w * 30))
                for wi in range(-steps_w, steps_w + 1):
                    side = wi / steps_w
                    if s > 0.84 and abs(side) < (s - 0.84) * 3.2:
                        continue
                    px = cx + lx * body_w * side
                    py = cy + ly * body_w * side
                    pz = cz + 0.06 * (1.0 - side * side) * (1.0 - s)
                    wx, wy, wz = pond_xf(px, py, pz)
                    tok = koi_color(pat, s, side)
                    if s < 0.12 and abs(side) > 0.55:
                        ch, tok = "•", "surface0"
                    elif s > 0.76:
                        ch = "░" if abs(side) > 0.55 else "~"
                    elif abs(side) < 0.30:
                        ch = "▓" if s < 0.45 else "m"
                    elif abs(side) < 0.72:
                        ch = "w" if (si + wi) % 2 == 0 else "c"
                    else:
                        ch = contour_char(lx * side, ly * side)
                    canvas.plot(wx, wy, wz, ch, tok)

                if 0.22 <= s <= 0.38:
                    fin_ph = math.sin(tau * 3.0 + ph * 6.28)
                    for sign in (-1.0, 1.0):
                        for fk in range(1, 6):
                            ft = fk / 5.0
                            fx_p = cx + lx * sign * (body_w + ft * 0.20 * scale) - tx * ft * (0.11 + 0.04 * fin_ph) * scale
                            fy_p = cy + ly * sign * (body_w + ft * 0.20 * scale) - ty * ft * (0.11 + 0.04 * fin_ph) * scale
                            canvas.plot(*pond_xf(fx_p, fy_p, cz - 0.02), "░" if fk < 4 else "·", "white" if pat == "kohaku" else "peach")

        # Floating Lily Pads with Radial Veins + Tiny Pink Lotus Bud
        for lpx, lpy, lpz, lrad, notch_ang, has_flower in lily_pads:
            bx, by = lpx + 0.03 * math.sin(tau + notch_ang), lpy + 0.03 * math.cos(tau + notch_ang)
            for ri in range(1, 13):
                rr = lrad * (ri / 12.0)
                n_a = int(16 + ri * 5)
                for ai in range(n_a):
                    a = 2 * math.pi * ai / n_a
                    da = abs((a - notch_ang + math.pi) % (2 * math.pi) - math.pi)
                    if da < 0.32:
                        continue
                    wx, wy, wz = pond_xf(bx + rr * math.cos(a), by + rr * math.sin(a), lpz)
                    if ri >= 11:
                        ch, tok = contour_char(math.cos(a), math.sin(a)), "green"
                    elif ai % 7 == 0:
                        ch, tok = "▒", "teal"
                    else:
                        ch, tok = ("░" if ri % 2 == 0 else "c"), "green"
                    canvas.plot(wx, wy, wz, ch, tok)
            if has_flower:
                for p in range(8):
                    pa = 2 * math.pi * p / 8.0 + tau * 0.5
                    for pr in (0.07, 0.14, 0.20):
                        canvas.plot(*pond_xf(bx + pr * math.cos(pa), by + pr * math.sin(pa), lpz + 0.10),
                                    "✦" if pr < 0.1 else "✧" if pr < 0.17 else "~",
                                    "yellow" if pr < 0.1 else "pink" if pr < 0.17 else "rosewater")

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 4. Translucent Hybrid 3D Bioluminescent Jellyfish (Sứa biển ░▒▓ huyền ảo!)
# ---------------------------------------------------------------------------

def generate_jellyfish_frames(n_frames: int = 48) -> list[list[list[tuple[str, str]]]]:
    frames = []
    lx, ly, lz = 0.35, 0.65, 0.68

    tentacles = []
    for i in range(9):
        a = 2 * math.pi * i / 9.0
        tentacles.append((0.68, a, 1.48 + 0.22 * (i % 2), "pink", "mauve", "sapphire", i * 0.72))
    for i in range(4):
        a = 2 * math.pi * i / 4.0 + 0.4
        tentacles.append((0.26, a, 1.66, "white", "rosewater", "teal", i * 1.45 + 0.5))

    plankton = [
        (-2.00, 0.05,  0.4, "sky"), ( 1.95, 0.32, -0.3, "pink"),
        (-1.62, 0.62, -0.5, "teal"), ( 1.68, 0.80,  0.5, "mauve"),
        (-1.18, 0.20,  0.8, "lavender"), ( 1.28, 0.50,  0.7, "yellow"),
        ( 1.84, 0.14,  0.2, "sky"), (-1.88, 0.88, -0.2, "pink"),
    ]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        bell_rad_scale = 1.0 + 0.15 * math.sin(tau - 0.6)
        bell_h_scale = 1.0 - 0.13 * math.sin(tau - 0.6)
        bob_y = 0.58 + 0.15 * math.sin(tau - 1.3)
        drift_x = 0.14 * math.sin(tau)
        tilt_z = 0.13 * math.cos(tau)
        spin_y = tau

        canvas = AsciiCanvas3D(cam_z=5.1, focal=68.0)

        def j_xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            x, y, z = rot_x(*rot_z(*rot_y(x, y, z, spin_y), tilt_z), 0.22)
            return x + drift_x, y + bob_y, z

        # Bioluminescent glowing inner heart
        canvas.draw_sphere(drift_x, bob_y + 0.45 * bell_h_scale, 0.0, 0.26, "white", "pink", "mauve", n_lat=10, n_lon=16)

        # Translucent 3D Dome Bell using ░ ▒ ▓ Fresnel glass shading + organic contours
        n_v, n_u = 24, 52
        for vi in range(1, n_v + 1):
            v = vi / n_v
            wave = 1.0 + 0.14 * math.sin(tau - v * 2.2)
            rad = (0.96 * math.sin(v * math.pi * 0.56)) * bell_rad_scale * wave
            if v > 0.82:
                rad *= 1.0 + 0.08 * math.sin(tau - 1.5)
            by = 0.92 * math.cos(v * math.pi * 0.56) * bell_h_scale

            for ui in range(n_u):
                u = 2 * math.pi * ui / n_u
                scallop = (0.065 * (v ** 3)) * math.cos(8 * u)
                r_eff = rad + scallop
                px, pz = r_eff * math.cos(u), r_eff * math.sin(u)
                py = by + (0.04 * (v ** 2)) * math.sin(8 * u)

                nx, ny, nz = math.cos(u) * math.sin(v * 1.5), math.cos(v * 1.5), math.sin(u) * math.sin(v * 1.5)
                wx, wy, wz = j_xf(px, py, pz)
                rnx, rny, rnz = rot_x(*rot_z(*rot_y(nx, ny, nz, spin_y), tilt_z), 0.22)

                is_rib = (ui % 6 == 0)
                fresnel = 1.0 - abs(rnz)
                lum = min(1.0, 0.20 + 0.55 * abs(rnx * lx + rny * ly + rnz * lz) + 0.45 * fresnel)

                if v >= 0.94:
                    ch, tok = ("✧" if ui % 3 == 0 else "~"), ("sky" if ui % 2 == 0 else "sapphire")
                elif is_rib and rnz > -0.25:
                    ch, tok = ("▓" if v < 0.35 else "▒"), ("white" if v < 0.35 else "pink")
                elif rnz < -0.15:
                    ch, tok = "░", "surface1"
                elif fresnel > 0.68:
                    ch = contour_char(rnx, rny)
                    tok = "white" if v < 0.4 else "sky"
                else:
                    ch = "▓" if lum > 0.78 else "▒" if lum > 0.52 else "░" if lum > 0.28 else "·"
                    tok = ("white" if lum > 0.74 else "rosewater") if v < 0.35 else ("pink" if lum > 0.62 else "mauve") if v < 0.72 else "lavender"

                canvas.plot(wx, wy, wz, ch, tok)

        # Sinuous 3D Glowing Tentacles with bioluminescent traveling pulses
        for r_base, ang, tlen, tok_top, tok_mid, tok_tip, ph in tentacles:
            bx0, bz0 = r_base * math.cos(ang) * bell_rad_scale, r_base * math.sin(ang) * bell_rad_scale
            steps = 32
            for si in range(1, steps + 1):
                s = si / steps
                amp = 0.10 + 0.30 * (s ** 1.35)
                wx_loc = bx0 * (1.0 - 0.25 * s) + amp * math.sin(tau - s * 4.8 + ph)
                wz_loc = bz0 * (1.0 - 0.25 * s) + amp * math.cos(tau - s * 4.2 + ph * 1.3)
                wx, wy, wz = j_xf(wx_loc, 0.02 - s * tlen, wz_loc)
                glow_w = math.sin(tau * 2.0 - s * 6.0 + ph)
                slope = math.cos(tau - s * 4.8 + ph)
                wave_ch = "(" if slope > 0.35 else ")" if slope < -0.35 else "~"
                if s < 0.32:
                    ch, tok = wave_ch, tok_top
                elif s < 0.70:
                    ch = "✦" if glow_w > 0.78 else wave_ch
                    tok = "white" if glow_w > 0.78 else tok_mid
                else:
                    ch = "✧" if glow_w > 0.68 else "◦" if si % 2 == 0 else "·"
                    tok = tok_tip if wz > -0.2 else "surface2"
                canvas.plot(wx, wy, wz, ch, tok)

        for idx, (px0, phase, pz0, ptok) in enumerate(plankton):
            pt = (t + phase) % 1.0
            vis = math.sin(math.pi * pt)
            if vis > 0.18:
                canvas.plot(px0 + 0.14 * math.sin(tau + idx * 1.4), -1.45 + pt * 2.90, pz0 + 0.14 * math.cos(tau + idx),
                            "✦" if vis > 0.76 else "✧" if vis > 0.45 else "·", ptok)

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 5. High-Res Hybrid 3D Blooming Flower (22 sculpted petals + 6 lush leaves!)
# ---------------------------------------------------------------------------

def generate_flower_frames(n_frames: int = 48) -> list[list[list[tuple[str, str]]]]:
    frames = []
    lx, ly, lz = 0.35, 0.72, 0.60
    tiers = [
        (8, 0.0,           1.78, 0.42, 0.16, 0.00, ("pink", "mauve", "lavender", "surface2")),
        (8, math.pi / 8.0, 1.42, 0.36, 0.12, 0.16, ("flamingo", "pink", "mauve", "red")),
        (6, 0.28,          0.98, 0.28, 0.08, 0.30, ("white", "rosewater", "flamingo", "pink")),
    ]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        raw_bloom = 0.5 - 0.5 * math.cos(tau + 2.0)
        bloom = 0.16 + 0.84 * (raw_bloom ** 0.78)

        spin_y, tilt_x, sway_z = tau, 0.94 + 0.12 * math.sin(tau), 0.08 * math.sin(tau)
        canvas = AsciiCanvas3D(cam_z=4.9, focal=70.0)

        def to_world(x: float, y: float, z: float) -> tuple[float, float, float]:
            x, y, z = rot_z(*rot_x(*rot_y(x, y, z, spin_y), tilt_x), sway_z)
            return x, y + 0.16, z

        # Emerald stem
        for i in range(28):
            s = i / 27.0
            canvas.plot(*to_world(0.10 * math.sin(s * 2.5 + tau), -0.32 - s * 1.15, 0.06 * math.cos(s * 2.0)),
                        "│" if i % 2 == 0 else "/", "green" if s < 0.6 else "teal")

        # 6 Lush Sculpted Green Leaves with central ribs & organic borders
        for l_idx in range(6):
            ang = 2 * math.pi * l_idx / 6.0 + 0.26
            ca, sa = math.cos(ang), math.sin(ang)
            leaf_len = 1.98 if l_idx % 2 == 0 else 1.68
            leaf_w = 0.36 if l_idx % 2 == 0 else 0.30
            for ui in range(1, 28):
                u = ui / 27.0
                wmax = leaf_w * math.sin(math.pi * (u ** 0.82))
                rad = 0.25 + u * (leaf_len + 0.20 * bloom)
                hy = -0.22 - 0.18 * (u ** 1.6) + 0.08 * math.sin(math.pi * u)
                for vi in range(-6, 7):
                    v = vi / 6.0
                    w = wmax * v
                    wx, wy, wz = to_world(rad * ca - w * sa, hy, rad * sa + w * ca)
                    if abs(v) > 0.80 or u > 0.88:
                        ch, tok = contour_char(ca * 0.5 - sa * v, sa * 0.5 + ca * v), "green"
                    elif abs(v) < 0.16:
                        ch, tok = "~", "yellow" if u < 0.35 else "green"
                    else:
                        ch, tok = ("▒" if (ui + vi) % 2 == 0 else "░"), ("green" if u > 0.35 else "teal")
                    canvas.plot(wx, wy, wz, ch, tok)

        # 22 Rich Shaded Petals
        for tier_idx, (n_pet, ph_off, plen, pwid, base_r, delay, (c_rim, c_hi, c_mid, c_lo)) in enumerate(tiers):
            t_bloom = max(0.05, min(1.0, (bloom - delay * 0.42) / (1.0 - delay * 0.42)))
            max_open = 1.42 - tier_idx * 0.24
            min_open = 0.24 - tier_idx * 0.04
            open_ang = min_open + (max_open - min_open) * t_bloom

            for p in range(n_pet):
                ang = 2 * math.pi * p / n_pet + ph_off
                ca, sa = math.cos(ang), math.sin(ang)
                for ui in range(1, 28):
                    u = ui / 27.0
                    half_w = pwid * math.sin(math.pi * (u ** 0.76)) * (0.68 + 0.32 * t_bloom)
                    curl = (0.34 - tier_idx * 0.06) * plen * (u ** 2.1) * t_bloom
                    rad = base_r + u * plen * math.sin(open_ang)
                    hy = u * plen * math.cos(open_ang) - curl + tier_idx * 0.11

                    for vi in range(-6, 7):
                        v = vi / 6.0
                        w = half_w * v
                        px, pz = rad * ca - w * sa, rad * sa + w * ca
                        py = hy + 0.22 * half_w * (v * v)

                        nx, nz = math.cos(open_ang) * ca - 0.55 * v * sa, math.cos(open_ang) * sa + 0.55 * v * ca
                        ny = math.sin(open_ang) + 0.42 * (1.0 - u)
                        nlen = math.hypot(nx, ny, nz) or 1.0
                        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

                        wx, wy, wz = to_world(px, py, pz)
                        rnx, rny, rnz = rot_z(*rot_x(*rot_y(nx, ny, nz, spin_y), tilt_x), sway_z)
                        dot = abs(rnx * lx + rny * ly + rnz * lz)
                        lum = min(1.0, 0.16 + 0.72 * dot + 0.18 * u)

                        if abs(v) > 0.80 or u > 0.88:
                            ch, tok = contour_char(rnx, rny), c_rim
                        elif abs(v) < 0.15 and u < 0.72:
                            ch, tok = ("░" if u < 0.45 else "~"), (c_lo if u < 0.4 else c_mid)
                        else:
                            ch = shade_char(lum)
                            tok = c_hi if lum > 0.68 else c_mid if lum > 0.36 else c_lo
                        canvas.plot(wx, wy, wz, ch, tok)

        # Radiant Stamen Center + Celestial Pollen
        for s in range(44):
            sr = 0.40 * math.sqrt((s + 0.5) / 44.0) * (0.48 + 0.52 * bloom)
            sa_ang = s * 2.39996323
            wx, wy, wz = to_world(sr * math.cos(sa_ang), 0.28 + 0.22 * (1.0 - sr / 0.44) + 0.04 * math.sin(tau * 2 + s), sr * math.sin(sa_ang))
            ch, tok = (("✦", "white" if bloom > 0.6 else "yellow") if s < 10 else ("✧", "yellow") if s < 28 else ("◦", "peach"))
            canvas.plot(wx, wy, wz + 0.10, ch, tok)

        for idx, (bx, phase, bz, ptok) in enumerate([
            (-1.95, 0.00,  0.5, "yellow"), ( 2.00, 0.22, -0.3, "pink"),
            (-1.55, 0.48, -0.6, "lavender"), ( 1.60, 0.72,  0.6, "yellow"),
            ( 0.42, 0.14,  1.2, "rosewater"), (-0.52, 0.84,  0.9, "green"),
        ]):
            pt = (t + phase) % 1.0
            vis = math.sin(math.pi * pt)
            if vis > 0.20:
                canvas.plot(bx + 0.16 * math.sin(tau + idx * 1.5), -1.25 + pt * 2.65, bz + 0.16 * math.cos(tau + idx),
                            "✦" if vis > 0.72 else "✧" if vis > 0.45 else "·", ptok)

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 6. High-Res Hybrid 3D Cosmic Polyhedra
# ---------------------------------------------------------------------------

def icosahedron_geometry(scale: float = 1.68):
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    norm = math.hypot(1.0, phi)
    verts = [(x / norm * scale, y / norm * scale, z / norm * scale) for x, y, z in raw]
    target_d = (2.0 / norm) * scale
    edges = [(i, j) for i in range(12) for j in range(i + 1, 12) if abs(math.dist(verts[i], verts[j]) - target_d) < 0.08 * scale]
    return verts, edges


def tetrahedron_geometry(scale: float = 1.35):
    s = scale / math.sqrt(3.0)
    return [(s, s, s), (s, -s, -s), (-s, s, -s), (-s, -s, s)], [(i, j) for i in range(4) for j in range(i + 1, 4)]


def morph_radius(dx: float, dy: float, dz: float, ws: float, wc: float, wo: float) -> float:
    return (
        ws * 0.94
        + wc * (0.78 / max(abs(dx), abs(dy), abs(dz), 1e-6))
        + wo * (1.24 / max(abs(dx) + abs(dy) + abs(dz), 1e-6))
    )


def generate_polyhedra_frames(n_frames: int = 48) -> list[list[list[tuple[str, str]]]]:
    frames = []
    ico_v, ico_e = icosahedron_geometry(1.68)
    tet_v, tet_e = tetrahedron_geometry(1.35)
    lx, ly, lz = 0.42, 0.68, 0.60
    spectrum = ["blue", "sapphire", "teal", "mauve", "pink", "peach"]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        ws = max(0.0, math.cos(tau)) ** 3
        wc = max(0.0, math.cos(tau - 2 * math.pi / 3)) ** 3
        wo = max(0.0, math.cos(tau - 4 * math.pi / 3)) ** 3
        wsum = (ws + wc + wo) or 1.0
        ws, wc, wo = ws / wsum, wc / wsum, wo / wsum

        canvas = AsciiCanvas3D(cam_z=5.1, focal=68.0)
        core_ry, core_rx, eps = tau, tau + 0.42, 0.04

        for i in range(1, 30):
            phi = -math.pi * 0.5 + math.pi * i / 30.0
            cphi, sphi = math.cos(phi), math.sin(phi)
            for j in range(48):
                theta = 2 * math.pi * j / 48.0
                dx, dy, dz = cphi * math.cos(theta), sphi, cphi * math.sin(theta)
                r = morph_radius(dx, dy, dz, ws, wc, wo)
                px, py, pz = dx * r, dy * r, dz * r

                dx1, dy1, dz1 = cphi * math.cos(theta + eps), sphi, cphi * math.sin(theta + eps)
                r1 = morph_radius(dx1, dy1, dz1, ws, wc, wo)
                t1 = (dx1 * r1 - px, dy1 * r1 - py, dz1 * r1 - pz)

                cphi2, sphi2 = math.cos(phi + eps), math.sin(phi + eps)
                dx2, dy2, dz2 = cphi2 * math.cos(theta), sphi2, cphi2 * math.sin(theta)
                r2 = morph_radius(dx2, dy2, dz2, ws, wc, wo)
                t2 = (dx2 * r2 - px, dy2 * r2 - py, dz2 * r2 - pz)

                nx, ny, nz = t2[1] * t1[2] - t2[2] * t1[1], t2[2] * t1[0] - t2[0] * t1[2], t2[0] * t1[1] - t2[1] * t1[0]
                nlen = math.hypot(nx, ny, nz) or 1.0
                nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

                wx, wy, wz = rot_x(*rot_y(px, py, pz, core_ry), core_rx)
                rnx, rny, rnz = rot_x(*rot_y(nx, ny, nz, core_ry), core_rx)
                if rnz < -0.18:
                    continue
                lum = max(0.10, min(1.0, 0.20 + 0.80 * max(0.0, rnx * lx + rny * ly + rnz * lz)))
                hue_idx = int(((t * 6.0) + (rny + 1.0) * 1.6 + (rnx + 1.0) * 0.8) % len(spectrum))
                ch = contour_char(rnx, rny) if rnz < 0.16 else shade_char(lum)
                canvas.plot(wx, wy, wz, ch, "white" if lum > 0.88 else spectrum[hue_idx])

        tet_rot = [rot_z(*rot_x(*rot_y(x, y, z, -tau), tau), 0.45) for x, y, z in tet_v]
        for a, b in tet_e:
            canvas.draw_line(tet_rot[a], tet_rot[b], "yellow", "surface2", steps=44)
        for vx, vy, vz in tet_rot:
            canvas.plot(vx, vy, vz + 0.05, "✦", "yellow" if vz > 0 else "peach")

        ico_rot = [rot_x(*rot_y(x, y, z, -tau), 0.35 * math.sin(tau) + 0.35) for x, y, z in ico_v]
        for a, b in ico_e:
            canvas.draw_line(ico_rot[a], ico_rot[b], "sapphire", "surface1", steps=36)
        for idx, (vx, vy, vz) in enumerate(ico_rot):
            canvas.plot(vx, vy, vz + (0.06 if vz > 0 else 0.0), "◈" if vz > 0 else "◦",
                        ("pink" if idx % 2 == 0 else "lavender") if vz > 0 else "surface2")

        for tilt_a, prec_a, direction, p_tok, r_tok in [(0.90, tau, 1, "green", "teal"), (1.18, -tau + 1.2, -1, "red", "mauve")]:
            def g_pt(ang: float) -> tuple[float, float, float]:
                return rot_y(*rot_x(2.08 * math.cos(ang), 2.08 * math.sin(ang), 0.0, tilt_a), prec_a)

            for k in range(88):
                if k % 2 == 0:
                    gx, gy, gz = g_pt(2 * math.pi * k / 88.0)
                    canvas.plot(gx, gy, gz, "~" if gz > 0.3 else "·", r_tok if gz > -0.1 else "surface1")
            for e_i in range(2):
                e_ang = direction * tau + e_i * math.pi
                for step in range(14, 0, -1):
                    tx, ty, tz = g_pt(e_ang - direction * step * 0.075)
                    canvas.plot(tx, ty, tz + 0.04, "✧" if step < 4 else "⋆" if step < 9 else "·", p_tok if step < 7 else r_tok)
                ex, ey, ez = g_pt(e_ang)
                canvas.plot_glow(ex, ey, ez + 0.10, "✦", "white" if e_i == 0 else p_tok, r_tok)

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 7. High-Res Hybrid 3D Orbiting Atom
# ---------------------------------------------------------------------------

def generate_atom_frames(n_frames: int = 44) -> list[list[list[tuple[str, str]]]]:
    frames = []
    nucleons = [
        ( 0.24,  0.18,  0.18, "white", "red", "maroon"),
        (-0.22,  0.20, -0.16, "yellow", "peach", "drum"),
        ( 0.18, -0.22, -0.20, "lavender", "mauve", "surface2"),
        (-0.22, -0.18,  0.22, "white", "red", "maroon"),
        ( 0.00,  0.30, -0.05, "yellow", "peach", "drum"),
        ( 0.03, -0.28,  0.08, "pink", "mauve", "surface2"),
        ( 0.29, -0.03,  0.05, "yellow", "peach", "drum"),
        (-0.29,  0.04, -0.04, "white", "red", "maroon"),
        ( 0.04,  0.05,  0.29, "white", "yellow", "peach"),
        (-0.05, -0.04, -0.29, "pink", "red", "maroon"),
    ]
    orbits = [
        (0.95, 0.0,             0.0,  1, 2.02, 0.86, "white", "sapphire", "surface1"),
        (0.95, math.pi / 3.0,   2.1, -1, 2.02, 0.86, "white", "mauve",    "surface1"),
        (0.95, 2 * math.pi / 3, 4.2,  1, 2.02, 0.86, "white", "teal",     "surface1"),
    ]

    for f in range(n_frames):
        t = f / n_frames
        tau = 2 * math.pi * t
        glob_x, glob_y, glob_z = 0.34 * math.sin(tau), 0.40 * math.cos(tau), 0.16 * math.sin(tau)
        float_x, float_y = 0.10 * math.sin(tau), 0.08 * math.cos(tau)
        pulse = 1.0 + 0.06 * math.sin(2 * tau)
        canvas = AsciiCanvas3D(cam_z=5.0, focal=69.0)

        def global_xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            x, y, z = rot_z(*rot_y(*rot_x(x, y, z, glob_x), glob_y), glob_z)
            return x + float_x, y + float_y, z

        for nx, ny, nz, c_hi, c_mid, c_lo in nucleons:
            wx, wy, wz = global_xf(*rot_x(*rot_y(nx * pulse, ny * pulse, nz * pulse, tau), tau))
            canvas.draw_sphere(wx, wy, wz, 0.25 * pulse, c_hi, c_mid, c_lo, n_lat=10, n_lon=16)

        for rx_t, rz_t, ph0, direction, ra, rb, e_hi, o_tok, o_dim in orbits:
            def orbit_pt(angle: float) -> tuple[float, float, float]:
                return global_xf(*rot_z(*rot_x(ra * math.cos(angle), rb * math.sin(angle), 0.0, rx_t), rz_t))

            for i in range(132):
                wx, wy, wz = orbit_pt(2 * math.pi * i / 132.0)
                ch, tok = (("═", o_tok) if wz > 0.35 else ("─", o_tok) if wz > -0.25 else (":", o_dim) if wz > -0.95 else ("·", o_dim))
                canvas.plot(wx, wy, wz, ch, tok)
            for e_idx in range(2):
                e_ang = ph0 + e_idx * math.pi + direction * tau
                for step in range(20, 0, -1):
                    tx, ty, tz = orbit_pt(e_ang - direction * step * 0.07)
                    frac = 1.0 - step / 20.0
                    tch, ttok = (("✦", e_hi) if frac > 0.75 else ("✧", o_tok) if frac > 0.48 else ("⋆", o_tok) if frac > 0.22 else ("·", o_dim))
                    canvas.plot(tx, ty, tz + 0.04, tch, ttok)
                ex, ey, ez = orbit_pt(e_ang)
                canvas.plot_glow(ex, ey, ez + 0.10, "◈", "yellow" if e_idx == 0 else e_hi, o_tok)

        for idx, (qx, qy, qz, qtok) in enumerate([
            (-2.10, 1.15, -0.9, "sapphire"), (2.12, -1.05, -0.8, "mauve"),
            (-2.00, -1.18, -0.7, "teal"), (2.05, 1.20, -0.9, "yellow"),
        ]):
            tw = math.sin(tau * 2 + idx * 1.4)
            if tw > -0.10:
                canvas.plot(qx, qy, qz, "✧" if tw > 0.55 else "·", qtok)

        frames.append(canvas.cbuf)
    return frames


# ---------------------------------------------------------------------------
# 8. High-Res 74x35 Animated ASCII Gura Drumming
# ---------------------------------------------------------------------------

def classify_gura_pixel(r: int, g: int, b: int) -> tuple[str, str]:
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if lum < 75:
        return ("outline", "surface2")
    if r > 155 and (r - g) > 55 and (r - b) > 55:
        return ("red", "red")
    if b > r + 20 and b > 100:
        return ("blue_hi", "sapphire") if (g > 140 and b > 190) else ("blue", "blue")
    if r > b + 20 and g > b + 8 and lum < 185:
        return ("drum", "peach" if lum > 130 else "drum")
    if r > 230 and g > 210 and (r - b) >= 12 and (r - g) < 28:
        return ("skin", "rosewater")
    if r > 195 and (r - b) >= 10 and lum < 232:
        return ("drumhead", "yellow")
    if lum >= 195:
        return ("white", "white" if lum >= 225 else "text")
    return ("mid", "subtext0")


def generate_gura_frames() -> list[list[list[tuple[str, str]]]]:
    im = Image.open(SRC_WEBP)
    n_frames = getattr(im, "n_frames", 1)
    crop_box = (28, 34, 536, 480)
    frames = []
    for fi in range(n_frames):
        im.seek(fi)
        rgba = im.convert("RGBA").crop(crop_box)
        w, h = rgba.size
        px, gpx = rgba.load(), rgba.convert("L").load()
        cell_w, cell_h = w / COLS, h / ROWS
        raw_cats, raw_toks, raw_lums = [], [], []
        for row in range(ROWS):
            c_row, t_row, l_row = [], [], []
            y0, y1 = int(row * cell_h), max(int(row * cell_h) + 1, int((row + 1) * cell_h))
            for col in range(COLS):
                x0, x1 = int(col * cell_w), max(int(col * cell_w) + 1, int((col + 1) * cell_w))
                cat_counts: dict[str, int] = {}
                cat_toks: dict[str, str] = {}
                opaque = total = 0
                lum_sum = 0.0
                for sy in range(3):
                    py = min(h - 1, y0 + int((sy + 0.5) * (y1 - y0) / 3))
                    for sx in range(3):
                        px_x = min(w - 1, x0 + int((sx + 0.5) * (x1 - x0) / 3))
                        r, g, b, a = px[px_x, py]
                        total += 1
                        if a >= 120:
                            opaque += 1
                            cat, tok = classify_gura_pixel(r, g, b)
                            cat_counts[cat] = cat_counts.get(cat, 0) + (2 if cat in ("red", "drum") else 1)
                            cat_toks[cat] = tok
                            lum_sum += 0.299 * r + 0.587 * g + 0.114 * b
                if opaque < total * 0.35 or not cat_counts:
                    c_row.append("empty"); t_row.append(""); l_row.append(0.0)
                else:
                    dom = max(cat_counts, key=cat_counts.__getitem__)
                    c_row.append(dom); t_row.append(cat_toks[dom]); l_row.append(lum_sum / opaque)
            raw_cats.append(c_row); raw_toks.append(t_row); raw_lums.append(l_row)

        grid = []
        for row in range(ROWS):
            line = []
            y0, y1 = int(row * cell_h), max(int(row * cell_h) + 1, int((row + 1) * cell_h))
            for col in range(COLS):
                dom_cat = raw_cats[row][col]
                if dom_cat == "empty":
                    line.append((" ", "")); continue
                dom_tok, avg_lum = raw_toks[row][col], raw_lums[row][col]
                x0, x1 = int(col * cell_w), max(int(col * cell_w) + 1, int((col + 1) * cell_w))
                cx, cy = min(w - 2, max(1, (x0 + x1) // 2)), min(h - 2, max(1, (y0 + y1) // 2))
                gx = int(gpx[cx + 1, cy]) - int(gpx[cx - 1, cy])
                gy = int(gpx[cx, cy + 1]) - int(gpx[cx, cy - 1])
                mag = math.hypot(gx, gy)
                if dom_cat == "outline":
                    skin_n = sum(1 for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                                 if 0 <= row + dr < ROWS and 0 <= col + dc < COLS and raw_cats[row + dr][col + dc] == "skin")
                    if skin_n >= 4:
                        line.append(("•", "surface0")); continue
                    if mag > 22:
                        ang = (math.degrees(math.atan2(gy, gx)) + 180) % 180
                        ch = "│" if (ang < 22.5 or ang >= 157.5) else "/" if ang < 67.5 else "─" if ang < 112.5 else "\\"
                    else:
                        ch = ":" if (row + col) % 2 == 0 else "·"
                elif dom_cat == "white":
                    ch = "▓" if avg_lum > 228 else "▒" if avg_lum > 205 else "░"
                elif dom_cat in ("blue", "blue_hi"):
                    ch = "▓" if avg_lum < 115 else "▒" if avg_lum < 148 else "m" if avg_lum < 175 else "c"
                elif dom_cat == "red":
                    ch = "▓"
                elif dom_cat == "drum":
                    ch = "W" if avg_lum < 125 else "M" if avg_lum < 150 else "#"
                elif dom_cat == "drumhead":
                    ch = "░" if (row + col) % 2 == 0 else "~"
                elif dom_cat == "skin":
                    ch = "▒" if avg_lum > 228 else "░"
                else:
                    ch = "o" if avg_lum > 140 else ":"
                line.append((ch, dom_tok))
            grid.append(line)
        frames.append(grid)
    return frames


# ---------------------------------------------------------------------------
# SVG Terminal Wrapper (74x35 high-res crisp typography)
# ---------------------------------------------------------------------------

def render_frame_svg(grid: list[list[tuple[str, str]]], frame_idx: int, x0: float, y0: float, line_h: float) -> str:
    lines = [f'    <g class="af f{frame_idx}">']
    for r_idx, row in enumerate(grid):
        last_non_space = -1
        for i, (ch, _) in enumerate(row):
            if ch != " ":
                last_non_space = i
        if last_non_space < 0:
            continue
        y = y0 + r_idx * line_h
        runs: list[tuple[str, str]] = []
        cur_tok = ""
        cur_chars: list[str] = []
        for ch, tok in row[: last_non_space + 1]:
            eff_tok = tok if ch != " " else cur_tok
            if eff_tok != cur_tok and cur_chars:
                runs.append((cur_tok, "".join(cur_chars)))
                cur_chars = []
            cur_tok = eff_tok
            cur_chars.append(ch)
        if cur_chars:
            runs.append((cur_tok, "".join(cur_chars)))

        tspans = []
        for tok, text in runs:
            esc = escape(text)
            cls = TOKEN_TO_CLASS.get(tok)
            tspans.append(f'<tspan class="{cls}">{esc}</tspan>' if cls else esc)
        lines.append(f'      <text x="{x0:.1f}" y="{y:.1f}" xml:space="preserve">{"".join(tspans)}</text>')
    lines.append("    </g>")
    return "\n".join(lines)


def icon_svg(name: str, x: float, y: float, color: str) -> str:
    icons = {
        "fedora": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="7" cy="7" r="5.5"/><path d="M5 10.2c1.5 0 2-1.2 2-3.2s.6-3.2 2.2-3.2c.9 0 1.4.5 1.4 1.2"/><path d="M4.8 7.2h4.2"/></g>',
        "branch": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="4" cy="3.5" r="1.5"/><circle cx="4" cy="10.5" r="1.5"/><circle cx="10" cy="5" r="1.5"/><path d="M4 5v4M10 6.5c0 2-2 2.5-6 2.5"/></g>',
        "os": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 1.8L2.2 12.2h2.2l1-2.3h3.2l1 2.3h2.2L7 1.8z"/></g>',
        "shell": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="1.5" y="2.2" width="11" height="9.6" rx="1.8"/><path d="M4.2 5.4l2 1.6-2 1.6M7.2 8.8h2.6"/></g>',
        "editor": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4L2 7l3 3M9 4l3 3-3 3M7.8 3.2L6.2 10.8"/></g>',
        "langs": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="6" height="6" rx="1"/><path d="M5.5 1.8V4M8.5 1.8V4M5.5 10v2.2M8.5 10v2.2M1.8 5.5H4M1.8 8.5H4M10 5.5h2.2M10 8.5h2.2"/></g>',
        "stack": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7 2L1.8 4.8 7 7.6l5.2-2.8L7 2z"/><path d="M1.8 7.5L7 10.3l5.2-2.8M1.8 10.2L7 13l5.2-2.8"/></g>',
        "focus": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="7" cy="7" r="5.2"/><polygon points="9.5,4.5 7.9,7.9 4.5,9.5 6.1,6.1" fill="{color}" stroke="none"/></g>',
        "status": f'<g transform="translate({x},{y})" fill="{color}"><path d="M7 1.5l1.3 3.7L12 6.5 8.3 7.8 7 11.5 5.7 7.8 2 6.5l3.7-1.3z"/></g>',
        "user": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="7" cy="4.8" r="2.4"/><path d="M2.5 12c.8-2.3 2.5-3.4 4.5-3.4s3.7 1.1 4.5 3.4"/></g>',
        "palette": f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M9.8 2.2l2 2-5.6 5.6-2.8.8.8-2.8z"/></g>',
    }
    return icons[name]


def ghost_svg(x: float, y: float, color: str, eye_bg: str, idx: int) -> str:
    return (
        f'<g class="ghost g{idx}" transform="translate({x:.1f},{y:.1f})">'
        f'<path d="M0 6.5C0 2.9 2.7 0 6 0s6 2.9 6 6.5V12l-2-1.4L8 12l-2-1.4L4 12l-2-1.4L0 12V6.5z" fill="{color}"/>'
        f'<circle cx="4.1" cy="5.4" r="1.25" fill="{eye_bg}"/><circle cx="7.9" cy="5.4" r="1.25" fill="{eye_bg}"/></g>'
    )


def wrap_terminal_svg(
    frames: list[list[list[tuple[str, str]]]],
    frame_ms: int,
    cmd_name: str,
    glow_tok: str,
    aria_label: str,
    theme_name: str = "mocha",
    font_size: float = 6.75,
    line_h: float = 7.45,
) -> str:
    C = THEMES[theme_name]
    n_frames = len(frames)
    total_dur = (n_frames * frame_ms) / 1000.0
    step_pct = 100.0 / n_frames

    color_css = " ".join(f".{cls}{{fill:{C[tok]}}}" for tok, cls in TOKEN_TO_CLASS.items())
    delay_css = " ".join(
        f".f{i}{{animation-delay:{-((n_frames - i) * frame_ms) / 1000.0:.3f}s}}"
        for i in range(n_frames)
    )
    ascii_svg = "\n".join(render_frame_svg(grid, i, x0=28.0, y0=97.0, line_h=line_h) for i, grid in enumerate(frames))

    info_rows = [
        ("user", "Handle", C["lavender"], "Vu Nguyen Dan (@dxpawn)"),
        ("focus", "Goal", C["yellow"], "Graduate early"),
        ("branch", "Next", C["teal"], "Make a career pivot"),
        ("langs", "IELTS", C["blue"], "Road to 9.0"),
        ("editor", "Learning", C["peach"], "Drawing"),
        ("status", "Fun fact", C["pink"], "I should have gone to NEU."),
    ]

    info_x, info_y0, row_gap = 382, 136, 23.0
    info_parts = []
    for idx, (icon_key, label, lcol, val) in enumerate(info_rows):
        ry = info_y0 + idx * row_gap
        info_parts.append(icon_svg(icon_key, info_x, ry - 11, lcol))
        info_parts.append(f'    <text x="{info_x + 20}" y="{ry:.1f}" class="ff-l" fill="{lcol}">{escape(label)}</text>')
        info_parts.append(f'    <text x="{info_x + 96}" y="{ry:.1f}" class="ff-v" fill="{C["text"]}">{escape(val)}</text>')

    pal_y = info_y0 + len(info_rows) * row_gap + 16
    pac_cx, pac_cy = info_x + 102, pal_y - 4
    ghost_colors = [C["red"], C["green"], C["sapphire"], C["mauve"], C["text"]]
    ghosts_svg = "\n".join(
        f"    {ghost_svg(info_x + 156 + i * 20, pal_y - 10, col, C['base'], i)}" for i, col in enumerate(ghost_colors)
    )
    dots_svg = "\n".join(
        f'    <circle class="dot d{i}" cx="{info_x + 120 + i * 8}" cy="{pal_y - 4}" r="1.7" fill="{C["sapphire"]}"/>'
        for i in range(4)
    )

    width, height = 860, 420
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(aria_label)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{C["base"]}"/>
      <stop offset="55%" stop-color="{C["base_mid"]}"/>
      <stop offset="100%" stop-color="{C["mantle"]}"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{C[glow_tok]}" stop-opacity="0.14"/>
      <stop offset="65%" stop-color="{C["mauve"]}" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="{C["base"]}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="tline" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{C["red"]}"/>
      <stop offset="35%" stop-color="{C["mauve"]}"/>
      <stop offset="70%" stop-color="{C["blue"]}"/>
      <stop offset="100%" stop-color="{C["blue"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="wc"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12"/></clipPath>
  </defs>
  <style>
    .asc text{{font-family:'JetBrains Mono','Fira Code','Cascadia Code','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace;font-size:{font_size:.2f}px;font-weight:700}}
    .wt{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12px;font-weight:600;fill:{C["subtext1"]}}}
    .pr{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12.5px;font-weight:500}}
    .ff-h{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:14px;font-weight:700}}
    .ff-l{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12.5px;font-weight:700}}
    .ff-v{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,monospace;font-size:12.5px;font-weight:400}}
    {color_css}
    .af{{opacity:0;animation:play {total_dur:.3f}s step-end infinite}}
    {delay_css}
    @keyframes play{{0%{{opacity:1}}{step_pct:.4f}%{{opacity:0}}100%{{opacity:0}}}}
    .cur{{animation:blink 1.05s steps(1,end) infinite}}
    @keyframes blink{{0%,50%{{opacity:1}}50.01%,100%{{opacity:0}}}}
    .pt{{transform-origin:{pac_cx}px {pac_cy:.1f}px;animation:ct .38s ease-in-out infinite alternate}}
    .pb{{transform-origin:{pac_cx}px {pac_cy:.1f}px;animation:cb .38s ease-in-out infinite alternate}}
    @keyframes ct{{0%{{transform:rotate(-34deg)}}100%{{transform:rotate(-6deg)}}}}
    @keyframes cb{{0%{{transform:rotate(34deg)}}100%{{transform:rotate(6deg)}}}}
    .ghost{{animation:gb 1.8s ease-in-out infinite}}
    .g0{{animation-delay:0s}}.g1{{animation-delay:.18s}}.g2{{animation-delay:.36s}}.g3{{animation-delay:.54s}}.g4{{animation-delay:.72s}}
    @keyframes gb{{0%,100%{{opacity:.96}}50%{{opacity:.68}}}}
    .dot{{animation:dp 1.2s ease-in-out infinite}}
    .d0{{animation-delay:0s}}.d1{{animation-delay:.2s}}.d2{{animation-delay:.4s}}.d3{{animation-delay:.6s}}
    @keyframes dp{{0%,100%{{opacity:.3}}50%{{opacity:1}}}}
    @media (prefers-reduced-motion:reduce){{.af,.cur,.pt,.pb,.ghost,.dot{{animation:none}}.f0{{opacity:1}}.pt{{transform:rotate(-30deg)}}.pb{{transform:rotate(30deg)}}}}
  </style>
  <g clip-path="url(#wc)">
    <rect width="{width}" height="{height}" fill="url(#bg)"/>
    <rect width="{width}" height="38" fill="{C["mantle"]}"/>
    <line x1="0" y1="38" x2="{width}" y2="38" stroke="{C["surface0"]}" stroke-width="1"/>
    <g stroke="{C["subtext0"]}" stroke-width="1.4" stroke-linecap="round">
      <line x1="20" y1="19" x2="28" y2="19"/><line x1="24" y1="15" x2="24" y2="23"/>
      <line x1="36" y1="13" x2="36" y2="25" stroke="{C["surface1"]}" stroke-width="1"/>
      <path d="M43 17.5l3 3 3-3" fill="none"/>
    </g>
    <text x="{width / 2:.1f}" y="23" text-anchor="middle" class="wt">~ — zsh ({escape(C["label"])})</text>
    <g>
      <circle cx="{width - 74}" cy="19" r="9" fill="{C["surface0"]}" opacity="0.65"/>
      <line x1="{width - 78}" y1="19" x2="{width - 70}" y2="19" stroke="{C["subtext1"]}" stroke-width="1.3" stroke-linecap="round"/>
      <circle cx="{width - 48}" cy="19" r="9" fill="{C["surface0"]}" opacity="0.65"/>
      <rect x="{width - 51.5}" y="15.5" width="7" height="7" rx="1.2" fill="none" stroke="{C["subtext1"]}" stroke-width="1.2"/>
      <circle cx="{width - 22}" cy="19" r="9" fill="{C["surface0"]}" opacity="0.65"/>
      <path d="M{width - 25} 16l6 6M{width - 19} 16l-6 6" stroke="{C["subtext1"]}" stroke-width="1.3" stroke-linecap="round"/>
    </g>
    <ellipse cx="186" cy="226" rx="152" ry="130" fill="url(#glow)"/>
    {icon_svg("user", 22, 52, C["blue"])}
    <text x="42" y="63" class="pr"><tspan fill="{C["blue"]}" font-weight="600">dxpawn</tspan><tspan fill="{C["pink"]}"> ~</tspan></text>
    {icon_svg("branch", 244, 52, C["mauve"])}
    <text x="262" y="63" class="pr"><tspan fill="{C["subtext0"]}">main </tspan><tspan fill="{C["mauve"]}" font-weight="700">&gt; </tspan><tspan fill="{C["green"]}" font-weight="600">{escape(cmd_name)}</tspan></text>
    <g class="asc">
{ascii_svg}
    </g>
    <line x1="356" y1="88" x2="356" y2="356" stroke="{C["surface0"]}" stroke-width="1" stroke-dasharray="3 4"/>
    <text x="{info_x}" y="100" class="ff-h"><tspan fill="{C["red"]}">dxpawn</tspan><tspan fill="{C["overlay1"]}">@</tspan><tspan fill="{C["mauve"]}">profile</tspan></text>
    <rect x="{info_x}" y="108" width="230" height="1.5" rx="1" fill="url(#tline)"/>
{chr(10).join(info_parts)}
    {icon_svg("palette", info_x, pal_y - 11, C["subtext1"])}
    <text x="{info_x + 20}" y="{pal_y:.1f}" class="ff-l" fill="{C["subtext1"]}">Color</text>
    <g>
      <path class="pt" d="M{pac_cx},{pac_cy:.1f} L{pac_cx + 6.5},{pac_cy:.1f} A6.5,6.5 0 1,0 {pac_cx - 6.5},{pac_cy:.1f} Z" fill="{C["yellow"]}"/>
      <path class="pb" d="M{pac_cx},{pac_cy:.1f} L{pac_cx - 6.5},{pac_cy:.1f} A6.5,6.5 0 1,0 {pac_cx + 6.5},{pac_cy:.1f} Z" fill="{C["yellow"]}"/>
      <circle cx="{pac_cx + 0.5}" cy="{pac_cy - 3.6:.1f}" r="0.95" fill="{C["base"]}"/>
    </g>
{dots_svg}
{ghosts_svg}
    {icon_svg("user", 22, 379, C["blue"])}
    <text x="42" y="390" class="pr"><tspan fill="{C["blue"]}" font-weight="600">dxpawn</tspan><tspan fill="{C["pink"]}"> ~</tspan></text>
    {icon_svg("branch", 244, 379, C["mauve"])}
    <text x="262" y="390" class="pr"><tspan fill="{C["subtext0"]}">main </tspan><tspan fill="{C["mauve"]}" font-weight="700">&gt; </tspan></text>
    <rect class="cur" x="316" y="378" width="8.5" height="15" rx="1.5" fill="{C["mauve"]}"/>
  </g>
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="none" stroke="{C["surface0"]}" stroke-width="1.5"/>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="tokyonight", choices=list(THEMES.keys()))
    parser.add_argument("--only", default="", help="Optional substring filter (e.g. jellyfish)")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        ("hero-cosmos.svg",         lambda: generate_cosmos_frames(52),         95, "fastfetch --ascii cosmos3d",    "lavender", "High-res hybrid 3D solar system to milky way"),
        ("hero-cosmos-braille.svg", lambda: generate_cosmos_braille_frames(52), 95, "fastfetch --braille cosmos3d",  "sapphire", "Ultra-fine Braille 3D solar system to milky way"),
        ("hero-koi.svg",            lambda: generate_koi_frames(48),            90, "fastfetch --ascii koi-pond3d",  "teal",     "High-res 3D koi pond with 4 koi and lily pads"),
        ("hero-jellyfish.svg",      lambda: generate_jellyfish_frames(48),      92, "fastfetch --ascii jellyfish3d", "sky",      "Translucent hybrid 3D bioluminescent jellyfish"),
        ("hero-flower.svg",         lambda: generate_flower_frames(48),         92, "fastfetch --ascii flower3d",    "pink",     "High-res 22-petal 3D blooming flower"),
        ("hero-polyhedra.svg",      lambda: generate_polyhedra_frames(48),      90, "fastfetch --ascii polyhedra3d", "mauve",    "High-res 3D morphing cosmic polyhedra"),
        ("hero-atom.svg",           lambda: generate_atom_frames(44),           88, "fastfetch --ascii atom3d",      "sapphire", "High-res 3D orbiting atom"),
        ("hero-gura.svg",           lambda: generate_gura_frames(),             70, "fastfetch --ascii gura-drum",   "blue",     "High-res animated ASCII Gura drumming"),
    ]
    for fname, gen_fn, fms, cmd, glow, label in specs:
        if args.only and args.only not in fname:
            continue
        frames = gen_fn()
        out = ASSETS_DIR / fname
        svg = wrap_terminal_svg(frames, fms, cmd, glow, label, theme_name=args.theme)
        out.write_text(svg, encoding="utf-8")
        dur = len(frames) * fms / 1000.0
        print(f"Generated {out.name:26s} ({len(frames):2d}f · {dur:4.2f}s · {out.stat().st_size/1024:6.1f} KB, theme={args.theme})")


if __name__ == "__main__":
    main()
