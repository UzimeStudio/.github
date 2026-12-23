#!/usr/bin/env python3
"""Builds the dual-theme (Light & Dark) editorial monograph & 3D axonometric
SVG plates for the Uzime Studio organization profile (and optionally the
matching Uzime Brain hero banner).

    python scripts/build.py [--brain-assets /path/to/uzime-brain/assets]

Requires fonttools (`pip install "fonttools==4.*"`). All typography — Instrument
Serif (Regular & Italic), Inter, and DejaVu Sans Mono — is converted directly to
SVG vector `<path>` outlines so every plate renders identically across Linux,
macOS, Windows, and mobile with zero external network or system-font fallbacks.
"""
import argparse
import html
import math
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "profile" / "assets"

THEMES = {
    "light": {
        "canvas": "#ffffff",
        "figure": "#f6f6f4",
        "panel": "#fafaf9",
        "ink_strong": "#151821",
        "ink": "#2a2f3d",
        "muted": "#525c70",
        "soft": "#727c90",
        "rule": "#dfe2e8",
        "rule_strong": "#c5cad6",
        "dots": "#d7dad4",
        "accent": "#bf4520",
        "accent_soft": "#fbf1ed",
        "accent_border": "#e5b5a4",
        "link": "#2e5aa8",
        "iso_top": "#ffffff",
        "iso_left": "#eceee9",
        "iso_right": "#dfe2dc",
        "iso_stroke": "#2a2f3d",
        "iso_crease": "#9aa2b2",
        "iso_socket": "#e5e8e3",
        "chip_top": "#3e4659",
        "chip_side": "#232836",
        "focal_top": "#fdf3ef",
        "focal_left": "#f3d3c7",
        "focal_right": "#e6b6a3",
        "focal_stroke": "#bf4520",
        "card_mini": "#ffffff",
        "cinema_bg": "#151924",
        "cinema_grid": "#242c3f",
    },
    "dark": {
        "canvas": "#11161f",
        "figure": "#0c1017",
        "panel": "#151c27",
        "ink_strong": "#f2f4f8",
        "ink": "#dce1ec",
        "muted": "#94a0b8",
        "soft": "#6a7791",
        "rule": "#232c3d",
        "rule_strong": "#34415a",
        "dots": "#1d2636",
        "accent": "#eb6c36",
        "accent_soft": "#261815",
        "accent_border": "#6e3422",
        "link": "#6ea1f7",
        "iso_top": "#1a2230",
        "iso_left": "#131924",
        "iso_right": "#0e131c",
        "iso_stroke": "#566684",
        "iso_crease": "#3a475f",
        "iso_socket": "#101620",
        "chip_top": "#2a354b",
        "chip_side": "#171e2c",
        "focal_top": "#2b1a16",
        "focal_left": "#3b211a",
        "focal_right": "#22130f",
        "focal_stroke": "#eb6c36",
        "card_mini": "#18202d",
        "cinema_bg": "#0a0d13",
        "cinema_grid": "#1a2232",
    },
}

MOTION_OFF = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def num(n: float) -> str:
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


class Face:
    def __init__(self, filename: str):
        self.font = TTFont(ASSETS / "fonts" / filename)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]

    def glyph(self, ch: str) -> str:
        name = self.cmap.get(ord(ch))
        if name is None:
            raise ValueError(f"glyph missing for {ch!r} (U+{ord(ch):04X})")
        return name

    def width(self, s: str, size: float, tracking: float = 0.0) -> float:
        if not s:
            return 0.0
        scale = size / self.upm
        return sum(self.hmtx[self.glyph(c)][0] * scale for c in s) + tracking * (len(s) - 1)

    def path(self, s: str, size: float, x: float, y: float, tracking: float = 0.0) -> str:
        pen = SVGPathPen(self.glyphs, ntos=num)
        scale = size / self.upm
        cx = x
        for ch in s:
            name = self.glyph(ch)
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, cx, y)))
            cx += self.hmtx[name][0] * scale + tracking
        return pen.getCommands()


F = {
    "serif": Face("serif-regular.woff"),
    "serif_i": Face("serif-italic.woff"),
    "display": Face("display-bold.woff"),
    "text": Face("text-medium.woff"),
    "semi": Face("text-semibold.woff"),
    "mono": Face("mono.woff"),
    "monob": Face("mono-bold.woff"),
}


def T(s: str, face: str, size: float, x: float, y: float, fill: str, anchor: str = "start", tracking: float = 0.0) -> str:
    f = F[face]
    w = f.width(s, size, tracking)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    d = f.path(s, size, x, y, tracking)
    return f'<path d="{d}" fill="{fill}"/>' if d else ""


def W(s: str, face: str, size: float, tracking: float = 0.0) -> float:
    return F[face].width(s, size, tracking)


