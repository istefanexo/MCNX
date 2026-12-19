#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
MCNX - Minecraft sem Launcher
=============================

Abre qualquer versao instalada do Minecraft: Java Edition direto pelo javaw,
sem passar pelo launcher oficial. Resolve classpath, natives, argumentos de JVM
e autenticacao Microsoft (device code + refresh automatico) por conta propria.

Uso:
    mcnx.py                  abre a versao padrao
    mcnx.py launch 1.21.10   abre uma versao especifica
    mcnx.py launch <v> --offline --name Nome
    mcnx.py versions         lista versoes instaladas e o que falta
    mcnx.py resolve <v>      mostra o comando java sem executar
    mcnx.py shortcuts [v..]  cria atalhos no Desktop
    mcnx.py doctor           diagnostico do ambiente
    mcnx.py login | logout   gerencia a conta Microsoft

Sem dependencias externas: so a stdlib do Python 3.8+.
"""

import argparse
import base64
import ctypes
import hashlib
import http.client as _http_client
import json
import os
import platform
import re
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

APP_NAME = "MCNX"
LAUNCHER_BRAND = "MCNX"
LAUNCHER_VERSION = "1.0.0"

# Client ID publico do Prism Launcher (usado para o fluxo de device code).
MSA_CLIENT_ID = "c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"
MSA_SCOPE = "XboxLive.signin offline_access"
DEVICE_CODE_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
USER_AGENT = "%s/%s (Minecraft no-launcher)" % (LAUNCHER_BRAND, LAUNCHER_VERSION)


def _detect_portable_root():
    """Ativa modo Portatil quando 'mcnx-portable.flag' ou 'MCNX-Data/' existe ao lado do executavel."""
    if os.environ.get("MCNX_HOME"):
        return None
    try:
        base_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
        if (base_dir / "mcnx-portable.flag").is_file() or (base_dir / "MCNX-Data").is_dir():
            return base_dir / "MCNX-Data"
        if (base_dir / "nexo-portable.flag").is_file() or (base_dir / "Nexo-Data").is_dir():
            return base_dir / "Nexo-Data"
    except Exception:
        pass
    return None


_PORTABLE_HOME = _detect_portable_root()
IS_PORTABLE = _PORTABLE_HOME is not None
HOME = _PORTABLE_HOME if IS_PORTABLE else Path(os.environ.get("MCNX_HOME") or (Path(os.environ["LOCALAPPDATA"]) / APP_NAME))
MC_DIR = Path(os.environ.get("MCNX_MC_DIR") or (Path(os.environ["APPDATA"]) / ".minecraft"))
DATA_DIR = HOME / "data"
ACCOUNT_FILE = HOME / "account.json"
ACCOUNTS_FILE = HOME / "accounts.json"
AUTH_PENDING = HOME / "auth-pending.json"
PROFILES_FILE = MC_DIR / "mcnx_profiles.json"
IPV4 = r"^(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?"


# --------------------------------------------------------------------------- #
# utilidades
# --------------------------------------------------------------------------- #
def log(msg=""):
    try:
        print(msg, flush=True)
    except Exception:
        pass


def die(msg, code=1):
    log("ERRO: " + msg)
    raise SystemExit(code)


def ensure_console():
    """pythonw nao tem console; cria um se precisar falar com o usuario."""
    if sys.stdout is not None and sys.stderr is not None:
        return  # ja existe um destino (terminal, pipe ou arquivo)
    try:
        kernel32 = ctypes.windll.kernel32
        if kernel32.GetConsoleWindow() == 0:
            kernel32.AllocConsole()
        sys.stdout = open("CONOUT$", "w", encoding="utf-8", buffering=1)
        sys.stderr = open("CONOUT$", "w", encoding="utf-8", buffering=1)
    except Exception:
        quiet_stdio()


def quiet_stdio():
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))


# --------------------------------------------------------------------------- #
# segredos em disco: DPAPI (Windows) + escrita atomica
# --------------------------------------------------------------------------- #
HTTP_MAX_JSON_BYTES = 64 * 1024 * 1024
HTTP_MAX_BINARY_BYTES = 512 * 1024 * 1024
DOWNLOAD_MAX_BYTES = 300 * 1024 * 1024


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def _dpapi(protect, raw):
    """CryptProtectData/CryptUnprotectData (escopo do usuario atual, crypt32.dll)."""
    if os.name != "nt" or not hasattr(ctypes, "WinDLL"):
        raise RuntimeError("DPAPI indisponivel neste sistema")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    buf = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
    blob_in = _DATA_BLOB(len(raw), buf)
    blob_out = _DATA_BLOB()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if protect:
        fn.argtypes = [ctypes.POINTER(_DATA_BLOB), ctypes.c_wchar_p, ctypes.c_void_p,
                       ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(_DATA_BLOB)]
    else:
        fn.argtypes = [ctypes.POINTER(_DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(_DATA_BLOB)]
    fn.restype = ctypes.c_int
    desc = "MCNX" if protect else None
    if not fn(ctypes.byref(blob_in), desc, None, None, None, 0, ctypes.byref(blob_out)):
        err = ctypes.get_last_error()
        raise OSError(err, "DPAPI falhou (%s)" % (ctypes.FormatError(err) if err else "erro"))
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        if blob_out.pbData:
            kernel32.LocalFree(ctypes.cast(blob_out.pbData, ctypes.c_void_p))


def _atomic_write_bytes(path, raw, mode=0o600):
    """Grava em tmp unico no mesmo diretorio e troca com os.replace."""
    path = Path(path)
    ensure_dir(path.parent)
    tmp = path.with_name("%s.tmp-%d-%d" % (path.name, os.getpid(), threading.get_ident()))
    try:
        with open(tmp, "wb") as fh:
            fh.write(raw)
            try:
                fh.flush()
                os.fsync(fh.fileno())
            except OSError:
                pass
        try:
            os.chmod(str(tmp), mode)
        except OSError:
            pass
        os.replace(str(tmp), str(path))
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _save_secret_json(path, data, indent=None):
    """Grava JSON cifrado via DPAPI (envelope {"v":1,"dpapi":...}) de forma atomica.
    No Windows, falha fechado se o DPAPI nao funcionar (nunca grava token em texto puro)."""
    raw = json.dumps(data, indent=indent).encode("utf-8")
    if os.name == "nt":
        enc = _dpapi(True, raw)
        out = json.dumps({"v": 1, "dpapi": base64.b64encode(enc).decode("ascii")}).encode("utf-8")
    else:
        out = raw
    _atomic_write_bytes(path, out)


def _load_secret_json(path):
    """Le envelope DPAPI ou JSON legado em texto puro. None se ausente/ilegivel."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if isinstance(parsed, dict) and "dpapi" in parsed:
        try:
            raw = _dpapi(False, base64.b64decode(parsed["dpapi"]))
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else None
        except Exception:
            return None
    return parsed


# --------------------------------------------------------------------------- #
# HTTP / download
# --------------------------------------------------------------------------- #
def _safe_url(url):
    """URL sem query/fragment/userinfo para mensagens de erro."""
    try:
        parts = urllib.parse.urlsplit(str(url))
        host = parts.hostname or ""
        if parts.port:
            host += ":%d" % parts.port
        return "%s://%s%s" % (parts.scheme, host, parts.path or "")
    except Exception:
        return "<url>"


def _require_https(url):
    if not isinstance(url, str):
        raise RuntimeError("URL invalida: apenas https e aceito")
    try:
        parts = urllib.parse.urlsplit(url)
    except Exception:
        raise RuntimeError("URL invalida: apenas https e aceito")
    if parts.scheme.lower() != "https" or not parts.netloc:
        raise RuntimeError("URL recusada (apenas https): %s" % _safe_url(url))


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        _require_https(target)
        return super(_HttpsOnlyRedirectHandler, self).redirect_request(
            req, fp, code, msg, headers, target)


_OPENER = None


def _https_opener():
    global _OPENER
    if _OPENER is None:
        _OPENER = urllib.request.build_opener(_HttpsOnlyRedirectHandler())
    return _OPENER


