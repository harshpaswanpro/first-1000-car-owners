# Data

`places.csv` and `roads.csv` are extracts of OpenStreetMap for Bengaluru, downloaded from
[Geofabrik](https://download.geofabrik.de/asia/india/southern-zone.html) on 22 December 2026.

© OpenStreetMap contributors. This data is available under the
[Open Database Licence (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), not the MIT licence of the code.

To rebuild both files (needs `pip install -e ".[extract]"` and DuckDB's `spatial` add-on):

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf

| File | One row is | Main columns |
|---|---|---|
| `places.csv` | an apartment block or named housing area, fuel station, showroom, garage, car wash, mall or emission test centre | `kind`, `name`, `flats`, `levels`, `lat`, `lon` |
| `roads.csv` | a main road or a lake outline | `kind`, `line` (longitude and latitude pairs) |

Map coverage is uneven. Only 153 garages are mapped, which is far too few for this city, so garages are never counted in the plan.
