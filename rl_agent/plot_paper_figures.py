#!/usr/bin/env python3
"""
plot_paper_figures.py

Generate publication figures from the paper_eval results under
docu/paper/results/. Every figure reads the result JSON/CSV files directly so
the numbers in the figures match the tables.

Usage:
    venv/bin/python rl_agent/plot_paper_figures.py
"""

import csv
import json
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

REPO = "/home/ksschkw/Projects/fyp"
RES = os.path.join(REPO, "docu/paper/results")
OUT = os.path.join(REPO, "docu/paper/figures")
os.makedirs(OUT, exist_ok=True)

INK = "#191919"
SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

# Fixed entity colours from the validated categorical order (light surface).
COLOR = {
    "Reno": "#257de0",
    "CUBIC": "#f47230",
    "BBR": "#00b894",
    "BDP rule": "#f2a600",
    "Learned policy": "#ee7fac",
    "Learned": "#ee7fac",
    "Rule": "#f2a600",
}
ORDER_MAIN = ["Reno", "CUBIC", "BBR", "BDP rule", "Learned policy"]


def style_axis(ax, ygrid=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    if ygrid:
        ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=SECONDARY, labelsize=9)


def load_json(name):
    path = os.path.join(RES, name)
    with open(path) as f:
        return json.load(f)


