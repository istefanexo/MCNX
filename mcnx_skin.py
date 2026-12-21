# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""Skin de jogador: leitura/validacao de PNG (64x64/64x32/HD), previa 2D frontal
do jogador (software puro, sem dependencias) e envio para a conta Microsoft pela
API oficial do Minecraft Services."""

import base64
import json
import os
import struct
import time
import zlib

import mcnx

MAX_SKIN_BYTES = 1024 * 1024  # 1 MB de arquivo PNG
MAX_SIDE = 256  # aceita 64, 128 ou 256 (HD)
SKIN_URL = "https://api.minecraftservices.com/minecraft/profile/skins"
PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
SKIN_PNG = mcnx.HOME / "skin.png"
SKIN_META = mcnx.HOME / "skin.json"
PNG_SIG = b"\x89PNG\r\n\x1a\n"


class SkinError(RuntimeError):
    """Erro curado com codigo curto (format/too_large/account/auth/forbidden/invalid/rate/network)."""

    def __init__(self, code, detail=""):
        super().__init__(detail or code)
        self.code = str(code or "unknown")
        self.detail = str(detail or "")


# --------------------------------------------------------------------------- PNG
def _paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _decode_png_rgba(raw):
    if not isinstance(raw, (bytes, bytearray)):
        raise SkinError("format", "conteudo invalido")
    raw = bytes(raw)
    if len(raw) < 33 or raw[:8] != PNG_SIG:
        raise SkinError("format", "nao e PNG")
    pos = 8
    width = height = bitdepth = colortype = interlace = None
    plte = None
    trns = None
    idat = []
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        pos += 8
        if length > len(raw) - pos - 4:
            raise SkinError("format", "chunk truncado")
        data = raw[pos : pos + length]
        pos += length + 4
        if ctype == b"IHDR":
            if length != 13:
                raise SkinError("format", "IHDR invalido")
            width, height, bitdepth, colortype, comp, filt, interlace = struct.unpack(
                ">IIBBBBB", data
            )
        elif ctype == b"PLTE":
            plte = data
        elif ctype == b"tRNS":
            trns = data
        elif ctype == b"IDAT":
            idat.append(data)
        elif ctype == b"IEND":
            break
    if not width or not height or not idat:
        raise SkinError("format", "PNG incompleto")
    if width > MAX_SIDE or height > MAX_SIDE or width < 64 or height < 32:
        raise SkinError("format", "dimensoes nao suportadas")
    if width not in (64, 128, 256) or height not in (width, width // 2):
        raise SkinError("format", "use 64x64, 64x32 ou HD equivalente")
    if bitdepth != 8 or interlace != 0 or colortype not in (0, 2, 3, 4, 6):
        raise SkinError(
            "format", "PNG nao suportado (use RGBA/RGB 8-bit sem entrelacamento)"
        )
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colortype]
    stride = width * channels
    expected = (stride + 1) * height
    try:
        dec = zlib.decompressobj()
        out = dec.decompress(b"".join(idat), expected + 1)
    except Exception:
        raise SkinError("format", "IDAT invalido")
    if len(out) != expected:
        raise SkinError("format", "tamanho de imagem inesperado")
    # unfilter
    rows = []
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ft = out[p]
        p += 1
        cur = bytearray(out[p : p + stride])
        p += stride
        if ft == 1:
            for i in range(channels, stride):
                cur[i] = (cur[i] + cur[i - channels]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                left = cur[i - channels] if i >= channels else 0
                cur[i] = (cur[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                left = cur[i - channels] if i >= channels else 0
                up = prev[i]
                ul = prev[i - channels] if i >= channels else 0
                cur[i] = (cur[i] + _paeth(left, up, ul)) & 0xFF
        elif ft != 0:
            raise SkinError("format", "filtro PNG invalido")
        rows.append(bytes(cur))
        prev = cur
    # to RGBA rows
    rgba_rows = []
    if colortype == 6:
        for r in rows:
            rgba_rows.append(r)
    elif colortype == 2:
        for r in rows:
            arr = bytearray(width * 4)
            for x in range(width):
                arr[x * 4 : x * 4 + 3] = r[x * 3 : x * 3 + 3]
                arr[x * 4 + 3] = 255
            rgba_rows.append(bytes(arr))
    elif colortype == 0:
        for r in rows:
            arr = bytearray(width * 4)
            for x in range(width):
                v = r[x]
                arr[x * 4 : x * 4 + 4] = bytes((v, v, v, 255))
            rgba_rows.append(bytes(arr))
    elif colortype == 4:
        for r in rows:
            arr = bytearray(width * 4)
            for x in range(width):
                v = r[x * 2]
                arr[x * 4 : x * 4 + 4] = bytes((v, v, v, r[x * 2 + 1]))
            rgba_rows.append(bytes(arr))
    else:  # palette
        if not plte or len(plte) % 3:
            raise SkinError("format", "PLTE ausente")
        pal = [
            bytes(
                (
                    plte[i * 3],
                    plte[i * 3 + 1],
                    plte[i * 3 + 2],
                    255 if trns is None or i >= len(trns) else trns[i],
                )
            )
            for i in range(len(plte) // 3)
        ]
        for r in rows:
            arr = bytearray(width * 4)
            for x in range(width):
                idx = r[x]
                arr[x * 4 : x * 4 + 4] = (
                    pal[idx] if idx < len(pal) else b"\x00\x00\x00\x00"
                )
            rgba_rows.append(bytes(arr))
    return width, height, rgba_rows


class Skin:
    """Textura normalizada em 64x64 RGBA (pix) para a previa 2D."""

    def __init__(self, pix64, width=64, height=64, legacy=False):
        self.pix = bytes(pix64)  # 64*64*4
        self.width = width
        self.height = height
        self.legacy = bool(legacy)

    def pixel(self, x, y):
        if x < 0 or y < 0 or x >= 64 or y >= 64:
            return (0, 0, 0, 0)
        i = (y * 64 + x) * 4
        return (self.pix[i], self.pix[i + 1], self.pix[i + 2], self.pix[i + 3])


def skin_from_png(raw):
    """Valida e decodifica um PNG de skin; retorna Skin (64x64 normalizado)."""
    if isinstance(raw, (bytes, bytearray)) and len(raw) > MAX_SKIN_BYTES:
        raise SkinError("too_large", "arquivo maior que 1 MB")
    w, h, rows = _decode_png_rgba(raw)
    f = w // 64
    pix = bytearray(64 * 64 * 4)
    # amostragem nearest para a grade 64x64
    for y64 in range(min(64, h // f)):
        row = rows[y64 * f]
        base = y64 * 64 * 4
        for x64 in range(64):
            si = (x64 * f) * 4
            pix[base + x64 * 4 : base + x64 * 4 + 4] = row[si : si + 4]
    legacy = h * 2 == w
    if legacy:
        # 64x32: perna/braco esquerdos espelham os direitos
        def copy_mirror(dx, dy, sx, sy, bw, bh):
            for j in range(bh):
                for i in range(bw):
                    di = ((dy + j) * 64 + (dx + (bw - 1 - i))) * 4
                    si = ((sy + j) * 64 + (sx + i)) * 4
                    pix[di : di + 4] = pix[si : si + 4]

        copy_mirror(
            16, 48, 0, 16, 16, 16
        )  # perna esquerda <- perna direita (espelhada)
        copy_mirror(
            32, 48, 40, 16, 16, 16
        )  # braco esquerdo <- braco direito (espelhado)
    return Skin(pix, width=w, height=h, legacy=legacy)


def png_bytes(width, height, rgba):
    """Codifica RGBA (bytes/bytearray, linhas de cima para baixo) em PNG."""

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * width * 4 : (y + 1) * width * 4])
    out = bytearray(PNG_SIG)
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    out += chunk(b"IEND", b"")
    return bytes(out)


# --------------------------------------------------------------------------- skin padrao de exemplo
def default_skin():
    """Skin de exemplo (estilo Steve) usada quando nenhum PNG foi escolhido."""
    pix = bytearray(64 * 64 * 4)

    def rect(x, y, w, h, col):
        r, g, b, a = col
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < 64 and 0 <= yy < 64:
                    i = (yy * 64 + xx) * 4
                    pix[i : i + 4] = bytes((r, g, b, a))

    skin = (198, 148, 116, 255)
    skin_d = (168, 122, 94, 255)
    hair = (58, 40, 30, 255)
    shirt = (0, 160, 156, 255)
    shirt_d = (0, 124, 122, 255)
    pants = (62, 74, 132, 255)
    pants_d = (48, 58, 108, 255)
    shoe = (72, 70, 72, 255)
    eye = (255, 255, 255, 255)
    pupil = (64, 52, 100, 255)
    # cabeca: frente (8,8) 8x8, laterais, tras, topo
    rect(8, 8, 8, 8, skin)
    rect(8, 8, 8, 2, hair)
    rect(9, 11, 1, 1, eye)
    rect(10, 11, 1, 1, pupil)
    rect(13, 11, 1, 1, pupil)
    rect(14, 11, 1, 1, eye)
    rect(11, 13, 2, 1, skin_d)
    rect(0, 8, 8, 8, skin)
    rect(0, 8, 8, 2, hair)
    rect(0, 8, 2, 8, hair)
    rect(16, 8, 8, 8, skin)
    rect(16, 8, 8, 2, hair)
    rect(22, 8, 2, 8, hair)
    rect(24, 8, 8, 8, hair)
    rect(8, 0, 8, 8, hair)
    rect(16, 0, 8, 8, hair)
    # corpo (frente 20,20 8x12)
    rect(20, 20, 8, 12, shirt)
    rect(20, 20, 8, 2, shirt_d)
    rect(27, 20, 1, 12, shirt_d)
    rect(16, 20, 4, 12, shirt_d)
    rect(28, 20, 4, 12, shirt)
    rect(32, 20, 8, 12, shirt_d)
    rect(20, 16, 8, 4, shirt)
    rect(28, 16, 8, 4, shirt_d)
    # bracos: direito (40..55,16..31) e esquerdo (32..47/48..63,48..63)
    for x0 in (40, 32):
        rect(x0 + 4, 20, 4, 4, shirt)
        rect(x0 + 4, 24, 4, 8, skin)
        rect(x0 + 0, 20, 4, 4, shirt_d)
        rect(x0 + 0, 24, 4, 8, skin_d)
        rect(x0 + 8, 20, 4, 4, shirt_d)
        rect(x0 + 8, 24, 4, 8, skin_d)
        rect(x0 + 12, 20, 4, 4, shirt_d)
        rect(x0 + 12, 24, 4, 8, skin)
        rect(x0 + 4, 16, 4, 4, shirt)
        rect(x0 + 8, 16, 4, 4, skin_d)
    for x0, y0 in ((36, 48), (48, 48)):
        rect(x0 + 4, y0 + 4, 4, 4, shirt)
        rect(x0 + 4, y0 + 8, 4, 8, skin)
        rect(x0 + 0, y0 + 4, 4, 4, shirt_d)
        rect(x0 + 0, y0 + 8, 4, 8, skin_d)
        rect(x0 + 8, y0 + 4, 4, 4, shirt_d)
        rect(x0 + 8, y0 + 8, 4, 8, skin_d)
        rect(x0 + 12, y0 + 4, 4, 4, shirt_d)
        rect(x0 + 12, y0 + 8, 4, 8, skin)
    # pernas: direita (0..15,16..31) e esquerda (16..31,48..63)
    for x0, y0 in ((0, 16), (16, 48)):
        rect(x0 + 4, y0 + 4, 4, 8, pants)
        rect(x0 + 4, y0 + 12, 4, 4, shoe)
        rect(x0 + 0, y0 + 4, 4, 8, pants_d)
        rect(x0 + 0, y0 + 12, 4, 4, shoe)
        rect(x0 + 8, y0 + 4, 4, 8, pants_d)
        rect(x0 + 8, y0 + 12, 4, 4, shoe)
        rect(x0 + 12, y0 + 4, 4, 8, pants_d)
        rect(x0 + 12, y0 + 12, 4, 4, shoe)
        rect(x0 + 4, y0 + 0, 4, 4, pants)
        rect(x0 + 8, y0 + 0, 4, 4, pants_d)
    return Skin(bytes(pix), width=64, height=64, legacy=False)


# --------------------------------------------------------------------------- previa 2D (frente e costas, estatica)
# Regioes UV (grade 64x64) das faces frontais: (u, v, w, h)
FRONT_REGIONS = {
    "leg_r": ((4, 20, 4, 12), (4, 36, 4, 12)),
    "leg_l": ((20, 52, 4, 12), (4, 52, 4, 12)),
    "body": ((20, 20, 8, 12), (20, 36, 8, 12)),
    "arm_r": ((44, 20, 4, 12), (44, 36, 4, 12)),
    "arm_l": ((36, 52, 4, 12), (52, 52, 4, 12)),
    "head": ((8, 8, 8, 8), (40, 8, 8, 8)),
}

FRONT_REGIONS_SLIM = {
    "leg_r": ((4, 20, 4, 12), (4, 36, 4, 12)),
    "leg_l": ((20, 52, 4, 12), (4, 52, 4, 12)),
    "body": ((20, 20, 8, 12), (20, 36, 8, 12)),
    "arm_r": ((44, 20, 3, 12), (44, 36, 3, 12)),
    "arm_l": ((36, 52, 3, 12), (52, 52, 3, 12)),
    "head": ((8, 8, 8, 8), (40, 8, 8, 8)),
}

# Regioes UV (grade 64x64) das faces traseiras (visto de costas)
BACK_REGIONS = {
    "leg_r": ((12, 20, 4, 12), (12, 36, 4, 12)),
    "leg_l": ((28, 52, 4, 12), (12, 52, 4, 12)),
    "body": ((32, 20, 8, 12), (32, 36, 8, 12)),
    "arm_r": ((52, 20, 4, 12), (52, 36, 4, 12)),
    "arm_l": ((44, 52, 4, 12), (60, 52, 4, 12)),
    "head": ((24, 8, 8, 8), (56, 8, 8, 8)),
}

BACK_REGIONS_SLIM = {
    "leg_r": ((12, 20, 4, 12), (12, 36, 4, 12)),
    "leg_l": ((28, 52, 4, 12), (12, 52, 4, 12)),
    "body": ((32, 20, 8, 12), (32, 36, 8, 12)),
    "arm_r": ((51, 20, 3, 12), (51, 36, 3, 12)),
    "arm_l": ((43, 52, 3, 12), (59, 52, 3, 12)),
    "head": ((24, 8, 8, 8), (56, 8, 8, 8)),
}


def _render_skin_2d_rgba(skin, variant="classic", width=228, height=330, bg=(43, 43, 48), side="front"):
    """Desenha o jogador de frente ou costas em 2D (estatico), pixel-art nitida."""
    if skin is None:
        skin = default_skin()
    pix = skin.pix
    W, H = int(width), int(height)
    img = bytearray(W * H * 4)
    br, bgc, bb = bg
    for i in range(0, W * H * 4, 4):
        img[i] = br
        img[i + 1] = bgc
        img[i + 2] = bb
        img[i + 3] = 255
    slim = (str(variant or "classic").lower() == "slim")
    aw = 3.0 if slim else 4.0
    is_back = (str(side or "front").lower() == "back")
    if is_back:
        regions = BACK_REGIONS_SLIM if slim else BACK_REGIONS
    else:
        regions = FRONT_REGIONS_SLIM if slim else FRONT_REGIONS
    # largura total do modelo (unidades de pixel do modelo): 16 classic / 14 slim
    total_w = 8.0 + 2.0 * aw
    scale = min((W - 16.0) / total_w, (H - 18.0) / 32.0)
    ox = (W - total_w * scale) * 0.5
    ground = H - 8.0
    minx = -4.0 - aw

    def sx_of(xu):
        return ox + (xu - minx) * scale

    def sy_of(yu):
        return ground - yu * scale

    # sombra suave no chao
    sh_y = ground + 1.0
    sh_cx = sx_of(0.0)
    for yy in range(max(0, int(sh_y - 7)), min(H, int(sh_y + 8))):
        for xx in range(W):
            dx = (xx - sh_cx) / (7.0 * scale)
            dy = (yy - sh_y) / 2.0
            v = 1.0 - (dx * dx + dy * dy)
            if v > 0:
                a = 0.30 * v * v
                j = (yy * W + xx) * 4
                img[j] = int(img[j] * (1 - a) + 10 * a)
                img[j + 1] = int(img[j + 1] * (1 - a) + 8 * a)
                img[j + 2] = int(img[j + 2] * (1 - a) + 16 * a)

    def draw_region(reg, x0, y0, wunits, hunits, overlay):
        u0, v0, tw, th = reg
        xs = [int(round(sx_of(x0 + wunits * k / float(tw)))) for k in range(tw + 1)]
        ys = [int(round(sy_of(y0 + hunits - hunits * r / float(th)))) for r in range(th + 1)]
        for r in range(th):
            ty = v0 + r
            if ty < 0 or ty >= 64:
                continue
            ya, yb = ys[r], ys[r + 1]
            if yb <= ya:
                continue
            ya = max(0, ya); yb = min(H, yb)
            for c in range(tw):
                tx = u0 + c
                if tx < 0 or tx >= 64:
                    continue
                xa, xb = xs[c], xs[c + 1]
                if xb <= xa:
                    continue
                xa = max(0, xa); xb = min(W, xb)
                si = (ty * 64 + tx) * 4
                sa = pix[si + 3]
                if sa == 0:
                    continue
                sr, sg, sb = pix[si], pix[si + 1], pix[si + 2]
                if sa >= 250 or not overlay:
                    for yy in range(ya, yb):
                        row = yy * W * 4
                        for xx in range(xa, xb):
                            di = row + xx * 4
                            img[di] = sr; img[di + 1] = sg; img[di + 2] = sb
                else:
                    af = sa / 255.0
                    for yy in range(ya, yb):
                        row = yy * W * 4
                        for xx in range(xa, xb):
                            di = row + xx * 4
                            img[di] = int(sr * af + img[di] * (1 - af))
                            img[di + 1] = int(sg * af + img[di + 1] * (1 - af))
                            img[di + 2] = int(sb * af + img[di + 2] * (1 - af))

    body_h = 12.0
    head_h = 8.0
    arm_y0 = 12.0
    # Na vista traseira, esquerdo e direito trocam de lado na tela
    if is_back:
        leg_left_x, leg_right_x = -4.0, 0.0
        arm_left_x, arm_right_x = -4.0 - aw, 4.0
    else:
        leg_right_x, leg_left_x = -4.0, 0.0
        arm_right_x, arm_left_x = -4.0 - aw, 4.0

    # ordem: pernas, corpo, bracos, cabeca (com sobrecamadas logo apos a base)
    draw_region(regions["leg_r"][0], leg_right_x, 0.0, 4.0, body_h, False)
    draw_region(regions["leg_r"][1], leg_right_x, 0.0, 4.0, body_h, True)
    draw_region(regions["leg_l"][0], leg_left_x, 0.0, 4.0, body_h, False)
    draw_region(regions["leg_l"][1], leg_left_x, 0.0, 4.0, body_h, True)
    draw_region(regions["body"][0], -4.0, arm_y0, 8.0, body_h, False)
    draw_region(regions["body"][1], -4.0, arm_y0, 8.0, body_h, True)
    draw_region(regions["arm_r"][0], arm_right_x, arm_y0, aw, body_h, False)
    draw_region(regions["arm_r"][1], arm_right_x, arm_y0, aw, body_h, True)
    draw_region(regions["arm_l"][0], arm_left_x, arm_y0, aw, body_h, False)
    draw_region(regions["arm_l"][1], arm_left_x, arm_y0, aw, body_h, True)
    draw_region(regions["head"][0], -4.0, 24.0, 8.0, head_h, False)
    draw_region(regions["head"][1], -4.0, 24.0, 8.0, head_h, True)
    return img


def render_skin_front_rgba(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    """Desenha o jogador de frente em 2D (estatico, um unico angulo), pixel-art nitida."""
    return _render_skin_2d_rgba(skin, variant=variant, width=width, height=height, bg=bg, side="front")


def render_skin_back_rgba(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    """Desenha o jogador de costas em 2D (estatico), pixel-art nitida."""
    return _render_skin_2d_rgba(skin, variant=variant, width=width, height=height, bg=bg, side="back")


def render_skin_front_png(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    return png_bytes(int(width), int(height), render_skin_front_rgba(skin, variant, width, height, bg))


def render_skin_back_png(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    return png_bytes(int(width), int(height), render_skin_back_rgba(skin, variant, width, height, bg))


def render_skin_front_png_b64(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    png = render_skin_front_png(skin, variant, width, height, bg)
    return base64.b64encode(png).decode("ascii")


def render_skin_back_png_b64(skin, variant="classic", width=228, height=330, bg=(46, 46, 49)):
    png = render_skin_back_png(skin, variant, width, height, bg)
    return base64.b64encode(png).decode("ascii")


def render_skin_head_rgba(skin, size=18):
    """Renderiza apenas o rosto (8x8 base + overlay do chapeu) em pixel-art nitida para avatar."""
    if skin is None:
        skin = default_skin()
    pix = skin.pix
    S = max(8, int(size))
    img = bytearray(S * S * 4)
    xs = [int(round(S * k / 8.0)) for k in range(9)]

    def _draw_face(u0, v0, overlay):
        for r in range(8):
            ya, yb = xs[r], xs[r + 1]
            ty = v0 + r
            for c in range(8):
                xa, xb = xs[c], xs[c + 1]
                tx = u0 + c
                si = (ty * 64 + tx) * 4
                sa = pix[si + 3]
                if sa == 0:
                    continue
                sr, sg, sb = pix[si], pix[si + 1], pix[si + 2]
                if sa >= 250 or not overlay:
                    for yy in range(ya, yb):
                        row = yy * S * 4
                        for xx in range(xa, xb):
                            di = row + xx * 4
                            img[di] = sr; img[di + 1] = sg; img[di + 2] = sb; img[di + 3] = 255
                else:
                    af = sa / 255.0
                    for yy in range(ya, yb):
                        row = yy * S * 4
                        for xx in range(xa, xb):
                            di = row + xx * 4
                            img[di] = int(sr * af + img[di] * (1 - af))
                            img[di + 1] = int(sg * af + img[di + 1] * (1 - af))
                            img[di + 2] = int(sb * af + img[di + 2] * (1 - af))
                            img[di + 3] = 255

    _draw_face(8, 8, False)
    _draw_face(40, 8, True)
    return img


def render_skin_head_png_b64(skin, size=18):
    png = png_bytes(int(size), int(size), render_skin_head_rgba(skin, size))
    return base64.b64encode(png).decode("ascii")


# --------------------------------------------------------------------------- armazenamento local
def save_local_skin(raw, variant, name):
    """Salva uma copia local da skin escolhida (previa persiste entre sessoes)."""
    if variant not in ("classic", "slim"):
        variant = "classic"
    try:
        skin_from_png(raw)
    except SkinError:
        raise
    mcnx.HOME.mkdir(parents=True, exist_ok=True)
    mcnx._atomic_write_bytes(SKIN_PNG, bytes(raw))
    meta = {
        "variant": variant,
        "name": str(name or "skin.png")[:120],
        "saved_at": int(time.time()),
    }
    mcnx._atomic_write_bytes(
        SKIN_META, json.dumps(meta, ensure_ascii=False).encode("utf-8")
    )
    return meta


def save_variant(variant, name=None):
    if variant not in ("classic", "slim"):
        return
    meta = load_meta() or {}
    meta["variant"] = variant
    if name:
        meta["name"] = str(name)[:120]
    try:
        mcnx.HOME.mkdir(parents=True, exist_ok=True)
        mcnx._atomic_write_bytes(
            SKIN_META, json.dumps(meta, ensure_ascii=False).encode("utf-8")
        )
    except Exception:
        pass


def load_meta():
    try:
        data = json.loads(SKIN_META.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            v = data.get("variant")
            return {
                "variant": v if v in ("classic", "slim") else "classic",
                "name": str(data.get("name") or "skin.png")[:120],
            }
    except Exception:
        pass
    return None


def load_local_skin():
    """Retorna (raw, variant, name) da skin salva localmente, ou None."""
    try:
        if not SKIN_PNG.is_file():
            return None
        raw = SKIN_PNG.read_bytes()
        if len(raw) > MAX_SKIN_BYTES:
            return None
        skin_from_png(raw)
        meta = load_meta() or {"variant": "classic", "name": "skin.png"}
        return raw, meta["variant"], meta["name"]
    except Exception:
        return None


ACCOUNT_SKIN_CACHE = mcnx.HOME / "cache" / "account-skin.png"
ACCOUNT_SKIN_META = mcnx.HOME / "cache" / "account-skin.json"


def detect_skin_variant(skin_obj):
    """Detecta se uma skin 64x64 parece Slim (braço 3px -> coluna x=54..55 do braço direito vazia)."""
    if skin_obj is None or getattr(skin_obj, "legacy", False):
        return "classic"
    # Na skin Classic, a face traseira do braco direito ocupa x=52..55, y=20..31.
    # Na skin Slim, termina em x=53, deixando x=54..55 totalmente transparente (alpha == 0).
    empty_cols = 0
    for x in (54, 55):
        if all(skin_obj.pixel(x, y)[3] == 0 for y in range(20, 32)):
            empty_cols += 1
    return "slim" if empty_cols == 2 else "classic"


def save_account_skin_cache(raw, variant=None):
    """Salva em cache local o PNG e o modelo (classic/slim) da skin ativa da conta Microsoft."""
    try:
        sk = skin_from_png(raw)
        mcnx.ensure_dir(ACCOUNT_SKIN_CACHE.parent)
        mcnx._atomic_write_bytes(ACCOUNT_SKIN_CACHE, bytes(raw))
        var = variant if variant in ("classic", "slim") else detect_skin_variant(sk)
        mcnx._atomic_write_bytes(
            ACCOUNT_SKIN_META,
            json.dumps({"variant": var, "saved_at": int(time.time())}).encode("utf-8"),
        )
        return True
    except Exception:
        return False


def load_account_skin_cache_with_variant():
    """Carrega (raw_png, variant) da skin em cache da conta Microsoft, ou None."""
    raw = load_account_skin_cache()
    if not raw:
        return None
    var = None
    try:
        if ACCOUNT_SKIN_META.is_file():
            meta = json.loads(ACCOUNT_SKIN_META.read_text(encoding="utf-8"))
            if isinstance(meta, dict) and meta.get("variant") in ("classic", "slim"):
                var = meta["variant"]
    except Exception:
        pass
    if var is None:
        try:
            var = detect_skin_variant(skin_from_png(raw))
        except Exception:
            var = "classic"
    return raw, var


def load_account_skin_cache():
    """Carrega o PNG em cache da skin da conta Microsoft (sem rede), ou None."""
    try:
        if not ACCOUNT_SKIN_CACHE.is_file():
            return None
        size = ACCOUNT_SKIN_CACHE.stat().st_size
        if size <= 0 or size > MAX_SKIN_BYTES:
            return None
        raw = ACCOUNT_SKIN_CACHE.read_bytes()
        skin_from_png(raw)
        return raw
    except Exception:
        return None


# --------------------------------------------------------------------------- API Minecraft
def _http_error_code(exc):
    msg = str(exc)
    if "HTTP 401" in msg:
        return "auth"
    if "HTTP 403" in msg:
        return "forbidden"
    if "HTTP 400" in msg or "HTTP 422" in msg:
        return "invalid"
    if "HTTP 429" in msg:
        return "rate"
    if "HTTP " in msg:
        return "invalid"
    return "network"


def upload_skin(access_token, raw, variant="classic"):
    """Envia a skin para a conta Microsoft via POST /minecraft/profile/skins (multipart)."""
    token = str(access_token or "").strip()
    if not token:
        raise SkinError("account", "sem token")
    if variant not in ("classic", "slim"):
        variant = "classic"
    skin_from_png(raw)  # valida formato/dimensoes antes de enviar
    raw = bytes(raw)
    if len(raw) > MAX_SKIN_BYTES:
        raise SkinError("too_large", "arquivo maior que 1 MB")
    boundary = "----MCNXSkin" + os.urandom(12).hex()
    parts = []
    parts.append(
        (
            '--%s\r\nContent-Disposition: form-data; name="variant"\r\n\r\n%s\r\n'
            % (boundary, variant)
        ).encode("utf-8")
    )
    parts.append(
        (
            '--%s\r\nContent-Disposition: form-data; name="file"; filename="skin.png"\r\n'
            "Content-Type: image/png\r\n\r\n" % boundary
        ).encode("utf-8")
    )
    parts.append(raw)
    parts.append(("\r\n--%s--\r\n" % boundary).encode("utf-8"))
    body = b"".join(parts)
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "multipart/form-data; boundary=" + boundary,
        "Accept": "application/json",
    }
    try:
        resp = mcnx.http(
            SKIN_URL, data=body, headers=headers, method="POST", timeout=45
        )
    except SkinError:
        raise
    except RuntimeError as exc:
        raise SkinError(_http_error_code(exc), str(exc)[:200])
    except Exception as exc:
        raise SkinError("network", "%s: %s" % (type(exc).__name__, str(exc)[:160]))
    return resp if isinstance(resp, dict) else {}


def fetch_account_skin(access_token):
    """Busca a skin ativa da conta: retorna (raw_png, variant 'classic'|'slim')."""
    token = str(access_token or "").strip()
    if not token:
        raise SkinError("account", "sem token")
    try:
        prof = mcnx.http(
            PROFILE_URL,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
        )
    except Exception as exc:
        raise SkinError(_http_error_code(exc), str(exc)[:160])
    if not isinstance(prof, dict):
        raise SkinError("invalid", "perfil invalido")
    skins = prof.get("skins") if isinstance(prof.get("skins"), list) else []
    active = None
    for sk in skins:
        if isinstance(sk, dict) and sk.get("state") == "ACTIVE":
            active = sk
            break
    if active is None:
        for sk in skins:
            if isinstance(sk, dict):
                active = sk
                break
    if active is None:
        raise SkinError("no_skin", "conta sem skin")
    url = str(active.get("url") or "")
    if url.startswith("http://textures.minecraft.net/"):
        url = "https://" + url[7:]
    host = ""
    try:
        import urllib.parse

        u = urllib.parse.urlsplit(url)
        host = (u.hostname or "").lower()
        if u.scheme != "https" or host not in ("textures.minecraft.net",):
            raise SkinError("invalid", "url de skin nao permitida")
    except SkinError:
        raise
    except Exception:
        raise SkinError("invalid", "url de skin invalida")
    try:
        raw = mcnx.http(
            url, headers={}, as_json=False, timeout=30, max_bytes=MAX_SKIN_BYTES
        )
    except Exception as exc:
        raise SkinError("network", str(exc)[:160])
    variant = (
        "slim" if str(active.get("variant") or "").upper() == "SLIM" else "classic"
    )
    skin_from_png(raw)
    return raw, variant
