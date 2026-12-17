from fastapi.testclient import TestClient

from app.main import app
from tests.geo_artworks import ARTWORKS

client = TestClient(app)


def test_health_traz_as_duas_versoes():
    j = client.get("/health").json()
    assert j["image_engine_version"] == "image-v1"
    assert j["embroidery_engine_version"] == "embroidery-v9-pes-jef"


def test_build_pattern_ok():
    r = client.post(
        "/build-pattern",
        json={
            "processed_artwork": ARTWORKS["08_letra_O"],
            "width_mm": 90.0,
            "height_mm": 90.0,
            "fabric": "algodao",
            "style": "automatico",
            "processed_checksum": "api-test",
            "hoop_mm": [130, 180],
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["embroidery_engine_version"] == "embroidery-v9-pes-jef"
    assert body["pattern"]["schema_version"] == 1
    assert body["hoop"]["fits"] is True
    assert sum(o["analysis"]["hole_count"] for o in body["pattern"]["objects"]) >= 1


def test_build_pattern_dimensoes_invalidas():
    r = client.post(
        "/build-pattern",
        json={"processed_artwork": ARTWORKS["03_circulo"], "width_mm": 0, "height_mm": 10},
    )
    assert r.status_code == 422


def test_build_pattern_artwork_vazio():
    r = client.post(
        "/build-pattern",
        json={"processed_artwork": {"width_px": 0, "height_px": 0, "regions": []},
              "width_mm": 50, "height_mm": 50},
    )
    assert r.status_code == 422