class _HttpsPool:
    """Pool thread-safe de conexoes HTTPS keep-alive (stdlib pura).

    Reaproveita sessoes TLS por (host, port), valida HTTPS em todos os hops
    de redirect e recua automaticamente para urllib se houver proxy do sistema.
    """

    MAX_PER_HOST = 12
    IDLE_TTL = 45.0
    MAX_REDIRECTS = 5

    def __init__(self):
        self._lock = threading.Lock()
        self._buckets = {}  # (host, port) -> list[(conn, last_used)]
        self._ssl_ctx = ssl.create_default_context()
        self._has_proxy = None

    def _proxy_active(self):
        if self._has_proxy is None:
            try:
                proxies = urllib.request.getproxies() or {}
                self._has_proxy = bool(proxies.get("https") or proxies.get("all"))
            except Exception:
                self._has_proxy = False
        return self._has_proxy

    def _checkout(self, host, port, timeout):
        key = (host.lower(), int(port))
        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.get(key)
            while bucket:
                conn, ts = bucket.pop()
                if (now - ts) <= self.IDLE_TTL and conn.sock is not None:
                    conn.timeout = timeout
                    try:
                        conn.sock.settimeout(timeout)
                    except OSError:
                        pass
                    return conn, True
                try:
                    conn.close()
                except Exception:
                    pass
        return _http_client.HTTPSConnection(host, port, timeout=timeout, context=self._ssl_ctx), False

    def _checkin(self, host, port, conn):
        if conn is None or conn.sock is None:
            return
        key = (host.lower(), int(port))
        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.setdefault(key, [])
            if len(bucket) >= self.MAX_PER_HOST:
                try:
                    conn.close()
                except Exception:
                    pass
                return
            bucket.append((conn, now))

    def _send_once(self, method, url, headers, body, timeout):
        u = urllib.parse.urlparse(url)
        host = u.hostname
        port = u.port or 443
        target = u.path or "/"
        if u.query:
            target = target + "?" + u.query

        req_hdrs = dict(headers)
        req_hdrs.setdefault("Connection", "keep-alive")
        if body is not None and "Content-Length" not in req_hdrs:
            req_hdrs["Content-Length"] = str(len(body))

        conn, reused = self._checkout(host, port, timeout)
        try:
            conn.request(method, target, body=body, headers=req_hdrs)
            resp = conn.getresponse()
            return conn, resp, host, port
        except (_http_client.HTTPException, OSError):
            try:
                conn.close()
            except Exception:
                pass
            if not reused:
                raise
            # Conexao reaproveitada caiu no servidor: abre uma nova transparentemente
            conn2 = _http_client.HTTPSConnection(host, port, timeout=timeout, context=self._ssl_ctx)
            try:
                conn2.request(method, target, body=body, headers=req_hdrs)
                resp2 = conn2.getresponse()
                return conn2, resp2, host, port
            except BaseException:
                try:
                    conn2.close()
                except Exception:
                    pass
                raise

    def request(self, url, method="GET", headers=None, body=None, timeout=60):
        """Retorna (conn, resp, host, port, final_url) ja seguindo redirects HTTPS."""
        cur_url = url
        cur_method = method
        cur_body = body
        cur_hdrs = dict(headers or {})
        for _hop in range(self.MAX_REDIRECTS + 1):
            _require_https(cur_url)
            conn, resp, host, port = self._send_once(cur_method, cur_url, cur_hdrs, cur_body, timeout)
            if resp.status in (301, 302, 303, 307, 308):
                loc = resp.getheader("Location")
                try:
                    resp.read(16384)
                except Exception:
                    pass
                will_close = getattr(resp, "will_close", True)
                if will_close:
                    try:
                        conn.close()
                    except Exception:
                        pass
                else:
                    self._checkin(host, port, conn)
                if not loc:
                    raise RuntimeError("Redirect sem Location em %s" % _safe_url(cur_url))
                next_url = urllib.parse.urljoin(cur_url, loc)
                _require_https(next_url)
                if resp.status == 303 or (resp.status in (301, 302) and cur_method == "POST"):
                    cur_method = "GET"
                    cur_body = None
                    cur_hdrs.pop("Content-Length", None)
                    cur_hdrs.pop("Content-Type", None)
                # Nunca vaza Authorization para outro host em redirect
                if (urllib.parse.urlparse(next_url).hostname or "").lower() != (host or "").lower():
                    cur_hdrs.pop("Authorization", None)
                cur_url = next_url
                continue
            return conn, resp, host, port, cur_url
        raise RuntimeError("Muitos redirects em %s" % _safe_url(url))

    def release(self, host, port, conn, resp, fully_read=True):
        if conn is None:
            return
        if not fully_read or getattr(resp, "will_close", True):
            try:
                conn.close()
            except Exception:
                pass
        else:
            self._checkin(host, port, conn)


_HTTPS_POOL = _HttpsPool()


def _read_limited_stream(resp, max_bytes, label="", gunzip=False):
    """Le um stream HTTP respeitando max_bytes (inclusive apos descompressao gzip)."""
    headers = getattr(resp, "headers", None)
    if headers is not None and not gunzip:
        try:
            declared = headers.get("Content-Length")
        except Exception:
            declared = None
        if declared:
            try:
                if int(declared) > max_bytes:
                    raise RuntimeError("Resposta excede o limite de %d bytes%s"
                                       % (max_bytes, (" em " + label) if label else ""))
            except (TypeError, ValueError):
                pass
    decomp = zlib.decompressobj(16 + zlib.MAX_WBITS) if gunzip else None
    chunks = []
    total = 0
    while True:
        chunk = resp.read(65536)
        if not chunk:
            break
        if decomp is not None:
            out = decomp.decompress(chunk, max_bytes - total + 1)
            if decomp.unconsumed_tail:
                raise RuntimeError("Resposta excede o limite de %d bytes%s"
                                   % (max_bytes, (" em " + label) if label else ""))
        else:
            out = chunk
        total += len(out)
        if total > max_bytes:
            raise RuntimeError("Resposta excede o limite de %d bytes%s"
                               % (max_bytes, (" em " + label) if label else ""))
        if out:
            chunks.append(out)
    if decomp is not None:
        tail = decomp.flush(max_bytes - total + 1)
        total += len(tail)
        if total > max_bytes:
            raise RuntimeError("Resposta excede o limite de %d bytes%s"
                               % (max_bytes, (" em " + label) if label else ""))
        if tail:
            chunks.append(tail)
    return b"".join(chunks)


def _response_url(resp, default=""):
    url = ""
    try:
        geturl = getattr(resp, "geturl", None)
        if callable(geturl):
            url = geturl()
    except Exception:
        url = ""
    if not url:
        url = getattr(resp, "url", "") or default
    return url


def _read_limited(resp, max_bytes, label=""):
    headers = getattr(resp, "headers", None)
    if headers is not None:
        try:
            declared = headers.get("Content-Length")
        except Exception:
            declared = None
        if declared:
            try:
                if int(declared) > max_bytes:
                    raise RuntimeError("Resposta excede o limite de %d bytes%s"
                                       % (max_bytes, (" em " + label) if label else ""))
            except (TypeError, ValueError):
                pass
    chunks = []
    total = 0
    while True:
        chunk = resp.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise RuntimeError("Resposta excede o limite de %d bytes%s"
                               % (max_bytes, (" em " + label) if label else ""))
        chunks.append(chunk)
    return b"".join(chunks)


def http(url, data=None, headers=None, method=None, timeout=60, as_json=True, retries=3,
         max_bytes=None):
    _require_https(url)
    safe = _safe_url(url)
    if max_bytes is None:
        max_bytes = HTTP_MAX_JSON_BYTES if as_json else HTTP_MAX_BINARY_BYTES
    max_bytes = int(max_bytes)
    retries = max(1, int(retries or 1))
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if as_json:
        hdrs["Accept-Encoding"] = "gzip"
    if headers:
        hdrs.update(headers)
    body = None
    if data is not None:
        if isinstance(data, dict):
            body = json.dumps(data).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        else:
            body = data
    eff_method = method or ("POST" if body is not None else "GET")
    use_pool = not _HTTPS_POOL._proxy_active()
    last = None
    for attempt in range(retries):
        try:
            if use_pool:
                conn, resp, host, port, final_url = _HTTPS_POOL.request(
                    url, method=eff_method, headers=hdrs, body=body, timeout=timeout
                )
                fully_read = False
                try:
                    if final_url:
                        _require_https(final_url)
                    status = resp.status
                    enc = (resp.getheader("Content-Encoding") or "").lower().strip()
                    gunzip = (enc == "gzip")
                    if status >= 400:
                        try:
                            err_raw = _read_limited_stream(resp, 65536, safe, gunzip=gunzip)
                            fully_read = True
                            detail = err_raw.decode("utf-8", "replace")
                        except Exception:
                            detail = ""
                        try:
                            detail = json.loads(detail).get("error_description") or detail
                        except Exception:
                            pass
                        if status in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                            time.sleep(1 + attempt)
                            last = RuntimeError("HTTP %s" % status)
                            continue
                        raise RuntimeError("HTTP %s em %s: %s" % (status, safe, detail[:300]))
                    raw = _read_limited_stream(resp, max_bytes, safe, gunzip=gunzip)
                    fully_read = True
                finally:
                    _HTTPS_POOL.release(host, port, conn, resp, fully_read=fully_read)
            else:
                req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
                with _https_opener().open(req, timeout=timeout) as resp:
                    final_url = _response_url(resp, url)
                    if final_url:
                        _require_https(final_url)
                    enc = ""
                    try:
                        enc = (resp.headers.get("Content-Encoding") or "").lower().strip()
                    except Exception:
                        pass
                    raw = _read_limited_stream(resp, max_bytes, safe, gunzip=(enc == "gzip"))
            if not as_json:
                return raw
            return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read(65536).decode("utf-8", "replace")
            except Exception:
                detail = ""
            try:
                detail = json.loads(detail).get("error_description") or detail
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(1 + attempt)
                last = exc
                continue
            raise RuntimeError("HTTP %s em %s: %s" % (exc.code, safe, detail[:300]))
        except (urllib.error.URLError, _http_client.HTTPException, OSError) as exc:
            if attempt + 1 < retries:
                time.sleep(1 + attempt)
                last = exc
                continue
            raise RuntimeError("Falha de rede em %s: %s" % (safe, exc))
    raise RuntimeError("Falha de rede: %s" % last)


