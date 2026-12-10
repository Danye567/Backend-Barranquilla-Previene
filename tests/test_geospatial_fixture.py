import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "database" / "datos"
LOCALIDAD_CAMPO_ALEGRE = "Norte-Centro Hist\u00f3rico"


def _point_in_ring(point: tuple[float, float], ring: list[list[float]]) -> bool:
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def _inside_boundary(point: tuple[float, float], geometry: dict) -> bool:
    for polygon in geometry["coordinates"]:
        rings = polygon
        if _point_in_ring(point, rings[0]) and not any(
            _point_in_ring(point, hole) for hole in rings[1:]
        ):
            return True
    return False


def _rings(coordinates):
    if (
        isinstance(coordinates, list)
        and coordinates
        and isinstance(coordinates[0], list)
        and coordinates[0]
        and isinstance(coordinates[0][0], (int, float))
    ):
        yield coordinates
        return
    for child in coordinates:
        yield from _rings(child)


def test_campo_alegre_synthetic_points_and_zone_fit_official_pot_boundary():
    boundary_data = json.loads((DATA / "barrios_barranquilla_pot.geojson").read_text(encoding="utf-8"))
    boundary = boundary_data["features"][0]["geometry"]

    with (DATA / "inmuebles.csv").open(encoding="utf-8", newline="") as source:
        properties = [
            row
            for row in csv.DictReader(source)
            if row["barrio"].strip().casefold() == "campo alegre"
        ]
    assert len(properties) == 70
    assert {row["localidad"] for row in properties} == {LOCALIDAD_CAMPO_ALEGRE}
    for row in properties:
        assert _inside_boundary((float(row["longitud"]), float(row["latitud"])), boundary)

    with (DATA / "eventos_historicos.csv").open(encoding="utf-8", newline="") as source:
        events = [
            row
            for row in csv.DictReader(source)
            if row["id_zona"] == "ZD-01" and row["barrio"].strip().casefold() == "campo alegre"
        ]
    assert len(events) == 10
    for row in events:
        assert _inside_boundary((float(row["longitud"]), float(row["latitud"])), boundary)

    geo = json.loads((DATA / "zonas_amenaza.geojson").read_text(encoding="utf-8"))
    zones = [
        feature
        for feature in geo["features"]
        if feature["properties"].get("id_zona") == "ZD-01"
        and feature["properties"].get("elemento") == "zona"
    ]
    assert len(zones) == 2
    for feature in zones:
        assert feature["properties"]["localidad"] == LOCALIDAD_CAMPO_ALEGRE
        for ring in _rings(feature["geometry"]["coordinates"]):
            for point in ring:
                assert _inside_boundary((point[0], point[1]), boundary)
            for start, end in zip(ring, ring[1:]):
                for step in range(1, 10):
                    fraction = step / 10
                    point = (
                        start[0] * (1 - fraction) + end[0] * fraction,
                        start[1] * (1 - fraction) + end[1] * fraction,
                    )
                    assert _inside_boundary(point, boundary)


def test_campo_alegre_zone_geometry_matches_frontend_copy():
    backend_geo = json.loads((DATA / "zonas_amenaza.geojson").read_text(encoding="utf-8"))
    frontend_geo_path = (
        ROOT.parent
        / "Frontend-Barranquilla-Previene"
        / "BARRANQUILLA-PREVIENE"
        / "frontend"
        / "src"
        / "modules"
        / "dashboard"
        / "pages"
        / "data"
        / "zonas_amenaza.geojson"
    )
    frontend_geo = json.loads(frontend_geo_path.read_text(encoding="utf-8"))

    def campo_alegre_zones(geo):
        return [
            (feature["geometry"], feature["properties"])
            for feature in geo["features"]
            if feature["properties"].get("id_zona") == "ZD-01"
            and feature["properties"].get("elemento") == "zona"
        ]

    assert campo_alegre_zones(backend_geo) == campo_alegre_zones(frontend_geo)
