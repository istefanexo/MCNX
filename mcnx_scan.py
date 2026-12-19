# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
# Official project: Nexo — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
"""
MCNX Scan - verificacao local heuristica de seguranca para jars de mods (WP7).

Nao e antivirus: e uma camada extra que procura padroes conhecidos de
stealer/cookie-grabber/exfil/persistencia/execucao suspeita dentro do jar
(entries e conteudo textual/binario legivel) antes de gravar/ativar o mod.

API publica:
    scan_jar_bytes(raw, filename="mod.jar") -> dict
    scan_jar_path(path) -> dict

Resultado:
    {"ok": bool, "risk": "low"|"medium"|"high", "blocked": bool,
     "findings": [{"severity": "high"|"medium", "code": str, "detail": str}],
     "summary": str}

- blocked=True somente quando ha achado HIGH; ok = not blocked.
- MEDIUM gera aviso (nao bloqueia); LOW nao gera ruido.
- Entradas limitadas (300 MB de jar, 5000 entries, 150 MB de bytes
  escaneados, 16 MB por entry) para evitar zip bomb / consumo excessivo.
- Jars aninhados em META-INF/jars/ e META-INF/jarjar/ sao escaneados
  recursivamente (profundidade maxima 3), com prefixo "jar aninhado <nome>: ".

Somente stdlib (zipfile, io, re, pathlib); sem rede; Python 3.8+.
"""

import io
import re
import zipfile
from pathlib import Path

MAX_JAR_BYTES = 300 * 1024 * 1024      # jar maior que isso: nao escaneia o conteudo
MAX_ENTRIES = 5000                     # teto de entries por zip
MAX_TOTAL_SCAN = 150 * 1024 * 1024     # teto total de bytes lidos (todos os zips/niveis)
MAX_ENTRY_BYTES = 16 * 1024 * 1024     # teto por entry lido
MAX_NESTED_DEPTH = 3                   # profundidade maxima de jars aninhados
MAX_FINDINGS = 50

_RISK_RANK = {"low": 0, "medium": 1, "high": 2}

# Extensoes de midia/fonte que nao interessam ao scanner (performance).
_SKIP_EXTS = (
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".tga", ".psd",
    ".ogg", ".wav", ".mp3", ".flac", ".m4a",
    ".mp4", ".webm", ".mkv", ".mov",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
)

# Extensoes executaveis/scripts perigosos em QUALQUER lugar do jar -> HIGH.
_DANGEROUS_EXTS = (
    ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".scr", ".hta", ".msi", ".lnk",
)

# ---- padroes de conteudo (regex case-insensitive) ------------------------- #

# Caminhos/arquivos especificos de navegador/credente -> HIGH direto.
_BROWSER_HIGH = [
    ("browser_chrome", r"appdata[\\/]+local[\\/]+google[\\/]+chrome"),
    ("browser_chromium", r"appdata[\\/]+local[\\/]+chromium"),
    ("browser_edge", r"appdata[\\/]+local[\\/]+microsoft[\\/]+edge"),
    ("browser_brave", r"appdata[\\/]+local[\\/]+bravesoftware"),
    ("browser_firefox", r"appdata[\\/]+roaming[\\/]+mozilla[\\/]+firefox"),
    ("browser_opera", r"appdata[\\/]+roaming[\\/]+opera software"),
    ("browser_discord", r"appdata[\\/]+roaming[\\/]+discord"),
    ("browser_chrome_userdata", r"google[\\/]+chrome[\\/]+user data"),
    ("browser_chromium_userdata", r"chromium[\\/]+user data"),
    ("browser_edge_userdata", r"microsoft[\\/]+edge[\\/]+user data"),
    ("browser_brave_userdata", r"bravesoftware[\\/]+brave-browser"),
    ("browser_firefox_profiles", r"mozilla[\\/]+firefox[\\/]+profiles"),
    ("discord_local_storage", r"discord[\\/]+local storage"),
    ("leveldb_path", r"local storage[\\/]+leveldb"),
    ("login_data", r"(?<![a-z])login data(?![a-z])"),
    ("login_data_account", r"login data for account"),
    ("network_cookies", r"network[\\/]+cookies"),
    ("cookies_sqlite", r"cookies\.sqlite"),
    ("key4_db", r"key4\.db"),
    ("logins_json", r"logins\.json"),
    ("webcache2", r"webcache2?"),
    ("web_data", r"(?<![a-z])web data(?![a-z])"),
]