def post_form(url, fields, timeout=40):
    data = urllib.parse.urlencode(fields).encode("utf-8")
    return http(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST", timeout=timeout)


def sha1_of(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def version_cmp(a, b):
    """Compara versoes numericas tipo 10.0.19041. Semanticamente: -1, 0, 1."""
    da = [int(x) for x in re.findall(r"\d+", str(a))] or [0]
    db = [int(x) for x in re.findall(r"\d+", str(b))] or [0]
    for i in range(max(len(da), len(db))):
        va = da[i] if i < len(da) else 0
        vb = db[i] if i < len(db) else 0
        if va != vb:
            return -1 if va < vb else 1
    return 0


def os_version():
    try:
        return platform.version()
    except Exception:
        return "10.0.0"


def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


def download(url, dest, expected_sha1=None, expected_size=None, quiet=False, max_bytes=None, retries=3):
    dest = Path(dest)
    _require_https(url)
    safe = _safe_url(url)
    ensure_dir(dest.parent)
    if dest.exists() and expected_sha1:
        try:
            if sha1_of(dest) == expected_sha1:
                return False
        except OSError:
            pass
    if not quiet:
        log("  baixando %s" % dest.name)
    limit = int(max_bytes) if max_bytes else DOWNLOAD_MAX_BYTES
    if expected_size:
        try:
            limit = max(limit, int(expected_size))
        except (TypeError, ValueError):
            pass
    retries = max(1, int(retries or 1))
    use_pool = not _HTTPS_POOL._proxy_active()
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Encoding": "identity"}

    for attempt in range(retries):
        tmp = dest.with_name("%s.part-%d-%d-%d" % (dest.name, os.getpid(), threading.get_ident(), attempt))
        try:
            digest = hashlib.sha1()
            total = 0
            if use_pool:
                conn, resp, host, port, final_url = _HTTPS_POOL.request(
                    url, method="GET", headers=hdrs, body=None, timeout=180
                )
                fully_read = False
                try:
                    if final_url:
                        _require_https(final_url)
                    if resp.status >= 400:
                        try:
                            resp.read(16384)
                            fully_read = True
                        except Exception:
                            pass
                        if resp.status in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                            time.sleep(1 + attempt)
                            continue
                        raise RuntimeError("HTTP %s ao baixar %s" % (resp.status, safe))
                    declared = resp.getheader("Content-Length")
                    if declared:
                        try:
                            if int(declared) > limit:
                                raise RuntimeError("Download excede o limite de %d bytes: %s" % (limit, safe))
                        except (TypeError, ValueError):
                            pass
                    with open(tmp, "wb") as fh:
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > limit:
                                raise RuntimeError("Download excede o limite de %d bytes: %s" % (limit, safe))
                            fh.write(chunk)
                            digest.update(chunk)
                        try:
                            fh.flush()
                            os.fsync(fh.fileno())
                        except OSError:
                            pass
                    fully_read = True
                finally:
                    _HTTPS_POOL.release(host, port, conn, resp, fully_read=fully_read)
            else:
                req = urllib.request.Request(url, headers=hdrs)
                with _https_opener().open(req, timeout=180) as resp:
                    final_url = _response_url(resp, url)
                    if final_url:
                        _require_https(final_url)
                    headers = getattr(resp, "headers", None)
                    if headers is not None:
                        try:
                            declared = headers.get("Content-Length")
                        except Exception:
                            declared = None
                        if declared:
                            try:
                                if int(declared) > limit:
                                    raise RuntimeError("Download excede o limite de %d bytes: %s" % (limit, safe))
                            except (TypeError, ValueError):
                                pass
                    with open(tmp, "wb") as fh:
                        while True:
                            chunk = resp.read(65536)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > limit:
                                raise RuntimeError("Download excede o limite de %d bytes: %s" % (limit, safe))
                            fh.write(chunk)
                            digest.update(chunk)
                        try:
                            fh.flush()
                            os.fsync(fh.fileno())
                        except OSError:
                            pass
            if expected_size:
                try:
                    if total != int(expected_size):
                        raise RuntimeError("Tamanho invalido para %s (esperado %s, obtido %s)"
                                           % (dest.name, expected_size, total))
                except (TypeError, ValueError):
                    pass
            if expected_sha1 and digest.hexdigest() != expected_sha1:
                raise RuntimeError("Checksum invalido para %s" % dest.name)
            os.replace(str(tmp), str(dest))
            return True
        except (urllib.error.URLError, _http_client.HTTPException, OSError) as exc:
            try:
                tmp.unlink()
            except OSError:
                pass
            if attempt + 1 < retries:
                time.sleep(1 + attempt)
                continue
            raise RuntimeError("Falha de rede ao baixar %s: %s" % (safe, exc))
        except BaseException:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise
    return False


def _ensure_artifact(target, url, expected_sha1=None, expected_size=None, quiet=False):
    """Garante o artefato em target. Se ja existe com sha1/size esperado, confere sem rede;
    se divergir, rebaixa via download() (tmp + validacao + replace). Sem sha1/size, confia
    na existencia. Devolve True se o arquivo esta presente."""
    target = Path(target)
    if target.exists():
        if expected_sha1:
            try:
                if sha1_of(target) == expected_sha1:
                    return True
            except OSError:
                pass
            if url:
                download(url, target, expected_sha1, expected_size, quiet=quiet)
                return target.exists()
            raise RuntimeError("Artefato com checksum divergente e sem URL: %s" % target)
        if expected_size:
            try:
                if target.stat().st_size == int(expected_size):
                    return True
            except (OSError, TypeError, ValueError):
                pass
            if url:
                download(url, target, expected_sha1, expected_size, quiet=quiet)
                return target.exists()
            raise RuntimeError("Artefato com tamanho divergente e sem URL: %s" % target)
        return True
    if url:
        download(url, target, expected_sha1, expected_size, quiet=quiet)
    return target.exists()


# --------------------------------------------------------------------------- #
# metadados de versao
# --------------------------------------------------------------------------- #
def load_version_json(mc_dir, version_id):
    path = Path(mc_dir) / "versions" / version_id / (version_id + ".json")
    if not path.exists():
        raise RuntimeError("Versao '%s' nao encontrada em %s" % (version_id, path.parent))
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def version_chain(mc_dir, version_id):
    """[versao, pai, avo...] - o cliente oficial herda via inheritsFrom."""
    chain, seen, current = [], set(), version_id
    while current:
        if current in seen:
            raise RuntimeError("Heranca circular em %s" % current)
        seen.add(current)
        data = load_version_json(mc_dir, current)
        chain.append(data)
        current = data.get("inheritsFrom")
    return chain


def chain_first(chain, key, default=None):
    for entry in chain:
        if key in entry and entry[key] is not None:
            return entry[key]
    return default


def rule_matches(rule, features):
    os_rule = rule.get("os")
    if os_rule:
        name = os_rule.get("name")
        if name and name != "windows":
            return False
        arch = os_rule.get("arch")
        if arch:
            machine = (platform.machine() or "").lower()
            is_arm = "arm" in machine
            if arch == "x86":
                return False
            if arch == "arm64":
                if not is_arm:
                    return False
            if arch == "x64" and is_arm:
                return False
        rng = os_rule.get("versionRange")
        if rng:
            current = os_version()
            low = rng.get("min")
            high = rng.get("max")
            if low and version_cmp(current, low) < 0:
                return False
            if high and version_cmp(current, high) >= 0:
                return False
    feats = rule.get("features")
    if feats:
        for key, wanted in feats.items():
            if bool(features.get(key, False)) != bool(wanted):
                return False
    return True


def flatten_arguments(chain, section, features):
    """Aplica rules e devolve a lista de argumentos da secao (jvm/game)."""
    out = []
    for entry in reversed(chain):  # base primeiro, filho depois
        args = (entry.get("arguments") or {}).get(section)
        if args is None:
            continue
        for item in args:
            if isinstance(item, str):
                out.append(item)
                continue
            rules = item.get("rules")
            if rules is not None and not any(rule_matches(r, features) for r in rules):
                continue
            value = item.get("value")
            if isinstance(value, str):
                out.append(value)
            elif isinstance(value, list):
                out.extend(value)
    return out


def legacy_game_arguments(chain):
    for entry in chain:
        raw = entry.get("minecraftArguments")
        if raw:
            return raw.split()
    return []


def maven_to_path(coord):
    """group:artifact:version[:classifier][@ext] -> caminho no maven local."""
    ext = ".jar"
    if "@" in coord:
        coord, ext = coord.split("@", 1)
        ext = "." + ext
    parts = coord.split(":")
    if len(parts) < 3:
        return None
    group, artifact, version = parts[0], parts[1], parts[2]
    classifier = parts[3] if len(parts) > 3 else None
    filename = "%s-%s%s%s" % (artifact, version, ("-" + classifier) if classifier else "", ext)
    return "/".join(group.split(".") + [artifact, version, filename])


def maven_base_url(url):
    """'https://maven.fabricmc.net/' -> 'https://maven.fabricmc.net'"""
    if not url:
        return "https://libraries.minecraft.net"
    url = url.rstrip("/")
    return url


# --------------------------------------------------------------------------- #
# build do comando
# --------------------------------------------------------------------------- #
class LaunchPlan(object):
    def __init__(self):
        self.java = None
        self.jvm_args = []
        self.game_args = []
        self.main_class = None
        self.classpath = []
        self.natives_dir = None
        self.cwd = None


def resolve_native_classifier(lib):
    """Devolve (classifier, template) do jar de natives para esta maquina."""
    natives = lib.get("natives")
    if not natives:
        return None
    template = None
    # formato antigo: {"windows": "natives-windows", ...}
    for key in ("windows", "windows-64", "windows-32"):
        if key in natives:
            template = natives[key]
            break
    # formato novo: {"natives-windows": "natives-windows-${arch}", ...}
    if template is None:
        for key in ("natives-windows", "natives-windows-64", "natives-windows-32"):
            if key in natives:
                template = natives[key]
                break
    if template is None:
        return None

    arch = (platform.machine() or "").lower()
    is_arm = "arm" in arch
    bits = "32" if "32" in str(template) else "64"
    if is_arm:
        classifier = "natives-windows-arm64"
    else:
        classifier = template.replace("${arch}", bits)
    return classifier, template


def is_native_lib(name):
    return "natives-windows" in (name or "").lower()


def native_arch_ok(name):
    """Um lib '-natives-windows[-arch]' serve para esta maquina?"""
    lower = (name or "").lower()
    if not is_native_lib(name):
        return True
    machine = (platform.machine() or "").lower()
    is_arm = "arm" in machine
    if "arm64" in lower:
        return is_arm
    if "windows-x86" in lower:
        return False
    return True


def _artifact_needs_work(target, expected_sha1=None, expected_size=None):
    """Checagem rapida sem rede para separar artefatos que precisam de download/verificacao."""
    target = Path(target)
    if not target.exists():
        return True
    if expected_size:
        try:
            if target.stat().st_size != int(expected_size):
                return True
        except (OSError, TypeError, ValueError):
            return True
    if expected_sha1:
        return True
    return False


def build_classpath(mc_dir, chain, version_id, quiet=False, progress_cb=None):
    """Resolve/baixa todas as libs (em paralelo) e devolve (classpath, jars_com_natives)."""
    libs_root = Path(mc_dir) / "libraries"
    entries, seen = [], {}
    native_candidates = []
    # Lista de tarefas de artefato: dict[path_str] = (target, url, sha1, size)
    tasks = {}

    def _queue(target, url, sha1, size):
        key = str(target).lower()
        if key not in tasks or (url and not tasks[key][1]):
            tasks[key] = (Path(target), url, sha1, size)

    for entry in reversed(chain):
        for lib in entry.get("libraries") or []:
            rules = lib.get("rules")
            if rules is not None and not any(rule_matches(r, {}) for r in rules):
                continue
            name = lib.get("name") or ""
            downloads = lib.get("downloads") or {}
            artifact = downloads.get("artifact") or {}
            rel_path = artifact.get("path") or maven_to_path(name)
            if not rel_path:
                continue

            # Sem artifact principal (so classifiers de natives) -> so extract
            if not artifact and (downloads.get("classifiers") or lib.get("natives")):
                native_info = resolve_native_classifier(lib)
                if native_info:
                    classifier, _pattern = native_info
                    cls = (downloads.get("classifiers") or {}).get(classifier) or {}
                    native_rel = cls.get("path") or maven_to_path(name + ":" + classifier)
                    if native_rel:
                        native_target = libs_root / native_rel.replace("/", os.sep)
                        _queue(native_target, cls.get("url"), cls.get("sha1"), cls.get("size"))
                        native_candidates.append(native_target)
                continue

            # Artefatos "-natives" (LWJGL 3) vao para o library path, nao para o classpath.
            if is_native_lib(name):
                if not native_arch_ok(name):
                    continue
                target = libs_root / rel_path.replace("/", os.sep)
                url = artifact.get("url")
                if not url and lib.get("url"):
                    url = maven_base_url(lib["url"]) + "/" + rel_path
                _queue(target, url, artifact.get("sha1"), artifact.get("size"))
                native_candidates.append(target)
                continue

            target = libs_root / rel_path.replace("/", os.sep)
            url = artifact.get("url")
            if not url and lib.get("url"):
                url = maven_base_url(lib["url"]) + "/" + rel_path
            if not url:
                # lib sem metadados de download (raro em versoes antigas): tenta maven padrao
                url = "https://libraries.minecraft.net/" + rel_path
            _queue(target, url, artifact.get("sha1"), artifact.get("size"))

            native_info = resolve_native_classifier(lib)
            if native_info:
                classifier, pattern = native_info
                cls = (downloads.get("classifiers") or {}).get(classifier) or {}
                native_rel = cls.get("path") or (maven_to_path(name + ":" + classifier))
                if native_rel:
                    native_target = libs_root / native_rel.replace("/", os.sep)
                    _queue(native_target, cls.get("url"), cls.get("sha1"), cls.get("size"))
                    native_candidates.append(native_target)

            coord_parts = (name or "").split(":")
            coord = ":".join(coord_parts[:2]).lower() if len(coord_parts) >= 2 else str(target).lower()
            if coord in seen:
                # Mesma biblioteca em duas versoes (perfil Fabric x vanilla,
                # ex.: ASM 9.6 x 9.9): o filho e processado por ultimo e vence;
                # duas copias na classpath quebram o Fabric Loader.
                entries.remove(seen[coord])
            seen[coord] = target
            entries.append(target)

    # Executa downloads/validacoes pendentes em paralelo (ate 6 workers)
    pending = [t for t in tasks.values() if _artifact_needs_work(t[0], t[2], t[3])]
    if pending:
        total = len(pending)
        done = 0
        workers = min(6, total)
        if workers == 1:
            t0, u0, s0, sz0 = pending[0]
            _ensure_artifact(t0, u0, s0, sz0, quiet=quiet)
            if progress_cb:
                try:
                    progress_cb(1, 1, t0.name)
                except Exception:
                    pass
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {pool.submit(_ensure_artifact, t[0], t[1], t[2], t[3], quiet): t[0] for t in pending}
                for fut in as_completed(futs):
                    path_obj = futs[fut]
                    fut.result()
                    done += 1
                    if progress_cb:
                        try:
                            progress_cb(done, total, path_obj.name)
                        except Exception:
                            pass

    native_jars = []
    seen_nat = set()
    for nt in native_candidates:
        nk = str(nt).lower()
        if nk not in seen_nat and nt.exists():
            seen_nat.add(nk)
            native_jars.append(nt)

    # jar do cliente: caminho canonico versions/<id>/<id>.jar
    jar_id = version_id
    for entry in chain:
        if entry.get("jar"):
            jar_id = entry["jar"]
            break
        if (entry.get("downloads") or {}).get("client"):
            jar_id = entry.get("id") or jar_id
            break
    client_jar = Path(mc_dir) / "versions" / jar_id / (jar_id + ".jar")
    client_meta = None
    for entry in chain:
        client = (entry.get("downloads") or {}).get("client")
        if client and (entry.get("id") or jar_id) == jar_id:
            client_meta = client
            break
    if client_meta is None:
        for entry in chain:
            client = (entry.get("downloads") or {}).get("client")
            if client:
                client_meta = client
                break
    if client_jar.exists():
        _ensure_artifact(client_jar, (client_meta or {}).get("url"), (client_meta or {}).get("sha1"),
                         (client_meta or {}).get("size"), quiet=quiet)
    else:
        for entry in chain:
            downloads = entry.get("downloads") or {}
            client = downloads.get("client")
            if not client or not client.get("url"):
                continue
            candidate = Path(mc_dir) / "versions" / (entry.get("id") or jar_id) / ((entry.get("id") or jar_id) + ".jar")
            if _ensure_artifact(candidate, client["url"], client.get("sha1"), client.get("size"), quiet=quiet):
                client_jar = candidate
                break
    if not client_jar.exists():
        raise RuntimeError("Jar do cliente ausente para %s" % version_id)
    entries.append(client_jar)
    return entries, native_jars


def extract_natives(native_jars, natives_dir):
    """Extrai as DLLs em pasta plana (layout aceito pelo LWJGL 2 e 3)."""
    natives_dir = ensure_dir(natives_dir)
    stamp = natives_dir / ".mcnx-natives.json"
    wanted = []
    for jar in native_jars:
        try:
            wanted.append("%s:%s" % (jar.name, int(jar.stat().st_mtime)))
        except OSError:
            pass
    manifest = {"jars": sorted(wanted)}
    if stamp.exists():
        try:
            if json.loads(stamp.read_text(encoding="utf-8")) == manifest:
                return natives_dir
        except Exception:
            pass

    for jar in native_jars:
        try:
            with zipfile.ZipFile(jar) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    lower = info.filename.lower()
                    if not lower.endswith(".dll"):
                        continue
                    if lower.startswith("meta-inf/"):
                        continue
                    # glfw/lwjgl/openal/... -> lwjgl ; jna -> jna ; netty -> netty
                    stem = os.path.basename(lower)
                    if stem.startswith("jna"):
                        sub = "jna"
                    elif stem.startswith("netty"):
                        sub = "netty"
                    elif stem.startswith("lwjgl") or stem in (
                            "glfw.dll", "openal.dll", "shaderc.dll", "spirv-cross.dll",
                            "freetype.dll", "jemalloc.dll", "jtracy-jni-windows.dll"):
                        sub = "lwjgl"
                    else:
                        sub = "java"
                    sub_dir = ensure_dir(natives_dir / sub)
                    target = sub_dir / os.path.basename(info.filename)
                    if target.exists() and target.stat().st_size == info.file_size:
                        continue
                    with zf.open(info) as src, open(target, "wb") as dst:
                        dst.write(src.read())
                    # LWJGL 3 carrega por <lib>.so/.dll direto do library path tambem
                    mirror = natives_dir / os.path.basename(info.filename)
                    if not mirror.exists():
                        try:
                            with open(mirror, "wb") as dst2:
                                dst2.write(target.read_bytes())
                        except OSError:
                            pass
        except (zipfile.BadZipFile, OSError) as exc:
            log("  aviso: nao consegui extrair %s (%s)" % (jar.name, exc))

    # java.library.path do snapshot aponta para <natives>/java: espelha tudo la
    java_dir = ensure_dir(natives_dir / "java")
    for dll in natives_dir.glob("*.dll"):
        mirror = java_dir / dll.name
        if not mirror.exists() or mirror.stat().st_size != dll.stat().st_size:
            try:
                mirror.write_bytes(dll.read_bytes())
            except OSError:
                pass
    stamp.write_text(json.dumps(manifest), encoding="utf-8")
    return natives_dir


def find_java(component, mc_dir, override=None):
    if override:
        return Path(override)
    if os.environ.get("MCNX_JAVA"):
        return Path(os.environ["MCNX_JAVA"])
    if component:
        base = Path(mc_dir) / "runtime" / component / "windows-x64" / component / "bin"
        for exe in ("javaw.exe", "java.exe"):
            if (base / exe).exists():
                return base / exe
    # fallback: runtime baixado pelo MCNX (Adoptium / Temurin)
    try:
        comp_low = str(component or "").lower()
        want_major = 21 if ("delta" in comp_low or "21" in comp_low) else (
            17 if ("gamma" in comp_low or "beta" in comp_low or "17" in comp_low) else (
                8 if ("legacy" in comp_low or "8" in comp_low) else 21
            )
        )
        rt_base = Path(HOME) / "runtimes" / ("temurin-%d" % want_major)
        if rt_base.is_dir():
            for exe in ("javaw.exe", "java.exe"):
                if (rt_base / "bin" / exe).is_file():
                    return rt_base / "bin" / exe
            for sub in sorted(rt_base.iterdir()):
                if sub.is_dir():
                    for exe in ("javaw.exe", "java.exe"):
                        if (sub / "bin" / exe).is_file():
                            return sub / "bin" / exe
    except Exception:
        pass
    # fallback: runtime do launcher (appx) e depois PATH
    appx = Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.4297127D64EC6_8wekyb3d8bbwe" / "LocalCache" / "Local" / "runtime"
    if component and appx.exists():
        candidate = appx / component / "windows-x64" / component / "bin" / "javaw.exe"
        if candidate.exists():
            return candidate
    import shutil as _shutil
    found = _shutil.which("javaw") or _shutil.which("java")
    if found:
        return Path(found)
    raise RuntimeError(
        "Nenhum Java %s encontrado. Abra o jogo uma vez pelo launcher oficial para "
        "baixar o runtime, ou passe --java CAMINHO." % (component or "compativel")
    )


_JAVA_MAJOR_CACHE = {}


def detect_java_major(java_path):
    """Detecta a versao major do Java (ex: 8, 17, 21, 25) lendo o arquivo 'release' sem abrir processo."""
    if not java_path:
        return 0
    key = str(java_path).lower()
    if key in _JAVA_MAJOR_CACHE:
        return _JAVA_MAJOR_CACHE[key]
    major = 0
    try:
        rel = Path(java_path).resolve().parent.parent / "release"
        if rel.is_file():
            txt = rel.read_text(encoding="utf-8", errors="replace")
            m = re.search(r'JAVA_VERSION\s*=\s*"([^"]+)"', txt)
            if m:
                ver = m.group(1)
                if ver.startswith("1."):
                    parts = ver.split(".")
                    major = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 8
                else:
                    m2 = re.match(r"(\d+)", ver)
                    if m2:
                        major = int(m2.group(1))
    except Exception:
        major = 0
    _JAVA_MAJOR_CACHE[key] = major
    return major


def build_jvm_tuning_args(profile, java_major, memory_gb=4):
    """Retorna flags seguras de Garbage Collector conforme o perfil escolhido e versao do Java."""
    prof = str(profile or "auto").lower().strip()
    if prof == "none":
        return []
    mem = int(memory_gb or 4)
    g1_args = [
        "-XX:+UseG1GC",
        "-XX:+ParallelRefProcEnabled",
        "-XX:MaxGCPauseMillis=50",
        "-XX:+UnlockExperimentalVMOptions",
        "-XX:+DisableExplicitGC",
        "-XX:G1NewSizePercent=30",
        "-XX:G1ReservePercent=20",
        "-XX:G1HeapRegionSize=8M",
    ]
    if prof == "g1gc":
        return g1_args
    if prof in ("auto", "zgc"):
        if java_major >= 23:
            # Java 23+: Generational ZGC ja e o padrao (flag -XX:+ZGenerational removida no Java 24+)
            return ["-XX:+UseZGC"]
        if java_major >= 21 and (prof == "zgc" or mem >= 3):
            return ["-XX:+UseZGC", "-XX:+ZGenerational"]
        return g1_args
    return []


def ensure_assets(mc_dir, chain, quiet=False, progress_cb=None):
    """Baixa o assetIndex e todos os objetos faltantes em assets/objects em paralelo.

    Permite iniciar uma versao nova em 1 clique (sem precisar abrir Vanilla e fechar).
    Retorna quantidade de objetos baixados.
    """
    asset_index = chain_first(chain, "assetIndex") or {}
    idx_id = asset_index.get("id")
    idx_url = asset_index.get("url")
    if not idx_id or not idx_url:
        return 0
    assets_root = Path(mc_dir) / "assets"
    idx_file = assets_root / "indexes" / (str(idx_id) + ".json")
    _ensure_artifact(idx_file, idx_url, asset_index.get("sha1"), asset_index.get("size"), quiet=quiet)
    if not idx_file.exists():
        return 0
    try:
        data = json.loads(idx_file.read_text(encoding="utf-8"))
    except Exception:
        return 0
    objects = data.get("objects")
    if not isinstance(objects, dict) or not objects:
        return 0

    obj_root = assets_root / "objects"
    missing = []
    seen_hashes = set()
    for _name, meta in objects.items():
        if not isinstance(meta, dict):
            continue
        h = str(meta.get("hash") or "").lower().strip()
        if len(h) < 4 or not re.match(r"^[0-9a-f]{40}$", h) or h in seen_hashes:
            continue
        seen_hashes.add(h)
        sz = meta.get("size")
        prefix = h[:2]
        target = obj_root / prefix / h
        if target.exists():
            if sz is not None:
                try:
                    if target.stat().st_size == int(sz):
                        continue
                except (OSError, TypeError, ValueError):
                    pass
            else:
                continue
        url = "https://resources.download.minecraft.net/%s/%s" % (prefix, h)
        missing.append((target, url, h, sz))

    if not missing:
        return 0
    total = len(missing)
    done = 0
    workers = min(10, total)
    if not quiet:
        log("Baixando %d recurso(s) do jogo (assets)..." % total)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(download, u, t, h, sz, True): t for (t, u, h, sz) in missing}
        for fut in as_completed(futs):
            t_path = futs[fut]
            fut.result()
            done += 1
            if progress_cb and (done == total or done == 1 or done % 8 == 0):
                try:
                    progress_cb(done, total, t_path.name)
                except Exception:
                    pass
    return total


def build_plan(mc_dir, version_id, account=None, options=None):
    options = options or {}
    chain = version_chain(mc_dir, version_id)
    qp_world = str(options.get("quick_play_world") or "").strip()
    qp_server = str(options.get("quick_play_server") or "").strip()
    features = {"is_demo_user": False, "has_custom_resolution": bool(options.get("width")),
                "has_quick_plays_support": bool(qp_world or qp_server),
                "is_quick_play_singleplayer": bool(qp_world),
                "is_quick_play_multiplayer": bool(qp_server),
                "is_quick_play_realms": False}

    client_jar_id = version_id
    for entry in chain:
        if (entry.get("downloads") or {}).get("client") or entry.get("jar"):
            client_jar_id = entry.get("jar") or entry.get("id") or version_id
            break

    classpath_paths, native_jars = build_classpath(
        mc_dir, chain, version_id, quiet=options.get("quiet"), progress_cb=options.get("progress_cb")
    )
    if options.get("ensure_assets", True):
        ensure_assets(mc_dir, chain, quiet=options.get("quiet"), progress_cb=options.get("assets_progress_cb"))
    natives_dir = ensure_dir(Path(DATA_DIR) / "natives" / ("%s-%s" % (version_id, "windows")))
    if native_jars:
        extract_natives(native_jars, natives_dir)

    java_component = None
    for entry in chain:
        jv = entry.get("javaVersion")
        if jv and jv.get("component"):
            java_component = jv["component"]
            break

    plan = LaunchPlan()
    plan.java = find_java(java_component, mc_dir, options.get("java"))
    plan.natives_dir = natives_dir
    plan.classpath = classpath_paths
    plan.cwd = str(mc_dir)

    asset_index = chain_first(chain, "assetIndex") or {}
    asset_index_id = asset_index.get("id") or "legacy"

    account = account or {"name": "Player", "uuid": "00000000000000000000000000000000",
                          "access_token": "0", "user_type": "legacy"}
    if not account.get("uuid"):
        account["uuid"] = hashlib.md5(("OfflinePlayer:" + account.get("name", "Player")).encode()).hexdigest()

    classpath = os.pathsep.join(str(p) for p in classpath_paths)
    stats = os.stat(str(mc_dir)) if Path(mc_dir).exists() else None
    user_props = "{}"
    quick_play_path = Path(DATA_DIR) / "quickplay" / (version_id + ".json")
    ensure_dir(quick_play_path.parent)
    if not quick_play_path.exists():
        quick_play_path.write_text(json.dumps({"path": str(Path(mc_dir) / "quickPlay")}), encoding="utf-8")

    substitutions = {
        "natives_directory": str(natives_dir),
        "launcher_name": LAUNCHER_BRAND,
        "launcher_version": LAUNCHER_VERSION,
        "classpath": classpath,
        "classpath_separator": os.pathsep,
        "library_directory": str(Path(mc_dir) / "libraries"),
        "version_name": version_id,
        "version_type": chain_first(chain, "type", "release"),
        "game_directory": str(mc_dir),
        "assets_root": str(Path(mc_dir) / "assets"),
        "assets_index_name": asset_index_id,
        "auth_player_name": account.get("name", "Player"),
        "auth_uuid": account.get("uuid", ""),
        "auth_access_token": account.get("access_token", "0"),
        "auth_session": account.get("access_token", "0"),
        "auth_xuid": account.get("xuid", ""),
        "user_type": account.get("user_type", "msa"),
        "clientid": MSA_CLIENT_ID,
        "user_properties": user_props,
        "resolution_width": str(options.get("width") or 1920),
        "resolution_height": str(options.get("height") or 1080),
        "quickPlayPath": str(quick_play_path),
        "quickPlaySingleplayer": options.get("quick_play_world", ""),
        "quickPlayMultiplayer": options.get("quick_play_server", ""),
        "quickPlayRealms": "",
        "game_assets": str(Path(mc_dir) / "resources"),
    }

    def subst(text):
        def repl(match):
            return substitutions.get(match.group(1), match.group(0))
        return re.sub(r"\$\{([A-Za-z0-9_]+)\}", repl, text)

    jvm_args = [subst(a) for a in flatten_arguments(chain, "jvm", features)]
    # Versoes antigas nao declaram -cp; garante classpath + library path explicitos.
    def has_flag(prefix):
        return any(a == prefix or a.startswith(prefix + " ") for a in jvm_args)

    if not has_flag("-cp") and not has_flag("-classpath"):
        jvm_args = ["-Djava.library.path=" + str(natives_dir)] + jvm_args + ["-cp", classpath]
    elif not has_flag("-Djava.library.path"):
        jvm_args = ["-Djava.library.path=" + str(natives_dir)] + jvm_args

    game_args = [subst(a) for a in flatten_arguments(chain, "game", features)]
    if not game_args:
        game_args = [subst(a) for a in legacy_game_arguments(chain)]
        if options.get("width") and options.get("height"):
            game_args.extend(["--width", str(options["width"]), "--height", str(options["height"])])
    if options.get("fullscreen") and "--fullscreen" not in game_args:
        game_args.append("--fullscreen")

    logging_meta = chain_first(chain, "logging") or {}
    client_log = (logging_meta.get("client") or {})
    log_argument = client_log.get("argument")
    if log_argument and client_log.get("file", {}).get("id"):
        log_file = Path(mc_dir) / "assets" / "log_configs" / client_log["file"]["id"]
        if not log_file.exists() and client_log["file"].get("url"):
            try:
                download(client_log["file"]["url"], log_file, client_log["file"].get("sha1"),
                         client_log["file"].get("size"), quiet=True)
            except Exception as exc:
                log("  aviso: log config nao baixado (%s)" % exc)
        if log_file.exists():
            jvm_args.append(subst(log_argument.replace("${path}", str(log_file))))

    default_user_jvm = []
    for entry in chain:
        raw = (entry.get("arguments") or {}).get("default-user-jvm")
        if raw:
            default_user_jvm = [subst(a) for a in flatten_arguments([{"arguments": {"default-user-jvm": raw}}], "default-user-jvm", features)]
            break

    memory = list(options.get("memory_jvm") or [])
    if any(a.startswith("-Xmx") for a in default_user_jvm):
        memory = [m for m in memory if not m.startswith("-Xm")]  # evita -Xmx duplicado

    # Flags de otimizacao de Garbage Collector (ZGC/G1GC) quando nao houver outro GC definido
    all_existing_jvm = list(jvm_args) + list(default_user_jvm) + memory
    has_gc = any(re.match(r"^-XX:\+Use.*GC$", a) for a in all_existing_jvm)
    tuning = []
    if not has_gc and options.get("jvm_profile") is not None:
        jmajor = detect_java_major(plan.java)
        tuning = build_jvm_tuning_args(options.get("jvm_profile"), jmajor, options.get("memory_gb", 4))

    plan.jvm_args = list(jvm_args) + list(default_user_jvm) + tuning + [m for m in memory if m]
    plan.game_args = game_args
    plan.main_class = chain_first(chain, "mainClass")
    if not plan.main_class:
        raise RuntimeError("mainClass ausente em %s" % version_id)
    return plan


def plan_command(plan):
    return [str(plan.java)] + plan.jvm_args + [plan.main_class] + plan.game_args


# --------------------------------------------------------------------------- #
# autenticacao Microsoft
# --------------------------------------------------------------------------- #
def decode_jwt(token):
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload).decode("utf-8"))
    except Exception:
        return {}


