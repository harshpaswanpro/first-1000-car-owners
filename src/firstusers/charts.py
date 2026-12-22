"""Two pictures for the README: the route, and how turnout changes the number of stops."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

INK, SOFT, LAMP, DONE = "#22252e", "#767c8c", "#b26a00", "#0b7a55"


def draw(folder: Path, stops, pockets, lines, summary: dict, cfg: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 7.6))
    ax.add_collection(LineCollection([p for k, p in lines if k == "road"], colors="#d5d8df", linewidths=0.5))
    ax.add_collection(LineCollection([p for k, p in lines if k == "big"], colors="#a9afbd", linewidths=1.1))
    ax.scatter(pockets["lon"], pockets["lat"], s=pockets["floors"] / 6, color=LAMP, alpha=0.35, linewidths=0,
               label="Tall apartment clusters")
    first = stops[stops["weekend"] == 1]
    ax.scatter(stops["lon"], stops["lat"], s=26, color=DONE, edgecolor="white", linewidth=0.6, label="Planned stops")
    for r in first.itertuples():
        ax.annotate(str(r.stop), (r.lon, r.lat), xytext=(6, 5), textcoords="offset points", weight="bold", color=INK)
    ax.set_title(f"{len(stops)} stops over {stops['weekend'].max()} weekends (first weekend numbered)", loc="left", color=INK)
    ax.set_aspect(1.026)
    ax.set_xlim(77.42, 77.80)
    ax.set_ylim(12.80, 13.16)
    ax.axis("off")
    ax.legend(loc="lower left", frameon=False, fontsize=9)
    fig.text(0.99, 0.01, "Map data © OpenStreetMap contributors", ha="right", fontsize=7, color=SOFT)
    fig.savefig(folder / "route.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    names = list(summary["by_turnout"])
    values = [summary["by_turnout"][k]["biggest_first"] for k in names]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.barh(names, [v or 0 for v in values], color=LAMP, height=0.6)
    for i, v in enumerate(values):
        ax.text((v or 0) + 1, i, f"{v} stops" if v else "never reaches the goal", va="center", color=INK, fontsize=10)
    ax.invert_yaxis()
    ax.set_title(f"Fewest stops to {cfg['goal']:,} users, by share of car owners who bring a bill", loc="left", color=INK)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xticks([])
    fig.savefig(folder / "turnout.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
