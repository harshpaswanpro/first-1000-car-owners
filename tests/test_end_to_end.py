"""Runs the real data once and checks the files people will open."""

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

from firstusers.__main__ import main, run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("build")
    shutil.copytree(ROOT / "data", root / "data")
    shutil.copy(ROOT / "config.yml", root)
    return root, run(root)


def test_stops_reach_the_goal(built):
    root, summary = built
    stops = pd.read_csv(root / "results" / "stops.csv")
    assert stops["total_users"].iloc[-1] >= 1000 > stops["total_users"].iloc[-2]
    assert stops["pocket"].is_unique and stops["drive_km"].notna().all()
    assert summary["plan"]["stops"] == len(stops)


def test_plan_is_close_to_the_fewest_possible(built):
    _, summary = built
    best = summary["compare"]["biggest_first"]
    assert best <= summary["plan"]["stops"] <= best * 1.15


def test_published_results_match_the_code(built):
    _, summary = built
    saved = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    assert saved == json.loads(json.dumps(summary))


def test_page_is_one_file_with_valid_data(built):
    root, _ = built
    page = (root / "docs" / "tool" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"const D=(.*);\n", page).group(1))
    assert len(data["pockets"]) > 100
    nodes = len(data["nodes"]) // 2
    assert all(0 <= p[5] < nodes for p in data["pockets"])
    assert all(0 <= e[0] < nodes and 0 <= e[1] < nodes for e in data["edges"])
    assert not re.search(r"<(script|link(?! rel=\"canonical\")|img)[^>]+(src|href)=", page)
    assert "OpenStreetMap" in page


def test_missing_data_gives_a_clean_error(tmp_path):
    shutil.copy(ROOT / "config.yml", tmp_path)
    assert main_with(tmp_path) == 1


def main_with(root):
    import sys

    old, sys.argv = sys.argv, ["firstusers", "run", "--root", str(root)]
    try:
        return main()
    finally:
        sys.argv = old
