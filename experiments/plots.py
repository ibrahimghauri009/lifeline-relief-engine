"""Plots for the experiments. Every figure has labelled axes with units, a legend
and a caption, as the brief asks. Figures are saved as PNG in results/plots."""

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# fixed colour order: slot 1 primary, slot 2 baseline, then the next slots
COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
MARKERS = ["o", "s", "^", "D"]
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

HIGHLIGHT = {"E_search": "42-49", "B_cheapest": "42-48", "B_fewest": "42-48", "A_knapsack": None}


def _style(ax):
    ax.grid(True, which="major", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)


def _series(rows, exp_id):
    names = []
    for r in rows:
        if r["experiment"] == exp_id and r["algorithm"] not in names:
            names.append(r["algorithm"])
    out = []
    for name in names:
        pts = sorted((r for r in rows if r["experiment"] == exp_id and r["algorithm"] == name),
                     key=lambda r: r["size"])
        out.append((name, pts))
    return out


def _slope(pts, key):
    data = [(math.log(p["size"]), math.log(p[key])) for p in pts
            if p["size"] > 0 and p[key] not in ("", None) and p[key] > (0.05 if key == "time_ms" else 0)]
    if len(data) < 4:
        return None
    mx = sum(d[0] for d in data) / len(data)
    my = sum(d[1] for d in data) / len(data)
    var = sum((d[0] - mx) ** 2 for d in data)
    return None if var == 0 else sum((d[0] - mx) * (d[1] - my) for d in data) / var


def _fit_line(pts, key):
    """Straight line of the least-squares fit on log-log axes, over the fitted range."""
    data = [(math.log(p["size"]), math.log(p[key])) for p in pts
            if p["size"] > 0 and p[key] not in ("", None) and p[key] > (0.05 if key == "time_ms" else 0)]
    if len(data) < 4:
        return None
    mx = sum(d[0] for d in data) / len(data)
    my = sum(d[1] for d in data) / len(data)
    var = sum((d[0] - mx) ** 2 for d in data)
    if var == 0:
        return None
    b = sum((d[0] - mx) * (d[1] - my) for d in data) / var
    lo, hi = min(d[0] for d in data), max(d[0] for d in data)
    return [math.exp(lo), math.exp(hi)], [math.exp(my + b * (lo - mx)), math.exp(my + b * (hi - mx))]


def draw_all(rows, quality, folder, meta):
    captions = []
    for number, (exp_id, (title, xlabel)) in enumerate(meta.items(), start=1):
        series = _series(rows, exp_id)
        if not series:
            continue
        has_memory = any(p["peak_kib"] not in ("", None) for _, pts in series for p in pts)
        fig, axes = plt.subplots(1, 2 if has_memory else 1, figsize=(10.5 if has_memory else 6, 4.2))
        axes = axes if has_memory else [axes]
        panels = [("time_ms", "Time (ms, median, log scale)")]
        if has_memory:
            panels.append(("peak_kib", "Peak extra memory (KiB, log scale)"))
        for ax, (key, ylabel) in zip(axes, panels):
            for i, (name, pts) in enumerate(series):
                xs = [p["size"] for p in pts if p[key] not in ("", None) and p[key] > 0]
                ys = [p[key] for p in pts if p[key] not in ("", None) and p[key] > 0]
                slope = _slope(pts, key)
                label = name + (f"  (slope {slope:.2f})" if slope is not None else "")
                ax.plot(xs, ys, color=COLOURS[i % 4], marker=MARKERS[i % 4], markersize=5,
                        linestyle="none", alpha=0.9, label=label,
                        markeredgecolor="white", markeredgewidth=0.6)
                fit = _fit_line(pts, key)
                if fit:
                    ax.plot(*fit, color=COLOURS[i % 4], linewidth=1.4, alpha=0.8)
                mark = HIGHLIGHT.get(exp_id)
                if mark and key == "time_ms" and i < 2:
                    for p in pts:
                        if p["input"] == mark:
                            ax.annotate(f"trap {mark}", (p["size"], p[key]), textcoords="offset points",
                                        xytext=(6, -12 if i else 6), fontsize=7, color=TEXT)
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel(f"Input size: {xlabel} (log scale)", fontsize=9, color=TEXT)
            ax.set_ylabel(ylabel, fontsize=9, color=TEXT)
            ax.legend(fontsize=7.5, frameon=False, loc="upper left")
            _style(ax)
        caption = (f"Figure {number}. {title}. Each point is one input from cases.xlsx"
                   + (" or the stated sweep" if exp_id in ("A_knapsack", "I_closest") else "")
                   + ". Dots are measurements; each line is the least-squares fit of log(y) on log(size) over the points"
                   " above the 0.05 ms timer floor. Slope 1 means linear growth, 2 quadratic.")
        fig.suptitle(title, fontsize=11, color=TEXT, x=0.02, ha="left")
        fig.text(0.02, 0.01, _wrap(caption, 150 if has_memory else 95), fontsize=7.5, color=MUTED, ha="left", va="bottom")
        fig.tight_layout(rect=(0, 0.08, 1, 0.95))
        fig.savefig(folder / f"{number:02d}_{exp_id}.png", dpi=150)
        plt.close(fig)
        captions.append(f"- `{number:02d}_{exp_id}.png`: {caption}")

    number = len(captions) + 1
    measures = []
    for q in quality:
        key = (q["module"], q["measure"].split(" (target")[0])
        if key not in measures:
            measures.append(key)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for y, (module, measure) in enumerate(measures):
        ratios = [q["ratio"] for q in quality if (q["module"], q["measure"].split(" (target")[0]) == (module, measure)
                  and q["ratio"] != ""]
        ax.scatter(ratios, [y] * len(ratios), s=22, color=COLOURS[0], alpha=0.55, edgecolors="white", linewidths=0.6,
                   label="one case" if y == 0 else None)
    ax.axvline(1, color=MUTED, linewidth=1, linestyle="--", label="ratio 1 (baseline matches reference)")
    ax.set_yticks(range(len(measures)))
    ax.set_yticklabels([f"{m}: {t}" for m, t in measures], fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("Ratio baseline answer / reference answer (no unit, log scale)", fontsize=9, color=TEXT)
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    _style(ax)
    caption = (f"Figure {number}. Answer quality of the baselines over all 50 cases. "
               "For values (cargo, window value, drum price) below 1 is worse; for costs (multiplications, "
               "route cost, tour length, bits) above 1 is worse.")
    fig.suptitle("How far the cheap baselines are from the best answer", fontsize=11, color=TEXT, x=0.02, ha="left")
    fig.text(0.02, 0.01, _wrap(caption, 130), fontsize=7.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(folder / f"{number:02d}_quality.png", dpi=150)
    plt.close(fig)
    captions.append(f"- `{number:02d}_quality.png`: {caption}")
    (folder / "captions.md").write_text("# Figure captions\n\n" + "\n".join(captions) + "\n")


def _wrap(text, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    lines.append(line)
    return "\n".join(lines)
