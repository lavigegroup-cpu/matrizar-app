import io
import os
import sys

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from tests.make_fixtures import DIR, gerar_todas  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _fixtures():
    gerar_todas()


@pytest.fixture(scope="session")
def fixture_dir():
    return DIR


def carregar_bytes(nome: str) -> bytes:
    with open(os.path.join(DIR, nome), "rb") as fh:
        return fh.read()


@pytest.fixture
def bytes_de():
    return carregar_bytes


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