# Indicadores isolados de cookie/credencial -> MEDIUM (combo com exec vira HIGH).
_CRED_MEDIUM = [
    ("leveldb", r"leveldb"),
    ("cookies_word", r"(?<![a-z])cookies(?![a-z])"),
    ("local_state", r"(?<![a-z])local state(?![a-z])"),
]

# Exfiltracao/webhooks conhecidos -> HIGH direto.
_EXFIL_HIGH = [
    ("webhook_discord", r"discord(?:app)?\.com[\\/]+api[\\/]+webhooks"),
    ("telegram_bot", r"api\.telegram\.org[\\/]+bot"),
    ("telegram_me", r"(?<![a-z0-9.\-])t\.me[\\/]+[a-z0-9_+\-]"),
    ("pastebin_raw", r"pastebin\.com[\\/]+raw"),
    ("transfer_sh", r"(?<![a-z0-9.\-])transfer\.sh(?![a-z0-9.\-])"),
    ("requestbin", r"requestbin"),
    ("gofile", r"gofile\.io"),
    ("anonfiles", r"anonfiles"),
    ("webhook_site", r"webhook\.site"),
]

# Exfiltracao generica/duvidosa -> MEDIUM.
_EXFIL_MEDIUM = [
    ("auth_bearer", r"authorization\s*:\s*bearer"),
    ("webhook_generic", r"[\\/]+api[\\/]+webhooks[\\/]+"),
    ("slack_webhook", r"hooks\.slack\.com[\\/]+services"),
]

# Execucao de processos -> MEDIUM isolado; HIGH se combinado com indicador sensivel.
_EXEC_RE = re.compile(
    r"runtime\s*\.\s*getruntime\s*\(\s*\)\s*\.\s*exec"
    r"|getruntime\s*\(\s*\)\s*\.\s*exec"
    r"|processbuilder"
    r"|java[\\/]+lang[\\/]+processbuilder",
    re.IGNORECASE,
)

# Ferramentas de shell/sistema -> MEDIUM isolado; HIGH se combinado.
_SHELL = [
    ("cmd.exe", r"(?<![a-z0-9_])cmd\.exe(?![a-z0-9_])"),
    ("powershell", r"(?<![a-z0-9_])powershell(?:\.exe)?(?![a-z0-9_])"),
    ("pwsh", r"(?<![a-z0-9_])pwsh(?:\.exe)?(?![a-z0-9_])"),
    ("wscript", r"(?<![a-z0-9_])wscript(?:\.exe)?(?![a-z0-9_])"),
    ("mshta", r"(?<![a-z0-9_])mshta(?:\.exe)?(?![a-z0-9_])"),
    ("certutil", r"(?<![a-z0-9_])certutil(?:\.exe)?(?![a-z0-9_])"),
    ("bitsadmin", r"(?<![a-z0-9_])bitsadmin(?:\.exe)?(?![a-z0-9_])"),
    ("schtasks", r"(?<![a-z0-9_])schtasks(?:\.exe)?(?![a-z0-9_])"),
    ("reg_add", r"(?<![a-z0-9_])reg\s+add\s"),
    ("curl", r"(?<![a-z0-9_])curl\s+"),
    ("wget", r"(?<![a-z0-9_])wget\s+"),
]

# Persistencia -> HIGH direto.
_PERSIST_HIGH = [
    ("run_key", r"currentversion[\\/]+run(?![a-z0-9_])"),
    ("schtasks_create", r"schtasks[^\r\n\"']{0,100}[\\/]create(?![a-z0-9_])"),
    ("reg_run", r"reg\s+add[^\r\n\"']{0,140}(?<![a-z0-9_])run(?![a-z0-9_])"),
    ("startup_file", r"startup[\\/]+[^\"'\r\n]{0,100}\.(?:bat|vbs|exe|lnk)(?![a-z0-9_])"),
]

