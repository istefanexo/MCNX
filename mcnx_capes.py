# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""Gerenciador de Capas oficiais da conta Microsoft (Minecraft Services API).
Lista capas da conta, gera miniaturas pixel-art 10x16 da frente da capa sem dependencias
externas e permite equipar/ocultar capa ativa direto pelo MCNX."""

import base64
import json
import re
import urllib.parse

import mcnx
import mcnx_skin

PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
CAPE_ACTIVE_URL = "https://api.minecraftservices.com/minecraft/profile/capes/active"
MAX_CAPE_BYTES = 512 * 1024  # 512 KB
_CAPE_ID_RE = re.compile(r"^[0-9a-fA-F-]{8,64}$")
CAPE_CACHE_DIR = mcnx.HOME / "cache" / "capes"


def _allowed_texture_url(url):
    u_str = str(url or "").strip()
    if u_str.startswith("http://textures.minecraft.net/"):
        u_str = "https://" + u_str[7:]
    try:
        u = urllib.parse.urlsplit(u_str)
        if u.scheme == "https" and (u.hostname or "").lower() == "textures.minecraft.net":
            return u_str
    except Exception:
        pass
    return ""


def render_cape_preview_b64(raw_png, scale=5):
    """Recorta a face frontal da capa (1,1 10x16 na textura 64x32) e amplia em pixel-art."""
    w, h, rows = mcnx_skin._decode_png_rgba(raw_png)
    f = max(1, w // 64)
    cw, ch = 10, 16
    s = max(2, min(10, int(scale)))
    out_w, out_h = cw * s, ch * s
    buf = bytearray(out_w * out_h * 4)
    for cy in range(ch):
        sy = min(h - 1, (1 + cy) * f)
        row = rows[sy]
        for cx in range(cw):
            sx = min(w - 1, (1 + cx) * f)
            si = sx * 4
            r, g, b, a = row[si], row[si + 1], row[si + 2], row[si + 3]
            if a == 0:
                r, g, b, a = 36, 36, 42, 255
            for dy in range(s):
                base = ((cy * s + dy) * out_w + cx * s) * 4
                for dx in range(s):
                    di = base + dx * 4
                    buf[di] = r
                    buf[di + 1] = g
                    buf[di + 2] = b
                    buf[di + 3] = 255
    return base64.b64encode(mcnx_skin.png_bytes(out_w, out_h, buf)).decode("ascii")


def _load_or_fetch_cape_png(cape_id, url):
    safe_url = _allowed_texture_url(url)
    if not safe_url:
        return None
    cache_file = CAPE_CACHE_DIR / ("%s.png" % re.sub(r"[^0-9a-fA-F-]", "", str(cape_id)))
    try:
        if cache_file.is_file() and 0 < cache_file.stat().st_size <= MAX_CAPE_BYTES:
            return cache_file.read_bytes()
    except Exception:
        pass
    try:
        raw = mcnx.http(safe_url, headers={}, as_json=False, timeout=20, max_bytes=MAX_CAPE_BYTES)
        mcnx_skin._decode_png_rgba(raw)
        mcnx.ensure_dir(CAPE_CACHE_DIR)
        mcnx._atomic_write_bytes(cache_file, raw)
        return raw
    except Exception:
        return None


def fetch_account_capes(access_token):
    """Retorna lista de capas da conta Microsoft: [{id, alias, active, preview_b64, texture_b64}]."""
    token = str(access_token or "").strip()
    if not token:
        raise mcnx_skin.SkinError("account", "sem token")
    try:
        prof = mcnx.http(
            PROFILE_URL,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            timeout=25,
        )
    except Exception as exc:
        raise mcnx_skin.SkinError(mcnx_skin._http_error_code(exc), str(exc)[:160])
    if not isinstance(prof, dict):
        raise mcnx_skin.SkinError("invalid", "perfil invalido")
    raw_capes = prof.get("capes") if isinstance(prof.get("capes"), list) else []
    out = []
    for c in raw_capes:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id") or "").strip()
        if not _CAPE_ID_RE.match(cid):
            continue
        alias = str(c.get("alias") or "Cape").strip()[:60]
        active = str(c.get("state") or "").upper() == "ACTIVE"
        url = _allowed_texture_url(c.get("url") or "")
        raw_png = _load_or_fetch_cape_png(cid, url) if url else None
        prev_b64 = ""
        tex_b64 = ""
        if raw_png:
            try:
                prev_b64 = render_cape_preview_b64(raw_png, scale=5)
                tex_b64 = base64.b64encode(raw_png).decode("ascii")
            except Exception:
                pass
        out.append({
            "id": cid,
            "alias": alias,
            "active": active,
            "preview_b64": prev_b64,
            "texture_b64": tex_b64,
        })
    return out


def set_active_cape(access_token, cape_id=None):
    """Equipa cape_id (PUT) ou oculta a capa ativa (DELETE) na conta Microsoft."""
    token = str(access_token or "").strip()
    if not token:
        raise mcnx_skin.SkinError("account", "sem token")
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
    }
    cid = str(cape_id or "").strip()
    try:
        if cid:
            if not _CAPE_ID_RE.match(cid):
                raise mcnx_skin.SkinError("invalid", "id de capa invalido")
            headers["Content-Type"] = "application/json"
            body = json.dumps({"capeId": cid}).encode("utf-8")
            mcnx.http(CAPE_ACTIVE_URL, data=body, headers=headers, method="PUT", timeout=30)
        else:
            mcnx.http(CAPE_ACTIVE_URL, headers=headers, method="DELETE", timeout=30)
    except mcnx_skin.SkinError:
        raise
    except Exception as exc:
        raise mcnx_skin.SkinError(mcnx_skin._http_error_code(exc), str(exc)[:180])
    return True
