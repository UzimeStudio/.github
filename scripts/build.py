#!/usr/bin/env python3
"""Builds the architectural SVG plates of the Uzime Studio organization profile.

    python scripts/build.py

Needs fonttools (pip install "fonttools==4.*"). Text is converted to vector paths
so every plate renders identically across Linux, macOS, Windows, and mobile in
both GitHub Light and Dark modes, matching uzime-brain's architectural diagram
system (assets/architecture-v2.svg).
"""
import html
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "profile" / "assets"

C = {
    "paper": "#f6f6f5",
    "paper2": "#efefed",
    "card": "#ffffff",
    "slate": "#2d3142",
    "ink": "#171a24",
    "muted": "#4f5d75",
    "soft": "#5a6580",
    "border": "#d8dbe2",
    "border_strong": "#b9bfd0",
    "dots": "#d9dce4",
    "accent": "#bf4520",
    "accent_bg": "#fbf1ee",
    "accent_border": "#e5b2a1",
    "blue": "#2e5aa8",
    "blue_bg": "#eff4fc",
    "blue_border": "#b5c8ea",
    "green": "#1d7a46",
    "green_bg": "#edf7f1",
    "green_border": "#a7d7bc",
    "amber": "#9a5b13",
    "amber_bg": "#fdf5e8",
    "amber_border": "#e8c897",
    "bar_text": "#f5f5f5",
    "bar_muted": "#c9d2ea",
}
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


def pill(label, x, y, face="mono", size=10.2, color=None, fill=None, border=None, pad=10, h=24, tracking=0.35, dot=None):
    color = color or C["ink"]
    fill = fill or C["card"]
    border = border or C["border"]
    dot_extra = 12 if dot else 0
    tw = W(label, face, size, tracking)
    w = tw + pad * 2 + dot_extra
    rx = h / 2 if dot else 5
    out = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(rx)}" fill="{fill}" stroke="{border}"/>'
    tx = x + pad
    if dot:
        out += f'<circle cx="{num(x + pad + 3.5)}" cy="{num(y + h / 2)}" r="3.2" fill="{dot}"/>'
        tx += 12
    out += T(label, face, size, tx, y + h / 2 + size * 0.35, color, tracking=tracking)
    return out, w


def tag_box(label, x, y, color=None, border=None, fill="none"):
    color = color or C["soft"]
    border = border or C["border_strong"]
    tw = W(label, "monob", 8.6, 0.7)
    w = tw + 12
    h = 16
    out = f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{h}" rx="3" fill="{fill}" stroke="{border}" stroke-width="0.9"/>'
    out += T(label, "monob", 8.6, x + w / 2, y + 11.2, color, anchor="middle", tracking=0.7)
    return out, w


def paper_plate(w, h, pid, top_bar=True, left_label="", right_label=""):
    b = [
        f'<defs><pattern id="dots-{pid}" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.2" cy="1.2" r="0.95" fill="{C["dots"]}"/></pattern>'
        f'<clipPath id="clip-{pid}"><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10"/></clipPath></defs>',
        f'<g clip-path="url(#clip-{pid})">',
        f'<rect width="{w}" height="{h}" fill="{C["paper"]}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#dots-{pid})" opacity="0.72"/>',
    ]
    if top_bar:
        b.append(f'<rect x="0" y="0" width="{w}" height="36" fill="{C["slate"]}"/>')
        b.append(f'<rect x="24" y="13" width="8" height="10" rx="1.5" fill="{C["accent"]}"/>')
        b.append(T(left_label, "monob", 9.8, 40, 21.5, C["bar_text"], tracking=1.3))
        if right_label:
            b.append(T(right_label, "mono", 9.5, w - 24, 21.5, C["bar_muted"], anchor="end", tracking=1.0))
    b.append("</g>")
    b.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{C["border"]}" stroke-width="1"/>')
    return b


def arrow_h(x1, x2, y, color=None, width=1.4):
    color = color or C["accent"]
    return (
        f'<line x1="{num(x1)}" y1="{num(y)}" x2="{num(x2 - 5)}" y2="{num(y)}" stroke="{color}" stroke-width="{width}"/>'
        f'<polygon points="{num(x2 - 7)},{num(y - 3.5)} {num(x2)},{num(y)} {num(x2 - 7)},{num(y + 3.5)}" fill="{color}"/>'
    )