def load_account():
    data = _load_secret_json(ACCOUNT_FILE)
    return data if isinstance(data, dict) else None


def _load_accounts_map():
    raw = _load_secret_json(ACCOUNTS_FILE)
    if isinstance(raw, dict) and isinstance(raw.get("accounts"), dict):
        return raw["accounts"]
    return {}


def _save_accounts_map(accounts_map):
    _save_secret_json(ACCOUNTS_FILE, {"accounts": accounts_map}, indent=1)


def save_account(data):
    _save_secret_json(ACCOUNT_FILE, data, indent=1)
    try:
        if isinstance(data, dict) and data.get("uuid"):
            accs = _load_accounts_map()
            accs[str(data["uuid"])] = dict(data)
            _save_accounts_map(accs)
    except Exception:
        pass


def list_saved_accounts():
    """Retorna lista de contas Microsoft salvas (DPAPI), colocando a conta ativa primeiro."""
    cur = load_account()
    accs = _load_accounts_map()
    if isinstance(cur, dict) and cur.get("uuid") and str(cur["uuid"]) not in accs:
        accs[str(cur["uuid"])] = dict(cur)
    cur_uuid = str(cur.get("uuid") or "") if isinstance(cur, dict) else ""
    out = []
    for uid, a in accs.items():
        if isinstance(a, dict) and a.get("name"):
            entry = dict(a)
            entry["active"] = (str(uid) == cur_uuid)
            out.append(entry)
    out.sort(key=lambda x: (not x.get("active"), str(x.get("name") or "").lower()))
    return out


