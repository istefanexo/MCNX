#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
make_icon.py - Gera o icone proprio do MCNX (squircle escuro
com cubo isometrico de vidro/aluminio + azul vibrante #0A84FF).

Renderiza em 1024x1024 (supersampling 4x) e exporta:
  - mcnx.ico (256, 128, 64, 48, 32, 16)
  - mcnx.png (256x256)
  - mcnx_header.png (28x28 para o cabecalho do app)
"""

import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def _squircle_mask(size, margin, exponent=4.6):
    """Cria mascara anti-aliased de squircle continuo."""
    # Render em resolucao 2x para bordas perfeitamente suaves
    hi = size * 2
    cx = cy = hi / 2.0
    rx = ry = (hi / 2.0) - (margin * 2.0)
    pts = []
    steps = 360
    for i in range(steps):
        ang = (2.0 * math.pi * i) / steps
        ca = math.cos(ang)
        sa = math.sin(ang)
        x = cx + rx * (1 if ca >= 0 else -1) * (abs(ca) ** (2.0 / exponent))
        y = cy + ry * (1 if sa >= 0 else -1) * (abs(sa) ** (2.0 / exponent))
        pts.append((x, y))
    mask_hi = Image.new("L", (hi, hi), 0)
    ImageDraw.Draw(mask_hi).polygon(pts, fill=255)
    return mask_hi.resize((size, size), Image.LANCZOS)


def _vertical_gradient(size, top_rgb, bot_rgb):
    img = Image.new("RGBA", (size, size))
    px = img.load()
    for y in range(size):
        t = y / float(max(1, size - 1))
        r = int(round(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t))
        g = int(round(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t))
        b = int(round(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t))
        for x in range(size):
            px[x, y] = (r, g, b, 255)
    return img


def _linear_face(size, poly, p_start, p_end, c_start, c_end):
    """Desenha um poligono preenchido com gradiente linear suave."""
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    bbox = mask.getbbox()
    if not bbox:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x0, y0, x1, y1 = bbox
    vx = p_end[0] - p_start[0]
    vy = p_end[1] - p_start[1]
    denom = max(1e-6, vx * vx + vy * vy)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    lpx = layer.load()
    mpx = mask.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            a = mpx[x, y]
            if a == 0:
                continue
            t = ((x - p_start[0]) * vx + (y - p_start[1]) * vy) / denom
            t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
            r = int(round(c_start[0] + (c_end[0] - c_start[0]) * t))
            g = int(round(c_start[1] + (c_end[1] - c_start[1]) * t))
            b = int(round(c_start[2] + (c_end[2] - c_start[2]) * t))
            lpx[x, y] = (r, g, b, a)
    return layer


def render_mcnx_icon(size=1024):
    """Renderiza o icone MCNX em alta resolucao (RGBA transparente fora do squircle)."""
    S = int(size)
    margin = int(round(S * 0.065))

    # 1. Sombra suave externa
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sq_mask = _squircle_mask(S, margin, exponent=4.6)
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow_alpha = sq_mask.point(lambda v: int(v * 0.42))
    shadow.paste((0, 0, 0, 255), (0, int(S * 0.018)), shadow_alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=S * 0.024))
    canvas = Image.alpha_composite(canvas, shadow)

    # 2. Corpo do squircle com gradiente escuro anodizado
    body = _vertical_gradient(S, (42, 43, 52), (17, 17, 21))

    # Glow sutil azul atras do cubo (profundidade)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx, gy = int(S * 0.54), int(S * 0.56)
    gr = int(S * 0.31)
    gd.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=(10, 132, 255, 86))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=S * 0.11))
    body = Image.alpha_composite(body, glow)

    # Brilho sutil no topo do squircle (iluminacao zenital)
    top_shine = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    td = ImageDraw.Draw(top_shine)
    td.ellipse((int(S * 0.12), int(-S * 0.12), int(S * 0.88), int(S * 0.34)), fill=(255, 255, 255, 24))
    top_shine = top_shine.filter(ImageFilter.GaussianBlur(radius=S * 0.07))
    body = Image.alpha_composite(body, top_shine)

    # Recorta o corpo no squircle
    body_clipped = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    body_clipped.paste(body, (0, 0), sq_mask)

    # 3. Borda interna hairline especular (mais clara no topo, sutil na base)
    inner_mask = _squircle_mask(S, margin + max(2, int(S * 0.0055)), exponent=4.6)
    ring_mask = Image.new("L", (S, S), 0)
    spx = sq_mask.load()
    ipx = inner_mask.load()
    rpx = ring_mask.load()
    for y in range(S):
        for x in range(S):
            v = spx[x, y] - ipx[x, y]
            if v > 0:
                rpx[x, y] = v
    ring_grad = _vertical_gradient(S, (255, 255, 255), (120, 125, 145))
    ring_grad_alpha = Image.new("L", (S, S), 0)
    rgpx = ring_grad_alpha.load()
    for y in range(S):
        t = y / float(max(1, S - 1))
        factor = 0.28 * (1.0 - t) + 0.07 * t
        for x in range(S):
            rv = rpx[x, y]
            if rv:
                rgpx[x, y] = int(rv * factor)
    ring_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ring_layer.paste(ring_grad, (0, 0), ring_grad_alpha)
    body_clipped = Image.alpha_composite(body_clipped, ring_layer)

    # 4. Cubo isometrico geometrico (simbolo proprio do MCNX)
    cx = S * 0.50
    cy = S * 0.505
    R = S * 0.285  # raio do hexagono do cubo
    dx = R * math.cos(math.radians(30))
    dy = R * math.sin(math.radians(30))

    p_top = (cx, cy - R)
    p_tr = (cx + dx, cy - dy)
    p_br = (cx + dx, cy + dy)
    p_bot = (cx, cy + R)
    p_bl = (cx - dx, cy + dy)
    p_tl = (cx - dx, cy - dy)
    p_mid = (cx, cy)

    # Sombra projetada do cubo dentro do squircle
    cube_sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh_off = S * 0.035
    ImageDraw.Draw(cube_sh).polygon(
        [(p[0], p[1] + sh_off) for p in (p_top, p_tr, p_br, p_bot, p_bl, p_tl)],
        fill=(0, 0, 0, 130),
    )
    cube_sh = cube_sh.filter(ImageFilter.GaussianBlur(radius=S * 0.032))
    cube_sh_clip = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    cube_sh_clip.paste(cube_sh, (0, 0), sq_mask)
    body_clipped = Image.alpha_composite(body_clipped, cube_sh_clip)

    # Face superior: aluminio claro / vidro gelo
    face_top = _linear_face(
        S, [p_top, p_tr, p_mid, p_tl],
        p_top, p_mid,
        (246, 248, 252), (198, 206, 220),
    )
    # Face esquerda: grafite metalico sofisticado
    face_left = _linear_face(
        S, [p_tl, p_mid, p_bot, p_bl],
        p_tl, p_bot,
        (76, 80, 94), (42, 44, 54),
    )
    # Face direita: azul vibrante com profundidade
    face_right = _linear_face(
        S, [p_mid, p_tr, p_br, p_bot],
        p_tr, p_bot,
        (76, 172, 255), (0, 102, 224),
    )

    body_clipped = Image.alpha_composite(body_clipped, face_left)
    body_clipped = Image.alpha_composite(body_clipped, face_right)
    body_clipped = Image.alpha_composite(body_clipped, face_top)

    # Pequeno detalhe geometrico luminoso sutil na quina (identidade MCNX)
    # Arestas especulares nitidas que destacam o cubo mesmo em 16x16
    edges = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ed = ImageDraw.Draw(edges)
    lw_in = max(2, int(round(S * 0.011)))
    lw_out = max(2, int(round(S * 0.007)))
    # Y interno luminoso (ponto focal do cubo)
    ed.line([p_tl, p_mid], fill=(255, 255, 255, 175), width=lw_in)
    ed.line([p_tr, p_mid], fill=(255, 255, 255, 215), width=lw_in)
    ed.line([p_mid, p_bot], fill=(220, 238, 255, 160), width=lw_in)
    # Contorno externo sutil no topo
    ed.line([p_tl, p_top, p_tr], fill=(255, 255, 255, 145), width=lw_out)
    # Ponto de luz no vertice central
    dot_r = S * 0.014
    ed.ellipse((p_mid[0] - dot_r, p_mid[1] - dot_r, p_mid[0] + dot_r, p_mid[1] + dot_r),
               fill=(255, 255, 255, 230))
    body_clipped = Image.alpha_composite(body_clipped, edges)

    canvas = Image.alpha_composite(canvas, body_clipped)
    return canvas


def render_shortcut_icon(size=1024):
    """Icone proprio dos atalhos diretos: cubo MCNX + selo verde de play (abre direto)."""
    base = render_mcnx_icon(size).convert("RGBA")
    badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    S = float(size)
    cx = cy = S * 0.735
    r = S * 0.205
    # aro escuro para separar do cubo + circulo verde vibrante
    d.ellipse((cx - r - S * 0.030, cy - r - S * 0.030, cx + r + S * 0.030, cy + r + S * 0.030),
              fill=(13, 15, 20, 255))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(34, 197, 94, 255))
    # triangulo de play branco
    tr = S * 0.100
    d.polygon([(cx - tr * 0.62, cy - tr), (cx - tr * 0.62, cy + tr), (cx + tr * 0.98, cy)],
              fill=(255, 255, 255, 255))
    return Image.alpha_composite(base, badge)


def main():
    parser = argparse.ArgumentParser(description="Gera os icones proprios do MCNX (.ico e .png).")
    parser.add_argument("--out", default=None, help="Caminho de saida do .ico principal")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    out_main = Path(args.out) if args.out else (here / "mcnx.ico")

    img_1024 = render_mcnx_icon(1024)
    sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    img_256 = img_1024.resize((256, 256), Image.LANCZOS)

    img_256.save(out_main, format="ICO", sizes=sizes)
    img_256.save(out_main.with_suffix(".png"), format="PNG")
    print("gerado:", out_main, out_main.stat().st_size, "bytes")

    # Miniatura 28x28 nitida para o cabecalho do app (identidade unificada)
    hdr_path = here / "mcnx_header.png"
    img_1024.resize((28, 28), Image.LANCZOS).save(hdr_path, format="PNG")
    print("gerado:", hdr_path, hdr_path.stat().st_size, "bytes")

    # Icone dos atalhos diretos de versao (cubo + selo de play)
    if args.out is None:
        sc_1024 = render_shortcut_icon(1024)
        sc_256 = sc_1024.resize((256, 256), Image.LANCZOS)
        sc_ico = here / "mcnx_shortcut.ico"
        sc_256.save(sc_ico, format="ICO", sizes=sizes)
        sc_256.save(sc_ico.with_suffix(".png"), format="PNG")
        print("gerado:", sc_ico, sc_ico.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