def build_header():
    w, h = 1000, 316
    b = paper_plate(
        w, h, "hdr",
        top_bar=True,
        left_label="UZIME STUDIO  ·  OPEN-SOURCE AI ENGINEERING TOOLS",
        right_label="LOCAL-FIRST  ·  DETERMINISTIC  ·  MIT",
    )

    # Left column: crisp geometric monogram + single-line Uzime Studio lockup
    b.append(f'<rect x="36" y="64" width="42" height="42" rx="8" fill="{C["card"]}" stroke="{C["slate"]}" stroke-width="1.4"/>')
    b.append(f'<rect x="36" y="64" width="42" height="5" rx="2" fill="{C["accent"]}"/>')
    b.append(T("U", "display", 23, 57, 94, C["ink"], anchor="middle"))

    uz_w = W("Uzime", "display", 46, -1.2)
    b.append(T("Uzime", "display", 46, 92, 100, C["ink"], tracking=-1.2))
    b.append(T("Studio", "display", 46, 92 + uz_w + 11, 100, C["accent"], tracking=-1.2))

    b.append(T("Verifiable project memory, cross-client session continuity,", "text", 15.8, 36, 138, C["muted"]))
    b.append(T("and read-only code review for AI coding agents.", "text", 15.8, 36, 161, C["muted"]))

    # Clean elevated 2-row specification card on the left
    b.append(f'<rect x="36" y="182" width="496" height="78" rx="7" fill="{C["card"]}" stroke="{C["border"]}"/>')
    b.append(f'<line x1="36" y1="221" x2="532" y2="221" stroke="{C["paper2"]}"/>')

    tb1, tw1 = tag_box("5 CLIENTS", 48, 193.5, color=C["accent"], border=C["accent_border"], fill=C["accent_bg"])
    b.append(tb1)
    b.append(T("Claude Code  ·  Codex  ·  Cursor  ·  OpenCode  ·  Pi", "semi", 12.2, 48 + tw1 + 12, 206, C["ink"]))

    tb2, tw2 = tag_box("RUNTIME", 48, 232.5, color=C["blue"], border=C["blue_border"], fill=C["blue_bg"])
    b.append(tb2)
    b.append(T("Python 3.12+ · SQLite FTS5 · Read-Only MCP · Git DAG", "mono", 10.5, 48 + tw2 + 12, 245, C["muted"]))

    # Right column: elevated Live Git Verification schematic card
    cx, cy, cw, ch = 556, 56, 408, 204
    b.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="8" fill="{C["card"]}" stroke="{C["border"]}"/>')
    b.append(f'<path d="M{cx + 3} {cy + 1}v{ch - 2}" stroke="{C["accent"]}" stroke-width="3.5"/>')

    b.append(T("LIVE SOURCE VERIFICATION", "monob", 9.4, cx + 18, cy + 23, C["soft"], tracking=1.1))
    st_pill, st_w = pill(
        "review_needed", cx + cw - 16 - (W("review_needed", "monob", 9.5, 0.3) + 30), cy + 10,
        face="monob", size=9.5, color=C["amber"], fill=C["amber_bg"], border=C["amber_border"], pad=9, h=20, tracking=0.3, dot=C["amber"],
    )
    b.append(st_pill)
    b.append(f'<line x1="{cx + 6}" y1="{cy + 36}" x2="{cx + cw - 1}" y2="{cy + 36}" stroke="{C["paper2"]}"/>')

    # Mini 2-node architectural flow inside card
    n1x, ny, nw, nh = cx + 18, cy + 48, 160, 52
    b.append(f'<rect x="{n1x}" y="{ny}" width="{nw}" height="{nh}" rx="6" fill="{C["accent_bg"]}" stroke="{C["accent"]}" stroke-width="1.1"/>')
    b.append(T("Refund Policy.md", "semi", 11.8, n1x + 11, ny + 21, C["accent"]))
    b.append(T("baseline  8a9c1f4", "mono", 9.8, n1x + 11, ny + 39, C["muted"]))

    n2x = cx + cw - 16 - nw
    b.append(arrow_h(n1x + nw + 6, n2x - 6, ny + nh / 2, color=C["accent"]))
    b.append(T("CHECK", "monob", 8.2, (n1x + nw + n2x) / 2, ny + nh / 2 - 6, C["accent"], anchor="middle", tracking=0.8))

    b.append(f'<rect x="{n2x}" y="{ny}" width="{nw}" height="{nh}" rx="6" fill="{C["paper"]}" stroke="{C["slate"]}" stroke-width="1"/>')
    b.append(T("payments-api", "semi", 11.8, n2x + 11, ny + 21, C["ink"]))
    b.append(T("HEAD      c41e90b", "mono", 9.8, n2x + 11, ny + 39, C["muted"]))

    # Readout box inside card
    rx, ry, rw, rh = cx + 18, cy + 112, cw - 34, 78
    b.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="5" fill="{C["paper"]}" stroke="{C["border"]}"/>')
    rows = [
        ("changed", "src/billing/refund.py (committed)", C["ink"]),
        ("policy", "inspect changed code before trusting note", C["accent"]),
        ("safety", "0 cloud calls · --plan-hash · 1-cmd rollback", C["muted"]),
    ]
    for idx, (k, v, col) in enumerate(rows):
        yy = ry + 21 + idx * 21
        b.append(T(k, "mono", 10.0, rx + 12, yy, C["soft"]))
        b.append(T(v, "mono", 10.2, rx + 76, yy, col))

    # Bottom metadata strip
    b.append(f'<rect x="1" y="{h - 38}" width="{w - 2}" height="37" rx="0" fill="{C["paper2"]}"/>')
    b.append(f'<line x1="1" y1="{h - 38}" x2="{w - 1}" y2="{h - 38}" stroke="{C["border"]}"/>')
    b.append(T("REPOSITORIES →  uzime-brain (v0.2.0)  ·  tubitak-2209a-kit", "mono", 10.5, 36, h - 15, C["muted"], tracking=0.3))
    b.append(T("804 AUTOMATED TESTS  ·  LINUX · MACOS · WINDOWS CI", "mono", 10.5, w - 36, h - 15, C["muted"], anchor="end", tracking=0.3))
    return doc(w, h, "Uzime Studio: local-first developer memory, continuity, and read-only review for AI coding agents", "".join(b))


