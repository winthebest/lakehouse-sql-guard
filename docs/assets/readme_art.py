"""Generate the README images (docs/assets/hero.svg, how-it-works.svg).

Run: python docs/assets/readme_art.py docs/assets
"""

# ruff: noqa: E501  (SVG markup reads better on one line)

import math
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
C30, S30 = math.cos(math.radians(30)), 0.5
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

BG0, BG1 = "#0b1220", "#152238"
TEXT, MUTED = "#e2e8f0", "#94a3b8"
ICE = ("#bae6fd", "#7dd3fc", "#38bdf8")
LEAK = ("#fed7aa", "#fb923c", "#ea580c")
SAFE = ("#a7f3d0", "#34d399", "#059669")
AGENT = ("#ddd6fe", "#a78bfa", "#7c3aed")
SLATE = ("#cbd5e1", "#64748b", "#334155")
AMBER = ("#fde68a", "#fbbf24", "#d97706")


class Iso:
    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def p(self, x, y, z=0):
        return (self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * S30 * self.s - z * self.s)

    def pts(self, *xyz):
        return " ".join(f"{a:.1f},{b:.1f}" for a, b in (self.p(*q) for q in xyz))

    def box(self, x, y, z, w, d, h, shades, opacity=1.0, stroke="#0b1220"):
        top, left, right = shades
        t = self.pts((x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h))
        lf = self.pts((x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h))
        rf = self.pts((x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h))
        common = f'stroke="{stroke}" stroke-width="1.2" stroke-linejoin="round" opacity="{opacity}"'
        return (
            f'<polygon points="{lf}" fill="{left}" {common}/>'
            f'<polygon points="{rf}" fill="{right}" {common}/>'
            f'<polygon points="{t}" fill="{top}" {common}/>'
        )


def text(x, y, s, size, fill=TEXT, weight=400, anchor="middle", font=FONT, extra=""):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'
    )


def pill(x, y, label, color, size=15, anchor="middle", dark="#0b1220"):
    w = len(label) * size * 0.58 + 26
    h = size + 14
    left = x - w / 2 if anchor == "middle" else x
    return (
        f'<rect x="{left:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" '
        f'fill="{color}" fill-opacity="0.16" stroke="{color}" stroke-width="1.4"/>'
        + text(left + w / 2, y + size * 0.36, label, size, fill=color, weight=600)
    )


def background(w, h, gid):
    return (
        f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>'
        f'<pattern id="{gid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1" fill="#1e2d4a"/></pattern></defs>'
        f'<rect width="{w}" height="{h}" rx="18" fill="url(#{gid})"/>'
        f'<rect width="{w}" height="{h}" rx="18" fill="url(#{gid}-dots)"/>'
    )


STYLE = """<style>
.float { animation: float 4s ease-in-out infinite; }
.float2 { animation: float 4s ease-in-out infinite; animation-delay: -2s; }
.flow { stroke-dasharray: 7 7; animation: flow 1.2s linear infinite; }
.pulse { animation: pulse 2.4s ease-in-out infinite; }
@keyframes float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
@keyframes flow { to { stroke-dashoffset: -28; } }
@keyframes pulse { 0%,100% { opacity: .35; } 50% { opacity: .9; } }
@media (prefers-reduced-motion: reduce) { .float, .float2, .flow, .pulse { animation: none; } }
</style>"""


def shield(cx, cy, r, color, mark="check"):
    path = (
        f"M{cx},{cy - r} L{cx + r * 0.85},{cy - r * 0.62} L{cx + r * 0.85},{cy + r * 0.05} "
        f"Q{cx + r * 0.8},{cy + r * 0.75} {cx},{cy + r} Q{cx - r * 0.8},{cy + r * 0.75} "
        f"{cx - r * 0.85},{cy + r * 0.05} L{cx - r * 0.85},{cy - r * 0.62} Z"
    )
    m = (
        f'<path d="M{cx - r * 0.38},{cy + r * 0.02} L{cx - r * 0.08},{cy + r * 0.32} '
        f'L{cx + r * 0.42},{cy - r * 0.3}" fill="none" stroke="#0b1220" stroke-width="{r * 0.16:.1f}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return (
        f'<path d="{path}" fill="{color}" stroke="#0b1220" stroke-width="2"/>'
        f'<path d="{path}" fill="url(#shine)" opacity="0.5"/>' + (m if mark == "check" else "")
    )


def card(x, y, w, h, title, body, color, tag=None, tag_color=None):
    out = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#0f1a2e" '
        f'stroke="{color}" stroke-width="1.6"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="12" fill="{color}" fill-opacity="0.18"/>'
        + text(x + 14, y + 20, title, 14, fill=color, weight=700, anchor="start")
    )
    for i, line in enumerate(body):
        out += text(x + 14, y + 52 + i * 19, line, 13, fill=TEXT, anchor="start", font=MONO)
    if tag:
        out += pill(x + 14, y + h - 22, tag, tag_color, size=12, anchor="start")
    return out


