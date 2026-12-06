#!/usr/bin/env python3
"""Builds assets/profile.svg: a terminal-style profile card with an animated
isometric skyline of your contributions and a language bar.

Usage (this is what the GitHub Action runs):
    GH_TOKEN=... GH_LOGIN=your-username python scripts/generate_profile.py

Options:
    --static   draw the final frame without animation (for previews)
    --sample   use made-up data (for previews only, never commit this)
    --out PATH write somewhere else (default: assets/profile.svg)

With no token and no --sample the card is drawn in an empty state.
"""
import datetime
import json
import math
import os
import random
import sys
import urllib.request
from html import escape

W, H = 860, 500
BG = "#0a0f24"
PANEL = "#101736"
LINE = "#263057"
INK = "#e6eaff"
MUTED = "#7c86b2"
CYAN = "#4de1ff"
VIOLET = "#9b8cff"
AMBER = "#ffc857"
LEVELS = ["#1b2347", "#3f4bb8", "#7a63f0", "#39c9ee", "#ffc857"]
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

ARGS = sys.argv[1:]
STATIC = "--static" in ARGS
SAMPLE = "--sample" in ARGS
OUT = "assets/profile.svg"
if "--out" in ARGS:
    OUT = ARGS[ARGS.index("--out") + 1]


