"""Preview TECNICO (admin/debug) do EmbroideryPattern. Nunca para a usuaria."""
from __future__ import annotations

import base64
import io

from PIL import Image, ImageDraw

from .commands import CommandType
from .pattern import EmbroideryPattern

ALVO_PX = 520
MARGEM = 16


def _tracejado(d, a, b, cor, traco=4, gap=3):
    import math

    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    if dist < 1e-6:
        return
    ux, uy = (b[0] - a[0]) / dist, (b[1] - a[1]) / dist
    s = 0.0
    while s < dist:
        e = min(dist, s + traco)
        d.line([(a[0] + ux * s, a[1] + uy * s), (a[0] + ux * e, a[1] + uy * e)], fill=cor, width=1)
        s = e + gap


def _escala(p: EmbroideryPattern) -> float:
    lado = max(p.width_mm, p.height_mm, 1e-6)
    return (ALVO_PX - 2 * MARGEM) / lado


def preview_tecnico(p: EmbroideryPattern, use_global: bool = False) -> str:
    """use_global=True desenha a partir de p.global_commands (ordem de bordado da Fase 9)."""
    s = _escala(p)
    W = int(p.width_mm * s) + 2 * MARGEM
    H = int(p.height_mm * s) + 2 * MARGEM
    img = Image.new("RGB", (max(W, 32), max(H, 32)), (250, 247, 242))
    d = ImageDraw.Draw(img, "RGBA")

    def tela(x, y):
        return (MARGEM + x * s, MARGEM + y * s)

    # borda da area
    d.rectangle([tela(0, 0), tela(p.width_mm, p.height_mm)], outline=(180, 170, 160), width=1)

    for o in p.objects:
        try:
            rgb = tuple(int(o.color_hex.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            rgb = (120, 120, 120)

        geoms = [o.geometry] if o.geometry.geom_type == "Polygon" else list(o.geometry.geoms)
        for g in geoms:
            ext = [tela(x, y) for x, y in g.exterior.coords]
            if len(ext) >= 3:
                d.polygon(ext, fill=(*rgb, 70), outline=(*rgb, 220))
            for anel in g.interiors:  # buracos
                hole = [tela(x, y) for x, y in anel.coords]
                if len(hole) >= 3:
                    d.polygon(hole, fill=(250, 247, 242, 255), outline=(200, 60, 60, 220))

        # bbox
        bx, by, bw, bh = o.bbox_mm
        d.rectangle([tela(bx, by), tela(bx + bw, by + bh)], outline=(150, 150, 150, 120))

        # centerline
        cl = (o.analysis or {}).get("centerline_mm")
        if cl and len(cl) >= 2:
            d.line([tela(x, y) for x, y in cl], fill=(30, 90, 180, 230), width=2)

        # rotulo: ordem global de bordado (Fase 9) quando disponivel
        cls = (o.analysis or {}).get("classification", "")
        seq_i = (o.stitch_summary or {}).get("sequence_index")
        rot = f"{seq_i + 1}. " if seq_i is not None else ""
        d.text(tela(bx, by), f"{rot}{o.id}:{cls[:4]}", fill=(40, 30, 26, 255))

        # rails do satin (esquerda = azul, direita = laranja)
        ss = o.stitch_summary or {}
        if ss.get("rail_left") and len(ss["rail_left"]) >= 2:
            d.line([tela(x, y) for x, y in ss["rail_left"]], fill=(30, 90, 200, 230), width=2)
        if ss.get("rail_right") and len(ss["rail_right"]) >= 2:
            d.line([tela(x, y) for x, y in ss["rail_right"]], fill=(220, 130, 20, 230), width=2)

        # marcadores de seam (losango azul) para objetos fechados
        if ss.get("closed") and ss.get("entry_point_mm"):
            sx, sy = tela(*ss["entry_point_mm"])
            d.polygon(
                [(sx, sy - 5), (sx + 5, sy), (sx, sy + 5), (sx - 5, sy)],
                outline=(30, 90, 180, 255),
            )

    # pontos de running / fill (ordem de planejamento ou sequencia global)
    fonte = p.global_commands if (use_global and p.global_commands) else p.commands
    ultimo = None
    primeiro_do_obj = True
    idx_no_obj = 0
    for c in fonte:
        if c.type in (CommandType.TRIM, CommandType.COLOR_CHANGE):
            primeiro_do_obj = True
            idx_no_obj = 0
            ultimo = None
        if c.type in (CommandType.STITCH, CommandType.JUMP) and c.x_mm is not None:
            px, py = tela(c.x_mm, c.y_mm)
            if c.type == CommandType.JUMP:
                # JUMP: linha vermelha tracejada, nao conta como ponto de bordado
                if ultimo is not None:
                    _tracejado(d, ultimo, (px, py), (200, 40, 40, 200))
                d.ellipse([px - 2, py - 2, px + 2, py + 2], outline=(200, 40, 40, 255))
                ultimo = (px, py)
                primeiro_do_obj = False
                continue
            is_underlay = getattr(c, "layer", "top") == "underlay"
            if ultimo is not None:
                cor_linha = (150, 120, 200, 150) if is_underlay else (20, 20, 20, 200)
                d.line([ultimo, (px, py)], fill=cor_linha, width=1)
            if is_underlay:
                d.ellipse([px - 1, py - 1, px + 1, py + 1], fill=(150, 120, 200, 200))
                ultimo = (px, py)
                primeiro_do_obj = False
                continue
            r = 3 if primeiro_do_obj else 1.5
            cor = (0, 150, 80, 255) if primeiro_do_obj else (20, 20, 20, 255)
            d.ellipse([px - r, py - r, px + r, py + r], fill=cor)
            if idx_no_obj < 5:
                d.text((px + 3, py - 3), str(idx_no_obj + 1), fill=(120, 60, 20, 255))
            ultimo = (px, py)
            primeiro_do_obj = False
            idx_no_obj += 1
    # marcador de saida do ultimo objeto planejado (quadrado vermelho)
    for o in reversed(p.objects):
        ss = o.stitch_summary or {}
        if ss.get("exit_point_mm"):
            ex, ey = tela(*ss["exit_point_mm"])
            d.rectangle([ex - 4, ey - 4, ex + 4, ey + 4], outline=(200, 40, 40, 255))
            break

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")
