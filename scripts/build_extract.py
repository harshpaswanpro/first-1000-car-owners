"""Pull Bengaluru's car-related places out of the OpenStreetMap file for South India.

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf

Writes data/places.csv (one row per place) and data/roads.csv (main roads and lakes, only for drawing the map).
Needs DuckDB's `spatial` add-on to read the file. The rest of the project does not.
"""

import sys
from pathlib import Path

import duckdb

SOURCE = Path(sys.argv[1]).as_posix()
OUT = Path(__file__).resolve().parents[1] / "data"
SOUTH, WEST, NORTH, EAST = 12.80, 77.42, 13.16, 77.80

KIND = """case
    when tags['shop'] = 'car_repair' then 'garage'
    when tags['shop'] = 'car' then 'showroom'
    when tags['amenity'] = 'car_wash' then 'car_wash'
    when tags['amenity'] = 'fuel' then 'fuel'
    when tags['amenity'] = 'vehicle_inspection' or tags['name'] ilike '%emission test%' then 'puc'
    when tags['building'] = 'apartments' or tags['residential'] in ('apartments', 'gated')
         or (tags['landuse'] = 'residential' and tags['name'] is not null) then 'homes'
    when tags['shop'] = 'mall' then 'mall'
end"""

# Work is kept on disk next to the source file, so a stopped run carries on where it left off.
con = duckdb.connect(str(Path(sys.argv[1]).with_suffix(".work.duckdb")))
con.execute("load spatial")
con.execute("set memory_limit = '1500MB'")
con.execute("set threads = 4")
con.execute("set preserve_insertion_order = false")
con.execute(f"""create table if not exists nodes as select id, lat, lon from st_readosm('{SOURCE}')
                where kind = 'node' and lat between {SOUTH} and {NORTH} and lon between {WEST} and {EAST}""")
print("nodes done", flush=True)
con.execute(f"""create table if not exists things as
    select kind::varchar as type, id, lat, lon, refs, tags, {KIND} as place,
           tags['highway'] as road, tags['natural'] = 'water' as water
    from st_readosm('{SOURCE}')
    where tags is not null and kind in ('node', 'way')
      and (kind = 'way' or (lat between {SOUTH} and {NORTH} and lon between {WEST} and {EAST}))
      and ({KIND} is not null
           or (kind = 'way' and (tags['highway'] in ('motorway', 'trunk', 'primary', 'secondary') or tags['natural'] = 'water')))""")
print("places and roads done", flush=True)
con.execute("""create temp table points as
    select t.id, u.i, n.lat, n.lon from things t, unnest(range(1, len(t.refs) + 1)) u(i)
    join nodes n on n.id = t.refs[u.i] where t.type = 'way'""")
con.execute("""create temp table places as
    select type, t.id, place as kind, coalesce(tags['name:en'], tags['name']) as name, tags['brand'] as brand,
           try_cast(tags['building:flats'] as integer) as flats, try_cast(tags['building:levels'] as integer) as levels,
           round(coalesce(t.lat, w.lat), 5) as lat, round(coalesce(t.lon, w.lon), 5) as lon
    from things t left join (select id, avg(lat) lat, avg(lon) lon from points group by 1) w on t.type = 'way' and w.id = t.id
    where place is not null and coalesce(t.lat, w.lat) is not null""")
con.execute(f"copy (from places order by kind, lat, lon, id) to '{(OUT / 'places.csv').as_posix()}' (header)")
con.execute(f"""copy (select t.id, case when t.water then 'water' when t.road in ('motorway', 'trunk') then 'big' else 'road' end as kind,
    string_agg(round(p.lon, 4) || ' ' || round(p.lat, 4), ',' order by p.i) as line
    from things t join points p using (id) where t.type = 'way' and t.place is null
    group by all having count(*) > 1 order by 2, 1) to '{(OUT / 'roads.csv').as_posix()}' (header)""")
for row in con.execute("select kind, count(*), count(name), count(flats), count(levels) from places group by 1 order by 1").fetchall():
    print(*row)