# ---------------------------------------------------------------- hero banner
def hero():
    W, H = 1280, 440
    iso = Iso(890, 150, 40)
    parts = [background(W, H, "bg")]
    parts.append(
        '<defs><linearGradient id="shine" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".7"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="glow"><stop offset="0" stop-color="#38bdf8" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></radialGradient></defs>'
    )
    # left: title block
    parts.append(text(64, 120, "lakehouse-sql-guard", 50, weight=800, anchor="start"))
    parts.append(
        text(
            66,
            166,
            "A safety check for SQL on an Apache Iceberg lakehouse.",
            21,
            fill=MUTED,
            anchor="start",
        )
    )
    parts.append(
        text(
            66,
            222,
            "Catches training data that peeks at the future,",
            20,
            fill=TEXT,
            anchor="start",
        )
    )
    parts.append(
        text(
            66,
            250,
            "and makes AI agents ask before they change real data.",
            20,
            fill=TEXT,
            anchor="start",
        )
    )
    x = 66
    for label, color in (
        ("Time-leak checker", LEAK[1]),
        ("Agent approval", AGENT[1]),
        ("Apache Iceberg", ICE[1]),
    ):
        w = len(label) * 15 * 0.58 + 26
        parts.append(pill(x, 318, label, color, anchor="start"))
        x += w + 12
    parts.append(
        text(
            66,
            384,
            "sqlglot · PyIceberg · DuckDB · dbt · MCP",
            15,
            fill=MUTED,
            anchor="start",
            font=MONO,
        )
    )

    # right: the lake, snapshot layers, a shield
    gx, gy = iso.p(2, 2, 0)
    parts.append(f'<ellipse cx="{gx:.0f}" cy="{gy + 20:.0f}" rx="300" ry="120" fill="url(#glow)"/>')
    parts.append(iso.box(-1, -1, -0.6, 6, 6, 0.6, ("#1e3a5f", "#172f4d", "#10243c")))
    # water surface lines
    for i in range(1, 6):
        a, b = iso.p(-1 + i, -1, 0), iso.p(-1 + i, 5, 0)
        parts.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="#38bdf8" stroke-opacity=".15"/>'
        )
    # three tables, each a stack of snapshot slabs
    tables = ((0.2, 0.4, 4, "orders"), (2.6, 0.2, 3, "tickets"), (1.2, 2.8, 5, "labels"))
    for tx, ty, n, _name in sorted(tables, key=lambda t: t[0] + t[1]):
        for k in range(n):
            op = 0.45 + 0.55 * (k + 1) / n
            parts.append(iso.box(tx, ty, 0.05 + k * 0.42, 1.8, 1.8, 0.32, ICE, opacity=op))
        lx, ly = iso.p(tx + 1.8, ty + 1.8, 0)
    # floating shield
    sx, sy = iso.p(3.4, 3.6, 4.6)
    parts.append(
        f'<g class="float"><ellipse cx="{sx:.0f}" cy="{sy + 120:.0f}" rx="34" ry="10" '
        f'fill="#000" opacity=".25" class="pulse"/>' + shield(sx, sy, 44, SAFE[1]) + "</g>"
    )
    # leak card and agent card
    parts.append(
        '<g class="float2">'
        + card(
            1000,
            34,
            236,
            124,
            "training SQL",
            ["JOIN tickets t", "  ON t.id = l.id"],
            LEAK[1],
            "LEAKY · L3",
            LEAK[1],
        )
        + "</g>"
    )
    parts.append(
        '<g class="float">'
        + card(
            1010,
            290,
            236,
            124,
            "AI agent",
            ["DELETE FROM", "  prod.orders …"],
            AGENT[1],
            "NEEDS APPROVAL",
            AMBER[1],
        )
        + "</g>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="lakehouse-sql-guard: a safety check for SQL on an Apache Iceberg lakehouse">{STYLE}'
        + "".join(parts)
        + "</svg>"
    )


# ------------------------------------------------------------ how it works
DX, DY = 26, -18  # oblique depth offset: blocks read left to right, labels sit on the front face


def oblique_box(x, y, w, h, shades, opacity=1.0):
    """A block whose front face is the rectangle (x, y, w, h); depth goes up and to the right."""
    top, front, side = shades[0], shades[1], shades[2]
    f = f"{x},{y} {x + w},{y} {x + w},{y + h} {x},{y + h}"
    t = f"{x},{y} {x + DX},{y + DY} {x + w + DX},{y + DY} {x + w},{y}"
    r = f"{x + w},{y} {x + w + DX},{y + DY} {x + w + DX},{y + h + DY} {x + w},{y + h}"
    c = f'stroke="#0b1220" stroke-width="1.4" stroke-linejoin="round" opacity="{opacity}"'
    return (
        f'<polygon points="{t}" fill="{top}" {c}/><polygon points="{r}" fill="{side}" {c}/>'
        f'<polygon points="{f}" fill="{front}" {c}/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#shine)" opacity=".18"/>'
    )


