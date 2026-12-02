#!/usr/bin/env python3
"""Builds the images of the Uzime Studio organization profile.

    python scripts/build.py

Needs fonttools (pip install "fonttools==4.*"). Text is converted to paths so the
images look the same everywhere GitHub renders them.
"""
import html
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "profile" / "assets"

C = {
    "ink": "#0e162b",
    "ink2": "#1c2c52",
    "panel": "#131d38",
    "panel2": "#18244a",
    "window": "#0b1226",
    "line": "#2a3a66",
    "grid": "#17234a",
    "text": "#f0ece0",
    "soft": "#c9d2ea",
    "muted": "#8593b8",
    "coral": "#ff5a36",
    "peri": "#7aa2ff",
    "yellow": "#f6c448",
    "green": "#7cd68c",
}
TONES = {"coral": C["coral"], "peri": C["peri"]}
MOTION_OFF = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def num(n):
    s = f"{n:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Face:
    def __init__(self, filename):
        self.font = TTFont(ASSETS / "fonts" / filename)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]

    def glyph(self, ch):
        name = self.cmap.get(ord(ch))
        if name is None:
            raise ValueError(f"glyph missing for {ch!r}")
        return name

    def width(self, s, size, tracking=0.0):
        if not s:
            return 0.0
        scale = size / self.upm
        return sum(self.hmtx[self.glyph(c)][0] * scale for c in s) + tracking * (len(s) - 1)

    def path(self, s, size, x, y, tracking=0.0):
        pen = SVGPathPen(self.glyphs, ntos=num)
        scale = size / self.upm
        cx = x
        for ch in s:
            name = self.glyph(ch)
            self.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, cx, y)))
            cx += self.hmtx[name][0] * scale + tracking
        return pen.getCommands()


F = {
    "display": Face("display-bold.woff"),
    "text": Face("text-medium.woff"),
    "semi": Face("text-semibold.woff"),
    "mono": Face("mono.woff"),
    "monob": Face("mono-bold.woff"),
}


def T(s, face, size, x, y, fill, anchor="start", tracking=0.0, extra=""):
    f = F[face]
    w = f.width(s, size, tracking)
    if anchor == "middle":
        x -= w / 2
    elif anchor == "end":
        x -= w
    d = f.path(s, size, x, y, tracking)
    return f'<path d="{d}" fill="{fill}" {extra}/>' if d else ""


def W(s, face, size, tracking=0.0):
    return F[face].width(s, size, tracking)


def wrap(s, face, size, max_w):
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


def doc(w, h, title, body, css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title>'
        f"<style>{css}{MOTION_OFF}</style>{body}</svg>"
    )


def chip(label, x, y, face="mono", size=11, color=None, fill="none", pad=11, h=24, tracking=0.6, stroke=None):
    color = color or C["soft"]
    tw = W(label, face, size, tracking)
    w = tw + pad * 2
    out = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{h}" rx="7" fill="{fill}" stroke="{stroke or C["line"]}"/>'
    out += T(label, face, size, x + pad, y + h / 2 + size * 0.36, color, tracking=tracking)
    return out, w


def backdrop(w, h, pid="g"):
    return (
        f'<defs><linearGradient id="bg{pid}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{C["ink"]}"/><stop offset="1" stop-color="{C["ink2"]}"/></linearGradient>'
        f'<radialGradient id="gl{pid}" cx=".84" cy=".4" r=".5">'
        f'<stop offset="0" stop-color="{C["coral"]}" stop-opacity=".22"/><stop offset="1" stop-color="{C["coral"]}" stop-opacity="0"/></radialGradient>'
        f'<pattern id="dots{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r="1" fill="{C["grid"]}"/></pattern></defs>'
        f'<rect width="{w}" height="{h}" rx="18" fill="url(#bg{pid})"/>'
        f'<rect width="{w}" height="{h}" rx="18" fill="url(#gl{pid})"/>'
        f'<rect width="{w}" height="{h}" rx="18" fill="url(#dots{pid})"/>'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{C["line"]}"/>'
    )


