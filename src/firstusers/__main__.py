"""python -m firstusers run        rebuild results/ and docs/tool/index.html from data/"""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from . import charts, homes, plan, roads, site

log = logging.getLogger("firstusers")


def run(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    places = homes.load_places(root / "data" / "places.csv")
    pockets = homes.make_pockets(places, cfg["homes"])
    lines = roads.read_lines(root / "data" / "roads.csv")
    network = roads.Network(lines)
    log.info("%s places, %s pockets, %s junctions", len(places), len(pockets), len(network.points))

    stops = plan.Planner(pockets, network, cfg["start"]).plan(cfg)
    draws, spread = plan.simulate(pockets, cfg)
    turnout = {}
    for share in (0.02, 0.04, 0.06, 0.08, 0.10):
        turnout[f"{share:.0%}"] = plan.compare(pockets, {**cfg, "owners": {**cfg["owners"], "turnout": share}})
    faster = {**cfg, "stall": {**cfg["stall"], "minutes_per_bill": cfg["stall"]["minutes_per_bill"] / 2}}
    summary = {
        "places": places["kind"].value_counts().sort_index().to_dict(),
        "plan": {
            "stops": len(stops),
            "weekends": int(stops["weekend"].max()),
            "km": round(float(stops["drive_km"].sum())),
            "users": float(stops["total_users"].iloc[-1]),
        },
        "compare": plan.compare(pockets, cfg),
        "by_turnout": turnout,
        "half_the_minutes": plan.compare(pockets, faster),
        "spread": spread,
        "timing": plan.timing(cfg),
        "flats_per_floor_mapped": homes.flats_per_floor_evidence(places, cfg["homes"]["min_floors"]),
    }
    results = root / "results"
    results.mkdir(exist_ok=True)
    charts.draw(root / "assets", stops, pockets, lines, summary, cfg)
    stops.to_csv(results / "stops.csv", index=False)
    draws.round(4).to_csv(results / "simulation.csv", index=False)
    (results / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    site.write_page(root / "docs" / "tool" / "index.html", site.page_data(pockets, places, lines, network, cfg, summary))
    log.info("%s stops over %s weekends; page written", len(stops), summary["plan"]["weekends"])
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(prog="firstusers", description=__doc__)
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(args.root)
    except (homes.DataError, FileNotFoundError, ValueError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