def block(x, y, w, h, shades, title, sub, dark=True):
    ink = "#0b1220" if dark else TEXT
    sub_ink = "#1e293b" if dark else MUTED
    return (
        oblique_box(x, y, w, h, shades)
        + text(x + w / 2, y + h / 2 - 2, title, 16, fill=ink, weight=800)
        + text(x + w / 2, y + h / 2 + 18, sub, 12.5, fill=sub_ink, weight=500)
    )


def flow_arrow(x1, y1, x2, y2, color):
    ang = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 12 * math.cos(ang), y2 - 12 * math.sin(ang)
    px, py = 6 * math.sin(ang), -6 * math.cos(ang)
    head = f"{x2:.1f},{y2:.1f} {hx + px:.1f},{hy + py:.1f} {hx - px:.1f},{hy - py:.1f}"
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{color}" '
        f'stroke-width="3.2" stroke-linecap="round" class="flow"/><polygon points="{head}" fill="{color}"/>'
    )


def lane(x, y, w, h, color, label):
    return oblique_box(x, y, w, h, (color + "33", color + "1f", color + "14")) + pill(
        x + 6, y + h + 30, label, color, size=13, anchor="start"
    )


def how():
    W, H = 1280, 560
    parts = [background(W, H, "bg2")]
    parts.append(
        '<defs><linearGradient id="shine" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
    )
    parts.append(text(48, 58, "How it works", 30, weight=800, anchor="start"))
    parts.append(
        text(
            48,
            88,
            "One SQL core, two checks. Nothing reaches the data until it passes.",
            17,
            fill=MUTED,
            anchor="start",
        )
    )

    bw, bh = 150, 84
    # lanes (flat plates under each row)
    parts.append(lane(388, 196, 860, 14, LEAK[1], "LEAKAGE CHECK · training SQL"))
    parts.append(lane(388, 426, 860, 14, AGENT[1], "AGENT SAFETY · writes by an AI agent"))

    # input and parse, centred between the rows
    cy = 250
    parts.append(
        block(48, cy - bh / 2 + 22, bw, bh + 20, SLATE, "SQL or action", "query, DELETE, …")
    )
    parts.append(block(232, cy - bh / 2 + 32, 120, bh, ICE, "Parse", "sqlglot"))

    ly, sy = 196 - bh, 426 - bh  # block tops: they stand on their lanes
    cols = (418, 618, 818)
    parts.append(flow_arrow(200, cy + 32, 232, cy + 32, ICE[2]))
    parts.append(flow_arrow(352, cy + 10, cols[0], ly + bh / 2, LEAK[1]))
    parts.append(flow_arrow(352, cy + 50, cols[0], sy + bh / 2, AGENT[1]))

    leak = [("Time bounds", "rules L1–L7"), ("Replay", "Iceberg snapshots")]
    for i, (t, sub) in enumerate(leak):
        parts.append(block(cols[i], ly, bw, bh, LEAK, t, sub))
        if i:
            parts.append(
                flow_arrow(cols[i - 1] + bw + 4, ly + bh / 2, cols[i] - 4, ly + bh / 2, LEAK[1])
            )
    parts.append(flow_arrow(cols[1] + bw + 4, ly + bh / 2, cols[2] + 10, ly + bh / 2, LEAK[1]))
    px = cols[2] + 20
    for label, col in (("clean", SAFE[1]), ("leaky", LEAK[1]), ("unverifiable", AMBER[1])):
        parts.append(pill(px, ly + bh / 2, label, col, size=14, anchor="start"))
        px += len(label) * 14 * 0.58 + 26 + 12
    parts.append(
        text(
            cols[2] + 20,
            ly + bh / 2 + 34,
            "it never says clean when it cannot tell",
            13,
            fill=MUTED,
            anchor="start",
        )
    )

    safe = [
        ("Policy", "allow · ask · deny", AGENT),
        ("Rehearse", "on an Iceberg branch", AGENT),
        ("Human approves", "sees the row diff", AMBER),
    ]
    for i, (t, sub, sh) in enumerate(safe):
        parts.append(block(cols[i], sy, bw + (14 if i == 2 else 0), bh, sh, t, sub))
        if i:
            parts.append(
                flow_arrow(cols[i - 1] + bw + 4, sy + bh / 2, cols[i] - 4, sy + bh / 2, AGENT[1])
            )
    ox = cols[2] + bw + 40
    parts.append(flow_arrow(cols[2] + bw + 18, sy + bh / 2, ox, sy + bh / 2, SAFE[1]))
    for i, line in enumerate(
        ("publishes what was reviewed", "a write in between → stale", "audit log · rollback")
    ):
        parts.append(
            text(
                ox + 10,
                sy + 20 + i * 22,
                line,
                14,
                fill=TEXT if i == 0 else MUTED,
                weight=600 if i == 0 else 400,
                anchor="start",
            )
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-label="How it works: SQL is parsed, then checked for time leakage (rules '
        'and replay) or for agent safety (policy, rehearsal on a branch, human approval)">'
        f"{STYLE}" + "".join(parts) + "</svg>"
    )


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "hero.svg").write_text(hero(), encoding="utf-8")
(OUT / "how-it-works.svg").write_text(how(), encoding="utf-8")
print("ok")