# ---------------------------------------------------------------- data
def fetch_github(login, token):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount weekday } }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          nodes {
            languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
      }
    }"""
    body = json.dumps({"query": query, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "profile-graphic",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    user = payload["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for wk in cal["weeks"]:
        weeks.append([(d["date"], d["contributionCount"], d["weekday"]) for d in wk["contributionDays"]])
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            entry = langs.setdefault(name, [0, edge["node"]["color"] or "#8b949e"])
            entry[0] += edge["size"]
    return {"total": cal["totalContributions"], "weeks": weeks, "langs": langs}


def sample_data():
    rnd = random.Random(7)
    start = datetime.date(2025, 12, 7)
    weeks, d = [], start
    for _ in range(53):
        wk = []
        for _ in range(7):
            burst = rnd.random() < 0.34
            n = rnd.choice([1, 2, 3, 4, 6, 9, 12, 18, 25]) if burst else 0
            wk.append((d.isoformat(), n, (d.weekday() + 1) % 7))
            d += datetime.timedelta(days=1)
        weeks.append(wk)
    total = sum(n for wk in weeks for _, n, _ in wk)
    langs = {"JavaScript": [52000, "#f1e05a"], "Java": [21000, "#b07219"], "C++": [14000, "#f34b7d"],
             "HTML": [9000, "#e34c26"], "CSS": [5000, "#563d7c"]}
    return {"total": total, "weeks": weeks, "langs": langs}


def empty_data():
    return None


# ---------------------------------------------------------------- helpers
def shade(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def fmt(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def anim_fade(begin, dur=0.5):
    if STATIC:
        return ""
    return '<animate attributeName="opacity" from="0" to="1" begin="%.2fs" dur="%.2fs" fill="freeze"/>' % (begin, dur)


def base_opacity():
    return "" if STATIC else ' opacity="0"'


def typed(idx, text, x, y, size, fill, begin, weight="400"):
    chars = len(text)
    width = chars * size * 0.61 + 6
    dur = max(0.25, chars * 0.035)
    node = '<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="%s" fill="%s" xml:space="preserve"%s>%s</text>' % (
        x, y, MONO, size, weight, fill, "" if STATIC else ' clip-path="url(#tc%d)"' % idx, escape(text))
    if STATIC:
        return node
    clip = ('<clipPath id="tc%d"><rect x="%s" y="%s" height="%s" width="0">'
            '<animate attributeName="width" from="0" to="%s" begin="%.2fs" dur="%.2fs" fill="freeze"/></rect></clipPath>'
            % (idx, x, y - size - 2, size + 8, fmt(width), begin, dur))
    return clip + node


# ---------------------------------------------------------------- stats
def compute(data):
    days = [(date, n) for wk in data["weeks"] for date, n, _ in wk]
    days.sort()
    counts = [n for _, n in days]
    best = run = 0
    for n in counts:
        run = run + 1 if n > 0 else 0
        best = max(best, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    active = sum(1 for n in counts if n > 0)
    return {"best": best, "current": cur, "active": active, "days": len(counts)}


# ---------------------------------------------------------------- build
def build(data):
    out = []
    add = out.append
    add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
        'aria-label="Profile card for Shivam Shinde: student developer, with a 3D skyline of GitHub contributions">' % (W, H, W, H))
    add('<defs>'
        '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1230"/><stop offset="1" stop-color="%s"/></linearGradient>'
        '<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s" stop-opacity="0"/>'
        '<stop offset="0.5" stop-color="%s" stop-opacity="0.45"/><stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
        '<clipPath id="card"><rect x="0.5" y="0.5" width="%d" height="%d" rx="16"/></clipPath>'
        '<clipPath id="sky"><rect x="330" y="52" width="520" height="396"/></clipPath>'
        '<pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.8" fill="#1a2247"/></pattern>'
        '</defs>' % (BG, CYAN, CYAN, CYAN, W - 1, H - 1))
    add('<g clip-path="url(#card)">')
    add('<rect width="%d" height="%d" fill="url(#bg)"/><rect width="%d" height="%d" fill="url(#dots)"/>' % (W, H, W, H))

    # window chrome
    add('<rect width="%d" height="38" fill="#0e1430"/><line x1="0" y1="38" x2="%d" y2="38" stroke="%s"/>' % (W, W, LINE))
    add('<circle cx="24" cy="19" r="5" fill="#ff5f57"/><circle cx="42" cy="19" r="5" fill="#febc2e"/><circle cx="60" cy="19" r="5" fill="#28c840"/>')
    add('<text x="%d" y="23" text-anchor="middle" font-family="%s" font-size="12" fill="%s">shivam@github: ~/profile  zsh</text>' % (W // 2, MONO, MUTED))
    add('</g>')

    # typed terminal block
    x = 28
    add(typed(1, "$ whoami", x, 78, 13, MUTED, 0.4))
    add(typed(2, "Shivam Shinde", x, 106, 20, CYAN, 0.9, "700"))
    add(typed(3, "student developer", x, 126, 13, INK, 1.4))
    add(typed(4, "$ cat now.md", x, 158, 13, MUTED, 1.8))
    add(typed(5, "> building DevConnect", x, 180, 13, INK, 2.2))
    add(typed(6, "> learning full-stack + AI", x, 198, 13, INK, 2.7))
    add(typed(7, "> looking for a first internship", x, 216, 13, INK, 3.2))
    add(typed(8, "$", x, 242, 13, MUTED, 3.8))
    cur = ('<rect x="%s" y="231" width="8" height="14" fill="%s"%s>%s</rect>' % (
        x + 16, CYAN, "" if STATIC else ' opacity="0"',
        "" if STATIC else
        '<animate attributeName="opacity" from="0" to="1" begin="3.9s" dur="0.01s" fill="freeze"/>'
        '<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;0.5;0.5;1;1" dur="1.1s" begin="4s" repeatCount="indefinite"/>'))
    add(cur)

    # stats tiles
    stats = compute(data) if data else None
    tiles = [
        ("contributions", str(data["total"]) if data else "--", "last 12 months", CYAN),
        ("best streak", ("%d days" % stats["best"]) if data else "--", "in a row", VIOLET),
        ("current streak", ("%d days" % stats["current"]) if data else "--",
         ("and counting" if stats["current"] > 0 else "start one today") if data else "", AMBER),
        ("active days", str(stats["active"]) if data else "--", ("of %d" % stats["days"]) if data else "waiting for data", INK),
    ]
    for k, (label, value, sub, color) in enumerate(tiles):
        tx = 28 + (k % 2) * 146
        ty = 266 + (k // 2) * 82
        add('<g%s>%s<rect x="%d" y="%d" width="134" height="70" rx="12" fill="%s" stroke="%s"/>'
            '<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s">%s</text>'
            '<text x="%d" y="%d" font-family="%s" font-size="24" font-weight="700" fill="%s">%s</text>'
            '<text x="%d" y="%d" font-family="%s" font-size="10.5" fill="%s">%s</text></g>' % (
                base_opacity(), anim_fade(2.0 + k * 0.18), tx, ty, PANEL, LINE,
                tx + 12, ty + 19, MONO, MUTED, escape(label),
                tx + 12, ty + 47, MONO, color, escape(value),
                tx + 12, ty + 62, MONO, MUTED, escape(sub)))

    # skyline
    add('<text x="336" y="70" font-family="%s" font-size="13" fill="%s">$ ./skyline --last-year</text>' % (MONO, MUTED))
    if data:
        add('<text x="840" y="70" text-anchor="end" font-family="%s" font-size="13" fill="%s">%s contributions</text>' % (MONO, INK, data["total"]))
    else:
        add('<text x="840" y="70" text-anchor="end" font-family="%s" font-size="12" fill="%s">waiting for the first workflow run</text>' % (MONO, MUTED))

    cw, ch, X0, Y0 = 8.14, 4.7, 393.0, 152.0
    weeks = data["weeks"] if data else [[("", 0, j) for j in range(7)] for _ in range(53)]
    mx = max([n for wk in weeks for _, n, _ in wk] + [1])
    cells = []
    for i, wk in enumerate(weeks):
        for date, n, wd in wk:
            cells.append((i, wd, date, n))
    cells.sort(key=lambda c: (c[0] + c[1], c[0]))

    def poly(ox, oy, h):
        top = [(ox, oy - h), (ox + cw, oy + ch - h), (ox, oy + 2 * ch - h), (ox - cw, oy + ch - h)]
        left = [(ox - cw, oy + ch - h), (ox, oy + 2 * ch - h), (ox, oy + 2 * ch), (ox - cw, oy + ch)]
        right = [(ox, oy + 2 * ch - h), (ox + cw, oy + ch - h), (ox + cw, oy + ch), (ox, oy + 2 * ch)]
        return [" ".join("%s,%s" % (fmt(px), fmt(py)) for px, py in p) for p in (left, right, top)]

    add('<g>')
    peak = None
    for i, wd, date, n in cells:
        ox = X0 + (i - wd) * cw
        oy = Y0 + (i + wd) * ch
        if n == 0:
            h, level = 2.2, 0
        else:
            h = 6 + 64 * math.sqrt(n / mx)
            level = max(1, min(4, math.ceil(4 * n / mx)))
            if peak is None or n > peak[0]:
                peak = (n, ox, oy - h, date)
        base = LEVELS[level]
        colors = [shade(base, 0.7), shade(base, 0.48), base]
        final = poly(ox, oy, h)
        if n == 0 or STATIC:
            for pts, col in zip(final, colors):
                add('<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.4" stroke-linejoin="round"/>' % (pts, col, BG))
        else:
            start = poly(ox, oy, 0.6)
            begin = 1.1 + i * 0.03
            for pts0, pts1, col in zip(start, final, colors):
                add('<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.4" stroke-linejoin="round">'
                    '<animate attributeName="points" from="%s" to="%s" begin="%.2fs" dur="0.55s" fill="freeze" '
                    'calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.2 1"/></polygon>' % (pts0, col, BG, pts0, pts1, begin))
    add('</g>')

    if peak:
        n, px, py, date = peak
        if py - 24 >= 90:
            lx = min(max(px, 400), 790)
            mark = ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-dasharray="3 3"/>'
                    '<circle cx="%s" cy="%s" r="3" fill="%s"/>'
                    '<text x="%s" y="%s" text-anchor="middle" font-family="%s" font-size="11" fill="%s">busiest day: %d</text>' % (
                        fmt(px), fmt(py), fmt(px), fmt(py - 18), AMBER, fmt(px), fmt(py), AMBER,
                        fmt(lx), fmt(py - 24), MONO, AMBER, n))
        else:
            mark = ('<circle cx="%s" cy="%s" r="3" fill="%s"/>'
                    '<text x="%s" y="%s" font-family="%s" font-size="11" fill="%s">busiest day: %d</text>' % (
                        fmt(px), fmt(py), AMBER, fmt(px + 10), fmt(py + 4), MONO, AMBER, n))
        add('<g%s>%s%s</g>' % (base_opacity(), anim_fade(3.6), mark))

    # light sweep across the skyline
    if not STATIC:
        add('<g clip-path="url(#sky)" style="mix-blend-mode:screen"><rect x="250" y="52" width="130" height="396" fill="url(#sweep)">'
            '<animate attributeName="x" values="250;850;850" keyTimes="0;0.6;1" dur="9s" begin="4.2s" repeatCount="indefinite"/></rect></g>')

    # legend
    lx0 = 622
    add('<text x="%d" y="438" font-family="%s" font-size="10" fill="%s">less</text>' % (lx0, MONO, MUTED))
    for k, col in enumerate(LEVELS):
        add('<rect x="%d" y="429" width="11" height="11" rx="2" fill="%s"/>' % (lx0 + 28 + k * 15, col))
    add('<text x="%d" y="438" font-family="%s" font-size="10" fill="%s">more</text>' % (lx0 + 28 + 5 * 15 + 4, MONO, MUTED))

    # languages
    add('<text x="28" y="462" font-family="%s" font-size="12" fill="%s">$ ./languages.sh</text>' % (MONO, MUTED))
    bx, by, bw, bh = 28, 472, 804, 9
    add('<clipPath id="lc"><rect x="%d" y="%d" width="%d" height="%d" rx="4.5"/></clipPath>' % (bx, by, bw, bh))
    add('<rect x="%d" y="%d" width="%d" height="%d" rx="4.5" fill="%s"/>' % (bx, by, bw, bh, LEVELS[0]))
    langs = data["langs"] if data else {}
    total = sum(v[0] for v in langs.values())
    if total:
        ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
        top, rest = ranked[:5], sum(v[0] for _, v in ranked[5:])
        segs = [(n, v[0], v[1]) for n, v in top]
        if rest:
            segs.append(("Other", rest, "#5b6592"))
        cx = float(bx)
        add('<g clip-path="url(#lc)"%s>%s' % (base_opacity(), anim_fade(3.0, 0.8)))
        for n, size, color in segs:
            w = bw * size / total
            add('<rect x="%s" y="%d" width="%s" height="%d" fill="%s"/>' % (fmt(cx), by, fmt(w + 0.5), bh, color))
            cx += w
        add('</g>')
        lx = float(bx)
        add('<g%s>%s' % (base_opacity(), anim_fade(3.2, 0.8)))
        for n, size, color in segs:
            label = "%s %d%%" % (n, round(100 * size / total))
            add('<circle cx="%s" cy="491" r="3.5" fill="%s"/><text x="%s" y="495" font-family="%s" font-size="11" fill="%s">%s</text>' % (
                fmt(lx + 4), color, fmt(lx + 12), MONO, INK, escape(label)))
            lx += 12 + len(label) * 6.9 + 16
        add('</g>')
    else:
        add('<text x="%d" y="495" font-family="%s" font-size="11" fill="%s">language data appears after the first workflow run</text>' % (bx, MONO, MUTED))

    add('<rect x="0.5" y="0.5" width="%d" height="%d" rx="16" fill="none" stroke="%s"/>' % (W - 1, H - 1, LINE))
    add('</svg>')
    return "\n".join(out) + "\n"


def main():
    data = None
    if SAMPLE:
        data = sample_data()
    else:
        token, login = os.environ.get("GH_TOKEN"), os.environ.get("GH_LOGIN")
        if token and login:
            data = fetch_github(login, token)
        else:
            print("No GH_TOKEN/GH_LOGIN set: drawing the empty state.")
    svg = build(data)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print("Wrote %s (%d bytes)" % (OUT, len(svg)))


if __name__ == "__main__":
    main()
