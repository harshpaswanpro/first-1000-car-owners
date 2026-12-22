import pandas as pd
import pytest

from firstusers import plan
from firstusers.roads import Network

STREET = [(round(77.50 + i * 0.01, 2), 12.95) for i in range(21)]


@pytest.fixture
def network():
    side = [("road", [p, (p[0], 12.951)]) for p in STREET]
    return Network([("road", STREET), *side])


def pockets(*spots):
    return pd.DataFrame([{"pocket": str(i), "lat": 12.95, "lon": lon, "blocks": 1, "floors": f, "names": str(i)}
                         for i, (lon, f) in enumerate(spots)])


def test_a_full_stall_cuts_the_queue(cfg):
    assert plan.capacity(cfg["stall"]) == 36
    small = plan.users_from(500, cfg["stall"], cfg["owners"])
    assert small == pytest.approx(500 * 0.04 * 0.7 * 1.3)
    assert plan.users_from(5000, cfg["stall"], cfg["owners"]) == plan.users_from(900, cfg["stall"], cfg["owners"])


def test_a_weekend_is_chosen_for_all_its_stops_together(cfg, network):
    # One bigger pocket alone in the west, three slightly smaller ones together in the east.
    p = pockets((77.51, 300), (77.66, 250), (77.67, 250), (77.68, 250))
    route = plan.Planner(p, network, (77.50, 12.95)).plan(cfg)
    assert route.loc[route["weekend"] == 1, "pocket"].tolist() == ["1", "2", "3"]
    assert route.loc[route["weekend"] == 2, "pocket"].tolist() == ["0"]


def test_stops_in_a_weekend_stay_close_and_are_never_repeated(cfg, network):
    p = pockets(*[(77.50 + i * 0.01, 200 + i) for i in range(20)])
    route = plan.Planner(p, network, (77.50, 12.95)).plan(cfg)
    assert route["pocket"].is_unique
    assert route.groupby("weekend").size().max() <= cfg["stall"]["per_weekend"]
    assert (route.groupby("weekend")["lon"].agg(lambda s: s.max() - s.min()) <= 0.12).all()


def test_the_plan_stops_at_the_goal_and_skips_tiny_pockets(cfg, network):
    cfg["goal"] = 20
    p = pockets((77.51, 400), (77.52, 400), (77.53, 10))
    route = plan.Planner(p, network, (77.50, 12.95)).plan(cfg)
    assert len(route) == 1
    cfg["goal"] = 10_000
    assert "2" not in plan.Planner(p, network, (77.50, 12.95)).plan(cfg)["pocket"].tolist()


def test_stops_needed():
    assert plan.stops_needed([5, 5, 5], 10) == 2
    assert plan.stops_needed([5, 5], 11) is None


def test_random_order_never_beats_biggest_first(cfg):
    p = pockets(*[(77.5, 60 + 7 * i) for i in range(120)])
    result = plan.compare(p, cfg, runs=50)
    assert result["biggest_first"] <= result["random"]


def test_simulation_repeats_and_higher_turnout_means_fewer_stops(cfg):
    cfg["simulation"]["runs"] = 200
    p = pockets(*[(77.5, 100 + 5 * i) for i in range(150)])
    a, spread = plan.simulate(p, cfg)
    b, _ = plan.simulate(p, cfg)
    pd.testing.assert_frame_equal(a, b)
    assert spread["matters"]["turnout"] < 0 < spread["matters"]["minutes_per_bill"]
    assert spread["low"] <= spread["middle"]


def test_an_unreachable_goal_is_reported_as_none(cfg):
    cfg["simulation"]["runs"] = 20
    _, spread = plan.simulate(pockets((77.5, 100)), cfg)
    assert spread["never"] == 1 and spread["middle"] is None


def test_timing(cfg):
    assert plan.timing(cfg) == {"service_this_week": 0.025, "one_in": 40}
