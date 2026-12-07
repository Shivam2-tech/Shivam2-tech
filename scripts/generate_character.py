#!/usr/bin/env python3
"""Builds assets/character.svg: an RPG-style player card.

Level and XP come from your contribution count, stat bars come from your most
used languages, and achievements unlock from real data. It reuses the data
helpers in generate_profile.py, so run it from the same folder layout.

Usage (this is what the GitHub Action runs):
    GH_TOKEN=... GH_LOGIN=your-username python scripts/generate_character.py

Options:
    --static      draw the final frame without animation (for previews)
    --sample      use made-up data (previews only, never commit this)
    --outdir DIR  write somewhere else (default: assets)
"""
import datetime
import math
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_profile as gp  # noqa: E402

W, H = 860, 388
BG, PANEL, LINE, INK, MUTED = gp.BG, gp.PANEL, gp.LINE, gp.INK, gp.MUTED
CYAN, VIOLET, AMBER, LEVELS, MONO = gp.CYAN, gp.VIOLET, gp.AMBER, gp.LEVELS, gp.MONO
STATIC = gp.STATIC
ARGS = sys.argv[1:]
OUTDIR = ARGS[ARGS.index("--outdir") + 1] if "--outdir" in ARGS else "assets"

PIXELS = [
    "....HHHHHH....",
    "...HHHHHHHH...",
    "..CHHHHHHHHC..",
    "..CHSSSSSSHC..",
    "..CSSESSESSC..",
    "...SSSSSSSS...",
    "....SSMMSS....",
    "...VVVVVVVV...",
    "..VVVVVVVVVV..",
    ".SVVVWVVWVVVS.",
    ".SVVVVVVVVVVS.",
    "..VVVVVVVVVV..",
    "..WVVVVVVVVW..",
    "...PPPPPPPP...",
    "...PPP..PPP...",
    "...PPP..PPP...",
    "...BBB..BBB...",
]
PAL = {"H": "#5a3b2a", "S": "#f2c29b", "M": "#d98a78", "V": "#7a63f0", "W": "#5640c9",
       "P": "#2f3b86", "B": "#e6eaff", "C": CYAN, "E": "#0a0f24"}


def star(cx, cy, r_out, r_in):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append("%s,%s" % (gp.fmt(cx + r * math.cos(ang)), gp.fmt(cy + r * math.sin(ang))))
    return " ".join(pts)


def grow(x, y, w, h, fill, begin, dur=1.1, rx=None):
    """A bar that fills from the left. Final width is drawn directly when static."""
    rx_attr = ' rx="%s"' % rx if rx is not None else ""
    if STATIC:
        return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>' % (x, y, gp.fmt(w), h, fill, rx_attr)
    return ('<rect x="%s" y="%s" width="0" height="%s" fill="%s"%s>'
            '<animate attributeName="width" from="0" to="%s" begin="%.2fs" dur="%.2fs" fill="freeze" '
            'calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/></rect>' % (
                x, y, h, fill, rx_attr, gp.fmt(w), begin, dur))


def sprite():
    s, ox, oy = 9, 56, 100
    cells, eyes = [], []
    for r, row in enumerate(PIXELS):
        assert len(row) == 14, (r, len(row))
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "E":
                eyes.append((ox + c * s, oy + r * s))
                cells.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (ox + c * s, oy + r * s, s, s, PAL["S"]))
                continue
            cells.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (ox + c * s, oy + r * s, s, s, PAL[ch]))
    blink = ""
    if not STATIC:
        blink = ('<animate attributeName="height" values="9;9;1;9;9" keyTimes="0;0.9;0.93;0.96;1" '
                 'dur="4.2s" begin="1s" repeatCount="indefinite"/>')
    eye_nodes = "".join(
        '<rect x="%d" y="%d" width="%d" height="9" fill="%s">%s</rect>' % (x, y, s, PAL["E"], blink) for x, y in eyes)
    bob = "" if STATIC else ('<animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0" '
                             'dur="1.8s" repeatCount="indefinite" calcMode="spline" keyTimes="0;0.5;1" '
                             'keySplines="0.4 0 0.6 1;0.4 0 0.6 1"/>')
    return '<g>%s%s%s</g>' % (bob, "".join(cells), eye_nodes)