# Palavras de malware -> MEDIUM isolado; HIGH se combinado.
_KEYWORD_RE = re.compile(
    r"(?<![a-z0-9_])(stealer|keylogger|cookie\s*grabber|token\s*grabber|grabber|rat\s*client)(?![a-z0-9_])",
    re.IGNORECASE,
)

_CLASSLOADER_URL_RE = re.compile(r"urlclassloader", re.IGNORECASE)
_CLASSLOADER_DEFINE_RE = re.compile(r"defineclass", re.IGNORECASE)
_BASE64_RE = re.compile(r"base64\s*\.\s*getdecoder", re.IGNORECASE)

_NESTED_RE = re.compile(r"^meta-inf/(?:jars|jarjar)/.*\.jar$", re.IGNORECASE)
_DRIVE_RE = re.compile(r"^[A-Za-z]:")

_BROWSER_HIGH_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _BROWSER_HIGH]
_CRED_MEDIUM_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _CRED_MEDIUM]
_EXFIL_HIGH_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _EXFIL_HIGH]
_EXFIL_MEDIUM_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _EXFIL_MEDIUM]
_SHELL_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _SHELL]
_PERSIST_HIGH_C = [(code, re.compile(rx, re.IGNORECASE)) for code, rx in _PERSIST_HIGH]


class _State(object):
    """Acumula achados e sinais (inclusive de jars aninhados) de um scan."""

    def __init__(self):
        self.findings = []
        self._seen = set()
        self._per_code = {}
        self.bytes_left = MAX_TOTAL_SCAN
        self.signals = set()
        self.first_exec_entry = ""
        self.first_classloader_entry = ""
        self.first_base64_entry = ""
        self.first_keyword_entry = ""
        self.first_shell_entry = ""

    def add(self, severity, code, detail):
        key = (severity, code, detail)
        if key in self._seen or len(self.findings) >= MAX_FINDINGS:
            return
        # limita repeticoes do mesmo codigo (ex.: mesmo padrao em varios entries)
        n = self._per_code.get((severity, code), 0)
        if n >= 3:
            return
        self._per_code[(severity, code)] = n + 1
        self._seen.add(key)
        self.findings.append({"severity": severity, "code": code, "detail": detail})

    def has_code(self, code):
        return any(f["code"] == code for f in self.findings)


def _entry_name_findings(name, prefix, add):
    """Estrutura do nome do entry: path traversal e extensoes perigosas."""
    low = name.lower()
    norm = name.replace("\\", "/")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    bad_path = False
    if name.startswith("/") or name.startswith("\\") or _DRIVE_RE.match(name):
        bad_path = True
    elif ".." in parts or ".." in name.replace("\\", "/").split("/"):
        bad_path = True
    if bad_path:
        add("high", "path_traversal",
            "%sentry com caminho suspeito/path traversal: %s" % (prefix, name[:120]))
    for ext in _DANGEROUS_EXTS:
        if low.endswith(ext):
            add("high", "dangerous_file",
                "%sarquivo executavel/script perigoso no jar: %s" % (prefix, name[:120]))
            break


