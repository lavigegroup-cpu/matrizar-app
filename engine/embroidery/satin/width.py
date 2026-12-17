"""Analise do perfil de largura da coluna satin."""
from __future__ import annotations

from .pairing import SatinPair


def perfil(pares: list[SatinPair]) -> dict:
    ws = [p.width_mm for p in pares if p.width_mm > 0]
    if not ws:
        return {"min": 0.0, "avg": 0.0, "max": 0.0, "median": 0.0}
    xs = sorted(ws)
    return {
        "min": xs[0],
        "avg": sum(xs) / len(xs),
        "max": xs[-1],
        "median": xs[len(xs) // 2],
    }


def avaliar(pares: list[SatinPair], settings) -> list[str]:
    """Retorna warnings de largura (nao bloqueia aqui — o generator decide)."""
    if not pares:
        return ["SATIN_CENTERLINE_INVALID"]
    w = perfil(pares)
    ws = [p.width_mm for p in pares]
    frac_estreita = sum(1 for x in ws if x < settings.min_width_mm) / len(ws)
    out: list[str] = []
    if frac_estreita > 0.25:
        out.append("SATIN_TOO_NARROW")
    if w["max"] > settings.hard_max_width_mm:
        out.append("SATIN_TOO_WIDE")
    return out


def precisa_split(width_mm: float, settings) -> bool:
    return (
        settings.split_enabled
        and width_mm > settings.split_threshold_mm
        and width_mm <= settings.hard_max_width_mm
    )


def detectar_taper(pares: list[SatinPair], settings) -> tuple[bool, bool]:
    """(taper_start, taper_end): largura afunilando para perto de zero numa ponta."""
    if len(pares) < 4:
        return False, False
    limiar = settings.min_width_mm * settings.taper_width_frac
    inicio = pares[0].width_mm < limiar or (
        pares[0].width_mm < pares[2].width_mm * 0.6 and pares[0].width_mm < settings.min_width_mm
    )
    fim = pares[-1].width_mm < limiar or (
        pares[-1].width_mm < pares[-3].width_mm * 0.6 and pares[-1].width_mm < settings.min_width_mm
    )
    return bool(inicio), bool(fim)