def build(data):
    out, add = [], None
    out = []
    add = out.append
    stats = gp.compute(data) if data else None

    total = data["total"] if data else 0
    level = 1 + int(math.sqrt(total))
    xp_in = total - (level - 1) ** 2
    xp_need = level ** 2 - (level - 1) ** 2

    langs = []
    if data and data["langs"]:
        langs = sorted(data["langs"].items(), key=lambda kv: -kv[1][0])[:5]
    top_size = langs[0][1][0] if langs else 1

    add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
        'aria-label="Player card for Shivam Shinde, student developer, level %s">' % (W, H, W, H, level if data else "unknown"))
    add('<defs><linearGradient id="xp" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
        '<linearGradient id="bg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1230"/><stop offset="1" stop-color="%s"/></linearGradient>'
        '<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#161e45" stroke-width="1"/></pattern>'
        '<clipPath id="card"><rect x="0.5" y="0.5" width="%d" height="%d" rx="16"/></clipPath></defs>' % (CYAN, VIOLET, BG, W - 1, H - 1))
    add('<g clip-path="url(#card)"><rect width="%d" height="%d" fill="url(#bg2)"/><rect width="%d" height="%d" fill="url(#grid)"/>' % (W, H, W, H))

    # header strip
    add('<rect width="%d" height="38" fill="#0e1430"/><line x1="0" y1="38" x2="%d" y2="38" stroke="%s"/>' % (W, W, LINE))
    add('<rect x="28" y="14" width="10" height="10" fill="%s"/>' % AMBER)
    add('<text x="46" y="24" font-family="%s" font-size="13" font-weight="700" fill="%s">SAVE SLOT 1</text>' % (MONO, INK))
    add('<text x="%d" y="24" text-anchor="end" font-family="%s" font-size="12" fill="%s">last synced %s</text>' % (
        W - 28, MONO, MUTED, datetime.date.today().isoformat()))
    add('</g>')

    # sprite stage
    add('<ellipse cx="119" cy="266" rx="62" ry="7" fill="#000" opacity="0.35"/>')
    add('<rect x="45" y="258" width="148" height="8" rx="4" fill="%s"/>' % LEVELS[1])
    add(sprite())
    add('<text x="119" y="298" text-anchor="middle" font-family="%s" font-size="14" font-weight="700" fill="%s">PLAYER 1</text>' % (MONO, CYAN))
    add('<text x="119" y="316" text-anchor="middle" font-family="%s" font-size="12" fill="%s">class: student dev</text>' % (MONO, MUTED))

    # name and level
    add('<text x="250" y="84" font-family="%s" font-size="26" font-weight="700" fill="%s">SHIVAM SHINDE</text>' % (MONO, CYAN))
    add('<text x="250" y="106" font-family="%s" font-size="14" fill="%s">full-stack builder in training</text>' % (MONO, INK))
    bx = W - 28 - 118
    add('<rect x="%d" y="58" width="118" height="54" rx="12" fill="%s" stroke="%s" stroke-width="1.5"/>' % (bx, PANEL, AMBER))
    add('<text x="%d" y="78" text-anchor="middle" font-family="%s" font-size="12" fill="%s">LEVEL</text>' % (bx + 59, MONO, MUTED))
    add('<text x="%d" y="104" text-anchor="middle" font-family="%s" font-size="28" font-weight="700" fill="%s">%s</text>' % (
        bx + 59, MONO, AMBER, level if data else "--"))

    # xp bar
    xw = W - 28 - 250
    add('<rect x="250" y="124" width="%d" height="14" rx="7" fill="%s"/>' % (xw, LEVELS[0]))
    if data:
        add(grow(250, 124, max(8, xw * xp_in / xp_need), 14, "url(#xp)", 0.5, 1.3, 7))
        add('<text x="250" y="160" font-family="%s" font-size="13" fill="%s">XP %d / %d to level %d</text>' % (MONO, INK, xp_in, xp_need, level + 1))
    else:
        add('<text x="250" y="160" font-family="%s" font-size="13" fill="%s">waiting for the first workflow run</text>' % (MONO, MUTED))

    # stats from languages
    add('<text x="250" y="190" font-family="%s" font-size="13" fill="%s">STATS</text>' % (MONO, MUTED))
    names = ["STR", "DEF", "AGI", "INT", "LUK"]
    for i, label in enumerate(names):
        y = 212 + i * 22
        add('<text x="250" y="%d" font-family="%s" font-size="14" font-weight="700" fill="%s">%s</text>' % (y + 11, MONO, AMBER, label))
        add('<rect x="292" y="%d" width="150" height="12" rx="6" fill="%s"/>' % (y, LEVELS[0]))
        if i < len(langs):
            name, (size, color) = langs[i]
            add(grow(292, y, max(8, 150 * size / top_size), 12, color, 0.9 + i * 0.15, 1.0, 6))
            add('<text x="454" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' % (y + 11, MONO, INK, escape(name)))
        else:
            add('<text x="454" y="%d" font-family="%s" font-size="13" fill="%s">%s</text>' % (
                y + 11, MONO, MUTED, "locked" if data else "--"))

    # quests
    add('<text x="610" y="190" font-family="%s" font-size="13" fill="%s">CURRENT QUEST</text>' % (MONO, MUTED))
    add('<text x="610" y="212" font-family="%s" font-size="14" fill="%s">&gt; Build DevConnect</text>' % (MONO, INK))
    add('<text x="610" y="246" font-family="%s" font-size="13" fill="%s">NEXT QUEST</text>' % (MONO, MUTED))
    add('<text x="610" y="268" font-family="%s" font-size="14" fill="%s">&gt; First internship</text>' % (MONO, INK))
    if stats and stats["current"] > 0:
        add('<text x="610" y="300" font-family="%s" font-size="14" font-weight="700" fill="%s">COMBO x%d days</text>' % (MONO, AMBER, stats["current"]))

    # achievements
    best = stats["best"] if stats else 0
    n_langs = len(data["langs"]) if data else 0
    ach = [
        ("Hello, world", "first contribution", total >= 1),
        ("On a roll", "3-day streak", best >= 3),
        ("Century", "100 contributions", total >= 100),
        ("Polyglot", "4+ languages", n_langs >= 4),
    ]
    cw = (W - 56 - 3 * 12) / 4
    for i, (title, sub, done) in enumerate(ach):
        x = 28 + i * (cw + 12)
        y = 326
        add('<rect x="%s" y="%d" width="%s" height="42" rx="10" fill="%s" stroke="%s" stroke-width="%s"/>' % (
            gp.fmt(x), y, gp.fmt(cw), PANEL, AMBER if done else LINE, "1.5" if done else "1"))
        add('<polygon points="%s" fill="%s"/>' % (star(x + 24, y + 22, 11, 4.6), AMBER if done else "#2a3466"))
        add('<text x="%s" y="%d" font-family="%s" font-size="13" font-weight="700" fill="%s">%s</text>' % (
            gp.fmt(x + 44), y + 18, MONO, INK if done else MUTED, escape(title)))
        add('<text x="%s" y="%d" font-family="%s" font-size="11" fill="%s">%s</text>' % (
            gp.fmt(x + 44), y + 33, MONO, MUTED, escape(sub if not done else "unlocked")))

    add('<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="none" stroke="%s"/>' % (W - 1, H - 1, LINE))
    add('</svg>')
    return "\n".join(out) + "\n"


def main():
    data = None
    if "--sample" in ARGS:
        data = gp.sample_data()
    else:
        token, login = os.environ.get("GH_TOKEN"), os.environ.get("GH_LOGIN")
        if token and login:
            data = gp.fetch_github(login, token)
        else:
            print("No GH_TOKEN/GH_LOGIN set: drawing the empty state.")
    svg = build(data)
    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "character.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print("Wrote %s (%d bytes)" % (path, len(svg)))


if __name__ == "__main__":
    main()
