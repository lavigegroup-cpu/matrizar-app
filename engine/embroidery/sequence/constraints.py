"""Restricoes de ordem + ordenacao topologica + deteccao de ciclo.

Prioridade (spec 12): restricoes obrigatorias > ordem de layers > validade tecnica
> agrupamento por cor > menos trims > menos jumps > menos distancia.
"""
from __future__ import annotations

from .types import SequenceConstraint

OVERLAP_MIN_RATIO = 0.06   # fracao de area sobreposta para considerar dependencia visual


def construir_constraints(objs, settings) -> tuple[list[SequenceConstraint], list[str]]:
    """objs: EmbroideryObjects PLANNED. Deriva dependencias de order_hint + overlap."""
    warnings: list[str] = []
    cons: list[SequenceConstraint] = []
    if not settings.preserve_object_dependencies:
        return cons, warnings

    # acima disso, deteccao O(n^2) de overlap fica cara -> confia so no order_hint
    MAX_OVERLAP_CHECK = 120
    if len(objs) > MAX_OVERLAP_CHECK:
        return cons, warnings

    # 1) overlap geometrico -> o de menor order_hint deve vir antes (fica "embaixo")
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            try:
                inter = a.geometry.intersection(b.geometry).area
            except Exception:  # noqa: BLE001
                inter = 0.0
            if inter <= 0:
                continue
            menor = min(a.geometry.area, b.geometry.area) or 1.0
            if inter / menor >= OVERLAP_MIN_RATIO:
                antes, depois = (a, b) if a.order_hint <= b.order_hint else (b, a)
                cons.append(
                    SequenceConstraint(antes.id, depois.id, reason="overlap", priority=10)
                )
    return cons, warnings


def _adjacencia(ids: list[int], cons: list[SequenceConstraint]):
    adj: dict[int, set[int]] = {i: set() for i in ids}
    indeg: dict[int, int] = {i: 0 for i in ids}
    vistos = set()
    for c in cons:
        if c.before_object_id not in adj or c.after_object_id not in adj:
            continue
        par = (c.before_object_id, c.after_object_id)
        if par in vistos:
            continue
        vistos.add(par)
        adj[c.before_object_id].add(c.after_object_id)
        indeg[c.after_object_id] += 1
    return adj, indeg


def detectar_ciclo(ids: list[int], cons: list[SequenceConstraint]) -> bool:
    adj, indeg = _adjacencia(ids, cons)
    fila = [i for i in ids if indeg[i] == 0]
    processados = 0
    while fila:
        n = fila.pop()
        processados += 1
        for m in adj[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                fila.append(m)
    return processados != len(ids)


def ordenar_topologicamente(
    ids: list[int], cons: list[SequenceConstraint], chave_desempate
) -> list[int]:
    """Kahn determinista: entre candidatos livres escolhe o menor `chave_desempate`."""
    adj, indeg = _adjacencia(ids, cons)
    livres = sorted((i for i in ids if indeg[i] == 0), key=chave_desempate)
    out: list[int] = []
    while livres:
        n = livres.pop(0)
        out.append(n)
        novos = []
        for m in sorted(adj[n], key=chave_desempate):
            indeg[m] -= 1
            if indeg[m] == 0:
                novos.append(m)
        if novos:
            livres = sorted(livres + novos, key=chave_desempate)
    if len(out) != len(ids):  # ciclo -> devolve ordem estavel de fallback
        return sorted(ids, key=chave_desempate)
    return out


def respeita_constraints(ordem: list[int], cons: list[SequenceConstraint]) -> bool:
    pos = {oid: k for k, oid in enumerate(ordem)}
    for c in cons:
        if c.before_object_id in pos and c.after_object_id in pos:
            if pos[c.before_object_id] > pos[c.after_object_id]:
                return False
    return True
