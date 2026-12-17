"""Rota dentro de um grupo de cor: nearest-neighbor + forward/reverse + 2-opt leve.

Deterministico. Empates -> menor order_hint, depois menor object_id.
"""
from __future__ import annotations

import math

from .constraints import respeita_constraints


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _endpoints(info, oid, direction):
    e = info[oid]["entry"]
    x = info[oid]["exit"]
    return (x, e) if direction == "REVERSE" else (e, x)


def nearest_neighbor(
    group_ids: list[int],
    info: dict,
    cons: list,
    start_pos,
    desempate,
) -> tuple[list[int], dict]:
    """info[oid] = {entry, exit, can_reverse, order_hint}. Retorna (ordem, direcoes)."""
    # precedencias internas ao grupo
    dep: dict[int, set[int]] = {o: set() for o in group_ids}
    gset = set(group_ids)
    for c in cons:
        if c.before_object_id in gset and c.after_object_id in gset:
            dep[c.after_object_id].add(c.before_object_id)

    restantes = set(group_ids)
    ordem: list[int] = []
    direcoes: dict[int, str] = {}
    pos = start_pos

    while restantes:
        candidatos = [o for o in restantes if dep[o] <= set(ordem)]
        if not candidatos:
            candidatos = list(restantes)
        melhor = None
        melhor_key = None
        for o in candidatos:
            opcoes = ["FORWARD"]
            if info[o]["can_reverse"]:
                opcoes.append("REVERSE")
            for d in opcoes:
                ent, _sai = _endpoints(info, o, d)
                custo = _dist(pos, ent) if pos is not None else 0.0
                key = (round(custo, 4), desempate(o), 0 if d == "FORWARD" else 1)
                if melhor_key is None or key < melhor_key:
                    melhor_key = key
                    melhor = (o, d)
        oid, d = melhor
        ordem.append(oid)
        direcoes[oid] = d
        _ent, sai = _endpoints(info, oid, d)
        pos = sai
        restantes.discard(oid)

    return ordem, direcoes


def _custo_ordem(ordem, direcoes, info, start_pos) -> float:
    pos = start_pos
    total = 0.0
    for oid in ordem:
        ent, sai = _endpoints(info, oid, direcoes[oid])
        if pos is not None:
            total += _dist(pos, ent)
        pos = sai
    return total


MAX_2OPT_GROUP = 60      # acima disso, nearest-neighbor ja e suficiente (spec 53)
MAX_2OPT_PASSES = 4


def duas_opt(ordem, direcoes, info, cons, start_pos):
    """2-opt determinista que nunca viola constraints. Melhora so distancia de travel.

    Limitado: so roda em grupos pequenos e por um numero fixo de passes — para
    500+ objetos nao explodir (O(n^3)).
    """
    if len(ordem) < 4 or len(ordem) > MAX_2OPT_GROUP:
        return ordem, direcoes
    melhor = list(ordem)
    melhor_custo = _custo_ordem(melhor, direcoes, info, start_pos)
    for _ in range(MAX_2OPT_PASSES):
        melhorou = False
        for i in range(len(melhor) - 1):
            for j in range(i + 1, len(melhor)):
                cand = melhor[:i] + melhor[i:j + 1][::-1] + melhor[j + 1:]
                if not respeita_constraints(cand, cons):
                    continue
                c = _custo_ordem(cand, direcoes, info, start_pos)
                if c + 1e-6 < melhor_custo:
                    melhor, melhor_custo = cand, c
                    melhorou = True
        if not melhorou:
            break
    return melhor, direcoes