PROJECTS = [
    {
        "num": "01",
        "title": "Uzime Brain",
        "kind": "DEVELOPER MEMORY & REVIEW",
        "status": "v0.2.0 RELEASE",
        "accent": C["accent"],
        "status_fg": C["green"],
        "status_bg": C["green_bg"],
        "status_bd": C["green_border"],
        "desc": "Verifiable Markdown project memory, cross-client savepoints, and 2-stage read-only code review across 5 AI coding agents.",
        "stack": ["5 AI Clients", "Zero-Flag CLI & MCP", "Python 3.12+", "MIT"],
    },
    {
        "num": "02",
        "title": "TÜBİTAK 2209-A Kit",
        "kind": "RESEARCH WORKING KIT · TR",
        "status": "SHARED AS-IS",
        "accent": C["blue"],
        "status_fg": C["blue"],
        "status_bg": C["blue_bg"],
        "status_bd": C["blue_border"],
        "desc": "Structured Claude Code and Codex working kit in Turkish for TÜBİTAK 2209-A grant proposals and final reports.",
        "stack": ["25 Skills", "14 CLI Tools", "Python", "Türkçe", "MIT"],
    },
]


def build_project(p):
    w, h = 492, 224
    b = [
        f'<defs><clipPath id="cp-{p["num"]}"><rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10"/></clipPath></defs>',
        f'<g clip-path="url(#cp-{p["num"]})">',
        f'<rect width="{w}" height="{h}" fill="{C["card"]}"/>',
        f'<rect x="0" y="0" width="{w}" height="4" fill="{p["accent"]}"/>',
        f'<rect x="0" y="{h - 50}" width="{w}" height="50" fill="{C["paper"]}"/>',
        f'<line x1="0" y1="{h - 50}" x2="{w}" y2="{h - 50}" stroke="{C["border"]}"/>',
        "</g>",
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="none" stroke="{C["border"]}" stroke-width="1"/>',
    ]

    tb, tw = tag_box(p["num"], 24, 22, color=p["accent"], border=p["accent"], fill="none")
    b.append(tb)
    b.append(T(p["kind"], "monob", 9.6, 24 + tw + 10, 33.5, C["soft"], tracking=1.0))

    st_w = W(p["status"], "monob", 9.2, 0.5) + 30
    st_svg, _ = pill(
        p["status"], w - 24 - st_w, 19,
        face="monob", size=9.2, color=p["status_fg"], fill=p["status_bg"], border=p["status_bd"], pad=9, h=21, tracking=0.5, dot=p["status_fg"],
    )
    b.append(st_svg)

    b.append(T(p["title"], "display", 25, 24, 76, C["ink"], tracking=-0.5))
    b.append(T("→", "monob", 15, w - 24, 74, C["soft"], anchor="end"))

    lines = wrap(p["desc"], "text", 14.2, w - 48)
    if len(lines) > 3:
        raise AssertionError(f"project {p['title']} description wraps past 3 lines")
    for idx, line in enumerate(lines):
        b.append(T(line, "text", 14.2, 24, 106 + idx * 21.5, C["muted"]))

    cx = 24
    for chip_label in p["stack"]:
        part, cw = pill(
            chip_label, cx, h - 37,
            face="mono", size=10.0, color=C["ink"], fill=C["card"], border=C["border"], pad=9, h=24, tracking=0.2,
        )
        if cx + cw > w - 20:
            raise AssertionError(f"project {p['title']} stack chip {chip_label!r} overflows card width")
        b.append(part)
        cx += cw + 6

    return doc(w, h, f"{p['title']}: {p['desc']}", "".join(b))


