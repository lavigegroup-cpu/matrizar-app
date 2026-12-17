"""Regras DETERMINISTICAS de sugestao de ajuste (Fase 13B usa; NAO aplica nada).

Entrada: defeitos agregados por grupo de teste. Saida: propostas textuais. O motor
NUNCA altera preset sozinho — isto so gera CalibrationSuggestion para revisao humana.
"""
from __future__ import annotations

# defeito -> (hipoteses, parametro sugerido, direcao)
_REGRAS = {
    "POOR_COVERAGE": ("espacamento excessivo", "row_spacing / satin_spacing", "reduzir em pequeno incremento"),
    "SATIN_GAPS": ("espacamento de satin excessivo", "satin_spacing", "reduzir em pequeno incremento"),
    "EXCESSIVE_DENSITY": ("espacamento insuficiente", "row_spacing / satin_spacing", "aumentar em pequeno incremento"),
    "EXCESSIVE_RIGIDITY": ("densidade alta / underlay pesado", "row_spacing, underlay", "revisar densidade e underlay"),
    "FABRIC_PUCKERING": ("densidade / underlay / compensacao / estabilizador", "density, underlay, pull_compensation", "investigar (pode ser fator externo)"),
    "SATIN_TOO_TIGHT": ("pull compensation alta ou tensao", "pull_compensation_mm", "reduzir; checar tensao"),
    "EDGE_MISALIGNMENT": ("compensacao insuficiente ou rails", "pull_compensation_mm", "avaliar aumento pequeno"),
    "DETAIL_LOST": ("min_feature_mm alto para este tamanho", "min_feature_mm", "reduzir com cautela"),
    "HOLE_CLOSED": ("compensacao invadindo hole / min_feature", "pull_compensation_mm, min_feature_mm", "revisar preservacao de hole"),
    "STITCHES_VISIBLE": ("cobertura de topo insuficiente", "row_spacing / satin_spacing", "reduzir em pequeno incremento"),
    "UNDERLAY_VISIBLE": ("underlay largo demais / inset pequeno", "underlay inset/spacing", "revisar underlay"),
    "LOOPING": ("tensao/linha/velocidade (fator externo provavel)", "-", "checar maquina antes do preset"),
    "THREAD_BREAK": ("agulha/linha/tensao/densidade", "-", "checar fatores externos primeiro"),
    "SHAPE_DISTORTED": ("compensacao / sequenciamento / estabilizador", "pull_compensation_mm", "investigar (pode ser externo)"),
    "TRAVEL_VISIBLE": ("travel entre objetos aparente", "sequence travel/trim thresholds", "revisar thresholds de trim"),
}

_EXTERNO = {"LOOPING", "THREAD_BREAK", "FABRIC_PUCKERING", "SHAPE_DISTORTED"}


def gerar_sugestoes(defeitos_por_grupo: dict[str, dict[str, int]], min_ocorrencias: int = 2) -> list[dict]:
    """defeitos_por_grupo: {grupo: {DEFEITO: contagem}}. Retorna lista de sugestoes."""
    out: list[dict] = []
    for grupo, contagens in sorted(defeitos_por_grupo.items()):
        for defeito, n in sorted(contagens.items(), key=lambda kv: (-kv[1], kv[0])):
            if n < min_ocorrencias:
                continue
            hip, param, direcao = _REGRAS.get(
                defeito, ("causa nao mapeada", "-", "investigar manualmente")
            )
            out.append({
                "group": grupo,
                "defect": defeito,
                "occurrences": n,
                "hypothesis": hip,
                "suggested_parameter": param,
                "direction": direcao,
                "likely_external_factor": defeito in _EXTERNO,
                "auto_apply": False,
                "note": (
                    "Sugestao NAO aplicada. Mudar UMA variavel por vez e re-bordar. "
                    "Defeito pode vir de agulha/linha/tensao/estabilizador/bastidor/maquina."
                ),
            })
    return out
