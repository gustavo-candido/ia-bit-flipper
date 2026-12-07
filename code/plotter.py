# Description:
#   Builds the tables and figures of the project from the JSON files written by
#   runner.py (searches, item II-E) and gradient.py (gradient descent, item III).
#   Figures are saved as PNG and PDF (vector, ready for LaTeX) in 'figures/'.
# Run:
#   python code/plotter.py searches   statistics + figures of BFS vs Greedy as a
#                                     function of L (reads output/experiment/)
#   python code/plotter.py gradient   figures of items III-C and III-D
#                                     (computed with gradient.py)
#   python code/plotter.py            both
#   Options: --input DIR   directory with the runner outputs (searches)
# Outputs (searches):
#   data/summary.csv           one row per (algorithm, L): mean, std, success rate...
#   figures/summary_table.tex  the same table as a LaTeX tabular
#   figures/search_*.png|pdf   cost, explored states, time, memory, success rate
# Notes:
#   - Cost, states, time and memory are averaged over the runs that FINISHED
#     (isSolutionFound = Yes). Runs that hit the timeout / state limit are
#     counted only in the success rate; skipped runs are not counted at all.
#   - 'Optimal' is the closed-form optimum (number of blocks of mismatching
#     bits), which BFS reaches whenever it finishes.

from __future__ import annotations
from pathlib import Path
import argparse
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_OUTPUT_DIR = ROOT / "output" / "experiment"
DATA_DIR = ROOT / "data"
FIGURES_DIR = ROOT / "figures"

# categorical slots 1 and 2 of the default palette + a neutral for references
COLORS = {"bfs": "#2a78d6", "greedy": "#eb6834", "optimal": "#52514e"}
MARKERS = {"bfs": "o", "greedy": "s", "optimal": "^"}
LABELS = {"bfs": "BFS", "greedy": "Greedy", "optimal": "Optimal (closed form)"}
TEXT = "#0b0b0b"
GRID = "#d9d8d3"

plt.rcParams.update({
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb",
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "text.color": TEXT,
    "xtick.color": "#52514e", "ytick.color": "#52514e",
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 10, "legend.frameon": False, "lines.linewidth": 2, "lines.markersize": 6,
})


def saveFigure(figure: plt.Figure, name: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "pdf"):
        figure.savefig(FIGURES_DIR / f"{name}.{extension}", dpi=200, bbox_inches="tight")
    plt.close(figure)
    print(FIGURES_DIR / f"{name}.png")


# ----------------------------------------------------------------- searches

def loadRuns(inputDir: Path) -> list[dict]:
    runs = []
    for file in sorted(inputDir.glob("sequenceTest*_output.json")):
        with file.open("r", encoding="utf-8") as handle:
            runs.append(json.load(handle))
    return runs


def meanStd(values: list[float]) -> tuple[float, float]:
    if not values:
        return float("nan"), float("nan")
    return float(np.mean(values)), float(np.std(values))


def summarize(runs: list[dict]) -> list[dict]:
    """One row per (algorithm, L) with the performance statistics."""
    rows = []
    for algorithm in ("bfs", "greedy"):
        for length in sorted({run["sequenceLength"] for run in runs}):
            group = [r for r in runs if r["algorithm"] == algorithm and r["sequenceLength"] == length]
            attempted = [r for r in group if r["status"] != "skipped"]
            if not attempted:
                continue
            solved = [r for r in attempted if r["status"] == "completed" and r["isSolutionFound"] == "Yes"]

            row = {"algorithm": algorithm, "L": length, "runs": len(attempted), "solved": len(solved),
                   "successRate": len(solved) / len(attempted)}
            for key, field, scale in [
                ("cost", "solutionCost", 1), ("optimalCost", "referenceOptimalCost", 1),
                ("states", "numberOfStatesExplored", 1), ("expansions", "numberOfExpansions", 1),
                ("timeMs", "wall_time_ms", 1), ("memoryMB", "peak_rss_bytes", 1 / 1e6),
            ]:
                mean, std = meanStd([r[field] * scale for r in solved if r[field] is not None])
                row[f"{key}Mean"], row[f"{key}Std"] = mean, std
            rows.append(row)
    return rows