def wrap(s: str, face: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if W(trial, face, size) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def doc(w: int, h: int, title: str, body: str, css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title>'
        f"<style>{css}{MOTION_OFF}</style>{body}</svg>"
    )


def micro_tag(label: str, x: float, y: float, C: dict, *, accent: bool = False) -> tuple[str, float]:
    fg = C["accent"] if accent else C["muted"]
    bd = C["accent_border"] if accent else C["rule_strong"]
    bg = C["accent_soft"] if accent else C["figure"]
    tw = W(label, "monob" if accent else "mono", 8.6, 0.75)
    w = tw + 13
    h = 18
    out = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{h}" rx="2.5" fill="{bg}" stroke="{bd}" stroke-width="0.9"/>'
    out += T(label, "monob" if accent else "mono", 8.6, x + w / 2, y + 12.1, fg, anchor="middle", tracking=0.75)
    return out, w


def monogram(letters: str, x: float, y: float, C: dict, size: float = 20.0) -> str:
    return (
        f'<rect x="{num(x)}" y="{num(y)}" width="{num(size)}" height="{num(size)}" rx="3" fill="{C["canvas"]}" stroke="{C["ink"]}" stroke-width="1.1"/>'
        + T(letters, "monob", 9.0, x + size / 2, y + size * 0.67, C["ink_strong"], anchor="middle", tracking=0.3)
    )


def northeast_arrow(x: float, y: float, color: str, size: float = 10.0) -> str:
    x0, y0 = x - size, y
    x1, y1 = x, y - size
    return (
        f'<g fill="none" stroke="{color}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round">'
        f'<line x1="{num(x0)}" y1="{num(y0)}" x2="{num(x1)}" y2="{num(y1)}"/>'
        f'<polyline points="{num(x1 - size * 0.62)},{num(y1)} {num(x1)},{num(y1)} {num(x1)},{num(y1 + size * 0.62)}"/>'
        f"</g>"
    )


# ── 2:1 Dimetric / Axonometric 3D Primitives (cathrynlavery/diagram-design) ──

def iso_pt(ox: float, oy: float, u: float, v: float, z: float = 0.0) -> tuple[float, float]:
    return (ox + (u - v), oy + (u + v) * 0.5 - z)


def iso_rounded_diamond_top(ox: float, oy: float, rx_u: float, ry_v: float, cr: float = 6.0) -> str:
    """Rounded 2:1 isometric parallelogram top path centered at (ox, oy)."""
    # 4 corners in (u, v): Top (-u,-v), Right (+u,-v), Bottom (+u,+v), Left (-u,+v)
    c_top = iso_pt(ox, oy, -rx_u, -ry_v)
    c_right = iso_pt(ox, oy, rx_u, -ry_v)
    c_bot = iso_pt(ox, oy, rx_u, ry_v)
    c_left = iso_pt(ox, oy, -rx_u, ry_v)

    def lerp(p1, p2, dist):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        ln = math.hypot(dx, dy) or 1.0
        t = min(0.45, dist / ln)
        return (p1[0] + dx * t, p1[1] + dy * t)

    t_in, t_out = lerp(c_top, c_left, cr), lerp(c_top, c_right, cr)
    r_in, r_out = lerp(c_right, c_top, cr), lerp(c_right, c_bot, cr)
    b_in, b_out = lerp(c_bot, c_right, cr), lerp(c_bot, c_left, cr)
    l_in, l_out = lerp(c_left, c_bot, cr), lerp(c_left, c_top, cr)

    return (
        f"M {num(t_out[0])} {num(t_out[1])} "
        f"L {num(r_in[0])} {num(r_in[1])} Q {num(c_right[0])} {num(c_right[1])} {num(r_out[0])} {num(r_out[1])} "
        f"L {num(b_in[0])} {num(b_in[1])} Q {num(c_bot[0])} {num(c_bot[1])} {num(b_out[0])} {num(b_out[1])} "
        f"L {num(l_in[0])} {num(l_in[1])} Q {num(c_left[0])} {num(c_left[1])} {num(l_out[0])} {num(l_out[1])} "
        f"L {num(t_in[0])} {num(t_in[1])} Q {num(c_top[0])} {num(c_top[1])} {num(t_out[0])} {num(t_out[1])} Z"
    )


def iso_slab(ox: float, oy: float, r: float, dz: float, C: dict, *, focal: bool = False, cr: float = 7.0) -> str:
    """Extruded 3D 2:1 axonometric slab with shaded left/right bevels and crisp hairline contour."""
    top_fill = C["focal_top"] if focal else C["iso_top"]
    left_fill = C["focal_left"] if focal else C["iso_left"]
    right_fill = C["focal_right"] if focal else C["iso_right"]
    stroke = C["focal_stroke"] if focal else C["iso_stroke"]
    crease = C["focal_stroke"] if focal else C["iso_crease"]

    lx, ly = ox - 2 * r, oy
    bx, by = ox, oy + r
    rx, ry = ox + 2 * r, oy

    left_side = (
        f"M {num(lx)} {num(ly)} L {num(bx - cr * 0.6)} {num(by - cr * 0.3)} "
        f"Q {num(bx)} {num(by)} {num(bx)} {num(by)} "
        f"L {num(bx)} {num(by + dz)} "
        f"Q {num(bx - cr * 0.3)} {num(by + dz)} {num(bx - cr * 0.6)} {num(by + dz - cr * 0.3)} "
        f"L {num(lx)} {num(ly + dz)} Z"
    )
    right_side = (
        f"M {num(bx)} {num(by)} L {num(rx)} {num(ry)} "
        f"L {num(rx)} {num(ry + dz)} "
        f"L {num(bx + cr * 0.6)} {num(by + dz - cr * 0.3)} "
        f"Q {num(bx + cr * 0.3)} {num(by + dz)} {num(bx)} {num(by + dz)} Z"
    )
    top_d = iso_rounded_diamond_top(ox, oy, r, r, cr=cr)
    outer_bottom = (
        f"M {num(lx)} {num(ly)} L {num(lx)} {num(ly + dz)} "
        f"L {num(bx - cr * 0.6)} {num(by + dz - cr * 0.3)} "
        f"Q {num(bx)} {num(by + dz + 0.8)} {num(bx + cr * 0.6)} {num(by + dz - cr * 0.3)} "
        f"L {num(rx)} {num(ry + dz)} L {num(rx)} {num(ry)}"
    )
    return (
        f'<path d="{left_side}" fill="{left_fill}"/>'
        f'<path d="{right_side}" fill="{right_fill}"/>'
        f'<path d="{top_d}" fill="{top_fill}" stroke="{crease}" stroke-width="0.75"/>'
        f'<path d="{top_d}" fill="none" stroke="{stroke}" stroke-width="1.15" stroke-linejoin="round"/>'
        f'<path d="{outer_bottom}" fill="none" stroke="{stroke}" stroke-width="1.15" stroke-linejoin="round"/>'
        f'<line x1="{num(bx)}" y1="{num(by)}" x2="{num(bx)}" y2="{num(by + dz)}" stroke="{crease}" stroke-width="0.7"/>'
    )


def iso_cylinder(cx: float, cy: float, rx: float, h: float, top_fill: str, side_fill: str, stroke: str, sw: float = 0.85) -> str:
    ry = rx * 0.5
    return (
        f'<path d="M {num(cx - rx)} {num(cy)} L {num(cx - rx)} {num(cy + h)} '
        f'A {num(rx)} {num(ry)} 0 0 0 {num(cx + rx)} {num(cy + h)} L {num(cx + rx)} {num(cy)} Z" '
        f'fill="{side_fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'
        f'<ellipse cx="{num(cx)}" cy="{num(cy)}" rx="{num(rx)}" ry="{num(ry)}" fill="{top_fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    )


def iso_mini_note_card(ox: float, oy: float, u: float, v: float, wu: float, wv: float, C: dict) -> str:
    """Miniature 3D isometric Markdown note card with burnt-terracotta heading rule."""
    cx, cy = iso_pt(ox, oy, u, v)
    p_top = iso_pt(cx, cy, -wu, -wv)
    p_right = iso_pt(cx, cy, wu, -wv)
    p_bot = iso_pt(cx, cy, wu, wv)
    p_left = iso_pt(cx, cy, -wu, wv)
    poly = f"{num(p_top[0])},{num(p_top[1])} {num(p_right[0])},{num(p_right[1])} {num(p_bot[0])},{num(p_bot[1])} {num(p_left[0])},{num(p_left[1])}"

    # Coral heading bar & 2 subtle body lines projected on the card plane
    h1 = iso_pt(cx, cy, -wu * 0.62, -wv * 0.45)
    h2 = iso_pt(cx, cy, wu * 0.45, -wv * 0.45)
    b1 = iso_pt(cx, cy, -wu * 0.62, 0.05)
    b2 = iso_pt(cx, cy, wu * 0.58, 0.05)
    c1 = iso_pt(cx, cy, -wu * 0.62, wv * 0.48)
    c2 = iso_pt(cx, cy, wu * 0.28, wv * 0.48)
    return (
        f'<polygon points="{poly}" fill="{C["card_mini"]}" stroke="{C["iso_stroke"]}" stroke-width="0.75" stroke-linejoin="round"/>'
        f'<line x1="{num(h1[0])}" y1="{num(h1[1])}" x2="{num(h2[0])}" y2="{num(h2[1])}" stroke="{C["accent"]}" stroke-width="1.45" stroke-linecap="round"/>'
        f'<line x1="{num(b1[0])}" y1="{num(b1[1])}" x2="{num(b2[0])}" y2="{num(b2[1])}" stroke="{C["rule_strong"]}" stroke-width="0.9" stroke-linecap="round"/>'
        f'<line x1="{num(c1[0])}" y1="{num(c1[1])}" x2="{num(c2[0])}" y2="{num(c2[1])}" stroke="{C["rule_strong"]}" stroke-width="0.9" stroke-linecap="round"/>'
    )


def render_exploded_stack(
    ox: float,
    ys: tuple[float, float, float, float],
    r: float,
    label_x: float,
    C: dict,
    labels: list[tuple[str, str, bool]],
) -> str:
    """Renders the 4-layer exploded 2:1 axonometric architecture stack + leader labels."""
    y3, y2, y1, y0 = ys
    r_base = r * 0.90
    b = []

    # 0. Base Slab: Git Commit DAG & Vault Lock Dial
    b.append(iso_slab(ox, y0, r_base, 12.0, C, focal=False))
    inner_d = iso_rounded_diamond_top(ox, y0, r_base * 0.78, r_base * 0.78, cr=4.0)
    b.append(f'<path d="{inner_d}" fill="none" stroke="{C["iso_crease"]}" stroke-width="0.65"/>')
    b.append(iso_cylinder(ox, y0 - 3.5, r_base * 0.36, 4.5, C["iso_top"], C["iso_right"], C["iso_stroke"], sw=0.85))
    b.append(f'<ellipse cx="{num(ox)}" cy="{num(y0 - 3.5)}" rx="{num(r_base * 0.21)}" ry="{num(r_base * 0.105)}" fill="none" stroke="{C["iso_crease"]}" stroke-width="0.7"/>')
    b.append(f'<ellipse cx="{num(ox)}" cy="{num(y0 - 3.5)}" rx="3.2" ry="1.6" fill="{C["muted"]}"/>')

    # Vertical dashed alignment guide rails rising from base corners
    b.append(f'<line x1="{num(ox - 2 * r_base)}" y1="{num(y0)}" x2="{num(ox - 2 * r_base)}" y2="{num(y3 + 6)}" stroke="{C["rule_strong"]}" stroke-width="0.8" stroke-dasharray="3 3"/>')
    b.append(f'<line x1="{num(ox + 2 * r_base)}" y1="{num(y0)}" x2="{num(ox + 2 * r_base)}" y2="{num(y3 + 6)}" stroke="{C["rule_strong"]}" stroke-width="0.8" stroke-dasharray="3 3"/>')

    # 1. Deterministic Engine Slab: 3x3 socket matrix + 4 raised pegs
    b.append(iso_slab(ox, y1, r, 10.0, C, focal=False))
    step_uv = r * 0.44
    for gu in (-step_uv, 0.0, step_uv):
        for gv in (-step_uv, 0.0, step_uv):
            sx, sy = iso_pt(ox, y1, gu, gv)
            b.append(f'<ellipse cx="{num(sx)}" cy="{num(sy)}" rx="6.6" ry="3.3" fill="{C["iso_socket"]}" stroke="{C["iso_crease"]}" stroke-width="0.6"/>')
    for pu, pv in ((-step_uv, 0.0), (0.0, -step_uv), (0.0, 0.0), (step_uv, 0.0)):
        px, py = iso_pt(ox, y1, pu, pv)
        b.append(iso_cylinder(px, py - 5.5, 5.2, 5.5, C["muted"], C["iso_top"], C["iso_stroke"], sw=0.75))

    # 2. FOCAL Burnt-Terracotta Slab: Verified Markdown Memory & Skills (gently levitating)
    b.append('<g class="focal-slab">')
    b.append(iso_slab(ox, y2, r, 10.5, C, focal=True))
    wu, wv = r * 0.23, r * 0.16
    for row_v in (-r * 0.30, r * 0.26):
        for col_u in (-r * 0.46, 0.0, r * 0.46):
            b.append(iso_mini_note_card(ox, y2, col_u, row_v, wu, wv, C))
    b.append("</g>")

    # 3. Top Slab: 5 AI Coding Clients (Silicon IC Die + Circuit Traces)
    b.append(iso_slab(ox, y3, r, 10.0, C, focal=False))
    ring_d = iso_rounded_diamond_top(ox, y3, r * 0.62, r * 0.62, cr=4.0)
    b.append(f'<path d="{ring_d}" fill="none" stroke="{C["iso_crease"]}" stroke-width="0.7"/>')
    for off in (-r * 0.32, 0.0, r * 0.32):
        # Trace rays along +u/-u and +v/-v
        p1, p2 = iso_pt(ox, y3, r * 0.36, off), iso_pt(ox, y3, r * 0.78, off)
        p3, p4 = iso_pt(ox, y3, -r * 0.36, off), iso_pt(ox, y3, -r * 0.78, off)
        p5, p6 = iso_pt(ox, y3, off, r * 0.36), iso_pt(ox, y3, off, r * 0.78)
        p7, p8 = iso_pt(ox, y3, off, -r * 0.36), iso_pt(ox, y3, off, -r * 0.78)
        for a, d_pt in ((p1, p2), (p3, p4), (p5, p6), (p7, p8)):
            b.append(f'<line x1="{num(a[0])}" y1="{num(a[1])}" x2="{num(d_pt[0])}" y2="{num(d_pt[1])}" stroke="{C["iso_crease"]}" stroke-width="0.65"/>')

    # Raised dark silicon chip die in center of Level 3
    die_r = r * 0.34
    die_top = iso_rounded_diamond_top(ox, y3 - 3.5, die_r, die_r, cr=3.0)
    b.append(f'<path d="{iso_rounded_diamond_top(ox, y3, die_r, die_r, cr=3.0)}" fill="{C["chip_side"]}"/>')
    b.append(f'<path d="{die_top}" fill="{C["chip_top"]}" stroke="{C["iso_stroke"]}" stroke-width="0.8"/>')
    b.append(f'<path d="{iso_rounded_diamond_top(ox, y3 - 3.5, die_r * 0.62, die_r * 0.62, cr=2.0)}" fill="none" stroke="#c9d2ea" stroke-opacity="0.45" stroke-width="0.65"/>')

    # Right-hand horizontal leader lines + crisp editorial layer labels
    slab_radii = (r, r, r, r_base)
    slab_dzs = (10.0, 10.5, 10.0, 12.0)
    for (ly, lr, ldz), (title, sub, is_focal) in zip(zip(ys, slab_radii, slab_dzs), labels):
        tip_x = ox + 2 * lr
        mid_y = ly + ldz * 0.35
        col_line = C["accent"] if is_focal else C["rule_strong"]
        col_dot = C["accent"] if is_focal else C["ink"]
        col_title = C["accent"] if is_focal else C["ink_strong"]
        col_sub = C["accent"] if is_focal else C["muted"]
        cls = ' class="focal-slab"' if is_focal else ""
        b.append(
            f"<g{cls}>"
            f'<line x1="{num(tip_x + 4)}" y1="{num(mid_y)}" x2="{num(label_x - 8)}" y2="{num(mid_y)}" stroke="{col_line}" stroke-width="0.85"/>'
            f'<circle cx="{num(tip_x)}" cy="{num(mid_y)}" r="2" fill="{col_dot}"/>'
            + T(title, "semi", 12.6, label_x, mid_y - 1.5, col_title)
            + T(sub, "mono", 9.0, label_x, mid_y + 12.5, col_sub, tracking=0.25)
            + "</g>"
        )

    return "".join(b)


def figure_frame_open(w: int, h: int, pid: str, C: dict) -> list[str]:
    return [
        f'<defs><pattern id="dots-{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.2" cy="1.2" r="0.9" fill="{C["dots"]}"/></pattern>'
        f'<clipPath id="clip-{pid}"><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6"/></clipPath></defs>',
        f'<g clip-path="url(#clip-{pid})">',
        f'<rect width="{w}" height="{h}" fill="{C["canvas"]}"/>',
    ]


def figure_frame_close(w: int, h: int, C: dict) -> str:
    return f'</g><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="none" stroke="{C["rule"]}" stroke-width="1"/>'


# ── Organization Profile Plates ─────────────────────────────────────────────

def build_header(theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 1000, 398
    split_x = 532
    b = figure_frame_open(w, h, f"hdr-{theme_name}", C)

    # Right half tinted figure canvas with dot-matrix grid
    b.append(f'<rect x="{split_x}" y="38" width="{w - split_x}" height="{h - 38}" fill="{C["figure"]}"/>')
    b.append(f'<rect x="{split_x}" y="38" width="{w - split_x}" height="{h - 38}" fill="url(#dots-hdr-{theme_name})" opacity="0.8"/>')

    # Top hairline monograph header bar (38px)
    b.append(f'<rect x="0" y="0" width="{w}" height="38" fill="{C["canvas"]}"/>')
    b.append(f'<line x1="0" y1="38" x2="{w}" y2="38" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(f'<line x1="{split_x}" y1="38" x2="{split_x}" y2="{h}" stroke="{C["rule"]}" stroke-width="1"/>')

    b.append(monogram("US", 28, 9, C, size=20))
    b.append(T("UZIME STUDIO", "monob", 9.6, 58, 22.5, C["ink_strong"], tracking=1.5))
    uz_hdr_w = W("UZIME STUDIO", "monob", 9.6, 1.5)
    b.append(T("·  OPEN-SOURCE AI ENGINEERING", "mono", 9.2, 58 + uz_hdr_w + 10, 22.5, C["soft"], tracking=1.1))

    r_hdr = "v0.2.0 ACTIVE  ·  MIT LICENSE"
    r_hdr_w = W(r_hdr, "mono", 9.2, 1.0)
    b.append(f'<circle class="pulse-dot" cx="{num(w - 28 - r_hdr_w - 10)}" cy="19" r="2.8" fill="{C["accent"]}"/>')
    b.append(T(r_hdr, "mono", 9.2, w - 28, 22.5, C["muted"], anchor="end", tracking=1.0))

    # Left half: Monograph editorial typography
    lx = 34
    b.append(T("CLAUDE CODE  ·  CODEX  ·  CURSOR  ·  OPENCODE  ·  PI", "mono", 9.2, lx, 74, C["accent"], tracking=1.25))

    b.append(T("Developer memory that", "serif", 43, lx, 122, C["ink_strong"], tracking=-0.4))
    line2_a = "verifies itself against "
    w2a = W(line2_a, "serif", 43, -0.4)
    b.append(T(line2_a, "serif", 43, lx, 168, C["ink_strong"], tracking=-0.4))
    b.append(T("live Git.", "serif_i", 43, lx + w2a, 168, C["accent"], tracking=-0.2))

    b.append(T("Plain Markdown project notes, cross-client session handoffs, and", "text", 13.8, lx, 202, C["muted"]))
    b.append(T("OS-sandboxed read-only code review — 100% local, human-approved.", "text", 13.8, lx, 223, C["muted"]))

    # 4-Column Hairline Editorial KPI Strip (y = 252..338)
    ky0, ky1 = 252, 338
    kw = split_x - lx - 30  # 468px -> 4 cells of 117px
    b.append(f'<line x1="{lx}" y1="{ky0}" x2="{lx + kw}" y2="{ky0}" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(f'<line x1="{lx}" y1="{ky1}" x2="{lx + kw}" y2="{ky1}" stroke="{C["rule"]}" stroke-width="1"/>')

    kpis = [
        ("0", "repo clutter", False),
        ("<9 ms", "warm FTS5 IR", True),
        ("5", "coding clients", False),
        ("804", "cross-OS tests", False),
    ]
    cell_w = kw / 4.0
    for idx, (val, lbl, is_acc) in enumerate(kpis):
        cx = lx + idx * cell_w
        if idx > 0:
            b.append(f'<line x1="{num(cx)}" y1="{ky0 + 10}" x2="{num(cx)}" y2="{ky1 - 10}" stroke="{C["rule"]}" stroke-width="1"/>')
        pad_l = 0 if idx == 0 else 14
        b.append(T(val, "serif", 31, cx + pad_l, ky0 + 44, C["accent"] if is_acc else C["ink_strong"]))
        b.append(T(lbl, "text", 11.2, cx + pad_l, ky0 + 67, C["muted"]))

    # Quiet technical guarantee on left bottom (authorship lives in the dedicated colophon footer)
    b.append(f'<circle cx="{lx + 3}" cy="366" r="2.4" fill="{C["accent"]}"/>')
    b.append(T("Python 3.12+  ·  zero cloud calls  ·  every write previewed & reversible", "serif_i", 15.5, lx + 14, 371, C["muted"]))

    # Right half: 4-Layer 3D Exploded Axonometric Stack
    b.append(T("FIG. 01  ·  EXPLODED SYSTEM ANATOMY", "mono", 8.8, split_x + 22, 62, C["soft"], tracking=1.3))
    b.append(
        render_exploded_stack(
            ox=662.0,
            ys=(112.0, 184.0, 256.0, 328.0),
            r=48.0,
            label_x=796.0,
            C=C,
            labels=[
                ("5 AI Clients", "skills · MCP · brief", False),
                ("Verified Memory", "compiled/ · wisdom/", True),
                ("Local Engine", "FTS5 · 5 read-only MCP", False),
                ("Git Commit DAG", "O(Repos) · SHA proof", False),
            ],
        )
    )

    b.append(figure_frame_close(w, h, C))
    css = (
        ".focal-slab{animation:floatSlab 4.8s ease-in-out infinite}"
        "@keyframes floatSlab{0%,100%{transform:translateY(0)}50%{transform:translateY(-3.5px)}}"
        ".pulse-dot{animation:pulseDot 2.8s ease-in-out infinite}"
        "@keyframes pulseDot{0%,100%{opacity:1}50%{opacity:.38}}"
    )
    return doc(w, h, "Uzime Studio: developer memory that verifies itself against live Git", "".join(b), css)


PROJECTS = [
    {
        "num": "01",
        "eyebrow": "FLAGSHIP REPOSITORY",
        "title": "Uzime Brain",
        "status": "RELEASE 0.2.0",
        "focal": True,
        "desc": "Source-backed Markdown project memory, cross-client savepoints, and two-stage read-only review for five AI coding agents.",
        "tags": ["5 AI CLIENTS", "SQLITE FTS5", "STDIO MCP", "PYTHON 3.12+", "MIT"],
    },
    {
        "num": "02",
        "eyebrow": "RESEARCH WORKING KIT · TR",
        "title": "TÜBİTAK 2209-A Kit",
        "status": "SHARED AS-IS",
        "focal": False,
        "desc": "Structured Claude Code and Codex working kit in Turkish for TÜBİTAK 2209-A research grant proposals and final reports.",
        "tags": ["25 SKILLS", "14 CLI TOOLS", "PYTHON", "TÜRKÇE", "MIT"],
    },
]


def build_project(p: dict, theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 492, 220
    b = figure_frame_open(w, h, f"prj-{p['num']}-{theme_name}", C)

    # Top hairline metadata strip
    b.append(f'<rect x="0" y="0" width="{w}" height="34" fill="{C["figure"]}"/>')
    b.append(f'<line x1="0" y1="34" x2="{w}" y2="34" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(T(f"{p['num']}  ·  {p['eyebrow']}", "mono", 9.0, 22, 21, C["soft"], tracking=1.2))

    dot_col = C["accent"] if p["focal"] else C["soft"]
    st_col = C["accent"] if p["focal"] else C["muted"]
    st_w = W(p["status"], "monob" if p["focal"] else "mono", 9.0, 0.9)
    b.append(f'<circle cx="{num(w - 22 - st_w - 10)}" cy="17.5" r="2.8" fill="{dot_col}"/>')
    b.append(T(p["status"], "monob" if p["focal"] else "mono", 9.0, w - 22, 21, st_col, anchor="end", tracking=0.9))

    # Serif title + crisp northeast vector arrow
    b.append(T(p["title"], "serif", 32, 22, 76, C["ink_strong"], tracking=-0.3))
    b.append(northeast_arrow(w - 24, 72, C["accent"] if p["focal"] else C["soft"], size=10.5))

    lines = wrap(p["desc"], "text", 13.6, w - 46)
    if len(lines) > 3:
        raise AssertionError(f"{p['title']} description exceeds 3 lines")
    for idx, line in enumerate(lines):
        b.append(T(line, "text", 13.6, 22, 105 + idx * 20.5, C["muted"]))

    # Bottom hairline spec bar with rectangular micro-tags
    fy = h - 46
    b.append(f'<line x1="0" y1="{fy}" x2="{w}" y2="{fy}" stroke="{C["rule"]}" stroke-width="1"/>')
    cx = 22.0
    for t_idx, tag in enumerate(p["tags"]):
        svg_t, tw = micro_tag(tag, cx, fy + 14, C, accent=(p["focal"] and t_idx == 0))
        if cx + tw > w - 18:
            raise AssertionError(f"{p['title']} tag {tag} overflows card width")
        b.append(svg_t)
        cx += tw + 6

    b.append(figure_frame_close(w, h, C))
    return doc(w, h, f"{p['title']}: {p['desc']}", "".join(b))


def build_walkthrough(theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 1000, 86
    b = figure_frame_open(w, h, f"vid-{theme_name}", C)

    # Left miniature 16:9 cinema preview frame
    vx, vy, vw, vh = 18, 15, 102, 56
    b.append(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="4" fill="{C["cinema_bg"]}" stroke="{C["rule_strong"]}" stroke-width="0.9"/>')
    b.append(f'<line x1="{vx}" y1="{vy + vh / 2}" x2="{vx + vw}" y2="{vy + vh / 2}" stroke="{C["cinema_grid"]}" stroke-width="0.7"/>')
    b.append(f'<line x1="{vx + vw / 2}" y1="{vy}" x2="{vx + vw / 2}" y2="{vy + vh}" stroke="{C["cinema_grid"]}" stroke-width="0.7"/>')
    pcx, pcy = vx + vw / 2, vy + vh / 2
    b.append(f'<circle cx="{num(pcx)}" cy="{num(pcy)}" r="13.5" fill="{C["accent"]}"/>')
    b.append(f'<polygon points="{num(pcx - 3.5)},{num(pcy - 5.5)} {num(pcx - 3.5)},{num(pcy + 5.5)} {num(pcx + 6)},{num(pcy)}" fill="#ffffff"/>')

    # Center editorial video title
    tx = 138
    b.append(T("LIVE SETUP WALKTHROUGH  ·  YOUTUBE (08:38)  ·  IN TURKISH WITH SOUND", "mono", 8.9, tx, 30, C["accent"], tracking=1.25))
    b.append(T("Connecting five AI coding agents to one shared memory from scratch", "serif", 24.5, tx, 60, C["ink_strong"], tracking=-0.2))

    # Right rectangular monograph CTA button
    btn_lbl = "WATCH WALKTHROUGH"
    bw = W(btn_lbl, "monob", 9.2, 0.9) + 42
    bx, by, bh = w - 22 - bw, 25, 36
    b.append(f'<rect x="{num(bx)}" y="{by}" width="{num(bw)}" height="{bh}" rx="4" fill="{C["accent_soft"]}" stroke="{C["accent"]}" stroke-width="1"/>')
    b.append(T(btn_lbl, "monob", 9.2, bx + 14, by + 21.5, C["accent"], tracking=0.9))
    b.append(northeast_arrow(bx + bw - 14, by + 22.5, C["accent"], size=8.5))

    b.append(figure_frame_close(w, h, C))
    return doc(w, h, "Watch on YouTube: Connecting five AI coding agents to one shared memory from scratch (08:38)", "".join(b))


def build_pipeline(theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 1000, 326
    b = figure_frame_open(w, h, f"pipe-{theme_name}", C)

    # Tinted dot-matrix figure body
    b.append(f'<rect x="0" y="36" width="{w}" height="{h - 80}" fill="{C["figure"]}"/>')
    b.append(f'<rect x="0" y="36" width="{w}" height="{h - 80}" fill="url(#dots-pipe-{theme_name})" opacity="0.8"/>')

    # Top hairline figure header (.figure-head)
    b.append(f'<rect x="0" y="0" width="{w}" height="36" fill="{C["canvas"]}"/>')
    b.append(f'<line x1="0" y1="36" x2="{w}" y2="36" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(T("FIG. 02", "monob", 9.4, 24, 22, C["ink_strong"], tracking=1.2))
    f2w = W("FIG. 02", "monob", 9.4, 1.2)
    b.append(T("·  END-TO-END LOCAL VERIFICATION & DELIVERY TOPOLOGY", "mono", 9.2, 24 + f2w + 10, 22, C["muted"], tracking=1.1))
    b.append(T("0 CLOUD CALLS  ·  0 ON-DISK SEARCH CACHE", "mono", 9.0, w - 24, 22, C["soft"], anchor="end", tracking=1.0))

    # 4 Planar Module Nodes — ONLY Node 02 is burnt-terracotta focal!
    nodes = [
        {
            "num": "01",
            "tag": "CLI · MCP",
            "title": "brain CLI & MCP",
            "sub1": "Code & Turkish FTS5",
            "sub2": "5 read-only stdio tools",
            "focal": False,
            "icon": "cli",
        },
        {
            "num": "02",
            "tag": "STORE",
            "title": "Portable Vault",
            "sub1": "brain.toml + machines.toml",
            "sub2": "compiled/ · wisdom/",
            "focal": True,
            "icon": "vault",
        },
        {
            "num": "03",
            "tag": "GIT DAG",
            "title": "Source Checker",
            "sub1": "O(Repos) commit & diff",
            "sub2": "flags review_needed",
            "focal": False,
            "icon": "git",
        },
        {
            "num": "04",
            "tag": "REVIEW",
            "title": "Continuity & Review",
            "sub1": "2-stage brain-reviewer",
            "sub2": "5-client /savepoint",
            "focal": False,
            "icon": "lock",
        },
    ]

    nw, nh = 204, 114
    gap = 42
    sx, sy = 28, 70
    edge_labels = [
        ("FTS5", True),
        ("SHA", True),
        ("DIFF", False),
    ]

    # Connectors drawn BEFORE boxes (planar rule)
    for idx in range(3):
        x1 = sx + idx * (nw + gap) + nw
        x2 = x1 + gap
        ym = sy + nh / 2
        lbl, is_acc = edge_labels[idx]
        col = C["accent"] if is_acc else C["muted"]
        b.append(f'<line x1="{x1}" y1="{num(ym)}" x2="{x2 - 6}" y2="{num(ym)}" stroke="{col}" stroke-width="1.3"/>')
        b.append(f'<polygon points="{x2 - 7},{num(ym - 3.2)} {x2},{num(ym)} {x2 - 7},{num(ym + 3.2)}" fill="{col}"/>')
        lw = W(lbl, "monob", 8.0, 0.7) + 8
        mx = (x1 + x2) / 2
        b.append(f'<rect x="{num(mx - lw / 2)}" y="{num(ym - 18)}" width="{num(lw)}" height="12" rx="2" fill="{C["figure"]}"/>')
        b.append(T(lbl, "monob", 8.0, mx, ym - 9.2, col, anchor="middle", tracking=0.7))

    for idx, nd in enumerate(nodes):
        x = sx + idx * (nw + gap)
        bg = C["accent_soft"] if nd["focal"] else C["canvas"]
        bd = C["accent"] if nd["focal"] else C["iso_stroke"]
        sw = "1.35" if nd["focal"] else "1.0"
        fg_title = C["accent"] if nd["focal"] else C["ink_strong"]
        fg_icon = C["accent"] if nd["focal"] else C["ink"]

        b.append(f'<rect x="{x}" y="{sy}" width="{nw}" height="{nh}" rx="6" fill="{bg}" stroke="{bd}" stroke-width="{sw}"/>')
        mt, _ = micro_tag(nd["tag"], x + 12, sy + 11, C, accent=nd["focal"])
        b.append(mt)
        b.append(T(nd["num"], "monob", 9.5, x + nw - 12, sy + 23, C["accent"] if nd["focal"] else C["soft"], anchor="end"))

        # Minimal monochrome stroke icon centered above title
        icx, icy = x + nw / 2 - 10, sy + 28
        if nd["icon"] == "cli":
            b.append(f'<g transform="translate({num(icx)},{num(icy)})" fill="none" stroke="{fg_icon}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="16" height="13" rx="2"/><path d="M6 8l2.8 2.2L6 12.5M11 12.5h3"/></g>')
        elif nd["icon"] == "vault":
            b.append(f'<g transform="translate({num(icx)},{num(icy)})" fill="none" stroke="{fg_icon}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 5a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5z"/><path d="M7 11h6M7 13.8h4"/></g>')
        elif nd["icon"] == "git":
            b.append(f'<g transform="translate({num(icx)},{num(icy)})" fill="none" stroke="{fg_icon}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="5" r="2.1"/><circle cx="14" cy="6" r="2.1"/><circle cx="6" cy="15" r="2.1"/><path d="M6 7.1v5.8M14 8.1c0 3-8 2-8 4.8"/></g>')
        elif nd["icon"] == "lock":
            b.append(f'<g transform="translate({num(icx)},{num(icy)})" fill="none" stroke="{fg_icon}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="9" width="10" height="8" rx="2"/><path d="M7 9V6a3 3 0 0 1 6 0v3"/></g>')

        b.append(T(nd["title"], "semi", 13.6, x + nw / 2, sy + 68, fg_title, anchor="middle"))
        b.append(T(nd["sub1"], "mono", 9.5, x + nw / 2, sy + 86, C["accent"] if nd["focal"] else C["muted"], anchor="middle"))
        b.append(T(nd["sub2"], "mono", 9.5, x + nw / 2, sy + 101, C["accent"] if nd["focal"] else C["muted"], anchor="middle"))

    # 2 Margin Instrument Serif Italic Callouts (exact diagram-design primitive-annotation.md)
    c2_x = sx + 1 * (nw + gap) + nw / 2  # center of 02 Portable Vault
    b.append(f'<path d="M {num(c2_x - 36)} 234 Q {num(c2_x)} 222 {num(c2_x)} 188" fill="none" stroke="{C["rule_strong"]}" stroke-width="0.95" stroke-dasharray="4 3"/>')
    b.append(f'<circle cx="{num(c2_x)}" cy="186" r="2.1" fill="{C["muted"]}"/>')
    b.append(T("0 executable scripts inside the vault", "serif_i", 15.0, c2_x - 44, 238, C["muted"], anchor="end"))

    c4_x = sx + 3 * (nw + gap) + nw / 2  # center of 04 Continuity & Review
    b.append(f'<path d="M {num(c4_x - 24)} 234 Q {num(c4_x + 16)} 222 {num(c4_x + 16)} 188" fill="none" stroke="{C["accent_border"]}" stroke-width="0.95" stroke-dasharray="4 3"/>')
    b.append(f'<circle cx="{num(c4_x + 16)}" cy="186" r="2.1" fill="{C["accent"]}"/>')
    b.append(T("write tools disabled by OS & client sandbox", "serif_i", 14.5, c4_x - 30, 238, C["accent"], anchor="end"))

    # Bottom hairline guarantee bar
    by = h - 44
    b.append(f'<rect x="0" y="{by}" width="{w}" height="44" fill="{C["canvas"]}"/>')
    b.append(f'<line x1="0" y1="{by}" x2="{w}" y2="{by}" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(
        f'<g transform="translate(24, {by + 12})" fill="none" stroke="{C["ink"]}" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M10 2L3 5v5c0 4.5 3 8.2 7 9.5 4-1.3 7-5 7-9.5V5l-7-3z"/><path d="M7.5 10.5l2 2 3.5-4"/></g>'
    )
    lbl = "HUMAN APPROVAL GATE"
    b.append(T(lbl, "monob", 9.4, 52, by + 26, C["ink_strong"], tracking=1.1))
    lw = W(lbl, "monob", 9.4, 1.1)
    b.append(T("draft preview before every write  ·  --plan-hash client installer  ·  brain doctor  ·  one-command rollback", "mono", 9.8, 52 + lw + 18, by + 26, C["muted"]))

    b.append(figure_frame_close(w, h, C))
    return doc(w, h, "How Uzime Brain works: end-to-end local verification and delivery topology", "".join(b))


def build_footer(theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 1000, 48
    b = figure_frame_open(w, h, f"ftr-{theme_name}", C)
    b.append(f'<rect width="{w}" height="{h}" fill="{C["figure"]}"/>')
    b.append(f'<circle cx="26" cy="24" r="2.8" fill="{C["accent"]}"/>')
    b.append(T("Built by Abdüllatif Cengiz, Bilal Abiç, and contributors", "text", 12.2, 38, 28.5, C["ink"]))
    b.append(T("UZIME STUDIO  ·  MIT LICENSE  ·  VAULTS & SCAFFOLDS 100% USER-OWNED", "mono", 9.2, w - 24, 28, C["muted"], anchor="end", tracking=0.95))
    b.append(figure_frame_close(w, h, C))
    return doc(w, h, "Built by Abdüllatif Cengiz, Bilal Abiç, and contributors · Uzime Studio · MIT License", "".join(b))


# ── Matching Uzime Brain Flagship Hero Banner (Light & Dark) ────────────────

def build_brain_banner(theme_name: str) -> str:
    C = THEMES[theme_name]
    w, h = 1000, 316
    split_x = 540
    b = figure_frame_open(w, h, f"ub-{theme_name}", C)

    b.append(f'<rect x="{split_x}" y="36" width="{w - split_x}" height="{h - 36}" fill="{C["figure"]}"/>')
    b.append(f'<rect x="{split_x}" y="36" width="{w - split_x}" height="{h - 36}" fill="url(#dots-ub-{theme_name})" opacity="0.8"/>')

    # Top hairline header bar
    b.append(f'<rect x="0" y="0" width="{w}" height="36" fill="{C["canvas"]}"/>')
    b.append(f'<line x1="0" y1="36" x2="{w}" y2="36" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(f'<line x1="{split_x}" y1="36" x2="{split_x}" y2="{h}" stroke="{C["rule"]}" stroke-width="1"/>')

    b.append(monogram("UB", 26, 8, C, size=20))
    b.append(T("UZIME BRAIN", "monob", 9.5, 56, 21.5, C["ink_strong"], tracking=1.5))
    ubw = W("UZIME BRAIN", "monob", 9.5, 1.5)
    b.append(T("·  SOURCE-VERIFIED DEVELOPER MEMORY", "mono", 9.1, 56 + ubw + 10, 21.5, C["soft"], tracking=1.1))

    r_ub = "RELEASE 0.2.0  ·  MIT LICENSE"
    r_ub_w = W(r_ub, "mono", 9.1, 1.0)
    b.append(f'<circle class="pulse-dot" cx="{num(w - 26 - r_ub_w - 10)}" cy="18" r="2.8" fill="{C["accent"]}"/>')
    b.append(T(r_ub, "mono", 9.1, w - 26, 21.5, C["muted"], anchor="end", tracking=1.0))

    lx = 34
    b.append(T("CLAUDE CODE  ·  CODEX  ·  CURSOR  ·  OPENCODE  ·  PI", "mono", 9.1, lx, 68, C["accent"], tracking=1.25))
    b.append(T("Uzime Brain", "serif", 54, lx, 122, C["ink_strong"], tracking=-0.5))
    b.append(T("Memory that verifies itself as your codebase moves.", "serif_i", 21.5, lx, 153, C["accent"]))
    b.append(T("Plain Markdown notes tied to exact Git commits, cross-client", "text", 13.5, lx, 182, C["muted"]))
    b.append(T("savepoints, and OS-sandboxed read-only code review.", "text", 13.5, lx, 202, C["muted"]))

    # 3-Column Hairline KPI Strip (y = 224..296)
    ky0, ky1 = 224, 296
    kw = split_x - lx - 30
    b.append(f'<line x1="{lx}" y1="{ky0}" x2="{lx + kw}" y2="{ky0}" stroke="{C["rule"]}" stroke-width="1"/>')
    b.append(f'<line x1="{lx}" y1="{ky1}" x2="{lx + kw}" y2="{ky1}" stroke="{C["rule"]}" stroke-width="1"/>')

    kpis = [
        ("0", "files added to repos", False),
        ("<9 ms", "Turkish & code FTS5", True),
        ("100%", "local & human-gated", False),
    ]
    cw = kw / 3.0
    for idx, (val, lbl, is_acc) in enumerate(kpis):
        cx = lx + idx * cw
        if idx > 0:
            b.append(f'<line x1="{num(cx)}" y1="{ky0 + 9}" x2="{num(cx)}" y2="{ky1 - 9}" stroke="{C["rule"]}" stroke-width="1"/>')
        pad_l = 0 if idx == 0 else 16
        b.append(T(val, "serif", 28, cx + pad_l, ky0 + 40, C["accent"] if is_acc else C["ink_strong"]))
        b.append(T(lbl, "text", 11.2, cx + pad_l, ky0 + 60, C["muted"]))

    # Right half: 4-layer compact 3D axonometric stack
    b.append(
        render_exploded_stack(
            ox=666.0,
            ys=(88.0, 146.0, 204.0, 262.0),
            r=42.0,
            label_x=788.0,
            C=C,
            labels=[
                ("5 AI Clients", "skills · MCP · brief", False),
                ("Portable Vault", "compiled/ · wisdom/", True),
                ("Local Engine", "FTS5 · 5 read-only MCP", False),
                ("Git Commit DAG", "O(Repos) · SHA proof", False),
            ],
        )
    )

    b.append(figure_frame_close(w, h, C))
    css = (
        ".focal-slab{animation:floatSlab 4.8s ease-in-out infinite}"
        "@keyframes floatSlab{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
        ".pulse-dot{animation:pulseDot 2.8s ease-in-out infinite}"
        "@keyframes pulseDot{0%,100%{opacity:1}50%{opacity:.38}}"
    )
    return doc(w, h, "Uzime Brain: source-backed project memory for Claude Code, Codex, Cursor, OpenCode, and Pi", "".join(b), css)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--brain-assets", type=Path, default=None, help="Optional uzime-brain/assets folder to also emit banner.svg and banner-dark.svg")
    args = parser.parse_args()

    ASSETS.mkdir(parents=True, exist_ok=True)
    generated = {}
    for theme in ("light", "dark"):
        generated[f"header-{theme}.svg"] = build_header(theme)
        generated[f"pipeline-{theme}.svg"] = build_pipeline(theme)
        generated[f"walkthrough-{theme}.svg"] = build_walkthrough(theme)
        generated[f"footer-{theme}.svg"] = build_footer(theme)
        for i, p in enumerate(PROJECTS, 1):
            generated[f"project-{i:02d}-{theme}.svg"] = build_project(p, theme)

    # Also keep base filenames pointing to the light monograph edition for backward compatibility
    for stem in ("header", "pipeline", "walkthrough", "footer", "project-01", "project-02"):
        generated[f"{stem}.svg"] = generated[f"{stem}-light.svg"]

    for name, svg in generated.items():
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"org/{name}: {len(svg) // 1024} KB")

    if args.brain_assets is not None:
        args.brain_assets.mkdir(parents=True, exist_ok=True)
        for fname, theme in (("banner.svg", "light"), ("banner-dark.svg", "dark")):
            svg = build_brain_banner(theme)
            (args.brain_assets / fname).write_text(svg, encoding="utf-8", newline="\n")
            print(f"brain/{fname}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
