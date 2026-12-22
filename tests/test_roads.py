import pytest

from firstusers.roads import Network, km, thin

A, B, C, D = (77.60, 12.90), (77.61, 12.90), (77.62, 12.90), (77.61, 12.91)


def test_distance_is_about_right():
    assert km((77.6, 12.9), (77.6, 13.0)) == pytest.approx(11.06, abs=0.05)
    assert km((77.6, 12.9), (77.7, 12.9)) == pytest.approx(10.85, abs=0.05)


def test_thin_keeps_corners_and_drops_straight_points():
    assert thin([(0, 0), (1, 0), (2, 0), (2, 2)], 0.1) == [(0, 0), (2, 0), (2, 2)]


def test_points_along_a_road_are_merged_into_one_stretch():
    net = Network([("road", [A, B, C])])
    assert len(net.points) == 2 and len(net.edges) == 1
    assert net.distances(net.nearest(A))[net.nearest(C)] == pytest.approx(km(A, C), rel=1e-6)


def test_shortest_way_beats_a_detour():
    net = Network([("road", [A, B, C]), ("road", [A, D, C]), ("road", [A, (77.60, 12.89)]), ("road", [C, (77.62, 12.89)])])
    assert net.distances(net.nearest(A))[net.nearest(C)] == pytest.approx(km(A, C), rel=1e-6)


def test_lakes_and_cut_off_roads_are_ignored():
    net = Network([("road", [A, B, C]), ("water", [A, D]), ("road", [(77.7, 13.0), (77.71, 13.0)])])
    assert set(net.points) == {A, C}


def test_highways_are_marked():
    net = Network([("big", [A, B]), ("road", [B, C]), ("road", [B, D])])
    assert sorted(e[4] for e in net.edges) == [False, False, True]


def test_no_roads_is_an_error():
    with pytest.raises(ValueError):
        Network([("water", [A, B])])