def switch_saved_account(uuid):
    """Alterna a conta Microsoft ativa para outra conta ja salva em accounts.json."""
    uid = str(uuid or "").strip()
    if not uid:
        return None
    accs = _load_accounts_map()
    target = accs.get(uid)
    if not isinstance(target, dict):
        return None
    _save_secret_json(ACCOUNT_FILE, target, indent=1)
    return target


def remove_saved_account(uuid):
    """Remove uma conta especifica da lista salva; se era a ativa, promove outra se houver."""
    uid = str(uuid or "").strip()
    accs = _load_accounts_map()
    if uid in accs:
        del accs[uid]
        _save_accounts_map(accs)
    cur = load_account()
    if isinstance(cur, dict) and str(cur.get("uuid") or "") == uid:
        if accs:
            nxt = next(iter(accs.values()))
            _save_secret_json(ACCOUNT_FILE, nxt, indent=1)
        else:
            logout_account()
    return True


def xbox_live(ms_access_token):
    payload = {
        "Properties": {"AuthMethod": "RPS", "SiteName": "user.auth.xboxlive.com",
                       "RpsTicket": "d=" + ms_access_token},
        "RelyingParty": "http://auth.xboxlive.com",
        "TokenType": "JWT",
    }
    xbl = http("https://user.auth.xboxlive.com/user/authenticate", payload,
               headers={"Accept": "application/json"})
    xsts_payload = {
        "Properties": {"SandboxId": "RETAIL", "UserTokens": [xbl["Token"]]},
        "RelyingParty": "rp://api.minecraftservices.com/",
        "TokenType": "JWT",
    }
    try:
        xsts = http("https://xsts.auth.xboxlive.com/xsts/authorize", xsts_payload,
                    headers={"Accept": "application/json"})
    except RuntimeError as exc:
        text = str(exc)
        if "2148916233" in text:
            raise RuntimeError("Esta conta Microsoft nao tem uma conta Xbox. Crie em xbox.com antes.")
        if "2148916238" in text:
            raise RuntimeError("Conta infantil: precisa ser adicionada a uma Familia Microsoft.")
        raise
    uhs = xsts["DisplayClaims"]["xui"][0]["uhs"]
    return uhs, xsts["Token"]