def build_pipeline():
    w, h = 1000, 286
    b = paper_plate(
        w, h, "pipe",
        top_bar=True,
        left_label="HOW UZIME BRAIN WORKS  ·  END-TO-END LOCAL ARCHITECTURE",
        right_label="0 CLOUD CALLS  ·  0 ON-DISK SEARCH CACHE",
    )

    stages = [
        {
            "num": "01",
            "tag": "STORE",
            "title": "Portable Vault",
            "focal": True,
            "color": C["accent"],
            "bg": C["accent_bg"],
            "bd": C["accent"],
            "lines": [
                "brain.toml + machines.toml",
                "compiled & wisdom/ notes",
                "0 scripts inside vault",
            ],
        },
        {
            "num": "02",
            "tag": "CLI · MCP",
            "title": "Search & Retrieval",
            "focal": False,
            "color": C["slate"],
            "bg": C["card"],
            "bd": C["slate"],
            "lines": [
                "Zero-flag brain CLI",
                "Code & Turkish SQLite FTS5",
                "5 read-only stdio MCP tools",
            ],
        },
        {
            "num": "03",
            "tag": "GIT DAG",
            "title": "Source Verification",
            "focal": False,
            "color": C["blue"],
            "bg": C["card"],
            "bd": C["blue"],
            "lines": [
                "O(Repos) commit & diff check",
                "Flags review_needed paths",
                "Cross-repo & git worktrees",
            ],
        },
        {
            "num": "04",
            "tag": "DELIVERY",
            "title": "Continuity & Review",
            "focal": False,
            "color": C["green"],
            "bg": C["card"],
            "bd": C["green"],
            "lines": [
                "Adaptive /build-feature",
                "Read-only brain-reviewer",
                "5-client /savepoint handoff",
            ],
        },
    ]

    cw, ch = 216, 146
    gap = 28
    sx, sy = 26, 56
    for idx, st in enumerate(stages):
        x = sx + idx * (cw + gap)
        sw = "1.4" if st["focal"] else "1.1"
        b.append(f'<rect x="{x}" y="{sy}" width="{cw}" height="{ch}" rx="8" fill="{st["bg"]}" stroke="{st["bd"]}" stroke-width="{sw}"/>')
        tb, _ = tag_box(st["tag"], x + 14, sy + 13, color=st["color"], border=st["bd"], fill=C["card"])
        b.append(tb)
        b.append(T(st["num"], "monob", 10.5, x + cw - 14, sy + 24.5, st["color"], anchor="end"))
        b.append(T(st["title"], "semi", 15.0, x + 14, sy + 56, st["color"] if st["focal"] else C["ink"]))
        b.append(f'<line x1="{x + 14}" y1="{sy + 68}" x2="{x + cw - 14}" y2="{sy + 68}" stroke="{C["border"]}"/>')
        for l_idx, line in enumerate(st["lines"]):
            b.append(T(line, "mono", 10.1, x + 14, sy + 88 + l_idx * 20, C["muted"]))
        if idx < len(stages) - 1:
            b.append(arrow_h(x + cw + 4, x + cw + gap - 4, sy + ch / 2, color=C["accent"] if idx < 2 else C["blue"]))

    # Bottom cross-cutting approval gate bar
    bx, by, bw, bh = 26, 220, 948, 46
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="7" fill="{C["card"]}" stroke="{C["border"]}"/>')
    b.append(
        f'<g transform="translate({bx + 16}, {by + 13})" fill="none" stroke="{C["green"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M10 2L3 5v5c0 4.5 3 8.2 7 9.5 4-1.3 7-5 7-9.5V5l-7-3z"/><path d="M7.5 10.5l2 2 3.5-4"/></g>'
    )
    lbl = "HUMAN APPROVAL BOUNDARY"
    b.append(T(lbl, "monob", 10.0, bx + 44, by + 27, C["ink"], tracking=0.9))
    lw = W(lbl, "monob", 10.0, 0.9)
    b.append(T("draft preview before every write  ·  --plan-hash client installer  ·  brain doctor  ·  one-command rollback", "mono", 10.4, bx + 44 + lw + 18, by + 27, C["muted"]))
    return doc(w, h, "How Uzime Brain works: Portable Vault, Search and MCP, Git Source Verification, and Gated Delivery", "".join(b))