def build_header():
    w, h = 1000, 420
    b = [backdrop(w, h, "h")]
    b.append(T("▸", "mono", 12, 48, 62, C["coral"]))
    b.append(T("github.com/UzimeStudio  ·  open source", "mono", 12, 64, 62, C["muted"], tracking=0.6))
    b.append(T("Uzime", "display", 92, 44, 160, C["text"], tracking=-3))
    b.append(T("Studio", "display", 92, 44, 246, C["coral"], tracking=-3))
    b.append(T("Developer tools for working with AI coding agents.", "text", 18.5, 48, 292, C["soft"]))
    b.append(T("Open source, early, and honest about the gaps.", "text", 18.5, 48, 318, C["soft"]))
    cx = 48
    for label in ("PYTHON", "CLAUDE CODE", "CODEX", "MIT"):
        part, cw = chip(label, cx, 340, fill=C["panel"])
        b.append(part)
        cx += cw + 8

    b.append(T("KNOWLEDGE GRAPH", "mono", 10, 612, 46, C["muted"], tracking=2))
    core = (790, 120)
    nodes = [
        (672, 80, 13, C["peri"], "note"),
        (900, 74, 15, C["peri"], "note"),
        (940, 164, 12, C["yellow"], "review"),
        (716, 178, 11, C["green"], "source"),
        (862, 182, 10, C["peri"], "note"),
    ]
    for nx, ny, _, _, _ in nodes:
        b.append(f'<line class="flow" x1="{core[0]}" y1="{core[1]}" x2="{nx}" y2="{ny}" stroke="{C["line"]}" stroke-width="2" stroke-dasharray="5 6"/>')
    b.append(f'<line x1="672" y1="80" x2="900" y2="74" stroke="{C["line"]}" stroke-width="1.5" opacity=".6"/>')
    b.append(f'<circle class="beat" cx="{core[0]}" cy="{core[1]}" r="38" fill="{C["coral"]}" opacity=".16"/>')
    b.append(f'<circle cx="{core[0]}" cy="{core[1]}" r="25" fill="{C["coral"]}"/>')
    b.append(T("repo", "monob", 11, core[0], core[1] + 4, C["ink"], anchor="middle", tracking=0.4))
    for nx, ny, r, col, label in nodes:
        b.append(f'<circle cx="{nx}" cy="{ny}" r="{r}" fill="{col}"/>')
        b.append(T(label, "mono", 10, nx, ny + r + 15, C["muted"], anchor="middle", tracking=0.6))

    wx, wy, ww, wh = 612, 224, 352, 144
    b.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="12" fill="{C["window"]}" stroke="{C["line"]}"/>')
    for i in range(3):
        b.append(f'<circle cx="{wx + 18 + i * 14}" cy="{wy + 17}" r="4" fill="{C["line"]}"/>')
    b.append(T("sources.py  ·  check", "mono", 10, wx + ww / 2, wy + 21, C["muted"], anchor="middle", tracking=0.6))
    b.append(f'<line x1="{wx}" y1="{wy + 33}" x2="{wx + ww}" y2="{wy + 33}" stroke="{C["line"]}"/>')
    rows = [
        ("state", "review_needed", C["yellow"]),
        ("affected", "app.py", C["text"]),
        ("reason", "declared sources changed", C["soft"]),
    ]
    for i, (k, v, col) in enumerate(rows):
        yy = wy + 58 + i * 22
        b.append(T(k, "mono", 11.5, wx + 20, yy, C["muted"], tracking=0.3))
        b.append(T(v, "mono", 11.5, wx + 92, yy, col, tracking=0.3))
    b.append(f'<circle class="beat" cx="{wx + 20}" cy="{wy + wh - 17}" r="3.5" fill="{C["coral"]}"/>')
    b.append(T("inspect the code first", "mono", 11, wx + 32, wy + wh - 13, C["coral"], tracking=0.4))

    b.append(f'<line x1="32" y1="378" x2="{w - 32}" y2="378" stroke="{C["line"]}"/>')
    b.append(T("now →  uzime-brain  ·  tubitak-2209a-kit", "mono", 12, 48, 404, C["muted"], tracking=0.4))
    b.append(T("release 0.1.0", "mono", 12, w - 48, 404, C["muted"], anchor="end", tracking=0.4))
    css = (".flow{animation:flow 2.4s linear infinite}@keyframes flow{to{stroke-dashoffset:-22}}"
           ".beat{animation:beat 2.2s ease-in-out infinite}@keyframes beat{50%{opacity:.45}}")
    return doc(w, h, "Uzime Studio: developer tools for working with AI coding agents", "".join(b), css)