def minecraft_login(uhs, xsts_token):
    payload = {"identityToken": "XBL3.0 x=%s;%s" % (uhs, xsts_token)}
    mc = http("https://api.minecraftservices.com/authentication/login_with_xbox", payload)
    token = mc.get("access_token")
    if not token:
        raise RuntimeError("API do Minecraft nao retornou token: %s" % mc)
    try:
        profile = http("https://api.minecraftservices.com/minecraft/profile",
                       headers={"Authorization": "Bearer " + token})
    except RuntimeError as exc:
        if "404" in str(exc):
            raise RuntimeError("Esta conta nao possui Minecraft: Java Edition.")
        raise
    jwt = decode_jwt(token)
    return {
        "access_token": token,
        "expires_at": time.time() + int(mc.get("expires_in") or 86000),
        "name": profile.get("name"),
        "uuid": (profile.get("id") or "").replace("-", ""),
        "xuid": jwt.get("xuid") or "",
        "user_type": "msa",
    }


def auth_begin():
    """Pede um device code e grava em disco (pode ser retomado depois)."""
    dc = post_form(DEVICE_CODE_URL, {"client_id": MSA_CLIENT_ID, "scope": MSA_SCOPE})
    pending = {
        "device_code": dc["device_code"],
        "user_code": dc.get("user_code"),
        "verification_uri": dc.get("verification_uri") or "https://www.microsoft.com/link",
        "interval": int(dc.get("interval") or 5),
        "expires_at": time.time() + int(dc.get("expires_in") or 900),
    }
    _save_secret_json(AUTH_PENDING, pending)
    return pending