def build_walkthrough():
    w, h = 1000, 72
    b = [
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{C["card"]}" stroke="{C["border"]}"/>',
        f'<path d="M4 10v{h - 20}" stroke="{C["accent"]}" stroke-width="3.5" stroke-linecap="round"/>',
        f'<circle cx="42" cy="{h / 2}" r="18" fill="{C["accent"]}"/>',
        f'<polygon points="38,{h / 2 - 7} 38,{h / 2 + 7} 50,{h / 2}" fill="#ffffff"/>',
        T("Live Setup Walkthrough: Connecting 5 AI Coding Agents to One Shared Memory", "semi", 14.5, 74, 31, C["ink"]),
        T("08:38 on YouTube · in Turkish, with sound · live setup for Claude Code, Codex, Cursor, OpenCode & Pi", "mono", 10.2, 74, 51, C["muted"]),
    ]
    btn_label = "Watch on YouTube  →"
    btn_w = W(btn_label, "monob", 10.5, 0.3) + 28
    btn_svg, _ = pill(
        btn_label, w - 22 - btn_w, (h - 32) / 2,
        face="monob", size=10.5, color=C["accent"], fill=C["accent_bg"], border=C["accent_border"], pad=14, h=32, tracking=0.3,
    )
    b.append(btn_svg)
    return doc(w, h, "Watch on YouTube: Connecting 5 AI Coding Agents to One Shared Memory from Scratch (08:38, in Turkish)", "".join(b))


def build_footer():
    w, h = 1000, 56
    b = [
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{C["paper"]}" stroke="{C["border"]}"/>',
        f'<rect x="24" y="24" width="8" height="8" transform="rotate(45 28 28)" fill="{C["accent"]}"/>',
        T("Built by Abdüllatif Cengiz, Bilal Abiç & contributors", "mono", 11.2, 44, 32, C["ink"], tracking=0.2),
        T("Uzime Studio  ·  MIT License  ·  Vault & Scaffolds 100% User-Owned", "mono", 10.8, w - 24, 32, C["muted"], anchor="end", tracking=0.2),
    ]
    return doc(w, h, "Built by Abdüllatif Cengiz, Bilal Abiç, and contributors · Uzime Studio · MIT License", "".join(b))


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    out = {
        "header.svg": build_header(),
        "pipeline.svg": build_pipeline(),
        "walkthrough.svg": build_walkthrough(),
        "footer.svg": build_footer(),
    }
    for i, p in enumerate(PROJECTS, 1):
        out[f"project-{i:02d}.svg"] = build_project(p)
    for name, svg in out.items():
        (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"{name}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