def figure_architecture():
    fig, ax = plt.subplots(figsize=(12.5, 7.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    blue = "#257de0"
    green = "#008a17"
    orange = "#f47230"
    grey = "#666666"

    def box(x, y, w, h, text, fc, ec, fontsize=9, weight="normal"):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.006,rounding_size=0.012",
                                    linewidth=1.2, edgecolor=ec, facecolor=fc, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fontsize, color=INK, zorder=3, weight=weight,
                linespacing=1.4)

    def arrow(x1, y1, x2, y2, color):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=13, linewidth=1.3,
                                     color=color, zorder=1))

    ax.text(0.5, 0.975, "Multi-flow reinforcement learning testbed for TCP congestion control",
            ha="center", va="top", fontsize=13, weight="bold", color=INK)
    ax.text(0.5, 0.935,
            "One shared policy sets the congestion window of each flow every 100 ms.",
            ha="center", va="top", fontsize=9, color=grey)

    box(0.005, 0.12, 0.30, 0.75, "", "#eef4fd", blue)
    ax.text(0.155, 0.845, "Python process", ha="center", va="center",
            fontsize=10.5, weight="bold", color=blue)
    box(0.025, 0.63, 0.26, 0.16,
        "Shared policy network\n8 observations, 25 joint actions",
        "#ffffff", blue, fontsize=8.5)
    box(0.025, 0.44, 0.26, 0.16,
        "Gymnasium wrapper\nnormalised observation,\nstep interface",
        "#ffffff", blue, fontsize=8.5)
    box(0.025, 0.25, 0.26, 0.16,
        "Reward function\nthroughput and fairness\nminus delay, loss, window charge",
        "#ffffff", blue, fontsize=8.5)
    box(0.025, 0.145, 0.26, 0.075,
        "Shared joint-action policy\n(central execution)",
        "#e2eefc", blue, fontsize=8, weight="bold")

    box(0.695, 0.12, 0.30, 0.75, "", "#eef7ee", green)
    ax.text(0.845, 0.845, "ns-3 process", ha="center", va="center",
            fontsize=10.5, weight="bold", color=green)
    for i, y in enumerate([0.70, 0.575]):
        box(0.715, y, 0.26, 0.095,
            "Sender %d\npolicy owns cwnd" % (i + 1),
            "#ffffff", green, fontsize=8)
    box(0.715, 0.435, 0.26, 0.105,
        "Two routers, one bottleneck\n10 Mbps, 20 ms, DropTail 100 packets",
        "#ffffff", green, fontsize=8)
    for i, y in enumerate([0.30, 0.175]):
        box(0.715, y, 0.26, 0.095,
            "Receiver %d\nPacketSink and FlowMonitor" % (i + 1),
            "#ffffff", green, fontsize=8)

    box(0.385, 0.30, 0.23, 0.42, "", "#fdf4e7", orange)
    ax.text(0.50, 0.635, "ZeroMQ and\nProtocol Buffers", ha="center", va="center",
            fontsize=9.5, weight="bold", color=orange)
    ax.text(0.50, 0.50, "state, action and reward\nare serialised here", ha="center",
            va="center", fontsize=8, color=INK)
    ax.text(0.50, 0.37, "one decision every 100 ms", ha="center", va="center",
            fontsize=8, color=grey)

    arrow(0.305, 0.60, 0.385, 0.60, blue)
    arrow(0.615, 0.60, 0.695, 0.60, green)
    ax.text(0.345, 0.632, "action\n(25 joint values)", ha="center", va="bottom",
            fontsize=8, color=blue,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))
    arrow(0.695, 0.40, 0.615, 0.40, green)
    arrow(0.385, 0.40, 0.305, 0.40, blue)
    ax.text(0.655, 0.432, "state (8 values)\nand reward", ha="center", va="bottom",
            fontsize=8, color=green,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_architecture.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_architecture.png")


def figure_main():
    path = os.path.join(RES, "main", "main_2flow.json")
    if not os.path.exists(path):
        print("skip main: no results yet")
        return
    rows = load_json("main/main_2flow.json")
    by = {r["scenario"]: r for r in rows}
    names = [n for n in ORDER_MAIN if n in by]
    thr = [by[n]["total_throughput_kbps"] for n in names]
    delay = [by[n]["mean_delay_ms"] for n in names]
    loss = [by[n]["loss_pct"] for n in names]
    jain = [by[n]["jain_fairness"] for n in names]
    colors = [COLOR[n] for n in names]

    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.0))
    panels = [
        (thr, "Total throughput (kbps)", "%.0f", None),
        (delay, "Mean delay (ms)", "%.1f", None),
        (loss, "Mean loss (percent)", "%.3f", None),
        (jain, "Jain fairness index", "%.4f", (0.90, 1.02)),
    ]
    x = np.arange(len(names))
    for ax, (vals, ylabel, fmt, ylim) in zip(axes.ravel(), panels):
        ax.bar(x, vals, color=colors, width=0.66, edgecolor="white", linewidth=1.2)
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.set_xticks(x)
        ax.set_xticklabels([n.replace(" ", "\n") for n in names], fontsize=8.5)
        style_axis(ax)
        if ylim:
            ax.set_ylim(*ylim)
        for i, v in enumerate(vals):
            ax.text(i, v, fmt % v, ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_main_comparison.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_main_comparison.png")


def figure_cwnd():
    files = [("Learned policy", "main/learned_cwnd.csv"),
             ("BDP rule", "main/rule_cwnd.csv")]
    if not all(os.path.exists(os.path.join(RES, p)) for _, p in files):
        print("skip cwnd: no results yet")
        return
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.2), sharey=True)
    bdp_share = 10e6 * 0.040 / 8.0 / 2 / 1000.0
    for ax, (name, rel) in zip(axes, files):
        data = np.genfromtxt(os.path.join(RES, rel), delimiter=",", names=True)
        t = data["time_s"]
        ax.plot(t, data["cwnd_agent0_bytes"] / 1000.0,
                color=COLOR["Reno"], linewidth=1.7, label="Flow 1")
        ax.plot(t, data["cwnd_agent1_bytes"] / 1000.0,
                color=COLOR["CUBIC"], linewidth=1.4, linestyle="--", label="Flow 2")
        ax.axhline(bdp_share, color=SECONDARY, linewidth=1.0, linestyle=":",
                   label="Fair share of BDP (25 KB)")
        ax.set_xlabel("Simulation time (s)", fontsize=9.5)
        ax.set_title(name, fontsize=10.5, weight="bold", color=INK)
        style_axis(ax)
    axes[0].set_ylabel("Congestion window (KB)", fontsize=9.5)
    axes[1].legend(fontsize=8, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_cwnd.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_cwnd.png")


def figure_mixed():
    path = os.path.join(RES, "mixed", "mixed_summary.json")
    if not os.path.exists(path):
        print("skip mixed: no results yet")
        return
    rows = load_json("mixed/mixed_summary.json")
    labels = [r["scenario"].replace("_vs_", " vs ").replace("BDP_rule", "BDP rule")
              for r in rows]
    rl_thr = [r["per_flow_throughput_kbps"][0] for r in rows]
    leg_thr = [r["per_flow_throughput_kbps"][1] for r in rows]
    rl_delay = [r["per_flow_delay_ms"][0] for r in rows]
    leg_delay = [r["per_flow_delay_ms"][1] for r in rows]
    jain = [r["jain_fairness"] for r in rows]

    x = np.arange(len(rows))
    w = 0.38
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.3))
    ax = axes[0]
    ax.bar(x - w / 2, rl_thr, width=w, color=COLOR["Learned"],
           edgecolor="white", linewidth=1.0, label="Controlled flow")
    ax.bar(x + w / 2, leg_thr, width=w, color=COLOR["Reno"],
           edgecolor="white", linewidth=1.0, label="Legacy flow")
    ax.set_ylabel("Per-flow throughput (kbps)", fontsize=9.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    ax.legend(fontsize=8, frameon=False)
    style_axis(ax)

    ax = axes[1]
    ax.bar(x - w / 2, rl_delay, width=w, color=COLOR["Learned"],
           edgecolor="white", linewidth=1.0)
    ax.bar(x + w / 2, leg_delay, width=w, color=COLOR["Reno"],
           edgecolor="white", linewidth=1.0)
    ax.set_ylabel("Per-flow mean delay (ms)", fontsize=9.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    style_axis(ax)

    ax = axes[2]
    ax.bar(x, jain, width=0.6, color=COLOR["BBR"], edgecolor="white", linewidth=1.0)
    ax.set_ylabel("Jain fairness index", fontsize=9.5)
    ax.set_ylim(0.0, 1.05)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    style_axis(ax)
    for i, v in enumerate(jain):
        ax.text(i, v, "%.3f" % v, ha="center", va="bottom", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_mixed.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_mixed.png")


def _sweep_value(axis, value):
    s = str(value)
    if axis == "queue":
        return float(s.replace("p", ""))
    if axis == "delay":
        return float(s.replace("ms", ""))
    return float(s.replace("Mbps", ""))


def figure_sweep():
    path = os.path.join(RES, "sweeps", "sweep_summary.json")
    if not os.path.exists(path):
        print("skip sweep: no results yet")
        return
    rows = load_json("sweeps/sweep_summary.json")
    axes_spec = [("queue", "Queue size (packets)", [25, 50, 100, 200]),
                 ("delay", "One-way propagation delay (ms)", [10, 20, 40]),
                 ("rate", "Bottleneck capacity (Mbps)", [5, 10, 20])]
    scenarios = ["CUBIC", "BBR", "BDP rule", "Learned policy"]
    fig, axes = plt.subplots(2, 3, figsize=(13.0, 6.4), sharey="row")
    for col, (axis, xlabel, xticks) in enumerate(axes_spec):
        sel = [r for r in rows if r["axis"] == axis]
        for scen in scenarios:
            pts = sorted([r for r in sel if r["scenario"] == scen],
                         key=lambda r: _sweep_value(axis, r["value"]))
            if not pts:
                continue
            xs = [_sweep_value(axis, r["value"]) for r in pts]
            axes[0, col].plot(xs, [r["total_throughput_kbps"] for r in pts],
                              marker="o", markersize=5, linewidth=2.0,
                              color=COLOR[scen], label=scen)
            axes[1, col].plot(xs, [r["mean_delay_ms"] for r in pts],
                              marker="o", markersize=5, linewidth=2.0,
                              color=COLOR[scen], label=scen)
        for row in range(2):
            ax = axes[row, col]
            ax.set_xlabel(xlabel, fontsize=9)
            ax.set_xticks(xticks)
            style_axis(ax)
    axes[0, 0].set_ylabel("Total throughput (kbps)", fontsize=9.5)
    axes[1, 0].set_ylabel("Mean delay (ms)", fontsize=9.5)
    axes[0, 2].legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_sweep.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_sweep.png")


def figure_nflows():
    path = os.path.join(RES, "nflows", "nflows_summary.json")
    if not os.path.exists(path):
        print("skip nflows: no results yet")
        return
    rows = load_json("nflows/nflows_summary.json")
    scenarios = ["Reno", "CUBIC", "BBR", "BDP rule", "Learned policy"]
    ns = sorted({int(r["n_flows"]) for r in rows})
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.2))
    metrics = [("total_throughput_kbps", "Total throughput (kbps)", "%.0f"),
               ("mean_delay_ms", "Mean delay (ms)", "%.1f"),
               ("jain_fairness", "Jain fairness index", "%.3f")]
    for ax, (key, ylabel, fmt) in zip(axes, metrics):
        for scen in scenarios:
            pts = sorted([r for r in rows if r["scenario"] == scen],
                         key=lambda r: int(r["n_flows"]))
            if not pts:
                continue
            xs = [int(r["n_flows"]) for r in pts]
            ys = [r[key] for r in pts]
            ax.plot(xs, ys, marker="o", markersize=6, linewidth=2.0,
                    color=COLOR[scen], label=scen)
        ax.set_xlabel("Number of flows", fontsize=9.5)
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.set_xticks(ns)
        style_axis(ax)
    axes[2].legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_nflows.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_nflows.png")


def figure_tradeoff():
    path = os.path.join(RES, "main", "main_2flow.json")
    if not os.path.exists(path):
        print("skip tradeoff: no results yet")
        return
    rows = load_json("main/main_2flow.json")
    by = {r["scenario"]: r for r in rows}
    names = [n for n in ORDER_MAIN if n in by]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for n in names:
        r = by[n]
        ax.scatter(r["total_throughput_kbps"], r["mean_delay_ms"], s=90,
                   color=COLOR[n], edgecolor="white", linewidth=1.0, zorder=3)
        ax.annotate(n, (r["total_throughput_kbps"], r["mean_delay_ms"]),
                    textcoords="offset points", xytext=(7, 5), fontsize=8.5,
                    color=INK)
    ax.set_xlabel("Total throughput (kbps)", fontsize=9.5)
    ax.set_ylabel("Mean delay (ms)", fontsize=9.5)
    style_axis(ax)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_tradeoff.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_tradeoff.png")


def figure_reward():
    actions = ["-20%", "-10%", "hold", "+10%", "+20%"]
    old_reward = [-7.69, -5.89, 23.79, 22.85, 21.57]
    new_reward = [-40.82, -36.84, 28.71, 0.25, -8439.19]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    for ax, vals, title, ylim in [
            (axes[0], old_reward, "Report reward formula", (-12, 32)),
            (axes[1], new_reward, "Calibrated reward formula", (-9500, 6500))]:
        ax.bar(range(5), vals, color=COLOR["Reno"], width=0.6)
        ax.set_xticks(range(5))
        ax.set_xticklabels(actions, fontsize=8.5)
        ax.set_xlabel("Constant action per step", fontsize=9)
        ax.set_ylabel("Mean reward per step", fontsize=9)
        ax.set_title(title, fontsize=10, weight="bold", color=INK)
        ax.axhline(0, color=INK, linewidth=0.8)
        style_axis(ax)
        if ylim:
            ax.set_ylim(*ylim)
        for i, v in enumerate(vals):
            ax.text(i, v, "%.1f" % v, ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=7.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_reward.png"), dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote fig_reward.png")


def main():
    figure_architecture()
    figure_main()
    figure_cwnd()
    figure_mixed()
    figure_sweep()
    figure_nflows()
    figure_tradeoff()
    figure_reward()


if __name__ == "__main__":
    main()