def auth_poll(pending=None, quiet=False, cancel_event=None):
    """Aguarda a autorizacao do device code pendente e salva a conta.

    cancel_event (opcional): objeto com .is_set()/.wait(timeout) (ex.: threading.Event).
    Se setado, a espera termina na hora, o AUTH_PENDING e apagado e levanta
    RuntimeError("Login cancelado.") (o caller distingue cancelamento de erro).
    """
    if pending is None:
        if not AUTH_PENDING.exists():
            raise RuntimeError("Nenhum login pendente. Rode 'mcnx.py login'.")
        pending = _load_secret_json(AUTH_PENDING)
        if not isinstance(pending, dict):
            raise RuntimeError("Login pendente invalido. Rode 'mcnx.py login'.")
    interval = int(pending.get("interval") or 5)
    deadline = min(pending.get("expires_at") or 0, time.time() + 1800)

    def _cancelled():
        return cancel_event is not None and cancel_event.is_set()

    def _cancel():
        try:
            AUTH_PENDING.unlink()
        except OSError:
            pass
        raise RuntimeError("Login cancelado.")

    while time.time() < deadline:
        if _cancelled():
            _cancel()
        if cancel_event is not None and hasattr(cancel_event, "wait"):
            if cancel_event.wait(interval):
                _cancel()
        else:
            time.sleep(interval)
        if _cancelled():
            _cancel()
        try:
            token = post_form(TOKEN_URL, {
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                "client_id": MSA_CLIENT_ID, "device_code": pending["device_code"],
            })
        except RuntimeError as exc:
            text = str(exc)
            # Microsoft manda o codigo AADSTS (authorization_pending = 70016)
            if "authorization_pending" in text or "AADSTS70016" in text:
                continue
            if "slow_down" in text or "AADSTS50196" in text:
                interval += 2
                continue
            if "expired_token" in text or "AADSTS70020" in text or "AADSTS70019" in text:
                raise RuntimeError("Codigo expirado. Rode 'mcnx.py login' de novo.")
            if "authorization_declined" in text or "AADSTS70017" in text:
                raise RuntimeError("Login cancelado.")
            raise
        uhs, xsts = xbox_live(token["access_token"])
        data = minecraft_login(uhs, xsts)
        data["refresh_token"] = token.get("refresh_token")
        save_account(data)
        try:
            AUTH_PENDING.unlink()
        except OSError:
            pass
        if not quiet:
            log("Logado como %s" % data.get("name"))
        return data
    raise RuntimeError("Tempo esgotado aguardando autorizacao.")


def logout_account():
    """Remove a conta salva e qualquer login pendente deste computador.

    Retorna True se existia uma conta salva e ela foi removida. Nao toca em
    settings, estado da GUI nem mods.
    """
    removed = False
    for path in (ACCOUNT_FILE, AUTH_PENDING):
        try:
            if path.exists():
                path.unlink()
                if path == ACCOUNT_FILE:
                    removed = True
        except OSError:
            pass
    return removed


def device_code_login():
    pending = auth_begin()
    ensure_console()
    log("")
    log("  Acesse: %s" % pending["verification_uri"])
    log("  Codigo: %s" % pending["user_code"])
    try:
        os.startfile(pending["verification_uri"])
    except Exception:
        pass
    return auth_poll(pending)


def refresh_account(account):
    refresh_token = account.get("refresh_token")
    if not refresh_token:
        return None
    try:
        token = post_form(TOKEN_URL, {
            "grant_type": "refresh_token", "client_id": MSA_CLIENT_ID,
            "refresh_token": refresh_token, "scope": MSA_SCOPE,
        })
        uhs, xsts = xbox_live(token["access_token"])
        data = minecraft_login(uhs, xsts)
    except Exception:
        return None
    data["refresh_token"] = token.get("refresh_token", refresh_token)
    save_account(data)
    return data


def _token_fresh(account, margin=300):
    """True se a conta tem access_token e expires_at numerico dentro da margem."""
    if not isinstance(account, dict) or not account.get("access_token"):
        return False
    try:
        expires_at = float(account.get("expires_at"))
    except (TypeError, ValueError):
        return False
    return expires_at > time.time() + margin


def current_account(allow_prompt=True):
    account = load_account()
    if account and _token_fresh(account, 300):
        return account
    if account:
        try:
            refreshed = refresh_account(account)
        except Exception:
            refreshed = None
        if refreshed:
            return refreshed
    if not allow_prompt:
        return None
    data = device_code_login()
    if not isinstance(data, dict) or not data.get("access_token"):
        raise RuntimeError("Login nao retornou uma conta valida.")
    # auth_poll ja salva a conta; garante que o refresh_token tambem ficou em disco.
    if data.get("refresh_token"):
        try:
            saved = load_account() or {}
        except Exception:
            saved = {}
        if saved.get("refresh_token") != data.get("refresh_token"):
            save_account(data)
    log("  logado como %s" % data.get("name"))
    return data


def offline_account(name=None):
    name = name or "Player"
    return {"name": name, "uuid": hashlib.md5(("OfflinePlayer:" + name).encode()).hexdigest(),
            "access_token": "0", "user_type": "legacy", "offline": True}


# --------------------------------------------------------------------------- #
# perfis / versoes
# --------------------------------------------------------------------------- #
def load_profiles():
    if PROFILES_FILE.exists():
        try:
            return json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def profile_java_args():
    """Reaproveita os argumentos de JVM que voce ja usa nos perfis do launcher."""
    source = MC_DIR / "launcher_profiles.json"
    args = []
    if not source.exists():
        return ["-Xmx8G"]
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
        profiles = data.get("profiles") or {}
        for profile in profiles.values():
            raw = (profile.get("javaArgs") or "").strip()
            if raw:
                for token in raw.split():
                    if re.match(r"^-Xm[ms]\S+$", token):
                        args.append(token)
                if any(a.startswith("-Xmx") for a in args):
                    break
    except Exception:
        pass
    return ["-Xmx8G"] if not args else [a for a in args if not a.startswith("-Xms")] or ["-Xmx8G"]


def installed_versions():
    root = Path(MC_DIR) / "versions"
    if not root.exists():
        return []
    items = []
    for folder in root.iterdir():
        if not folder.is_dir():
            continue
        meta = folder / (folder.name + ".json")
        if not meta.exists():
            continue
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        jar_id = data.get("jar") or data.get("id") or folder.name
        if not isinstance(jar_id, str) or not jar_id:
            jar_id = folder.name
        jar = folder / (folder.name + ".jar")
        available = jar.exists()
        if not available and data.get("inheritsFrom"):
            try:
                available = (root / jar_id / (jar_id + ".jar")).exists()
            except (TypeError, OSError):
                available = False
        items.append({
            "id": folder.name,
            "type": data.get("type") or "release",
            "release_time": data.get("releaseTime") or "",
            "parent": data.get("inheritsFrom"),
            "ready": bool(available),
        })
    items.sort(key=lambda i: (i["release_time"], i["id"]), reverse=True)
    return items


def default_version():
    profiles = load_profiles()
    if profiles.get("default"):
        return profiles["default"]
    for item in installed_versions():
        if item["ready"] and item["type"] == "release" and item["id"].startswith("1."):
            return item["id"]
    ready = [i for i in installed_versions() if i["ready"]]
    return ready[0]["id"] if ready else None


def redact_command(command):
    """Copia o comando substituindo segredos (--accessToken/--session) por '***'."""
    secret_flags = ("--accessToken", "--session")
    redacted = []
    hide_next = False
    for arg in command:
        text = str(arg)
        if hide_next:
            redacted.append("***")
            hide_next = False
            continue
        if text in secret_flags:
            redacted.append(text)
            hide_next = True
            continue
        if any(text.startswith(flag + "=") for flag in secret_flags):
            redacted.append(text.split("=", 1)[0] + "=***")
            continue
        redacted.append(text)
    return redacted