PROJECTS = [
    {
        "title": "Uzime Brain",
        "kind": "DEVELOPER TOOL",
        "status": "pre-release",
        "tone": "coral",
        "desc": "Source-backed project memory for Claude Code and Codex. Notes record the files they rest on and say when those files changed.",
        "stack": ["Python 3.12+", "MIT", "Claude Code", "Codex"],
    },
    {
        "title": "TÜBİTAK 2209-A kit",
        "kind": "WORKING KIT · TÜRKÇE",
        "status": "shared as-is",
        "tone": "peri",
        "desc": "A Claude Code and Codex working kit for the TÜBİTAK 2209-A application and report: 25 skills and 14 command-line tools.",
        "stack": ["Skills", "Python", "MIT", "Türkçe"],
    },
]


def build_project(i, p):
    w, h = 490, 232
    tone = TONES[p["tone"]]
    b = [f'<rect width="{w}" height="{h}" rx="16" fill="{C["ink"]}"/>']
    b.append(T(f"{i:02d}", "display", 150, w - 22, h + 26, C["panel2"], anchor="end", tracking=-6))
    b.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="{C["line"]}"/>')
    b.append(f'<rect x="0" y="28" width="3" height="40" rx="1.5" fill="{tone}"/>')
    b.append(T(f"{i:02d}", "monob", 12, 28, 44, tone, tracking=1))
    b.append(T(p["kind"], "mono", 11, 58, 44, C["muted"], tracking=1.4))
    status = p["status"].upper()
    sw = W(status, "mono", 10, 1.2) + 34
    b.append(f'<rect x="{w - 28 - sw:.1f}" y="27" width="{sw:.1f}" height="24" rx="12" fill="none" stroke="{tone}" stroke-opacity=".5"/>')
    b.append(f'<circle cx="{w - 28 - sw + 14:.1f}" cy="39" r="3.5" fill="{tone}"/>')
    b.append(T(status, "mono", 10, w - 28 - sw + 24, 42.5, tone, tracking=1.2))
    b.append(T(p["title"], "display", 28, 27, 94, C["text"], tracking=-0.6))
    for k, line in enumerate(wrap(p["desc"], "text", 14.5, w - 60)[:3]):
        b.append(T(line, "text", 14.5, 28, 124 + k * 22, C["soft"]))
    cx = 28
    for s in p["stack"]:
        if cx + W(s, "mono", 10.5) + 22 > w - 28:
            break
        part, cw = chip(s, cx, 186, size=10.5, h=22, pad=9, tracking=0.2, fill=C["panel"])
        b.append(part)
        cx += cw + 6
    return doc(w, h, f"{p['title']}: {p['desc']}", "".join(b))


def arrow(x1, y, x2, color=None):
    color = color or C["muted"]
    return (f'<line x1="{num(x1)}" y1="{y}" x2="{num(x2 - 4)}" y2="{y}" stroke="{color}" stroke-width="1.5"/>'
            f'<path d="M{num(x2 - 8)} {y - 4}L{num(x2)} {y}L{num(x2 - 8)} {y + 4}" fill="none" stroke="{color}" stroke-width="1.5"/>')


