# MCNX — Fast, Clutter-Free Minecraft: Java Edition Launcher

**English** | [Português (BR)](README.pt-BR.md)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-0A84FF.svg)](LICENSE)
[![CI](https://github.com/istefanexo/MCNX/actions/workflows/ci.yml/badge.svg)](https://github.com/istefanexo/MCNX/actions/workflows/ci.yml)
[![Release](https://img.shields.io/badge/Version-1.1.1-30D158.svg)](https://github.com/istefanexo/MCNX/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows_10%2F11-1d1d22.svg)](#requirements--building)
[![Open Source](https://img.shields.io/badge/Open_Source-100%25-FF5C93.svg)](#open-source-license--attribution)

> **Official open-source project created by [@istefanexo](https://github.com/istefanexo).**  
> A fast, lightweight, 100% open-source launcher for **Minecraft: Java Edition** on Windows — launches Java (`javaw`) directly with automatic FPS optimization and a clean, distraction-free interface.

---

## Why MCNX Exists

The official Minecraft launcher became **slow and bloated**:
- Every launch forces a **slow intro / splash loading sequence** that you can't disable.
- The interface is crowded with banners, news, and **games you never asked for** (Bedrock, Dungeons, Legends, extra tabs) when all you want is to launch **Minecraft: Java Edition**.

**MCNX** was built to do the exact opposite:
- **Zero intro, zero clutter:** opens immediately and gets straight to the point.
- **1-click play:** pick your version, click **Play**, and you're in.
- **Automatic optimization:** downloads and keeps the best Fabric performance mods from Modrinth (Sodium, Lithium, FerriteCore, Iris, and friends) matched to your chosen version with automatic conflict resolution — while still giving you complete control to **choose, toggle, or install any mods you want** (or play pure **Vanilla** with zero mods).

---

## Overview — What MCNX Does

### Fast, Frictionless Launching
- **1-Click Launch (`Fabric`, `NeoForge`, or `Vanilla`):** downloads missing versions, loaders, libraries, and assets in parallel — no need to open and close Vanilla first.
- **Wide Version Support (1.12.2 to latest):** instant searchable version picker (`Ctrl+K`) with filters (*All / Installed / Fabric / NeoForge / Vanilla*).
- **Isolated Per-Version Profiles & Playtime Tracking:** create dedicated mod profiles per version (*Survival*, *PvP*, *Technical*) and track playtime automatically with zero in-game overhead.
- **1-Click Crash-Fix:** when a Fabric or NeoForge mod breaks startup, MCNX identifies the culprit `.jar` and offers a **"Disable & launch"** recovery button.
- **Quick Play on Home Screen:** jump straight into your recent worlds (`saves/`) or saved servers (`servers.dat`) in 1 click, plus **1-click `.zip` world backups**.
- **Automatic Official Java Runtime:** if a version requires Java 8, 17, or 21 and it's missing, MCNX automatically downloads the official **Eclipse Temurin JRE** (verified via SHA-256).
- **Smart JVM Tuning (GC):** selectable **Auto / ZGC / G1GC / Stock** profiles (Auto enables Generational ZGC on Java 21+ to cut stutters and tuned G1GC on Java 17/8) plus a smooth RAM slider with recommended-range guidance.

### Full Control Over Mods, Shaders, Packs & Modpacks
- **Verified Auto-Optimization & NeoForge Support:** installs **Fabric** (with curated Modrinth performance mods + automatic conflict resolution) or **NeoForge** (1.20.2+, official SHA-256 verified installer) with isolated mod folders so loaders never mix.
- **1-Click Modrinth Modpacks (`.mrpack`):** search and install full modpacks (e.g., *Fabulously Optimized*) straight from the **Explore → Modpacks** tab into an isolated profile.
- **Per-Version Mod Isolation:** each version stores its mods separately in `.minecraft/mods/Mods Ver/<version>/` (and `_neoforge/` / `_profiles/`) — switching versions never wipes or mixes your mods.
- **4-Tab Content Manager:**
  - **Mods:** individual toggle switches (preserving scroll position), **Enable / Disable All**, batch **Update** via Modrinth (single request), and **Export `.mrpack`**.
  - **Shaders & Resource Packs:** list, toggle, remove, or **drag & drop `.zip`** packs directly onto the window.
  - **Worlds & Servers:** Quick Play and `.zip` backups.
- **Built-in Explorer (Modrinth + CurseForge):** search and install mods, shaders, and resource packs in 1 click, with curated discovery chips (*FPS Boost*, *Popular Shaders*, *Minimap*, *Zoom & QoL*) and automatic dependency resolution.
- **Native Drag & Drop:** drop `.jar` (mods), `.zip` (shaders / resource packs), or `.mrpack` (modpacks) anywhere on the window to verify and install.

### Modern Interface, Themes & Accessibility
- **Clean Native Desktop UI (Edge WebView2):** crisp resizable window (`860×560`, native Windows 11 DWM rounded corners & shadows) with smooth rendering and zero visual noise.
- **Themes & Customizer:** **Dark / Light** mode with live Windows DWM border sync, **3 built-in styled themes** (*Sakura Anime*, *Tech Armor*, *Craft Emerald*) alongside *MCNX Default*, plus a **Custom Theme Creator** with live preview.
- **Accessibility & Languages:** simple **Reduce animations** toggle (on/off), keyboard shortcuts (`Ctrl+K`, `Ctrl+F`, `Ctrl+L`, `Ctrl+,`), and full **English** & **Portuguese (BR)** localization.
- **What's New & Light Mode:** a **What's New** button in the sidebar (with a `!` badge for new updates) that opens a simple changelog, plus a **Light mode** toggle in Settings (auto-suggested on 4 GB / 2-core PCs) that turns off blur, shadows and animations for slower computers.
- **Interactive 3D Skin & Microsoft Capes Manager:** drag-to-rotate lightweight `<canvas>` 3D player preview (Classic or Slim, zero heavy 3D libraries), direct skin upload, and official Microsoft account cape switching right inside MCNX.
- **In-App SHA-256 Auto-Updater:** notifies when a new GitHub release drops, downloads with live progress bar and mandatory SHA-256 verification, and updates on restart (toggleable in Settings).
- **Microsoft Account (Multi-Account) & Offline Mode:** official device-code login, quick switching between multiple saved accounts, and Offline mode for singleplayer.

### Minecraft: Bedrock Edition (Vanilla)
- **Automatic Detection (Microsoft Store / Xbox app):** if Minecraft for Windows (Bedrock, `Microsoft.MinecraftUWP`) is installed on your PC, MCNX detects it automatically and shows a dedicated **Bedrock** tab in the sidebar (e.g. **"Bedrock 1.26.71"**), separate from Java versions.
- **1-Click Launch:** opening the **Bedrock** tab and clicking **Play Bedrock** opens the installed game directly through the Windows shell (`shell:AppsFolder`).
- **Vanilla Only:** Bedrock runs **Vanilla only** — Bedrock mods/addons are not managed by MCNX, and Java content tools (Mods, Shaders, Resource Packs, Worlds, and Explore install) stay on the Java side. The Bedrock installation is managed by Windows/Xbox and is never modified or deleted by MCNX.
- **No MCNX Login Needed:** launching Bedrock does not require a Microsoft login in MCNX — the game uses your own Xbox account.
- **Requirement:** Minecraft: Bedrock Edition must already be installed on the PC.

---

## Security & Privacy

- **Protected Tokens (Windows DPAPI fail-closed):** Microsoft/Minecraft credentials are stored outside the repository (`%LOCALAPPDATA%\MCNX` or `./MCNX-Data/` in Portable mode) and encrypted with **Windows DPAPI** tied to your user account. If DPAPI fails on Windows, MCNX refuses to save plaintext tokens.
- **Zero UI or Log Exposure:** tokens are never passed to the web frontend (JavaScript), never written to launch logs, and automatically redacted from error summaries.
- **Verified Official Sources:** strict HTTPS to Mojang, Microsoft/Xbox Live, Eclipse Adoptium, Fabric, Modrinth, and CurseForge, with cryptographic hash checks (**SHA-512**, **SHA-256**, **SHA-1/MD5**) before writing files.
- **Local Heuristic Scanner (`mcnx_scan.py`):** inspects downloaded and dropped `.jar` files (including nested jars) for high-risk patterns (stealers, credential/cookie grabbers, exfiltration webhooks, path traversal) and blocks with automatic rollback. *(Extra defense layer — not a replacement for antivirus software.)*

---

## Download & Installation

Download from **[GitHub Releases](https://github.com/istefanexo/MCNX/releases/latest)**:

| Package | Best For | How to Use |
|---|---|---|
| **`MCNX-Setup-1.1.1.exe`** | Standard Windows install | Classic setup wizard (*Next → License → Install folder → Shortcuts → Install*) with official Windows uninstaller (no admin required by default). |
| **`MCNX-Portable-1.1.1.zip`** | USB drive or standalone folder | Extract anywhere and run `MCNX.exe`. With `mcnx-portable.flag` next to the executable, all data stays inside `./MCNX-Data/`. |
| **`SHA256SUMS.txt`** | Integrity verification | Official SHA-256 checksums for all release downloads. |
| **`winget` / `Scoop`** | Windows package managers | Official manifests ready in [`packaging/`](packaging/README.md). |

---

## Project Architecture

```text
MCNX.exe  (PyInstaller, onefile/windowed, ~10.7 MB)
├── mcnx_app.py       Edge WebView2 shell (pywebview), Windows 11 DWM & native Drag & Drop
├── web/              clean modern HTML5/CSS3/JS frontend (index.html, style.css, app.js)
├── mcnx_api.py       secure Python↔JS bridge (zero tokens exposed to JS, async events)
├── installer/        Inno Setup script (MCNX.iss), Windows version metadata & build_release.ps1
└── Python engine
    ├── mcnx.py       HTTPS keep-alive/gzip pool, Microsoft auth/DPAPI, portable mode, parallel classpath/assets
    ├── mcnx_core.py  settings, themes, per-version mods (Mods Ver/), conflict resolver, security & launch
    ├── mcnx_v3.py    Auto-Java Temurin, Shaders/Packs, Quick Play, Backups, Batch Updates & .mrpack
    ├── mcnx_mods.py  Modrinth verification, SHA-512, Fabric installer, optimization & shaders
    ├── mcnx_cf.py    CurseForge search, SHA-1/MD5 verification & dependency resolution
    ├── mcnx_scan.py  local heuristic jar security scanner
    ├── mcnx_skin.py  skin PNG parser, front/back 2D preview, avatar & official upload
    ├── mcnx_bedrock.py Bedrock Edition detection (Microsoft Store/Xbox) & 1-click shell launch
    └── mcnx_ui_kit.py Windows 11 DWM chrome (HWND) & automatic crash diagnosis
```

---

## Requirements & Building

- **To use:** Windows 10/11 (Edge WebView2 built in) and a Microsoft account with Minecraft: Java Edition (or Offline mode).
- **To use Minecraft: Bedrock Edition (Vanilla):** have Minecraft: Bedrock Edition installed on the PC (Microsoft Store / Xbox app). No MCNX Microsoft login is needed — the game uses your Xbox account.
- **Run from source (Python 3.10+):**
  ```powershell
  pip install -r requirements.txt
  python mcnx_app.py
  ```
- **Run automated tests:**
  ```powershell
  python -m unittest discover -s tests -v
  ```
- **Build full release (`MCNX-Setup-1.1.1.exe` + `MCNX-Portable-1.1.1.zip` + `SHA256SUMS.txt`):**
  ```powershell
  .\installer\build_release.ps1
  ```

---

## Open Source, License & Attribution

- **100% Open Source ([Apache License 2.0](LICENSE)):** anyone is free to study, audit, modify, and build derivative works or forks from **MCNX**.
- **Official Project:** this is the official **MCNX** repository, created by **[@istefanexo](https://github.com/istefanexo)**.
- **Mandatory Attribution (`NOTICE`):** under **Section 4 of the Apache License 2.0**, any copy, fork, derivative work, or redistributed binary **must preserve the `LICENSE` and `NOTICE` files and all original copyright/attribution notices crediting `istefanexo` (`https://github.com/istefanexo`)**. Removing, hiding, or omitting attribution violates the license and the author's copyright.
- **Third-Party Disclaimer:** independent open-source project not affiliated with Mojang AB, Microsoft Corporation, FabricMC, Modrinth, or CurseForge. Please respect the Minecraft EULA.
