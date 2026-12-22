"""Read the places file, check it, and group apartment blocks into pockets about 550 m wide."""

import re
from pathlib import Path

import pandas as pd

KINDS = {"garage", "showroom", "car_wash", "fuel", "puc", "homes", "mall"}
CELL = 0.005  # degrees: about 550 m in Bengaluru
# "Tower F" or "Block 3" says nothing to someone reading a stop list.
GENERIC = re.compile(r"^((tower|block|wing|building|phase)\b.*|[a-z]?-?\d*[a-z]?)$", re.I)


# Hostels and low-income housing have flats but few cars.
FEW_CARS = re.compile(r"\b(?:pg|co-?living|hostel|ews|slum|quarters|student|paying guest)\b", re.I)


NAME_WITHIN_KM = 0.4


def useful_name(name) -> bool:
    return isinstance(name, str) and not GENERIC.match(name.strip()) and not FEW_CARS.search(name)


class DataError(ValueError):
    """The input file is not safe to plan from."""


def load_places(path: Path) -> pd.DataFrame:
    places = pd.read_csv(path)
    needed = {"type", "id", "kind", "name", "flats", "levels", "lat", "lon"}
    if missing := needed - set(places.columns):
        raise DataError(f"{path.name} is missing columns: {sorted(missing)}")
    problems = []
    if places.duplicated(["type", "id"]).any():
        problems.append("the same map object appears twice")
    if unknown := set(places["kind"]) - KINDS:
        problems.append(f"unknown kinds: {sorted(unknown)}")
    if not (places["lat"].between(12.7, 13.3) & places["lon"].between(77.3, 77.9)).all():
        problems.append("places outside Bengaluru")
    if (places["kind"] == "homes").sum() == 0:
        problems.append("no homes")
    if problems:
        raise DataError("; ".join(problems))
    return places


def make_pockets(places: pd.DataFrame, homes_cfg: dict) -> pd.DataFrame:
    """One row per pocket, with the floors of its tall blocks added up.

    Blocks with no mapped height are left out rather than guessed, so pockets are undercounted, never invented.
    """
    homes = places[places["kind"] == "homes"].copy()
    named_homes = homes[homes["name"].map(useful_name)]
    homes = homes[homes["levels"].between(homes_cfg["min_floors"], 60)]
    homes = homes[~homes["name"].fillna("").str.contains(FEW_CARS)]
    homes["floors"] = homes["levels"]
    homes["row"] = (homes["lat"] / CELL).round().astype(int)
    homes["col"] = (homes["lon"] / CELL).round().astype(int)
    out = []
    for (row, col), group in homes.groupby(["row", "col"], sort=True):
        weight = group["floors"]
        named = group[group["name"].map(useful_name)]
        names = named.sort_values(["floors", "name"], ascending=[False, True])["name"].drop_duplicates().head(3)
        lat, lon = (group["lat"] * weight).sum() / weight.sum(), (group["lon"] * weight).sum() / weight.sum()
        if names.empty:
            away = ((named_homes["lat"] - lat) * 110.57) ** 2 + ((named_homes["lon"] - lon) * 108.47) ** 2
            if len(away) and away.min() <= NAME_WITHIN_KM**2:
                names = pd.Series(["Near " + named_homes.loc[away.idxmin(), "name"].strip()])
        out.append(
            {
                "pocket": f"{row}-{col}",
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "blocks": len(group),
                "floors": int(weight.sum()),
                "names": " · ".join(names),
            }
        )
    return pd.DataFrame(out)


def flats_per_floor_evidence(places: pd.DataFrame, min_floors: int) -> dict:
    both = places[(places["kind"] == "homes") & (places["flats"] > 0) & (places["levels"] >= min_floors)]
    ratio = both["flats"] / both["levels"]
    return {
        "blocks": len(both),
        "low": round(float(ratio.quantile(0.25)), 1),
        "middle": round(float(ratio.median()), 1),
        "high": round(float(ratio.quantile(0.75)), 1),
    }
