# OpenTela-Hetero Week 7 Day 6: draw the figures from the analysis tables.
# Reads only analysis/*.csv (made by analyze.py), writes figures/*.svg.
# One dot = one run (or one table row); hover a dot to see its value and
# the raw folder it came from. No plotting library needed.
# Usage, from the repo root: python3 analysis/analyze.py && python3 analysis/figures.py
import csv
import html

INK, SOFT, GRID = "#191919", "#666666", "#e5e5e5"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"  # off/random, ours, shortest-queue


def rows(name):
    with open("analysis/" + name) as f:
        return list(csv.DictReader(f))


def text(x, y, s, size=12, color=INK, anchor="middle", weight="normal"):
    return '<text x="%g" y="%g" font-size="%d" fill="%s" text-anchor="%s" font-weight="%s">%s</text>' % (
        x, y, size, color, anchor, weight, html.escape(s))


def strip(out, title, note, ylabel, ymax, step, groups, series, points, refs=(), fmt="%g"):
    """Dot strip: x = groups, one column of dots per series inside each group.
    points: (group, series, value, tip); refs: (group, value, label) dashed lines."""
    w, h, left, top, bottom = 760, 420, 64, 92, 52
    pw, ph = w - left - 16, h - top - bottom
    gw, cw = pw / len(groups), pw / len(groups) / (len(series) + 1)
    y = lambda v: top + ph - v / ymax * ph
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="system-ui, sans-serif">' % (w, h),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (w, h),
           text(16, 26, title, 16, anchor="start", weight="600"), text(16, 46, note, 12, SOFT, "start")]
    x = 16
    for name, color, hollow in series:  # legend: mark + name in text ink
        svg.append('<circle cx="%g" cy="66" r="5" fill="%s" stroke="%s" stroke-width="2"/>' % (x + 5, "#ffffff" if hollow else color, color))
        svg.append(text(x + 16, 70, name, 12, anchor="start"))
        x += 30 + 7 * len(name)
    v = 0
    while v <= ymax:  # recessive grid and y labels
        svg.append('<line x1="%d" x2="%d" y1="%g" y2="%g" stroke="%s"/>' % (left, w - 16, y(v), y(v), GRID))
        svg.append(text(left - 8, y(v) + 4, "%g" % v, 11, SOFT, "end"))
        v += step
    svg.append('<text transform="translate(18 %g) rotate(-90)" font-size="12" fill="%s" text-anchor="middle">%s</text>' % (top + ph / 2, SOFT, ylabel))
    for gi, g in enumerate(groups):
        svg.append(text(left + gw * (gi + 0.5), h - bottom + 22, g, 12))
        for rg, value, label in refs:
            if rg == g:
                svg.append('<line x1="%g" x2="%g" y1="%g" y2="%g" stroke="%s" stroke-dasharray="4 3"/>' % (left + gw * gi + 6, left + gw * (gi + 1) - 6, y(value), y(value), SOFT))
                svg.append(text(left + gw * (gi + 1) - 6, y(value) + 16, label, 10, SOFT, "end"))
        for si, (name, color, hollow) in enumerate(series):
            mine = [p for p in points if p[0] == g and p[1] == name]
            cx = left + gw * gi + cw * (si + 1)
            for k, (_, _, value, tip) in enumerate(mine):
                dx = (k - (len(mine) - 1) / 2) * 11
                svg.append('<g><title>%s</title><circle cx="%g" cy="%g" r="10" fill="transparent"/>' % (html.escape(tip), cx + dx, y(value)))
                svg.append('<circle cx="%g" cy="%g" r="4" fill="%s" stroke="%s" stroke-width="2"/></g>' % (cx + dx, y(value), "#ffffff" if hollow else color, color))
            if mine:  # direct label: the range of this column
                vals = [p[2] for p in mine]
                lab = fmt % min(vals) if min(vals) == max(vals) else (fmt + "-" + fmt) % (min(vals), max(vals))
                svg.append(text(cx, y(max(vals)) - 10, lab, 11))
    svg.append("</svg>")
    open("figures/" + out, "w").write("\n".join(svg) + "\n")
    print("figures/%s: %d dots" % (out, len(points)))



CLUSTERS = ["same", "mixed_arch", "mixed_arch_real", "mixed_gpu"]
OFF, STRICT = "off (ETH routing, Day 4)", "strict (our filter, Day 5)"

h1 = [r for r in rows("h1-runs.csv") if (r["day"], r["mode"]) in (("day4", "off"), ("day5", "strict"))]
chance = {r["cluster"]: float(r["chance_wrong"]) for r in h1}
strip("h1-wrong-placements.svg", "H1: jobs sent to a worker whose reported hardware cannot run them",
      "One dot = one run: of 80 tries with hardware needs. Dashed line = chance (coin flip between the 2 workers).",
      "wrong placements (of 80)", 80, 20, CLUSTERS, [(OFF, BLUE, False), (STRICT, ORANGE, False)],
      [(r["cluster"], OFF if r["mode"] == "off" else STRICT, int(r["wrong_placements"]),
        "%s, %s, run %s: %s of 80 wrong. %s" % (r["mode"], r["cluster"], r["run"], r["wrong_placements"], r["run_folder"]))
       for r in h1],
      [(c, chance[c], "chance") for c in CLUSTERS])

PICKERS = {"random": ("random (ETH default)", BLUE), "shortest-queue": ("shortest-queue (ETH)", AQUA),
           "score": ("score (ours: most free GPU memory)", ORANGE)}
REPORTS = {"true": "reports true", "stale": "reports stale (t4 filled up after it reported)"}
h2 = [r for r in rows("h2-runs.csv") if r["day"] == ("day5" if r["picker"] == "score" else "day4")]
most = {r["reports"]: int(r["most_possible"]) for r in h2}
strip("h2-jobs-finished.svg", "H2: jobs finished when 8 jobs of 3000 MiB arrive at once, 10 rounds",
      "One dot = one run: jobs that got a GPU (200) of 80. Dashed line = the most any picker could finish.",
      "jobs finished (of 80)", 80, 20, list(REPORTS.values()), [(n, c, False) for n, c in PICKERS.values()],
      [(REPORTS[r["reports"]], PICKERS[r["picker"]][0], int(r["finished_200"]),
        "%s, %s, run %s: %s of 80 finished (rtx %s, t4 %s). %s" % (r["picker"], REPORTS[r["reports"]], r["run"],
        r["finished_200"], r["finished_rtx"], r["finished_t4"], r["run_folder"])) for r in h2],
      [(REPORTS[k], v, "most possible") for k, v in most.items()])

SENT, REFUSED = "strict, delivered (Day 5)", "strict, refused with 503 (Day 5)"
t = [r for r in rows("time-per-request.csv") if (r["day"], r["mode"]) in (("day4", "off"), ("day5", "strict"))]
strip("time-per-request.svg", "H3: time per request with hardware needs, as the sender measured it",
      "One dot = median of all such requests in 5 runs. Day 4 and Day 5 ran at different times on the same PC.",
      "median ms per request", 2, 0.5, CLUSTERS,
      [("off, delivered (Day 4)", BLUE, False), (SENT, ORANGE, False), (REFUSED, ORANGE, True)],
      [(r["cluster"], "off, delivered (Day 4)" if r["mode"] == "off" else SENT if r["reply"] == "200" else REFUSED,
        float(r["median_ms"]), "%s %s %s: median %s ms, p90 %s ms, %s requests. %s" % (r["mode"], r["cluster"],
        r["reply"], r["median_ms"], r["p90_ms"], r["requests"], r["from"])) for r in t], fmt="%.2f")
