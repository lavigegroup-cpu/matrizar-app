"""Reader DST independente (NAO usa pyembroidery) — para verificar o arquivo gerado.

Formato: 512 bytes de header ASCII + N registros de 3 bytes. Cada registro codifica
(dx, dy) em passos de 1 unidade DST (0.1 mm) usando o esquema de bits classico Tajima.
"""
from __future__ import annotations

from .constants import DST_HEADER_SIZE, DST_RECORD_SIZE


class DSTFormatError(ValueError):
    pass


def parse_header(raw: bytes) -> dict:
    if len(raw) < DST_HEADER_SIZE:
        raise DSTFormatError("header_curto")
    txt = raw[:DST_HEADER_SIZE].split(b"\x1a")[0].decode("latin-1", "replace")
    campos: dict[str, str] = {}
    for linha in txt.replace("\r", "\n").split("\n"):
        linha = linha.strip()
        if ":" in linha:
            k, v = linha.split(":", 1)
            campos[k.strip()] = v.strip()
    return campos


def _decode_record(b0: int, b1: int, b2: int) -> tuple[int, int, str]:
    dx = dy = 0
    if b0 & 0x01: dx += 1
    if b0 & 0x02: dx -= 1
    if b0 & 0x04: dx += 9
    if b0 & 0x08: dx -= 9
    if b0 & 0x80: dy += 1
    if b0 & 0x40: dy -= 1
    if b0 & 0x20: dy += 9
    if b0 & 0x10: dy -= 9
    if b1 & 0x01: dx += 3
    if b1 & 0x02: dx -= 3
    if b1 & 0x04: dx += 27
    if b1 & 0x08: dx -= 27
    if b1 & 0x80: dy += 3
    if b1 & 0x40: dy -= 3
    if b1 & 0x20: dy += 27
    if b1 & 0x10: dy -= 27
    if b2 & 0x04: dx += 81
    if b2 & 0x08: dx -= 81
    if b2 & 0x20: dy += 81
    if b2 & 0x10: dy -= 81

    flag = b2 & 0xC3
    if b2 == 0xF3:
        kind = "END"
    elif flag == 0xC3:
        kind = "COLOR_CHANGE"
    elif flag == 0x83:
        kind = "JUMP"
    else:
        kind = "STITCH"
    return dx, dy, kind


def read_dst_bytes(raw: bytes) -> dict:
    """Retorna dict com header, records decodificados e stitches absolutos (unidades DST)."""
    if len(raw) < DST_HEADER_SIZE:
        raise DSTFormatError("arquivo_curto")
    header = parse_header(raw)
    corpo = raw[DST_HEADER_SIZE:]
    if len(corpo) % DST_RECORD_SIZE != 0:
        raise DSTFormatError("corpo_nao_multiplo_de_3")

    records: list[dict] = []
    stitches: list[tuple[int, int, str]] = []
    x = y = 0
    tem_end = False
    for i in range(0, len(corpo), DST_RECORD_SIZE):
        b0, b1, b2 = corpo[i], corpo[i + 1], corpo[i + 2]
        dx, dy, kind = _decode_record(b0, b1, b2)
        if kind == "END":
            tem_end = True
            records.append({"kind": "END", "dx": 0, "dy": 0})
            break
        x += dx
        y += dy
        records.append({"kind": kind, "dx": dx, "dy": dy})
        stitches.append((x, y, kind))

    return {
        "header": header,
        "records": records,
        "stitches_units": stitches,      # (x, y, kind) absolutos em unidades DST
        "record_count": len(records),
        "has_end": tem_end,
        "byte_length": len(raw),
        "header_ok": len(raw) >= DST_HEADER_SIZE,
        "body_multiple_of_3": len(corpo) % DST_RECORD_SIZE == 0,
    }