# --------------------------------------------------------------------------- #
# comandos
# --------------------------------------------------------------------------- #
def cmd_launch(args):
    quiet_stdio()
    options = {
        "java": args.java,
        "width": args.width,
        "height": args.height,
        "memory_jvm": profile_java_args() if not args.no_memory_flag else [],
        "quiet": True,
    }
    version = args.version or default_version()
    if not version:
        ensure_console()
        die("Nenhuma versao instalada encontrada.")

    if args.offline:
        account = offline_account(args.name or args.username)
    else:
        account = current_account(allow_prompt=not args.no_prompt)
        if account is None or not account.get("access_token"):
            account = offline_account(args.name or args.username)

    try:
        plan = build_plan(MC_DIR, version, account, options)
    except Exception as exc:
        ensure_console()
        die("Falha ao montar o comando: %s" % exc)

    command = plan_command(plan)
    if args.dry_run:
        ensure_console()
        safe_command = redact_command(command)
        log(" ".join('"%s"' % c if " " in c else c for c in safe_command))
        return 0

    log_path = ensure_dir(HOME / "logs") / ("launch-%s.log" % re.sub(r"[^A-Za-z0-9_.-]", "_", version))
    with open(log_path, "ab") as logf:
        logf.write(("=== %s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), version)).encode())
        try:
            proc = subprocess.Popen(command, cwd=plan.cwd, stdin=subprocess.DEVNULL,
                                    stdout=logf, stderr=logf, close_fds=True,
                                    creationflags=0x00000008)  # DETACHED_PROCESS
        except OSError as exc:
            ensure_console()
            die("Nao consegui iniciar o Java (%s). Comando salvo em %s" % (exc, log_path))
    if not args.detach:
        try:
            proc.wait(timeout=15)
        except Exception:
            pass
    return 0


def cmd_versions(args):
    items = installed_versions()
    if not items:
        log("Nenhuma versao em %s" % (Path(MC_DIR) / "versions"))
        return 1
    log("%-46s %-10s %s" % ("VERSAO", "TIPO", "STATUS"))
    for item in items:
        status = "ok" if item["ready"] else "falta jar"
        if item["parent"]:
            status += " (pai: %s)" % item["parent"]
        log("%-46s %-10s %s" % (item["id"], item["type"], status))
    return 0


def cmd_resolve(args):
    version = args.version or default_version()
    account = offline_account(args.name) if args.offline else (current_account(False) or offline_account(args.name))
    plan = build_plan(MC_DIR, version, account, {"java": args.java, "quiet": False})
    log("java: %s" % plan.java)
    log("natives: %s" % plan.natives_dir)
    log("classpath: %d entradas" % len(plan.classpath))
    log("")
    log(" ".join('"%s"' % c if (" " in c or ";" in c) else c for c in redact_command(plan_command(plan))))
    return 0


def cmd_shortcuts(args):
    desktop = Path(os.path.expanduser("~")) / "Desktop"
    if not desktop.exists():
        desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    icon = Path(HOME) / "minecraft.ico"
    if not icon.exists():
        # gera o icone a partir das texturas do proprio jogo
        generator = Path(__file__).resolve().with_name("make_icon.py")
        if generator.exists():
            try:
                subprocess.run([sys.executable, str(generator), "--out", str(icon)],
                               capture_output=True, timeout=120)
            except Exception:
                pass
    if not icon.exists():
        for fallback in (Path(__file__).resolve().with_name("mcnx.ico"),
                         Path(__file__).resolve().with_name("mcnx.png"),
                         Path(__file__).resolve().with_name("minecraft.ico")):
            if fallback.exists():
                ensure_dir(HOME)
                try:
                    icon.write_bytes(fallback.read_bytes())
                    break
                except OSError:
                    pass
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.exists():
        pythonw = Path(sys.executable)
    script = Path(__file__).resolve()

    targets = args.versions or [default_version()]
    targets = [t for t in targets if t]
    if not targets:
        die("Nenhuma versao para criar atalho.")

    created = []
    ps_lines = ["$ErrorActionPreference='Stop'", "$sh = New-Object -ComObject WScript.Shell"]
    for version in targets:
        lnk = desktop / ("Minecraft %s.lnk" % version)
        ps_lines.append("$s = $sh.CreateShortcut('%s')" % str(lnk))
        ps_lines.append("$s.TargetPath = '%s'" % str(pythonw))
        ps_lines.append("$s.Arguments = '\"%s\" launch \"%s\" --detach'" % (str(script), version))
        ps_lines.append("$s.WorkingDirectory = '%s'" % str(MC_DIR))
        if icon.exists():
            ps_lines.append("$s.IconLocation = '%s,0'" % str(icon))
        ps_lines.append("$s.Description = 'Minecraft %s sem launcher (MCNX)'" % version)
        ps_lines.append("$s.WindowStyle = 7")
        ps_lines.append("$s.Save()")
        created.append(str(lnk))
    ps_lines.append("exit 0")
    ps_script = Path(HOME) / "make_shortcuts.ps1"
    ensure_dir(HOME)
    ps_script.write_text("\r\n".join(ps_lines), encoding="utf-8-sig")
    result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                             "-File", str(ps_script)], capture_output=True, text=True)
    if result.returncode != 0:
        die("Falha ao criar atalhos: %s" % (result.stderr.strip() or result.stdout.strip()))
    for path in created:
        log("atalho criado: %s" % path)
    return 0


def cmd_doctor(args):
    log("%s %s" % (APP_NAME, LAUNCHER_VERSION))
    log("python: %s" % sys.version.split()[0])
    log("mc_dir: %s (%s)" % (MC_DIR, "ok" if MC_DIR.exists() else "AUSENTE"))
    log("data:   %s" % DATA_DIR)
    account = load_account()
    if account and account.get("access_token"):
        left = int((account.get("expires_at", 0) - time.time()) / 3600)
        log("conta:  %s (token %s, %dh)" % (account.get("name"), "valido" if left > 0 else "vencido", max(left, 0)))
    else:
        log("conta:  sem login (rode: mcnx.py login)")
    items = installed_versions()
    log("versoes: %d em %s" % (len(items), Path(MC_DIR) / "versions"))
    try:
        log("java default: %s" % find_java(None, MC_DIR))
    except Exception as exc:
        log("java default: %s" % exc)
    if PROFILES_FILE.exists():
        log("perfis: %s" % json.dumps(load_profiles()))
    log("memoria: %s" % " ".join(profile_java_args()))
    return 0


def cmd_login(args):
    ensure_console()
    account = load_account()
    if account and _token_fresh(account, 0) and not args.force:
        log("Ja logado como %s (expira em %dh). Use --force para reconectar."
            % (account.get("name"), int((float(account["expires_at"]) - time.time()) / 3600)))
        return 0
    data = device_code_login()
    if not isinstance(data, dict) or not data.get("access_token"):
        die("Login nao retornou uma conta valida.")
    log("")
    log("Logado como %s (%s). Token renova sozinho por ~90 dias." % (data.get("name"), data.get("uuid")))
    return 0


def cmd_logout(args):
    if ACCOUNT_FILE.exists():
        ACCOUNT_FILE.unlink()
    log("Conta removida deste computador.")
    return 0


def cmd_play(args):
    """Alias amigavel para o atalho padrao."""
    return cmd_launch(args)


def build_parser():
    parser = argparse.ArgumentParser(prog="mcnx", description="Minecraft Java sem launcher.")
    parser.add_argument("--version", default=None, help="versao do Minecraft (padrao: a mais recente instalada)")
    sub = parser.add_subparsers(dest="command")

    def add_launch_opts(p, with_detach=True):
        p.add_argument("version", nargs="?", default=None, help="versao do Minecraft")
        p.add_argument("-v", "--version-flag", dest="version_flag", default=None)
        p.add_argument("--offline", action="store_true", help="entra sem conta Microsoft (singleplayer)")
        p.add_argument("--name", default=None, help="nome usado no modo offline")
        p.add_argument("--uuid", default=None)
        p.add_argument("--java", default=None, help="caminho do javaw.exe")
        p.add_argument("--width", type=int, default=None)
        p.add_argument("--height", type=int, default=None)
        p.add_argument("--no-memory-flag", action="store_true", help="nao reaproveita o -Xmx dos perfis")
        p.add_argument("--no-prompt", action="store_true", help="nao pede login interativo")
        p.add_argument("--dry-run", action="store_true", help="mostra o comando sem executar")
        if with_detach:
            p.add_argument("--detach", action="store_true", help="nao espera o processo terminar")

    p_launch = sub.add_parser("launch", help="abre o jogo")
    add_launch_opts(p_launch)
    p_launch.set_defaults(func=cmd_launch)

    p_play = sub.add_parser("play", help="alias de launch")
    add_launch_opts(p_play)
    p_play.set_defaults(func=cmd_play)

    p_versions = sub.add_parser("versions", help="lista versoes instaladas")
    p_versions.set_defaults(func=cmd_versions)

    p_resolve = sub.add_parser("resolve", help="mostra o comando java montado")
    add_launch_opts(p_resolve, with_detach=False)
    p_resolve.set_defaults(func=cmd_resolve)

    p_short = sub.add_parser("shortcuts", help="cria atalhos no Desktop")
    p_short.add_argument("versions", nargs="*")
    p_short.set_defaults(func=cmd_shortcuts)

    p_doctor = sub.add_parser("doctor", help="diagnostico")
    p_doctor.set_defaults(func=cmd_doctor)

    p_login = sub.add_parser("login", help="login Microsoft (device code)")
    p_login.add_argument("--force", action="store_true")
    p_login.set_defaults(func=cmd_login)

    p_logout = sub.add_parser("logout", help="esquece a conta")
    p_logout.set_defaults(func=cmd_logout)

    for p in (parser,):
        pass
    parser.set_defaults(func=cmd_launch)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    # -v/--version-flag tem prioridade sobre a posicional
    if getattr(args, "version_flag", None):
        args.version = args.version_flag
    if getattr(args, "command", None) is None:
        # sem subcomando: completa os defaults do launch
        for key, value in {"offline": False, "name": None, "uuid": None, "java": None,
                           "width": None, "height": None, "no_memory_flag": False,
                           "no_prompt": False, "dry_run": False, "detach": True}.items():
            if not hasattr(args, key):
                setattr(args, key, value)
        args.func = cmd_launch
    try:
        return args.func(args) or 0
    except KeyboardInterrupt:
        return 130
    except SystemExit:
        raise
    except Exception as exc:
        ensure_console()
        log("ERRO: %s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
