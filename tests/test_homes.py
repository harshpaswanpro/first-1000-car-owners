import pandas as pd
import pytest

from firstusers import homes


def row(i, **kw):
    base = {"type": "way", "id": i, "kind": "homes", "name": None, "brand": None, "flats": None, "levels": 10}
    return {**base, "lat": 12.95, "lon": 77.70, **kw}


def write(tmp_path, rows):
    path = tmp_path / "places.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_only_tall_blocks_with_a_known_height_count(cfg):
    places = pd.DataFrame([row(1, levels=8), row(2, levels=7), row(3, levels=None), row(4, levels=99), row(5, levels=20)])
    pockets = homes.make_pockets(places, cfg["homes"])
    assert pockets["floors"].tolist() == [28]
    assert pockets["blocks"].tolist() == [2]


@pytest.mark.parametrize("name", ["Bluebell PG", "SS Co-Living", "EWS Quarters", "Boys Hostel", "Karnataka Slum Board Block"])
def test_homes_with_few_cars_are_left_out(cfg, name):
    places = pd.DataFrame([row(1, name=name), row(2, name="Lake View")])
    assert homes.make_pockets(places, cfg["homes"])["blocks"].tolist() == [1]


def test_words_that_only_contain_pg_or_ews_stay(cfg):
    places = pd.DataFrame([row(1, name="Mews Upgrade Heights")])
    assert len(homes.make_pockets(places, cfg["homes"])) == 1


def test_tower_letters_are_not_used_as_names(cfg):
    places = pd.DataFrame([row(1, name="Tower F"), row(2, name="G-1"), row(3, name="Lake View")])
    assert homes.make_pockets(places, cfg["homes"])["names"].tolist() == ["Lake View"]


def test_unnamed_towers_borrow_a_close_name_but_not_a_far_one(cfg):
    close = pd.DataFrame([row(1), row(2, name="Green Park", levels=3, lat=12.952)])
    assert homes.make_pockets(close, cfg["homes"])["names"].tolist() == ["Near Green Park"]
    far = pd.DataFrame([row(1), row(2, name="Green Park", levels=3, lat=12.98)])
    assert homes.make_pockets(far, cfg["homes"])["names"].tolist() == [""]


def test_bad_files_are_refused(tmp_path):
    with pytest.raises(homes.DataError, match="twice"):
        homes.load_places(write(tmp_path, [row(1), row(1)]))
    with pytest.raises(homes.DataError, match="outside"):
        homes.load_places(write(tmp_path, [row(1, lat=28.6)]))
    with pytest.raises(homes.DataError, match="unknown kinds"):
        homes.load_places(write(tmp_path, [row(1), row(2, kind="zoo")]))
    with pytest.raises(homes.DataError, match="no homes"):
        homes.load_places(write(tmp_path, [row(1, kind="fuel")]))
    with pytest.raises(homes.DataError, match="missing columns"):
        homes.load_places(write(tmp_path, [{"id": 1}]))