def _compile_entry_findings(text, entry_label, prefix, st):
    """Aplica as regras de conteudo num texto (entry) e registra sinais."""
    def add(severity, code, detail):
        st.add(severity, code, detail)

    # Recursos (assets/data: lang json, modelos, tags) citam "cookies", "cookie"
    # etc. como texto de jogo: nao aplicar ali os padroes fracos (medium) — so
    # os padroes especificos (HIGH) continuam valendo em qualquer entry.
    low_signal = not (entry_label.startswith("assets/") or entry_label.startswith("data/")
                      or "/assets/" in entry_label or "/data/" in entry_label)

    # Pre-filtros baratos (substring em C) antes das regex: a maioria das classes
    # nao contem nenhuma palavra-chave e e descartada sem rodar dezenas de regex.
    tl = text.lower()

    k_cred = ("cookies" in tl or "leveldb" in tl or "local state" in tl or "login data" in tl
              or "network" in tl or "key4.db" in tl or "logins.json" in tl or "webcache" in tl
              or "web data" in tl or "chrome" in tl or "chromium" in tl or "edge" in tl
              or "brave" in tl or "firefox" in tl or "mozilla" in tl or "opera software" in tl
              or "discord" in tl or "local storage" in tl)
    browser_hit = False
    if k_cred:
        for code, rx in _BROWSER_HIGH_C:
            if rx.search(text):
                browser_hit = True
                st.signals.add("browser")
                add("high", "browser_credentials",
                    "%spadrao de credencial/dado de navegador (%s) em %s" % (prefix, code, entry_label))
        if not browser_hit and low_signal:
            for code, rx in _CRED_MEDIUM_C:
                if rx.search(text):
                    st.signals.add("cred")
                    add("medium", "credential_ref",
                        "%sreferencia a cookie/credencial (%s) em %s" % (prefix, code, entry_label))

    if ("webhook" in tl or "telegram" in tl or "t.me" in tl or "pastebin" in tl or "transfer.sh" in tl
            or "requestbin" in tl or "gofile" in tl or "anonfiles" in tl or "bearer" in tl or "slack" in tl):
        for code, rx in _EXFIL_HIGH_C:
            if rx.search(text):
                st.signals.add("exfil")
                add("high", "exfil",
                    "%sdestino conhecido de exfiltracao/webhook (%s) em %s" % (prefix, code, entry_label))
        for code, rx in _EXFIL_MEDIUM_C:
            if rx.search(text):
                st.signals.add("exfil_med")
                add("medium", "exfil_ref",
                    "%sreferencia de exfiltracao generica (%s) em %s" % (prefix, code, entry_label))

    if "processbuilder" in tl or ("getruntime" in tl and "exec" in tl):
        if _EXEC_RE.search(text):
            st.signals.add("exec")
            if not st.first_exec_entry:
                st.first_exec_entry = prefix + entry_label
            add("medium", "exec",
                "%schamada de execucao de processo (ProcessBuilder/Runtime.exec) em %s" % (prefix, entry_label))

    if ("cmd.exe" in tl or "powershell" in tl or "pwsh" in tl or "wscript" in tl or "mshta" in tl
            or "certutil" in tl or "bitsadmin" in tl or "schtasks" in tl or "reg add" in tl
            or "curl" in tl or "wget" in tl):
        for code, rx in _SHELL_C:
            if rx.search(text):
                st.signals.add("shell")
                if not st.first_shell_entry:
                    st.first_shell_entry = prefix + entry_label
                add("medium", "shell",
                    "%sreferencia a shell/ferramenta do sistema (%s) em %s" % (prefix, code, entry_label))

    if "currentversion" in tl or "schtasks" in tl or "reg add" in tl or "startup" in tl:
        for code, rx in _PERSIST_HIGH_C:
            if rx.search(text):
                st.signals.add("persist")
                add("high", "persistence",
                    "%spadrao de persistencia (%s) em %s" % (prefix, code, entry_label))

    if "urlclassloader" in tl or "defineclass" in tl:
        if "urlclassloader" in tl:
            st.signals.add("urlclassloader")
        if "defineclass" in tl:
            st.signals.add("defineclass")
        if not st.first_classloader_entry:
            st.first_classloader_entry = prefix + entry_label

    if "base64" in tl and "getdecoder" in tl:
        if _BASE64_RE.search(text):
            st.signals.add("base64")
            if not st.first_base64_entry:
                st.first_base64_entry = prefix + entry_label

    m = None
    if low_signal and ("stealer" in tl or "keylogger" in tl or "grabber" in tl
                       or ("rat" in tl and "client" in tl)):
        m = _KEYWORD_RE.search(text)
    if m:
        st.signals.add("keyword")
        if not st.first_keyword_entry:
            st.first_keyword_entry = prefix + entry_label
        add("medium", "stealer_keyword",
            "%stermo associado a malware (%s) em %s" % (prefix, m.group(1).lower()[:20], entry_label))


