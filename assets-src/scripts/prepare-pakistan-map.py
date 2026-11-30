"""Refresh map geometry from Natural Earth 5.1.2.

uv run --no-project --with shapely==2.1.2 python assets-src/scripts/prepare-pakistan-map.py
"""
import json
from concurrent.futures import ThreadPoolExecutor
from math import cos, radians
from pathlib import Path
from subprocess import check_output

from shapely import coverage_is_valid, coverage_simplify, orient_polygons, union_all
from shapely.geometry import LineString, Point, shape
from shapely.ops import transform


NATURAL_EARTH = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson"
REGIONS = {
    "Punjab": ("PK-PB",), "Sindh": ("PK-SD",), "KhyberPakhtunkhwa": ("PK-KP", "PK-TA"),
    "Balochistan": ("PK-BA",), "GilgitBaltistan": ("PK-GB",), "AzadKashmir": ("PK-JK",),
    "Islamabad": ("PK-IS",),
}
# Longitude, latitude. Port Qasim uses the port's onshore authority facility.
CITIES = {
    "Karachi": (67.0011, 24.8607), "PortQasim": (67.34830, 24.77586),
    "Nooriabad": (67.7996, 25.1750), "Lahore": (74.3587, 31.5204),
    "Islamabad_City": (73.0479, 33.6844), "Faisalabad": (73.0791, 31.4180),
    "Multan": (71.5249, 30.1575), "Peshawar": (71.5249, 34.0151),
    "Quetta": (66.9750, 30.1798), "Rawalpindi": (73.0479, 33.5651),
}


def features(dataset):
    return json.loads(check_output([
        "curl", "-fsSL", "--compressed", "--retry", "2", "--retry-all-errors", "--max-time", "150",
        f"{NATURAL_EARTH}/ne_10m_{dataset}.geojson",
    ]))["features"]


def project(lon, lat):
    return (lon - 69.64) * cos(radians(30.4)) / 13.85, (lat - 30.46) / 13.85


def parts(geometry, kind):
    if geometry.is_empty:
        return []
    if geometry.geom_type == kind:
        return [geometry]
    return [part for child in getattr(geometry, "geoms", ()) for part in parts(child, kind)]


def coords(points):
    return [[round(x, 6), round(y, 6)] for x, y in points]


def main():
    with ThreadPoolExecutor(max_workers=2) as pool:
        admin = pool.submit(features, "admin_1_states_provinces")
        hydro = pool.submit(features, "rivers_lake_centerlines")
    shapes = {
        feat["properties"]["iso_3166_2"]: transform(project, shape(feat["geometry"]))
        for feat in admin.result() if feat["properties"]["adm0_a3"] == "PAK"
    }
    provinces = [union_all([shapes[code] for code in codes]) for codes in REGIONS.values()]
    assert coverage_is_valid(provinces)
    provinces = coverage_simplify(provinces, .0022)
    rivers = [
        transform(project, LineString(line))
        for feat in hydro.result() if feat["properties"].get("name") == "Indus"
        for line in feat["geometry"]["coordinates"]
    ]
    indus = union_all(rivers).simplify(.0007)
    result = {}
    for name, province in zip(REGIONS, provinces):
        footprint = orient_polygons(province.buffer(-.0016, quad_segs=2).simplify(.00032))
        assert footprint.is_valid and not footprint.is_empty
        result[name] = {
            "polygons": [
                [coords(ring.coords[:-1]) for ring in [poly.exterior, *poly.interiors]]
                for poly in parts(footprint, "Polygon") if poly.area > .000004
            ],
            "cities": {
                city: coords([project(*location)])[0] for city, location in CITIES.items()
                if footprint.contains(Point(project(*location)))
            },
            "river": [
                coords(line.segmentize(.0034).coords)
                for line in parts(indus.intersection(footprint.buffer(-.004)), "LineString")
                if line.length > .012
            ],
        }
    found = {city for region in result.values() for city in region["cities"]}
    assert found == set(CITIES), f"Cities outside simplified land: {set(CITIES) - found}"
    output = Path(__file__).resolve().parents[1] / "pakistan-map-geometry.json"
    output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
