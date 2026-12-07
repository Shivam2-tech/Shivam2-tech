#!/usr/bin/env python3
"""Builds assets/sort-divider.svg: a row of bars that sort themselves
(selection sort), hold for a moment, then shuffle back and repeat.
It needs no data, so run it once; the Action does not need to rebuild it.

Usage: python scripts/make_sort_divider.py [--outdir DIR]
"""
import os
import random
import sys

W, H = 860, 104
BG, LINE, MUTED = "#0a0f24", "#263057", "#7c86b2"
VIOLET, CYAN = "#7a63f0", "#4de1ff"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
N = 32
STEP = 0.42
HOLD = 2.2
BACK = 1.0

args = sys.argv[1:]
OUTDIR = args[args.index("--outdir") + 1] if "--outdir" in args else "assets"


def fmt(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def main():
    rnd = random.Random(11)
    heights = list(range(1, N + 1))
    rnd.shuffle(heights)  # heights[bar] is that bar's height rank

    pitch = (W - 56) / N
    bw = pitch * 0.68
    base_y = H - 12
    top_pad = 34
    max_h = base_y - top_pad

    def x_of(pos):
        return 28 + pos * pitch + (pitch - bw) / 2

    order = list(range(N))  # order[pos] = bar id (initially bar i at position i)
    states = [list(order)]
    for k in range(N - 1):
        m = min(range(k, N), key=lambda p: heights[order[p]])
        order[k], order[m] = order[m], order[k]
        states.append(list(order))
    swaps = N - 1
    total = swaps * STEP + HOLD + BACK

    times = [i * STEP for i in range(swaps + 1)]
    times += [swaps * STEP + HOLD, total]
    key_times = ";".join(fmt(t / total) for t in times)

    parts = []
    add = parts.append
    add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
        'aria-label="Animation of bars being sorted with selection sort">' % (W, H, W, H))
    add('<rect x="0.5" y="0.5" width="%d" height="%d" rx="14" fill="%s" stroke="%s"/>' % (W - 1, H - 1, BG, LINE))
    add('<text x="28" y="22" font-family="%s" font-size="12" fill="%s">$ ./sort --algo selection</text>' % (MONO, MUTED))
    add('<text x="%d" y="22" text-anchor="end" font-family="%s" font-size="12" fill="%s">learning DSA, one swap at a time</text>' % (W - 28, MONO, MUTED))

    for bar in range(N):
        h = 6 + (max_h - 6) * heights[bar] / N
        pos_by_state = []
        fill_by_state = []
        for j, st in enumerate(states):
            pos = st.index(bar)
            pos_by_state.append(pos)
            done = (j >= 1 and pos <= j - 1) or j == swaps
            fill_by_state.append(CYAN if done else VIOLET)
        xs = [fmt(x_of(p)) for p in pos_by_state]
        xs.append(xs[-1])                      # hold
        xs.append(fmt(x_of(bar)))              # glide back to the start
        fills = fill_by_state + [VIOLET, VIOLET]
        add('<rect x="%s" y="%s" width="%s" height="%s" rx="3" fill="%s">'
            '<animate attributeName="x" values="%s" keyTimes="%s" dur="%ss" repeatCount="indefinite"/>'
            '<animate attributeName="fill" values="%s" keyTimes="%s" dur="%ss" repeatCount="indefinite" calcMode="discrete"/>'
            '</rect>' % (fmt(x_of(bar)), fmt(base_y - h), fmt(bw), fmt(h), VIOLET,
                         ";".join(xs), key_times, fmt(total),
                         ";".join(fills), key_times, fmt(total)))
    add('</svg>')

    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "sort-divider.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    print("Wrote %s, loop length %.1fs" % (path, total))


if __name__ == "__main__":
    main()
