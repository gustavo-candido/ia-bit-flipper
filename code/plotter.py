# Description:
#   Builds the tables and figures of the project from the JSON files written by
#   runner.py (searches, item II-E) and gradient.py (gradient descent, item III).
#   Figures are saved as PNG and PDF (vector, ready for LaTeX) in 'figures/'.
# Run:
#   python code/plotter.py searches   statistics + figures of BFS vs Greedy as a
#                                     function of L (reads output/experiment/)
#   python code/plotter.py gradient   figures of items III-C and III-D
#                                     (reads output/gradient/, run gradient.py
#                                     --experiments first)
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
GRADIENT_OUTPUT_DIR = ROOT / "output" / "gradient"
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
                ("timeMs", "search_time_ms", 1), ("memoryMB", "peak_rss_bytes", 1 / 1e6),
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

    panels = [
        ("cost", "mean cost (number of operations)", True, True, "search_cost"),
        ("states", "mean states explored", True, False, "search_states"),
        ("timeMs", "mean search time (ms)", True, False, "search_time"),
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

def loadJson(name: str):
    with (GRADIENT_OUTPUT_DIR / f"{name}.json").open("r", encoding="utf-8") as handle:
        return json.load(handle)


def plotGradient() -> None:
    if not (GRADIENT_OUTPUT_DIR / "negative_values.json").exists():
        print("No gradient outputs found. Run: python code/gradient.py --experiments")
        return

    # III-C: one bit, several learning rates
    curves = loadJson("negative_values")
    ramp = ["#9ec5f4", "#5598e7", "#256abf", "#eb6834", "#d03b3b", "#6250d6", "#52514e"]
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    for color, curve in zip(ramp, curves.values()):
        values = curve["values"][:9]
        ax.plot(range(len(values)), values, marker="o", markersize=4, linewidth=1.5, color=color,
                label=f"$\\eta$ = {curve['eta']}")
    ax.axhline(0, color=TEXT, linewidth=0.8)
    ax.axhspan(-1.2, 0, color="#f0efec", alpha=0.7, zorder=0)
    ax.set_ylim(-1.2, 1.2)
    ax.set_xlabel("iteration")
    ax.set_ylabel("$x_k$ (start 1, target 0)")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    saveFigure(figure, "gradient_negative_values")

    # III-C: loss curves for several learning rates
    sweep = loadJson("eta_sweep")
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    for color, run in zip(plt.cm.viridis(np.linspace(0, 0.9, len(sweep))), sweep):
        losses = np.maximum(run["losses"][:60], 1e-12)
        ax.plot(range(len(losses)), losses, color=color, linewidth=1.5, label=f"$\\eta$ = {run['eta']} ({run['status']})")
    ax.set_yscale("log")
    ax.set_xlabel("iteration")
    ax.set_ylabel("$\\mathcal{L}(\\mathbf{x})$")
    ax.legend(fontsize=6.5, ncol=2)
    saveFigure(figure, "gradient_eta_loss")

    # III-D: lambda sweep (project instance)
    sweep = loadJson("lambda_sweep_project")
    combos = [("abs", "l2"), ("abs", "l1"), ("square", "l2"), ("square", "l1")]
    comboColors = ["#2a78d6", "#eb6834", "#1baf7a", "#e87ba4"]
    comboMarkers = ["o", "s", "^", "D"]
    metrics = [("iterations", "iterations"), ("discreteOperations", "discrete operations (rounded)"),
               ("meanSupportBlocks", "active blocks per iteration")]
    figure, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, (key, ylabel) in zip(axes, metrics):
        for (zMode, costMode), color, marker in zip(combos, comboColors, comboMarkers):
            runs = [r for r in sweep if r["zMode"] == zMode and r["costMode"] == costMode and r["status"] == "converged"]
            offset = 0.0 if key != "discreteOperations" else 0.03 * combos.index((zMode, costMode))
            ax.plot([r["lambda"] for r in runs], [r[key] + offset for r in runs], marker=marker, color=color,
                    linestyle="none" if key == "discreteOperations" else "-", label=f"z={zMode}, C={costMode}")
        if key == "discreteOperations":
            ax.axhline(sweep[0]["optimalOperations"], linestyle="--", color=COLORS["optimal"], linewidth=1.5,
                       label="optimal (BFS)")
        ax.set_xlabel("$\\lambda$")
        ax.set_ylabel(ylabel)
    axes[0].legend(fontsize=7)
    figure.suptitle("Only runs that converged are drawn (z=abs, C=l1 never reaches the tolerance with a constant step); small vertical offsets avoid overlap", fontsize=8, color="#52514e")
    figure.tight_layout()
    saveFigure(figure, "gradient_lambda_summary")

    # III-D: loss curves for several lambdas (z=square, C=l2)
    figure, ax = plt.subplots(figsize=(5.6, 3.6))
    runs = [r for r in sweep if r["zMode"] == "square" and r["costMode"] == "l2"]
    for color, run in zip(plt.cm.viridis(np.linspace(0, 0.9, len(runs))), runs):
        losses = np.maximum(run["losses"][:80], 1e-12)
        ax.plot(range(len(losses)), losses, color=color, linewidth=1.5, label=f"$\\lambda$ = {run['lambda']} ({run['status']})")
    ax.set_yscale("log")
    ax.set_ylim(1e-10, 1e8)
    ax.set_xlabel("iteration")
    ax.set_ylabel("$\\mathcal{L}(\\mathbf{x})$")
    ax.legend(fontsize=6.5, ncol=2)
    saveFigure(figure, "gradient_lambda_loss")

    # III-D: trajectories as heat maps (z=abs, C=l2), lambda = 0 and 1
    chosen = [r for r in sweep if r["zMode"] == "abs" and r["costMode"] == "l2" and "trajectory" in r]
    if chosen:
        figure, axes = plt.subplots(1, len(chosen), figsize=(5.2 * len(chosen), 3.4), squeeze=False)
        for ax, run in zip(axes[0], chosen):
            trajectory = np.array(run["trajectory"])[:40].T
            image = ax.imshow(trajectory, aspect="auto", cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
            ax.set_title(f"$\\lambda$ = {run['lambda']}", fontsize=10)
            ax.set_xlabel("iteration")
            ax.set_ylabel("bit index $k$")
            ax.grid(False)
        figure.colorbar(image, ax=axes[0].tolist(), label="$x_k$")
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
