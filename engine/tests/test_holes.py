"""Buracos obrigatorios: O A B P R 8 0 nao podem virar formas cheias."""
import pytest

from embroidery.build import build_pattern
from tests.geo_artworks import W, H, _art, _circulo, _region, _ret


def _P():
    return _art(_region(1, _ret(90, 60, 250, 340), holes=[_ret(150, 95, 225, 185)]))


def _R():
    return _art(
        _region(
            1,
            [[90, 60], [230, 60], [250, 130], [230, 200], [140, 200], [250, 340],
             [190, 340], [130, 210], [90, 210], [90, 60]],
            holes=[_ret(140, 95, 210, 165)],
        )
    )


def _8():
    return _art(
        _region(1, _circulo(200, 130, 70), holes=[_circulo(200, 130, 32)])
        if False
        else _region(
            1,
            _ret(120, 40, 280, 360),
            holes=[_ret(150, 70, 250, 170), _ret(150, 200, 250, 330)],
        )
    )


def _0():
    return _art(_region(1, _circulo(200, 200, 130), holes=[_circulo(200, 200, 80)]))


CASOS = {"P": _P(), "R": _R(), "8": _8(), "0": _0()}


@pytest.mark.parametrize("letra,art", list(CASOS.items()))
def test_letra_preserva_buraco(letra, art):
    out = build_pattern(art, 80.0, 80.0, fabric="algodao", style="automatico", processed_checksum="hole:" + letra)
    holes = sum(o["analysis"]["hole_count"] for o in out["pattern"]["objects"])
    assert holes >= 1, f"{letra} perdeu o buraco"
    # a geometria serializada precisa manter holes_mm
    geo = out["pattern"]["objects"][0]["geometry"]
    tem = geo.get("holes_mm") or any(p.get("holes_mm") for p in geo.get("polygons", []))
    assert tem


def test_O_e_0_da_geo_artworks_tem_buraco():
    from tests.geo_artworks import ARTWORKS

    for nome in ("08_letra_O", "04_anel"):
        out = build_pattern(
            ARTWORKS[nome], 80.0, 80.0, fabric="algodao", style="automatico",
            processed_checksum="x:" + nome,
        )
        assert sum(o["analysis"]["hole_count"] for o in out["pattern"]["objects"]) >= 1
