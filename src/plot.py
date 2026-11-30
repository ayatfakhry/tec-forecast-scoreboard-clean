"""Draw figures/rmse.png (RMSE with 95% intervals per frozen model, development and frozen test) from
the results JSON files.

Usage: python src/plot.py [results/dev2024.json results/test2025.json]
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FROZEN = ("persistence", "climatology", "klobuchar", "blend")
COLORS = {"persistence": "#555555", "climatology": "#999999", "klobuchar": "#c0504d", "blend": "#1f7070"}
TITLES = {"development": "Development (Feb-Dec 2024)", "frozen_test": "Frozen test (Jan-Oct 2025)"}


def rmse_figure(results, out):
    fig, axes = plt.subplots(1, len(results), figsize=(5 * len(results), 3.8), sharey=True)
    axes = [axes] if len(results) == 1 else axes
    for ax, r in zip(axes, results):
        m = [k for k in FROZEN if k in r["models"]]
        v = [r["models"][k]["rmse"] for k in m]
        lo = [r["models"][k]["rmse"] - r["models"][k]["rmse_ci95"][0] for k in m]
        hi = [r["models"][k]["rmse_ci95"][1] - r["models"][k]["rmse"] for k in m]
        ax.bar(m, v, yerr=[lo, hi], capsize=4, color=[COLORS[k] for k in m])
        ax.set_title(TITLES.get(r["label"], r["label"]), fontsize=10)
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set_ylabel("24 h forecast RMSE (TECU)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)


if __name__ == "__main__":
    files = sys.argv[1:] or ["results/dev2024.json", "results/test2025.json"]
    rmse_figure([json.load(open(f)) for f in files], "figures/rmse.png")
    print("wrote figures/rmse.png")
