#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
"""Gera as artes do instalador Inno Setup do MCNX (BMP 24 bits, fundo escuro)."""
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT_DIR = Path(r"C:\Windows\Fonts")


def app_version():
    try:
        m = re.search(r'LAUNCHER_VERSION\s*=\s*"([^"]+)"', (ROOT / "mcnx.py").read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    except Exception:
        pass
    return "1.1.1"


def font(size, bold=False, light=False):
    names = ["segoeuib.ttf" if bold else ("segoeuil.ttf" if light else "segoeui.ttf"),
             "seguisb.ttf", "arialbd.ttf" if bold else "arial.ttf"]
    for n in names:
        p = FONT_DIR / n
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def gradient(w, h, top=(18, 18, 21), bot=(30, 30, 38)):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(round(top[i] + (bot[i] - top[i]) * t)) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def glow(img, cx, cy, radius, color=(10, 132, 255), strength=0.30):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.55))
    alpha = layer.split()[3].point(lambda a: int(a * strength))
    layer.putalpha(alpha)
    out = img.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def logo(size):
    src = Image.open(ROOT / "mcnx.png").convert("RGBA")
    if src.width != size or src.height != size:
        src = src.resize((size, size), Image.LANCZOS)
    return src


def make_large():
    w, h = 328, 628
    img = gradient(w, h, (17, 17, 21), (27, 27, 35))
    img = glow(img, w // 2, 110, 170, (10, 132, 255), 0.42)
    img = glow(img, w // 2, 560, 140, (255, 92, 147), 0.16)
    rgba = img.convert("RGBA")
    lg = logo(132)
    rgba.alpha_composite(lg, ((w - lg.width) // 2, 42))
    img = rgba.convert("RGB")
    d = ImageDraw.Draw(img)
    f_brand = font(44, bold=True)
    f_sub = font(13)
    f_feat = font(15)
    f_small = font(11, light=True)
    tw = d.textlength("MCNX", font=f_brand)
    d.text(((w - tw) / 2, 205), "MCNX", font=f_brand, fill=(245, 245, 247))
    sub = "MINECRAFT LAUNCHER"
    sw = d.textlength(sub, font=f_sub)
    d.text(((w - sw) / 2, 260), sub, font=f_sub, fill=(160, 190, 235))
    # divisor de destaque
    d.rounded_rectangle((w // 2 - 34, 288, w // 2 + 34, 291), radius=2, fill=(10, 132, 255))
    feats = ["Java + Fabric", "Bedrock Vanilla", "Mods & Themes", "Fast & Lightweight"]
    y = 330
    for feat in feats:
        fw = d.textlength(feat, font=f_feat)
        x = (w - fw) / 2
        d.ellipse((x - 16, y + 5, x - 8, y + 13), fill=(10, 132, 255))
        d.text((x, y), feat, font=f_feat, fill=(230, 232, 238))
        y += 38
    ver = "v" + app_version()
    vw = d.textlength(ver, font=f_small)
    d.text(((w - vw) / 2, h - 72), ver, font=f_small, fill=(150, 152, 162))
    url = "github.com/istefanexo/MCNX"
    uw = d.textlength(url, font=f_small)
    d.text(((w - uw) / 2, h - 50), url, font=f_small, fill=(110, 112, 124))
    d.rectangle((0, h - 6, w, h), fill=(10, 132, 255))
    out = HERE / "mcnx_wizard.bmp"
    img.convert("RGB").save(out, "BMP")
    return out


def make_small():
    # area 58x58 a 100% (ate 159x159 em 250%); usar 116x116 (2x) fundo branco do topo
    size = 116
    img = Image.new("RGB", (size, size), (255, 255, 255))
    rgba = img.convert("RGBA")
    lg = logo(92)
    rgba.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    out = HERE / "mcnx_wizard_small.bmp"
    rgba.convert("RGB").save(out, "BMP")
    return out


if __name__ == "__main__":
    print(make_large())
    print(make_small())
