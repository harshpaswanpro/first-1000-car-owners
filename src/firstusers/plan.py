"""Decide which pockets to visit, and how long 1,000 users would take under different guesses."""

import random
from functools import cache

import pandas as pd

from .roads import Network, km


def capacity(stall: dict) -> int:
    """Bills one stall can check before it closes."""
    return int(stall["people"] * stall["hours"] * 60 // stall["minutes_per_bill"])


def users_from(cars: float, stall: dict, owners: dict) -> float:
    """Expected sign-ups from one stop. Queues are cut off at what the stall can check."""
    bills = min(cars * owners["turnout"], capacity(stall))
    return bills * owners["join"] * (1 + owners["referral"])


def cars_in(floors, homes: dict):
    return floors * homes["flats_per_floor"] * homes["cars_per_flat"]


class Planner:
    """Pick weekends one at a time: always the cluster of nearby pockets expected to bring the most users."""

    def __init__(self, pockets: pd.DataFrame, network: Network, start: tuple):
        self.pockets = pockets.reset_index(drop=True)
        self.network = network
        self.nodes = [network.nearest((r.lon, r.lat)) for r in self.pockets.itertuples()]
        self.start = network.nearest(tuple(start))
        self.from_node = cache(network.distances)

    def near(self, usable: list[int], limit: float) -> dict[int, list[int]]:
        spots = [(r.lon, r.lat) for r in self.pockets.itertuples()]
        out = {}
        for i in usable:
            roads = self.from_node(self.nodes[i])
            # Straight-line distance also has to fit, so two pockets on one junction are not "0 km" apart by mistake.
            out[i] = [j for j in usable if km(spots[i], spots[j]) <= limit and roads[self.nodes[j]] <= limit]
        return out

    def plan(self, cfg: dict) -> pd.DataFrame:
        cars = cars_in(self.pockets["floors"], cfg["homes"])
        users = cars.map(lambda c: users_from(c, cfg["stall"], cfg["owners"]))
        usable = [i for i in self.pockets.index if cars[i] >= cfg["homes"]["smallest_pocket_cars"]]
        # Ties are common, because every big pocket fills the stall. More cars wins, then position in the file.
        usable.sort(key=lambda i: (-users[i], -cars[i], i))
        near = self.near(usable, cfg["stall"]["day_trip_km"])
        left, rows, total, weekend, at = set(usable), [], 0.0, 0, self.start
        while left and total < cfg["goal"]:
            weekend += 1
            trips = [[j for j in near[i] if j in left][: cfg["stall"]["per_weekend"]] for i in usable if i in left]
            trip = max(trips, key=lambda t: (round(sum(users[j] for j in t), 6), sum(cars[j] for j in t)))
            left -= set(trip)
            while trip and total < cfg["goal"]:
                here = self.from_node(at)
                i = min(trip, key=lambda t: (here[self.nodes[t]], t))
                trip.remove(i)
                total += users[i]
                rows.append(
                    {"weekend": weekend, "stop": len(rows) + 1, **self.pockets.loc[i].to_dict(),
                     "cars": round(cars[i]), "drive_km": round(here[self.nodes[i]], 1),
                     "users": round(users[i], 1), "total_users": round(total, 1)}
                )
                at = self.nodes[i]
        return pd.DataFrame(rows)


def stops_needed(users: list[float], goal: float) -> int | None:
    total = 0.0
    for n, u in enumerate(users, 1):
        total += u
        if total >= goal:
            return n
    return None


def compare(pockets: pd.DataFrame, cfg: dict, runs: int = 500) -> dict:
    """Stops needed when going biggest-first, against picking usable pockets at random."""
    cars = cars_in(pockets["floors"], cfg["homes"])
    cars = cars[cars >= cfg["homes"]["smallest_pocket_cars"]]
    users = sorted((users_from(c, cfg["stall"], cfg["owners"]) for c in cars), reverse=True)
    rng = random.Random(cfg["simulation"]["seed"])
    tries = [stops_needed(rng.sample(users, len(users)), cfg["goal"]) for _ in range(runs)]
    tries = sorted(t if t is not None else len(users) + 1 for t in tries)
    return {"pockets": len(users), "biggest_first": stops_needed(users, cfg["goal"]), "random": tries[len(tries) // 2]}


def simulate(pockets: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    """Draw every guess from its range and see how many stops 1,000 users takes."""
    sim = cfg["simulation"]
    rng = random.Random(sim["seed"])
    names = ["flats_per_floor", "cars_per_flat", "turnout", "join", "referral", "minutes_per_bill"]
    rows = []
    for _ in range(sim["runs"]):
        draw = {n: rng.uniform(*sim[n]) for n in names}
        homes = {**cfg["homes"], "flats_per_floor": draw["flats_per_floor"], "cars_per_flat": draw["cars_per_flat"]}
        stall = {**cfg["stall"], "minutes_per_bill": draw["minutes_per_bill"]}
        owners = {k: draw[k] for k in ("turnout", "join", "referral")}
        users = sorted((users_from(c, stall, owners) for c in cars_in(pockets["floors"], homes)), reverse=True)
        rows.append({**draw, "stops": stops_needed(users, cfg["goal"])})
    out = pd.DataFrame(rows)
    stops = out["stops"].fillna(float("inf"))
    ranks = out.assign(stops=stops).rank()
    # A run that never reaches the goal counts as endless; None says so in the summary.
    low, middle, high = (stops.quantile(q, interpolation="lower") for q in (0.1, 0.5, 0.9))
    return out, {
        **{k: None if v == float("inf") else int(v) for k, v in {"low": low, "middle": middle, "high": high}.items()},
        "never": round(float(out["stops"].isna().mean()), 3),
        "matters": {n: round(float(ranks[n].corr(ranks["stops"])), 2) for n in names},
    }


def timing(cfg: dict) -> dict:
    """Owners you can help today: those with a service this week, against anyone who has had one before."""
    share = cfg["timing"]["services_per_year"] / 52
    return {"service_this_week": round(share, 4), "one_in": round(1 / share)}
