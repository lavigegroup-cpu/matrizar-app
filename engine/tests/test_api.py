import io

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from tests.conftest import carregar_bytes

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["engine_version"] == "image-v1"


def test_process_ok():
    r = client.post(
        "/process",
        files={"file": ("logo.png", carregar_bytes("05_logo_2_cores.png"), "image/png")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["complexity"] in ("simple", "medium", "complex", "photo_like")
    assert len(body["palette"]) >= 1


def test_process_rejeita_tipo():
    r = client.post("/process", files={"file": ("a.txt", b"nao sou imagem", "text/plain")})
    assert r.status_code == 415


def test_process_rejeita_gif_extensao():
    r = client.post("/process", files={"file": ("a.gif", b"GIF89a", "image/gif")})
    assert r.status_code == 415


def test_process_rejeita_corrompido():
    r = client.post("/process", files={"file": ("a.png", b"\x89PNG\r\n corrompido", "image/png")})
    assert r.status_code == 422


def test_process_parametros():
    r = client.post(
        "/process",
        files={"file": ("f.png", carregar_bytes("03_flor_3_cores.png"), "image/png")},
        data={"remove_background": "true", "target_colors": "3", "simplification": "forte"},
    )
    assert r.status_code == 200
    assert len(r.json()["palette"]) <= 3
    assert r.json()["simplification_level"] == "forte"