def writeSummary(rows: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with (DATA_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(DATA_DIR / "summary.csv")

    def fmt(value: float, digits: int = 1) -> str:
        if value != value:
            return "--"
        if abs(value) >= 1e6:
            exponent = int(np.floor(np.log10(abs(value))))
            return f"${value / 10 ** exponent:.1f}\\times10^{{{exponent}}}$"
        return f"{value:.{digits}f}"

    lines = [
        "\\begin{tabular}{llrrrrrr}", "\\hline",
        "Algorithm & $L$ & solved & cost & optimal & states & time (ms) & mem (MB) \\\\", "\\hline",
    ]
    for r in rows:
        lines.append(
            f"{LABELS[r['algorithm']]} & {r['L']} & {r['solved']}/{r['runs']} & {fmt(r['costMean'])} & "
            f"{fmt(r['optimalCostMean'])} & {fmt(r['statesMean'], 0)} & {fmt(r['timeMsMean'], 2)} & {fmt(r['memoryMBMean'])} \\\\")
    lines += ["\\hline", "\\end{tabular}"]
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    (FIGURES_DIR / "summary_table.tex").write_text("\n".join(lines), encoding="utf-8")
    print(FIGURES_DIR / "summary_table.tex")


def writeShortTable(rows: list[dict], lengths: list[int] = (8, 16, 24, 32, 256, 4096)) -> None:
    """Compact table for the report: BFS and Greedy side by side for a few lengths (figures/summary_table_short.tex)."""
    def get(algorithm: str, length: int) -> dict | None:
        return next((r for r in rows if r["algorithm"] == algorithm and r["L"] == length), None)

    def sci(value: float) -> str:
        if value != value:
            return "--"
        if value < 1e4:
            return f"{value:.0f}"
        exponent = int(np.floor(np.log10(value)))
        return f"${value / 10 ** exponent:.1f}\\times10^{{{exponent}}}$"

    def timeText(value: float) -> str:
        return "--" if value != value else (f"{value:.3f}" if value < 1 else f"{value:.1f}")

    lines = ["\\begin{tabular}{r|rrr|rrr}", "\\hline",
             " & \\multicolumn{3}{c|}{BFS} & \\multicolumn{3}{c}{Greedy} \\\\",
             "$L$ & solved & states & time (ms) & cost & states & time (ms) \\\\", "\\hline"]
    for length in lengths:
        b, g = get("bfs", length), get("greedy", length)
        bfsCells = ["--", "--", "--"] if b is None else [f"{b['solved']}/{b['runs']}", sci(b["statesMean"]), timeText(b["timeMsMean"])]
        greedyCells = ["--", "--", "--"] if g is None else [f"{g['costMean']:.1f}", sci(g["statesMean"]), timeText(g["timeMsMean"])]
        lines.append(f"{length} & " + " & ".join(bfsCells + greedyCells) + " \\\\")
    lines += ["\\hline", "\\end{tabular}"]
    (FIGURES_DIR / "summary_table_short.tex").write_text("\n".join(lines), encoding="utf-8")
    print(FIGURES_DIR / "summary_table_short.tex")


def plotMetric(ax, rows: list[dict], key: str, ylabel: str, logY: bool = False, withOptimal: bool = False) -> None:
    for algorithm in ("bfs", "greedy"):
        subset = [r for r in rows if r["algorithm"] == algorithm and r["solved"] > 0]
        if not subset:
            continue
        x = [r["L"] for r in subset]
        y = np.array([r[f"{key}Mean"] for r in subset])
        err = np.array([r[f"{key}Std"] for r in subset])
        if logY:
            ax.plot(x, y, marker=MARKERS[algorithm], color=COLORS[algorithm], label=LABELS[algorithm])
        else:
            ax.errorbar(x, y, yerr=err, marker=MARKERS[algorithm], color=COLORS[algorithm],
                        label=LABELS[algorithm], capsize=3, elinewidth=1)
    if withOptimal:
        subset = [r for r in rows if r["algorithm"] == "greedy"]
        ax.plot([r["L"] for r in subset], [r["optimalCostMean"] for r in subset], linestyle="--",
                marker=MARKERS["optimal"], markerfacecolor="none", color=COLORS["optimal"],
                linewidth=1.5, label=LABELS["optimal"])
    ax.set_xscale("log", base=2)
    if logY:
        ax.set_yscale("log")
    ax.set_xlabel("sequence length $L$")
    ax.set_ylabel(ylabel)


def plotSearches(inputDir: Path) -> None:
    runs = loadRuns(inputDir)
    if not runs:
        print(f"No outputs found in {inputDir}. Run: python code/runner.py --experiment")
        return
    rows = summarize(runs)
    writeSummary(rows)
    writeShortTable(rows)

    panels = [
        ("cost", "mean cost (number of operations)", True, True, "search_cost"),
        ("states", "mean states explored", True, False, "search_states"),
        ("timeMs", "mean running time (ms)", True, False, "search_time"),
        ("memoryMB", "mean peak memory (MB)", True, False, "search_memory"),
    ]
    for key, ylabel, logY, withOptimal, name in panels:
        figure, ax = plt.subplots(figsize=(5.2, 3.4))
        plotMetric(ax, rows, key, ylabel, logY, withOptimal)
        ax.legend()
        saveFigure(figure, name)

    figure, ax = plt.subplots(figsize=(5.2, 3.4))
    for algorithm in ("bfs", "greedy"):
        subset = [r for r in rows if r["algorithm"] == algorithm]
        ax.plot([r["L"] for r in subset], [100 * r["successRate"] for r in subset],
                marker=MARKERS[algorithm], color=COLORS[algorithm], label=LABELS[algorithm])
    ax.set_xscale("log", base=2)
    ax.set_xlabel("sequence length $L$")
    ax.set_ylabel("runs solved (%)")
    ax.set_ylim(-5, 105)
    ax.legend()
    saveFigure(figure, "search_success")

    figure, axes = plt.subplots(2, 2, figsize=(9.5, 6.4))
    for ax, (key, ylabel, logY, withOptimal, _) in zip(axes.flat, panels):
        plotMetric(ax, rows, key, ylabel, logY, withOptimal)
    axes[0, 0].legend()
    figure.tight_layout()
    saveFigure(figure, "search_overview")


# ----------------------------------------------------------------- gradient

def plotGradient() -> None:
    """Figures of items III-C and III-D. The numbers are computed on the fly with gradient.py."""
    import gradient as gd

    # III-C: one bit, several learning rates (x_k leaves [0, 1] and becomes negative for eta > 1/2)
    curves = gd.illustrateNegativeValues([0.1, 0.3, 0.5, 0.75, 0.9, 1.0, 1.05], iterations=8)
    ramp = ["#9ec5f4", "#5598e7", "#256abf", "#eb6834", "#d03b3b", "#6250d6", "#52514e"]
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    for color, (eta, curve) in zip(ramp, curves.items()):
        values = curve["values"]
        ax.plot(range(len(values)), values, marker="o", markersize=4, linewidth=1.5, color=color, label=f"$\\eta$ = {eta}")
    ax.axhline(0, color=TEXT, linewidth=0.8)
    ax.axhspan(-1.2, 0, color="#f0efec", alpha=0.7, zorder=0)
    ax.set_ylim(-1.2, 1.2)
    ax.set_xlabel("iteration")
    ax.set_ylabel("$x_k$ (start 1, target 0)")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    saveFigure(figure, "gradient_negative_values")

    # III-C: loss curves for several learning rates (project instance)
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    etas = [0.05, 0.1, 0.25, 0.45, 0.55, 0.75, 0.95, 1.05]
    for color, eta in zip(plt.cm.viridis(np.linspace(0, 0.9, len(etas))), etas):
        run = gd.gradientDescent(gd.PROJECT_INITIAL, gd.PROJECT_TARGET, N=eta, maxIterations=60, epsConverge=0.0)
        ax.plot(range(len(run["losses"])), np.maximum(run["losses"], 1e-12), color=color, linewidth=1.5,
                label=f"$\\eta$ = {eta} ({run['status']})")
    ax.set_yscale("log")
    ax.set_xlabel("iteration")
    ax.set_ylabel("$\\mathcal{L}(\\mathbf{x})$")
    ax.legend(fontsize=6.5, ncol=2)
    saveFigure(figure, "gradient_eta_loss")

    # III-D: lambda sweep (project instance, eta = 0.1)
    lambdas = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]
    sweep = gd.lambdaSweep(gd.PROJECT_INITIAL, gd.PROJECT_TARGET, 0.1, lambdas)
    converged = [r for r in sweep if r["status"] == "converged"]
    metrics = [("iterations", "iterations"), ("discreteOperations", "discrete operations (rounded)")]
    figure, axes = plt.subplots(1, 2, figsize=(8, 3.2))
    for ax, (key, ylabel) in zip(axes, metrics):
        ax.plot([r["lamb"] for r in converged], [r[key] for r in converged], marker="o", color=COLORS["bfs"],
                linestyle="-" if key == "iterations" else "none", label="gradient descent")
        if key == "discreteOperations":
            ax.axhline(sweep[0]["optimalOperations"], linestyle="--", color=COLORS["optimal"], linewidth=1.5, label="optimal (BFS)")
            ax.set_ylim(0, max(r[key] for r in converged) + 2)
            ax.legend(fontsize=7)
        ax.set_xlabel("$\\lambda$")
        ax.set_ylabel(ylabel)
    figure.suptitle("Only runs that converged are drawn", fontsize=8, color="#52514e")
    figure.tight_layout()
    saveFigure(figure, "gradient_lambda_summary")

    # III-D: loss curves for several lambdas
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    for color, lam in zip(plt.cm.viridis(np.linspace(0, 0.9, len(lambdas))), lambdas):
        run = gd.gradientDescent(gd.PROJECT_INITIAL, gd.PROJECT_TARGET, N=0.1, lamb=lam, maxIterations=80, epsConverge=0.0)
        ax.plot(range(len(run["losses"])), np.maximum(run["losses"], 1e-12), color=color, linewidth=1.5,
                label=f"$\\lambda$ = {lam} ({run['status']})")
    ax.set_yscale("log")
    ax.set_ylim(1e-10, 1e8)
    ax.set_xlabel("iteration")
    ax.set_ylabel("$\\mathcal{L}(\\mathbf{x})$")
    ax.legend(fontsize=6.5, ncol=2)
    saveFigure(figure, "gradient_lambda_loss")

    # III-D: trajectories as heat maps, lambda = 0 and 1
    figure, axes = plt.subplots(1, 2, figsize=(10.4, 3.4))
    for ax, lam in zip(axes, (0.0, 1.0)):
        run = gd.gradientDescent(gd.PROJECT_INITIAL, gd.PROJECT_TARGET, N=0.1, lamb=lam)
        image = ax.imshow(run["trajectory"][:40].T, aspect="auto", cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(f"$\\lambda$ = {lam}", fontsize=10)
        ax.set_xlabel("iteration")
        ax.set_ylabel("bit index $k$")
        ax.grid(False)
    figure.colorbar(image, ax=list(axes), label="$x_k$")
    saveFigure(figure, "gradient_trajectories")


def main() -> int:
    parser = argparse.ArgumentParser(description="Tables and figures of the project.")
    parser.add_argument("what", nargs="?", choices=["searches", "gradient", "all"], default="all")
    parser.add_argument("--input", type=Path, default=EXPERIMENT_OUTPUT_DIR)
    options = parser.parse_args()

    if options.what in ("searches", "all"):
        plotSearches(options.input)
    if options.what in ("gradient", "all"):
        plotGradient()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
