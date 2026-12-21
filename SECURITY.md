# Security Policy — MCNX

**English** | [Português (BR)](SECURITY.pt-BR.md)

The security of player credentials and the integrity of downloaded files are top priorities in **MCNX**.

## Security Guarantees

- **Token protection (fail-closed Windows DPAPI):** Microsoft/Minecraft authentication tokens are stored outside the repository (`%LOCALAPPDATA%\MCNX` or `./MCNX-Data/` in portable mode) and encrypted with **Windows DPAPI** bound to the current Windows user account. If DPAPI fails on Windows, MCNX refuses to write tokens in plain text.
- **Web UI isolation:** no `access_token` or `refresh_token` is ever exposed to the WebView2 layer (HTML/JS).
- **Sanitized logs & support exports:** the Java command line containing `--accessToken` is never written to disk, and all log/error output passes through centralized redaction (`_redact_text`).
- **Cryptographic download verification:** all downloads enforce strict HTTPS against official sources (Mojang, Microsoft/Xbox Live, Eclipse Adoptium, Fabric, Modrinth, and CurseForge) with hash (**SHA-512**, **SHA-256**, **SHA-1/MD5**) and file-size validation.
- **Local heuristic scanner (`mcnx_scan.py`):** inspects downloaded and dropped `.jar` files (including nested jars) before saving or enabling them, blocking high-risk patterns with automatic rollback.

## Reporting a Vulnerability

If you discover any security issue in **MCNX**:

1. **Do not** disclose exploitable details in a public issue before a fix is available.
2. Use the **Security → Report a vulnerability** tab in this repository (`https://github.com/istefanexo/MCNX/security`) or reach out directly via **[@istefanexo](https://github.com/istefanexo)**.
3. Include clear reproduction steps and the affected version (e.g., `v1.0.2`).
