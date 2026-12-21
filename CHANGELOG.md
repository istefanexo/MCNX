# Changelog

All notable changes to **MCNX** are documented in this file.  
Format follows disciplined Semantic Versioning (`MAJOR.MINOR.PATCH`).

## [1.1.1] - 2026-12-21

### New
- **Explore Popular Feed & Sorting:** Explore now opens with popular Mods, Modpacks, Shaders, and Resource Packs pre-loaded for your active version and loader, with **Popular**, **Relevance**, and **Newest** sorting.
- **Shortcut Status & 1-Click Removal:** The Home shortcut button detects when a version shortcut already exists (`✓ Shortcut`) and removes it in 1 click.

### Improved
- **Instant Direct-Shortcut Splash:** Replaced the WebView2 splash on direct shortcuts (`--launch`) with a native Win32/DWM Windows 11 loading card (~30 ms startup, zero .NET/WebView2 overhead).
- **Leaner Default Optimization:** Trimmed Fabric default optimization mods to the 6 conflict-free essentials (`Fabric API`, `Sodium`, `Lithium`, `Iris`, `FerriteCore`, `Entity Culling`) with automatic migration of old manifests, and added 4-mod auto-optimization for NeoForge (`Sodium`, `Lithium`, `FerriteCore`, `Entity Culling`) always picking the newest compatible build.
- **Performance:** Faster world size scanning via `os.scandir` + `mtime` cache, removed unused 2D Python skin renders on Home/Skin, and throttled/paused 3D skin canvas when unfocused (0% background CPU).
- **UI Polish:** Cleaner 2-row Explore toolbar, subtle Quick Play Join buttons keeping Play as the sole hero CTA, auto-hiding Profile bar when only `Default` exists, compact Skin 3D + Capes layout, and short taskbar name (`MCNX`).

### Fixed
- Fixed 3D cape orientation and back-face UV mapping.
- Fixed automatic Slim skin variant detection and Microsoft account skin cache sync.
- Fixed `Install file` dialog failing on Windows due to `/` characters in pywebview file filters.
- Fixed NeoForge duplicate JARs during root sync and added delayed startup crash detection (up to 45s).
- Fixed RAM slider pill showing `Light` between 9 GB and 65% on 32–64 GB PCs.

> **Resumo (PT-BR):** Atalho direto instantâneo em Win32 nativo (~30 ms), Explorar abrindo já com populares + ordenação, botão `✓ Atalho` com remoção em 1 clique, otimização enxuta no Fabric e automática no NeoForge, correções da capa 3D / skin Slim / seletor de arquivos / indicador de RAM, e otimizações de CPU/disco.

---

## [1.1.0] - 2026-12-20

### New
- **NeoForge Loader Support (1.20.2+):** Switch between **Fabric**, **NeoForge**, and **Vanilla** directly on Home, with official SHA-256 verified NeoForge installation and isolated mod storage (`_neoforge/`).
- **Interactive 3D Skin Viewer & Microsoft Capes:** Zero-dependency `<canvas>` 3D player preview (drag to rotate, Classic/Slim) and official Microsoft account cape switcher.
- **Isolated Per-Version Profiles:** Create separate mod profiles per version (e.g., *Survival*, *PvP*, *Technical*).
- **1-Click Modrinth Modpacks (`.mrpack`):** Search and install full Modrinth modpacks into an isolated profile straight from **Explore → Modpacks**.
- **1-Click Crash-Fix:** Automatically identifies the culprit `.jar` (Fabric & NeoForge) on startup crashes and offers a **"Disable & launch"** button.
- **In-App SHA-256 Auto-Updater & Playtime Tracking:** Downloads verified updates with a progress bar and restart-to-apply flow (toggleable in Settings), plus lightweight playtime tracking.
- **Windows Package Manager Manifests:** Added `winget` and `Scoop` manifests in `packaging/`.

> **Resumo (PT-BR):** Suporte completo a NeoForge, Skin 3D interativa + gerenciamento de Capas Microsoft, perfis isolados por versão, Modpacks `.mrpack` em 1 clique, Crash-Fix automático, auto-update in-app com SHA-256 e manifestos `winget`/`Scoop`.

---

## [1.0.2] - 2026-12-20

### New
- **Free Window Resizing & Dragging:** Native Win32 edge/corner resizing and multi-monitor window dragging with saved geometry.
- **2-Column Home Redesign:** Added player skin showcase, quick stats (`Mods`, `RAM`, `Java`), and real world icons in Quick Play.
- **Update Alerts & Collapsible Changelog:** Automatic GitHub release checks and collapsible past versions in **What's New**.

### Improved
- Replaced the direct-shortcut splash minigame with a clean centered loading card, double-click mutex protection, and real cancellation.
- Refined all 4 Light themes contrast and elevation.

---

## [1.0.1] - 2026-12-20

### New
- **Dedicated Minecraft: Bedrock Edition (Vanilla) Tab:** Auto-detects Microsoft Store / Xbox installations for 1-click launch.
- **Direct Version Shortcuts:** Create Desktop / Start Menu shortcuts with a custom icon and background mod verification.
- **What's New Modal & Light Mode:** Sidebar changelog button and low-end PC mode (disables blur/shadows/animations).
- **Branded Inno Setup Installer:** Custom wizard artwork and EN / PT-BR localization.

---

## [1.0.0] - 2026-12-19

### New
- Initial Edge WebView2 release with Dark/Light themes (*MCNX Default*, *Sakura Anime*, *Tech Armor*, *Craft Emerald*, Custom Theme Creator), Fabric auto-optimization, 4-tab Content Manager, Modrinth + CurseForge Explorer, Quick Play, Auto-Java (Temurin), and DPAPI-encrypted Microsoft multi-account auth.