def build_pipeline():
    w, h = 1000, 330
    b = [f'<rect width="{w}" height="{h}" rx="18" fill="{C["ink"]}"/>',
         f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{C["line"]}"/>']
    b.append(T("HOW BRAIN WORKS", "mono", 11, 32, 40, C["muted"], tracking=2))
    b.append(f'<rect x="0" y="22" width="3" height="26" rx="1.5" fill="{C["coral"]}"/>')

    b.append(T("PROJECT MEMORY", "mono", 10, 32, 84, C["coral"], tracking=1.6))
    x, y = 32, 98
    steps = ["Add Project", "notes list their sources", "Use Project Note", "sources changed?"]
    for k, label in enumerate(steps):
        part, cw = chip(label, x, y, size=11.5, h=34, pad=14, tracking=0.2, fill=C["panel"],
                        color=C["text"] if k == 3 else C["soft"], stroke=C["coral"] if k == 3 else C["line"])
        b.append(part)
        x += cw
        if k < len(steps) - 1:
            b.append(arrow(x + 4, y + 17, x + 26))
            x += 30
    ox = x + 24
    b.append(f'<path d="M{num(x + 4)} {y + 17}L{num(ox - 10)} {y + 17}" stroke="{C["muted"]}" stroke-width="1.5" fill="none"/>')
    b.append(f'<path d="M{num(ox - 10)} {y - 2}V{y + 36}" stroke="{C["muted"]}" stroke-width="1.5" fill="none"/>')
    part, _ = chip("no  →  answer from the note", ox, y - 12, size=10.5, h=26, pad=10, tracking=0.2, color=C["green"], fill=C["panel"], stroke=C["green"])
    b.append(part)
    part, _ = chip("yes →  inspect the code first", ox, y + 20, size=10.5, h=26, pad=10, tracking=0.2, color=C["coral"], fill=C["panel"], stroke=C["coral"])
    b.append(part)

    b.append(T("GATED PROCESS", "mono", 10, 32, 190, C["peri"], tracking=1.6))
    gx, gy = 32, 204
    gates = ["spec", "plan", "build", "review", "verify"]
    bw = 112
    for k, label in enumerate(gates):
        b.append(f'<rect x="{gx}" y="{gy}" width="{bw}" height="44" rx="10" fill="{C["panel"]}" stroke="{C["peri"]}" stroke-opacity=".55"/>')
        b.append(T(label, "monob", 13, gx + bw / 2, gy + 27, C["text"], anchor="middle", tracking=0.6))
        gx += bw
        if k < len(gates) - 1:
            gcx = gx + 24
            b.append(f'<line x1="{gx}" y1="{gy + 22}" x2="{gx + 48}" y2="{gy + 22}" stroke="{C["muted"]}" stroke-width="1.5"/>')
            b.append(f'<rect x="{gcx - 6}" y="{gy + 16}" width="12" height="12" transform="rotate(45 {gcx} {gy + 22})" fill="{C["coral"]}"/>')
            gx += 48
    b.append(T("approval at each gate", "mono", 10.5, gx + 22, gy + 26, C["coral"], tracking=0.2))

    b.append(f'<line x1="32" y1="282" x2="{w - 32}" y2="282" stroke="{C["line"]}"/>')
    b.append(T("Deterministic tools  ·  no network or model calls  ·  your notes stay in your own vault/ folder", "mono", 11, 32, 308, C["muted"], tracking=0.3))
    return doc(w, h, "How Brain works: a project memory loop and a gated process", "".join(b))


def build_footer():
    w, h = 1000, 84
    b = [backdrop(w, h, "f")]
    b.append(T("maintained by Abdüllatif Cengiz  ·  Elazığ", "mono", 12, 32, 49, C["muted"], tracking=0.4))
    b.append(T("open source  ·  MIT", "mono", 12, w - 32, 49, C["muted"], anchor="end", tracking=0.4))
    return doc(w, h, "Uzime Studio footer", "".join(b))


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    out = {"header.svg": build_header(), "pipeline.svg": build_pipeline(), "footer.svg": build_footer()}
    for i, p in enumerate(PROJECTS, 1):
        out[f"project-{i:02d}.svg"] = build_project(i, p)
    for name, svg in out.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"{name}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
