"""Agrupamento por cor respeitando dependencias (spec 13-16).

So agrupa cores quando isso NAO obriga a violar uma constraint obrigatoria.
"""
from __future__ import annotations

from .constraints import detectar_ciclo
from .types import ColorGroup, SequenceConstraint


def agrupar_por_cor(
    ordem_topologica: list[int],
    cor_por_obj: dict[int, int],
    cons: list[SequenceConstraint],
    settings,
) -> list[ColorGroup]:
    """Devolve grupos de cor numa ordem que respeita as constraints.

    Estrategia determinista: percorre a ordem topologica e, para cada objeto ainda
    nao colocado, tenta "puxar" os proximos objetos da mesma cor cujas dependencias
    ja estejam satisfeitas.
    """
    if not settings.group_same_color:
        return [
            ColorGroup(thread_color_id=cor_por_obj[o], object_ids=[o])
            for o in ordem_topologica
        ]

    # arestas obrigatorias (before -> after)
    depois_de: dict[int, set[int]] = {o: set() for o in ordem_topologica}
    for c in cons:
        if c.after_object_id in depois_de and c.before_object_id in depois_de:
            depois_de[c.after_object_id].add(c.before_object_id)

    restantes = list(ordem_topologica)
    colocados: set[int] = set()
    grupos: list[ColorGroup] = []

    while restantes:
        seed = None
        for o in restantes:
            if depois_de[o] <= colocados:
                seed = o
                break
        if seed is None:  # dependencia nao satisfeita em ordem — fallback seguro
            seed = restantes[0]
        cor = cor_por_obj[seed]
        grupo_ids = [seed]
        colocados.add(seed)
        restantes.remove(seed)

        # tenta anexar mais objetos da MESMA cor sem violar dependencias
        mudou = True
        while mudou:
            mudou = False
            for o in list(restantes):
                if cor_por_obj[o] != cor:
                    continue
                if depois_de[o] <= colocados:
                    grupo_ids.append(o)
                    colocados.add(o)
                    restantes.remove(o)
                    mudou = True

        grupos.append(ColorGroup(thread_color_id=cor, object_ids=grupo_ids))

    # funde grupos consecutivos de mesma cor (podem aparecer separados)
    fundidos: list[ColorGroup] = []
    for g in grupos:
        if fundidos and fundidos[-1].thread_color_id == g.thread_color_id:
            fundidos[-1].object_ids.extend(g.object_ids)
        else:
            fundidos.append(g)
    return fundidos
