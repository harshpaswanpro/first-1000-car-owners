"""Write docs/tool/index.html: one self-contained page where you drive the plan through Bengaluru at night."""

import json
from pathlib import Path

import pandas as pd

from .roads import Network, thin

ORIGIN = (77.42, 12.80)
UNIT = 1e-4  # about 11 m


def whole(point: tuple) -> list[int]:
    return [round((point[0] - ORIGIN[0]) / UNIT), round((point[1] - ORIGIN[1]) / UNIT)]


def flat(points: list[tuple]) -> list[int]:
    return [v for p in points for v in whole(p)]


def page_data(pockets: pd.DataFrame, places: pd.DataFrame, lines, network: Network, cfg: dict, summary: dict) -> dict:
    lights = places[(places["kind"] == "homes") & places["levels"].notna()]
    lakes = [thin(p, 0.0003) for kind, p in lines if kind == "water" and len(p) > 12]
    return {
        "cfg": {k: cfg[k] for k in ("goal", "start", "homes", "stall", "owners", "timing")},
        "unit": UNIT,
        "origin": ORIGIN,
        "nodes": flat(network.points),
        "edges": [[a, b, round(length, 3), int(big), flat(thin(line, 0.00012))] for a, b, length, line, big in network.edges],
        "lakes": [flat(p) for p in lakes if len(p) > 3],
        "lights": flat(list(zip(lights["lon"], lights["lat"], strict=False))),
        "pockets": [
            [round(r.lon, 5), round(r.lat, 5), r.floors, r.blocks, r.names, network.nearest((r.lon, r.lat))]
            for r in pockets.itertuples()
        ],
        "summary": summary,
    }


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("map_template.html").read_text(encoding="utf-8")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
