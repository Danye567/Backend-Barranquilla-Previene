from app.core.dependencies import get_current_user


def test_health_and_existing_schema(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_public_geojson_contains_aggregates_only(api_client):
    response = api_client.get("/api/publico/zonas")

    assert response.status_code == 200
    geojson = response.json()
    assert geojson["type"] == "FeatureCollection"
    zones = [f for f in geojson["features"] if f["properties"]["elemento"] == "zona"]
    rivers = [f for f in geojson["features"] if f["properties"]["elemento"] == "cauce"]
    assert len({feature["properties"]["id_zona"] for feature in zones}) == 14
    assert all(feature["geometry"]["type"] == "Polygon" for feature in zones)
    assert rivers and all(set(f["properties"]) == {"id_zona", "elemento"} for f in rivers)

    personal_fields = {
        "id_inmueble",
        "id_hogar",
        "direccion_aprox",
        "telefono_enmascarado",
        "acepta_notificaciones",
    }
    for feature in geojson["features"]:
        assert personal_fields.isdisjoint(feature["properties"])
    for feature in zones:
        props = feature["properties"]
        for field in ("total_inmuebles", "total_personas", "total_criticos", "total_altos"):
            assert isinstance(props[field], int)
        assert "orden" in props and "medida" in props
    assert isinstance(geojson["meta"]["riesgo_calculado"], bool)


def test_public_neighborhoods_hide_small_counts(api_client):
    response = api_client.get("/api/publico/barrios")

    assert response.status_code == 200
    body = response.json()
    minimum = body["meta"]["minimo_publico"]
    assert body["data"]
    for row in body["data"]:
        assert set(row) == {
            "barrio", "localidad", "zonas", "total_inmuebles",
            "total_alto_o_critico", "pct_alto_o_critico",
        }
        high = row["total_alto_o_critico"]
        assert high is None or high == 0 or high >= minimum
        if high is None:
            assert row["pct_alto_o_critico"] is None


def test_private_endpoints_require_login(api_client):
    for path in (
        "/api/inmuebles",
        "/api/hogares",
        "/api/hogares/consentimiento-por-zona",
        "/api/usuarios",
        "/api/alertas",
        "/api/indicadores",
        "/api/mapa",
    ):
        response = api_client.get(path)
        assert response.status_code == 401, (path, response.text)

def test_office_read_routes_work_against_existing_database(api_client):
    app = api_client.app
    app.dependency_overrides[get_current_user] = lambda: {
        "id_usuario": 1,
        "nombre": "Prueba",
        "usuario": "oficina_test",
        "rol": "oficina",
        "activo": 1,
    }
    try:
        paths = (
            "/api/usuarios",
            "/api/inmuebles?page_size=5",
            "/api/hogares?page_size=5",
            "/api/hogares/consentimiento-por-zona",
            "/api/zonas",
            "/api/eventos",
            "/api/alertas",
            "/api/plan",
            "/api/visitas",
            "/api/historial",
            "/api/indicadores",
            "/api/dashboard",
            "/api/riesgos",
            "/api/resultados.csv",
            "/api/mapa",
        )
        for path in paths:
            response = api_client.get(path)
            assert response.status_code == 200, (path, response.text[:300])
        assert api_client.get("/api/mis-visitas/999999").status_code == 403
        consent = api_client.get("/api/hogares/consentimiento-por-zona")
        assert consent.status_code == 200
        assert all(
            set(row) == {"id_zona", "hogares_consentidos"}
            and isinstance(row["hogares_consentidos"], int)
            for row in consent.json()["data"]
        )
    finally:
        app.dependency_overrides.clear()


def test_field_role_sees_only_own_visit_routes(api_client):
    app = api_client.app
    app.dependency_overrides[get_current_user] = lambda: {
        "id_usuario": 1,
        "nombre": "Campo",
        "usuario": "campo_test",
        "rol": "campo",
        "activo": 1,
    }
    try:
        assert api_client.get("/api/mis-visitas").status_code == 200
        assert api_client.get("/api/mis-visitas/999999").status_code == 404
        assert api_client.get("/api/historial").status_code == 200
        assert api_client.get("/api/usuarios").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_approved_risk_calculation_and_plan_simulation_work(api_client, monkeypatch):
    app = api_client.app
    app.dependency_overrides[get_current_user] = lambda: {
        "id_usuario": 1,
        "nombre": "Oficina",
        "usuario": "oficina_test",
        "rol": "oficina",
        "activo": 1,
    }
    monkeypatch.setattr(
        "app.api.v1.riesgos.calculate_and_persist_risks",
        lambda _session, _tables: {
            "total_inmuebles": 910,
            "por_nivel": {"critico": 10, "alto": 20, "medio": 30, "bajo": 850},
            "incompletos": 76,
            "alertas_creadas": 39,
            "usuarios_campo_activos": 0,
            "visitas_por_asignar": 76,
        },
    )
    try:
        risk = api_client.post("/api/riesgos/calcular")
        simulation = api_client.get("/api/plan/simulacion")
        assert risk.status_code == 200
        assert risk.json()["data"]["total_inmuebles"] == 910
        assert risk.json()["data"]["incompletos"] == 76
        assert simulation.status_code == 200, simulation.text[:300]
        data = simulation.json()["data"]
        totals = data["totales"]
        assert len(data["zonas"]) == totals["total_zonas"] == 14
        assert {zone["orden"] for zone in data["zonas"]} == set(range(1, 15))
        assert all(zone["medida"] and zone["justificacion"] for zone in data["zonas"])
        assert totals["criticos_antes"] == sum(z["criticos_antes"] for z in data["zonas"])
        assert totals["criticos_que_bajan"] == (
            totals["criticos_antes"] - totals["criticos_despues"]
        )
        assert totals["personas_despues"] <= totals["personas_antes"]
    finally:
        app.dependency_overrides.clear()
