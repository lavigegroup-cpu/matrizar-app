"""Leitura/checagem do header DST (512 bytes). O writer e o pyembroidery;
aqui so validamos o que ele escreveu contra as metricas esperadas.
"""
from __future__ import annotations


def _int(campos: dict, chave: str):
    v = campos.get(chave, "").strip().replace("+", "")
    try:
        return int(v)
    except ValueError:
        return None


def checar_header(campos: dict, *, record_count: int, color_changes: int) -> list[str]:
    """Retorna lista de codigos de mismatch (vazia = ok).

    ST no DST conta registros de movimento (stitch + jump). Toleramos pequena folga
    porque o writer pode inserir jumps de posicionamento.
    """
    problemas: list[str] = []
    st = _int(campos, "ST")
    co = _int(campos, "CO")
    if st is not None and abs(st - record_count) > max(12, record_count // 50):
        problemas.append("DST_HEADER_MISMATCH")
    # CO no DST = numero de blocos de cor (color_changes + 1)
    if co is not None and co not in (color_changes, color_changes + 1):
        problemas.append("DST_HEADER_MISMATCH")
    if "LA" not in campos:
        problemas.append("DST_HEADER_MISMATCH")
    return problemas


_ACENTOS = str.maketrans(
    "ÁÀÂÃÄáàâãäÉÈÊËéèêëÍÌÎÏíìîïÓÒÔÕÖóòôõöÚÙÛÜúùûüÇçÑñ",
    "AAAAAaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUUuuuuCcNn",
)


def sanitizar_nome(nome: str) -> str:
    base = (nome or "").translate(_ACENTOS).upper()
    limpo: list[str] = []
    for ch in base:
        if ("A" <= ch <= "Z") or ("0" <= ch <= "9"):
            limpo.append(ch)
        elif ch in (" ", "-", "_") and (not limpo or limpo[-1] != "_"):
            limpo.append("_")
    s = "".join(limpo).strip("_") or "MATRIZ"
    return s[:16]