def _scan_zip_bytes(raw, filename, depth, prefix, st):
    """Escaneia um zip (bytes) recursivamente; retorna False se nao for zip valido."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except Exception:
        if depth == 0:
            st.add("medium", "invalid_zip", "%snao e um zip/jar valido: %s" % (prefix, filename[:80]))
        else:
            st.add("medium", "invalid_zip", "%sjar aninhado invalido: %s" % (prefix, filename[:80]))
        return False
    try:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            st.add("medium", "too_many_entries",
                "%sjar com entries demais (%d > %d); escaneando apenas as primeiras %d"
                % (prefix, len(infos), MAX_ENTRIES, MAX_ENTRIES))
            infos = infos[:MAX_ENTRIES]
        budget_hit = False
        for info in infos:
            name = info.filename or ""
            if not name:
                continue
            _entry_name_findings(name, prefix, st.add)
            if info.is_dir() or name.endswith("/") or name.endswith("\\"):
                continue
            low = name.lower()
            is_nested = bool(_NESTED_RE.match(name.replace("\\", "/")))
            if low.endswith(_SKIP_EXTS) and not is_nested:
                continue
            if is_nested and depth >= MAX_NESTED_DEPTH:
                st.add("medium", "nested_depth",
                    "%sjar aninhado ignorado (profundidade maxima %d): %s"
                    % (prefix, MAX_NESTED_DEPTH, name[:100]))
                continue
            if st.bytes_left <= 0:
                if not budget_hit:
                    budget_hit = True
                    st.add("medium", "scan_limit",
                        "%slimite de bytes escaneados (%d MB) atingido; restante ignorado"
                        % (prefix, MAX_TOTAL_SCAN // (1024 * 1024)))
                if not is_nested:
                    continue
            limit = min(MAX_ENTRY_BYTES, max(0, st.bytes_left))
            if limit <= 0 and not is_nested:
                continue
            try:
                with zf.open(info) as fh:
                    data = fh.read(limit + 1) if limit > 0 else b""
            except Exception:
                st.add("medium", "entry_unreadable",
                    "%snao foi possivel ler o entry: %s" % (prefix, name[:100]))
                continue
            truncated = len(data) > limit
            if truncated:
                data = data[:limit]
                if not is_nested:
                    st.add("medium", "scan_limit",
                        "%sentry grande truncado em %d MB: %s"
                        % (prefix, MAX_ENTRY_BYTES // (1024 * 1024), name[:100]))
            st.bytes_left -= len(data)
            if is_nested:
                base = name.replace("\\", "/").split("/")[-1]
                if truncated:
                    # jar aninhado maior que o teto por entry: nao da para abrir o zip
                    # truncado (o diretorio central fica no fim); registra aviso e segue.
                    st.add("medium", "scan_limit",
                        "%sjar aninhado grande demais para escanear (tamanho %d MB; teto %d MB): %s"
                        % (prefix, (info.file_size or 0) // (1024 * 1024),
                           MAX_ENTRY_BYTES // (1024 * 1024), name[:100]))
                    continue
                _scan_zip_bytes(data, base, depth + 1,
                                prefix + "jar aninhado %s: " % base[:60], st)
                continue
            if not data:
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("latin-1", errors="ignore")
            _compile_entry_findings(text, name[:120], prefix, st)
            if st.bytes_left <= 0 and not budget_hit:
                budget_hit = True
                st.add("medium", "scan_limit",
                    "%slimite de bytes escaneados (%d MB) atingido; restante ignorado"
                    % (prefix, MAX_TOTAL_SCAN // (1024 * 1024)))
    finally:
        try:
            zf.close()
        except Exception:
            pass
    return True


def _finalize(st):
    """Regras de combinacao + agregacao final."""
    sig = st.signals
    has_exec = "exec" in sig or "shell" in sig
    has_exec_only = "exec" in sig
    has_browser = "browser" in sig
    has_webhook = "exfil" in sig
    has_persist = "persist" in sig
    has_sensitive = (
        has_browser or has_webhook or has_persist
        or "cred" in sig or "exfil_med" in sig
    )
    if has_exec and has_sensitive:
        where = st.first_exec_entry or st.first_shell_entry or "?"
        st.add("high", "exec_sensitive",
            "execucao/shell combinada com indicador sensivel (navegador/credencial/webhook/persistencia) em %s" % where)

    if "urlclassloader" in sig and "defineclass" in sig:
        where = st.first_classloader_entry or "?"
        if has_exec or has_browser or has_webhook or has_persist:
            st.add("high", "classloader_sensitive",
                "URLClassLoader + defineClass combinados com execucao/navegador/webhook em %s" % where)
        else:
            st.add("medium", "classloader",
                "carregamento dinamico de classes (URLClassLoader + defineClass) em %s" % where)

    if "base64" in sig and (has_exec_only or has_browser):
        where = st.first_base64_entry or "?"
        st.add("high", "obfuscation_sensitive",
            "Base64.getDecoder combinado com execucao/navegador em %s" % where)

    if "keyword" in sig:
        if has_browser or has_exec or has_webhook or has_persist:
            st.add("high", "stealer_sensitive",
                "termo de malware combinado com navegador/execucao/webhook em %s"
                % (st.first_keyword_entry or "?"))

    findings = list(st.findings)
    risk = "low"
    for f in findings:
        if _RISK_RANK[f["severity"]] > _RISK_RANK[risk]:
            risk = f["severity"]
    blocked = risk == "high"
    findings.sort(key=lambda f: -_RISK_RANK[f["severity"]])
    findings = findings[:MAX_FINDINGS]
    return _result(risk, blocked, findings)


def _result(risk, blocked, findings):
    high_codes = []
    med_codes = []
    for f in findings:
        if f["severity"] == "high" and f["code"] not in high_codes:
            high_codes.append(f["code"])
        elif f["severity"] == "medium" and f["code"] not in med_codes:
            med_codes.append(f["code"])
    if risk == "low":
        summary = "limpo"
    elif risk == "high":
        summary = "risco alto: " + ", ".join(high_codes)
        if med_codes:
            summary += " | avisos: " + ", ".join(med_codes)
    else:
        summary = "aviso: " + ", ".join(med_codes)
    return {"ok": not blocked, "risk": risk, "blocked": blocked,
            "findings": findings, "summary": summary}


def scan_jar_bytes(raw, filename="mod.jar"):
    """Escaneia os bytes de um jar. Retorna dict {ok, risk, blocked, findings, summary}."""
    try:
        size = len(raw) if raw is not None else 0
    except Exception:
        size = 0
    if not isinstance(raw, (bytes, bytearray)) or size == 0:
        return _result("medium", False, [{
            "severity": "medium", "code": "invalid_zip",
            "detail": "jar vazio ou ilegivel: %s" % str(filename)[:80]}])
    if size > MAX_JAR_BYTES:
        return _result("medium", False, [{
            "severity": "medium", "code": "large_jar",
            "detail": "jar muito grande (%d MB > %d MB) - conteudo nao escaneado"
                      % (size // (1024 * 1024), MAX_JAR_BYTES // (1024 * 1024))}])
    st = _State()
    try:
        _scan_zip_bytes(bytes(raw), str(filename or "mod.jar"), 0, "", st)
    except Exception as exc:
        st.add("medium", "scan_error", "falha ao escanear o jar (%s)" % type(exc).__name__)
    return _finalize(st)


def scan_jar_path(path):
    """Escaneia um jar no disco. Le o arquivo em memoria (limite MAX_JAR_BYTES)."""
    p = Path(path)
    try:
        st_file = p.stat()
    except OSError as exc:
        return _result("medium", False, [{
            "severity": "medium", "code": "invalid_zip",
            "detail": "jar nao encontrado/ilegivel (%s)" % type(exc).__name__}])
    if st_file.st_size > MAX_JAR_BYTES:
        return _result("medium", False, [{
            "severity": "medium", "code": "large_jar",
            "detail": "jar muito grande (%d MB > %d MB) - conteudo nao escaneado"
                      % (st_file.st_size // (1024 * 1024), MAX_JAR_BYTES // (1024 * 1024))}])
    try:
        raw = p.read_bytes()
    except OSError as exc:
        return _result("medium", False, [{
            "severity": "medium", "code": "invalid_zip",
            "detail": "jar nao encontrado/ilegivel (%s)" % type(exc).__name__}])
    return scan_jar_bytes(raw, p.name)
