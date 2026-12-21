/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
 */
(() => {
  const I18N = {
    pt: {
      subtitle: "Minecraft sem launcher", nav_play: "Jogar", nav_content: "Conteúdo",
      nav_explore: "Explorar", nav_skin: "Skin", nav_settings: "Configurações",
      version_label: "Versão selecionada", mode_fabric: "Fabric", mode_neoforge: "NeoForge", mode_vanilla: "Vanilla",
      play: "Jogar", play_neoforge: "Jogar (NeoForge)", play_vanilla: "Jogar (Vanilla)", working: "Preparando…",
      copy_error: "Copiar erro", retry: "Tentar novamente", install_file: "Instalar arquivo",
      console_btn: "Detalhes", delete_ver: "Excluir versão", quickplay_title: "Acesso rápido (Quick Play)",
      see_all: "Ver todos →", tab_mods: "Mods", tab_shaders: "Shaders", tab_packs: "Texturas", tab_worlds: "Mundos",
      src_all: "Todas", search: "Buscar",
      explore_hint: "Digite o nome de um mod, shader ou textura para buscar no Modrinth e CurseForge.",
      skin_front: "Frente", skin_back: "Costas", skin_model: "Modelo", skin_classic: "Clássico",
      skin_slim: "Slim", skin_choose: "Escolher PNG…", skin_apply: "Aplicar no Minecraft",
      skin_note: "Aceita PNG 64×64, 64×32 ou HD. Aplicar envia direto para sua conta Microsoft.",
      acc_section: "Conta Microsoft", sign_in: "Entrar / Adicionar", sign_out: "Sair",
      mem_section: "Memória RAM do Minecraft", jvm_section: "Desempenho Java (GC)",
      jvm_hint: "Auto usa ZGC no Java 21+ (menos travadinhas) e G1GC no Java 17/8.", jvm_none: "Puro",
      win_section: "Janela do jogo", screenshots: "Screenshots", fullscreen_label: "Iniciar o Minecraft em Tela Cheia",
      resolution_label: "Resolução inicial", res_default: "Padrão", general_section: "Geral",
      lang_label: "Idioma", close_on_launch: "Fechar o MCNX ao abrir o Minecraft",
      allow_pre: "Permitir mods beta/alpha sem release", vanilla_default: "Jogar sem mods (modo Vanilla)",
      pick_version: "Escolher versão", chip_all: "Todas", chip_installed: "Instaladas",
      login_title: "Entrar com Microsoft", login_starting: "Gerando código de dispositivo…",
      login_wait: "Digite este código no navegador para conectar sua conta:", copy_code: "Copiar código",
      open_browser: "Abrir navegador", cancel: "Cancelar", drop_title: "Solte para instalar no MCNX",
      disable_all: "Desativar todos", enable_all: "Ativar todos", update_btn: "Atualizar",
      export_btn: "Exportar .mrpack", open_folder: "Abrir pasta", install_btn: "Instalar",
      installed_tag: "Instalado", join_btn: "Entrar", backup_btn: "Backup", backups_btn: "Pasta backups",
      opt_tag: "Otimização", man_tag: "Manual", off_tag: "Desativado",
      empty_mods: "Nenhum mod instalado nesta versão ainda.",
      empty_shaders: "Nenhum shader em shaderpacks/. Arraste um .zip ou busque em Explorar.",
      empty_packs: "Nenhuma textura em resourcepacks/. Arraste um .zip ou busque em Explorar.",
      empty_worlds: "Nenhum mundo ou servidor salvo encontrado.",
      empty_qp: "Seus mundos e servidores aparecerão aqui para entrar em 1 clique.",
      about_section: "Sobre o MCNX",
      about_official: "MCNX — Projeto Oficial por istefanexo",
      about_license: "© 2026 istefanexo · Código aberto (Apache License 2.0)",
      about_github: "GitHub @istefanexo",
      about_notice: "Livre para usar e criar derivações desde que a menção de autoria (LICENSE e NOTICE) seja preservada. Remover os créditos viola a licença e os direitos autorais.",
      appearance_section: "Aparência & Temas",
      theme_dark: "Escuro",
      theme_light: "Claro",
      custom_themes_title: "Temas personalizados",
      custom_theme_new: "+ Criar tema",
      ct_accent: "Destaque",
      ct_bg: "Fundo",
      ct_surface: "Cartões",
      ct_preview_hint: "Prévia aplicada ao vivo",
      ct_save: "Salvar tema",
      reduced_motion: "Reduzir animações",
      reduced_motion_hint: "Desativa transições e efeitos de movimento na interface.",
      theme_default_name: "MCNX Padrão",
      theme_default_desc: "Neutro · Azul",
      theme_sakura_name: "Sakura Anime",
      theme_sakura_desc: "Cerejeira · Rosa suave",
      theme_crimson_name: "Armadura Tech",
      theme_crimson_desc: "Carmesim · Dourado",
      theme_emerald_name: "Esmeralda Craft",
      theme_emerald_desc: "Obsidiana · Esmeralda",
      portable_badge: "Portátil",
      step_version: "Versão",
      step_launch: "Abrir",
      chip_fps: "FPS",
      chip_shaders: "Shaders",
      chip_map: "Minimapa",
      chip_qol: "Zoom",
      ram_ideal: "Recomendado",
      ram_low: "Econômico",
      ram_heavy: "Modpacks",
      ram_high: "Alto",
      confirm_saves_safe: "Seus mundos (saves) e servidores não serão apagados.",
      delete_confirm_btn: "Excluir versão",
      play_bedrock: "Jogar Bedrock",
      bedrock_ready: "Bedrock · Vanilla (sem mods)",
      bedrock_content_note: "O Minecraft Bedrock roda só em modo Vanilla por aqui — mods/addons do Bedrock não são gerenciados.",
      nav_bedrock: "Bedrock",
      bedrock_section: "Minecraft Bedrock",
      bedrock_vanilla_only: "Somente Vanilla",
      bedrock_installed: "Instalado neste PC",
      bedrock_not_found: "Minecraft Bedrock não encontrado",
      bedrock_not_found_hint: "Instale o Minecraft for Windows pelo Microsoft Store ou Xbox app e clique em Verificar novamente.",
      bedrock_info_title: "Sobre o Bedrock no MCNX",
      bedrock_account_note: "Usa a conta Xbox do próprio jogo — não precisa entrar com Microsoft aqui.",
      bedrock_version_label: "Versão detectada",
      bedrock_package: "Pacote",
      bedrock_refresh: "Verificar novamente",
      lite_mode: "Modo leve (menos efeitos)",
      lite_mode_hint: "Desliga desfoques, sombras e animações para PCs mais fracos.",
      news_section: "Novidades",
      news_sub: "O que mudou no MCNX, em linguagem simples.",
      news_tag_new: "Novo",
      news_tag_imp: "Melhoria",
      news_tag_fix: "Correção",
      load_fail: "Falha ao carregar",
      load_fail_hint: "Feche e abra o MCNX novamente.",
      ui_window_section: "Interface",
      ui_scale_label: "Tamanho da interface",
      ui_scale_hint: "Ajusta o tamanho de textos, ícones e controles (a janela você redimensiona livremente pelos cantos).",
      ui_scale_auto: "Automático",
      ui_scale_small: "Pequeno",
      ui_scale_medium: "Médio",
      ui_scale_large: "Grande",
      shortcut_btn: "Atalho",
      shortcut_title: "Criar atalho da versão",
      shortcut_desktop: "Área de trabalho",
      shortcut_startmenu: "Menu Iniciar (Todos os aplicativos)",
      shortcut_pin_hint: "Para fixar na barra de tarefas: clique com o botão direito no atalho criado e escolha \"Fixar na barra de tarefas\" (o Windows não permite fixar automaticamente).",
      shortcut_create: "Criar atalho",
      shortcut_creating: "Criando atalho…",
      shortcut_need_dest: "Escolha pelo menos um destino.",
      shortcut_done: "Atalho criado!",
      shortcut_err: "Não foi possível criar o atalho.",
      shortcut_active: "✓ Atalho",
      shortcut_removed: "Atalho removido!",
      shortcut_remove_tip: "Atalho criado · clique para remover",
      home_skin_edit: "Personalizar skin",
      stat_mods: "Mods",
      stat_ram: "RAM",
      stat_java: "Java",
      app_update_avail: "Nova versão",
      upd_title: "Atualização do MCNX",
      upd_downloading: "Baixando atualização…",
      upd_verifying: "Verificando integridade (SHA-256)…",
      upd_extracting: "Preparando novo executável…",
      upd_ready: "Pronto! Reinicie o MCNX para aplicar a atualização.",
      upd_restart_btn: "Reiniciar para atualizar",
      upd_open_github: "Abrir no GitHub",
      upd_err: "Não foi possível baixar a atualização.",
      auto_update_label: "Verificar atualizações automaticamente",
      auto_update_hint: "Avisa quando sair uma nova versão do MCNX no GitHub.",
      tab_modpacks: "Modpacks",
      chip_modpacks: "Modpacks",
      profile_label: "Perfil",
      profile_new: "Novo perfil",
      profile_new_title: "Criar perfil isolado",
      profile_name_ph: "Ex.: Survival, PvP, Técnico…",
      profile_copy_mods: "Copiar mods do perfil atual",
      profile_create_btn: "Criar perfil",
      profile_del_title: "Excluir perfil",
      fix_culprit_btn: "Desativar {jar} e abrir",
      playtime_suffix: "jogadas",
      step_loader: "Loader",
      skin_drag_hint: "Arraste para girar 3D · 2× clique para resetar",
      skin_spin: "Girar",
      capes_title: "Capas da conta Microsoft",
      capes_refresh: "Atualizar",
      capes_none: "Sem capa",
      capes_empty: "Nenhuma capa encontrada nesta conta Microsoft.",
      capes_login_hint: "Conecte sua conta Microsoft (fora do modo Offline) para ver e trocar suas capas.",
      sort_downloads: "Populares",
      sort_relevance: "Relevância",
      sort_newest: "Recentes",
    },
    en: {
      subtitle: "Minecraft without launcher", nav_play: "Play", nav_content: "Content",
      nav_explore: "Explore", nav_skin: "Skin", nav_settings: "Settings",
      version_label: "Selected version", mode_fabric: "Fabric", mode_neoforge: "NeoForge", mode_vanilla: "Vanilla",
      play: "Play", play_neoforge: "Play (NeoForge)", play_vanilla: "Play (Vanilla)", working: "Working…",
      copy_error: "Copy error", retry: "Try again", install_file: "Install file",
      console_btn: "Details", delete_ver: "Delete version", quickplay_title: "Quick Play",
      see_all: "See all →", tab_mods: "Mods", tab_shaders: "Shaders", tab_packs: "Packs", tab_worlds: "Worlds",
      src_all: "All", search: "Search",
      explore_hint: "Type a mod, shader or resource pack name to search Modrinth and CurseForge.",
      skin_front: "Front", skin_back: "Back", skin_model: "Model", skin_classic: "Classic",
      skin_slim: "Slim", skin_choose: "Choose PNG…", skin_apply: "Apply to Minecraft",
      skin_note: "Accepts 64×64, 64×32 or HD PNG. Apply uploads directly to your Microsoft account.",
      acc_section: "Microsoft Account", sign_in: "Sign in / Add", sign_out: "Sign out",
      mem_section: "Minecraft RAM", jvm_section: "Java Performance (GC)",
      jvm_hint: "Auto uses ZGC on Java 21+ (fewer stutters) and G1GC on Java 17/8.", jvm_none: "Stock",
      win_section: "Game Window", screenshots: "Screenshots", fullscreen_label: "Launch Minecraft in Fullscreen",
      resolution_label: "Initial resolution", res_default: "Default", general_section: "General",
      lang_label: "Language", close_on_launch: "Close MCNX when Minecraft launches",
      allow_pre: "Allow beta/alpha mods without release", vanilla_default: "Play without mods (Vanilla mode)",
      pick_version: "Choose version", chip_all: "All", chip_installed: "Installed",
      login_title: "Sign in with Microsoft", login_starting: "Generating device code…",
      login_wait: "Enter this code in your browser to connect your account:", copy_code: "Copy code",
      open_browser: "Open browser", cancel: "Cancel", drop_title: "Drop to install in MCNX",
      disable_all: "Disable all", enable_all: "Enable all", update_btn: "Update",
      export_btn: "Export .mrpack", open_folder: "Open folder", install_btn: "Install",
      installed_tag: "Installed", join_btn: "Join", backup_btn: "Backup", backups_btn: "Backups folder",
      opt_tag: "Optimization", man_tag: "Manual", off_tag: "Disabled",
      empty_mods: "No mods installed for this version yet.",
      empty_shaders: "No shaders in shaderpacks/. Drop a .zip or browse Explore.",
      empty_packs: "No resource packs in resourcepacks/. Drop a .zip or browse Explore.",
      empty_worlds: "No saved worlds or servers found.",
      empty_qp: "Your worlds and servers will appear here for 1-click launch.",
      about_section: "About MCNX",
      about_official: "MCNX — Official Project by istefanexo",
      about_license: "© 2026 istefanexo · Open Source (Apache License 2.0)",
      about_github: "GitHub @istefanexo",
      about_notice: "Free to use and create derivatives as long as original attribution (LICENSE & NOTICE) is preserved. Removing credits violates the license and copyright.",
      appearance_section: "Appearance & Themes",
      theme_dark: "Dark",
      theme_light: "Light",
      custom_themes_title: "Custom themes",
      custom_theme_new: "+ Create theme",
      ct_accent: "Accent",
      ct_bg: "Background",
      ct_surface: "Cards",
      ct_preview_hint: "Live preview enabled",
      ct_save: "Save theme",
      reduced_motion: "Reduce animations",
      reduced_motion_hint: "Turns off transitions and motion effects across the UI.",
      theme_default_name: "MCNX Default",
      theme_default_desc: "Neutral · Blue",
      theme_sakura_name: "Sakura Anime",
      theme_sakura_desc: "Cherry blossom · Pink",
      theme_crimson_name: "Tech Armor",
      theme_crimson_desc: "Crimson · Gold glow",
      theme_emerald_name: "Craft Emerald",
      theme_emerald_desc: "Obsidian · Emerald",
      portable_badge: "Portable",
      step_version: "Version",
      step_launch: "Launch",
      chip_fps: "FPS",
      chip_shaders: "Shaders",
      chip_map: "Minimap",
      chip_qol: "Zoom",
      ram_ideal: "Recommended",
      ram_low: "Light",
      ram_heavy: "Modpacks",
      ram_high: "High",
      confirm_saves_safe: "Your worlds (saves) and servers will NOT be deleted.",
      delete_confirm_btn: "Delete version",
      play_bedrock: "Play Bedrock",
      bedrock_ready: "Bedrock · Vanilla (no mods)",
      bedrock_content_note: "Minecraft Bedrock runs Vanilla-only here — Bedrock mods/addons are not managed.",
      nav_bedrock: "Bedrock",
      bedrock_section: "Minecraft Bedrock",
      bedrock_vanilla_only: "Vanilla only",
      bedrock_installed: "Installed on this PC",
      bedrock_not_found: "Minecraft Bedrock not found",
      bedrock_not_found_hint: "Install Minecraft for Windows from the Microsoft Store or Xbox app, then click Check again.",
      bedrock_info_title: "About Bedrock in MCNX",
      bedrock_account_note: "Uses the game's own Xbox account — no Microsoft sign-in needed here.",
      bedrock_version_label: "Detected version",
      bedrock_package: "Package",
      bedrock_refresh: "Check again",
      lite_mode: "Light mode (fewer effects)",
      lite_mode_hint: "Turns off blur, shadows and animations for slower PCs.",
      news_section: "What's New",
      news_sub: "What changed in MCNX, in plain words.",
      news_tag_new: "New",
      news_tag_imp: "Improved",
      news_tag_fix: "Fixed",
      load_fail: "Failed to load",
      load_fail_hint: "Close and reopen MCNX.",
      ui_window_section: "Interface",
      ui_scale_label: "Interface size",
      ui_scale_hint: "Scales text, icons and controls (drag window edges freely to resize).",
      ui_scale_auto: "Auto",
      ui_scale_small: "Small",
      ui_scale_medium: "Medium",
      ui_scale_large: "Large",
      shortcut_btn: "Shortcut",
      shortcut_title: "Create version shortcut",
      shortcut_desktop: "Desktop",
      shortcut_startmenu: "Start Menu (All apps)",
      shortcut_pin_hint: "To pin it to the taskbar: right-click the created shortcut and choose \"Pin to taskbar\" (Windows does not allow pinning automatically).",
      shortcut_create: "Create shortcut",
      shortcut_creating: "Creating shortcut…",
      shortcut_need_dest: "Choose at least one destination.",
      shortcut_done: "Shortcut created!",
      shortcut_err: "Could not create the shortcut.",
      shortcut_active: "✓ Shortcut",
      shortcut_removed: "Shortcut removed!",
      shortcut_remove_tip: "Shortcut active · click to remove",
      home_skin_edit: "Customize skin",
      stat_mods: "Mods",
      stat_ram: "RAM",
      stat_java: "Java",
      app_update_avail: "New version",
      upd_title: "MCNX Update",
      upd_downloading: "Downloading update…",
      upd_verifying: "Verifying integrity (SHA-256)…",
      upd_extracting: "Preparing new executable…",
      upd_ready: "Ready! Restart MCNX to apply the update.",
      upd_restart_btn: "Restart to update",
      upd_open_github: "Open on GitHub",
      upd_err: "Could not download the update.",
      auto_update_label: "Check for updates automatically",
      auto_update_hint: "Notifies you when a new MCNX release is available on GitHub.",
      tab_modpacks: "Modpacks",
      chip_modpacks: "Modpacks",
      profile_label: "Profile",
      profile_new: "New profile",
      profile_new_title: "Create isolated profile",
      profile_name_ph: "e.g., Survival, PvP, Technical…",
      profile_copy_mods: "Copy mods from current profile",
      profile_create_btn: "Create profile",
      profile_del_title: "Delete profile",
      fix_culprit_btn: "Disable {jar} & launch",
      playtime_suffix: "played",
      step_loader: "Loader",
      skin_drag_hint: "Drag to rotate 3D · double-click to reset",
      skin_spin: "Spin",
      capes_title: "Microsoft Account Capes",
      capes_refresh: "Refresh",
      capes_none: "No cape",
      capes_empty: "No capes found on this Microsoft account.",
      capes_login_hint: "Sign in with Microsoft (outside Offline mode) to view and switch your capes.",
      sort_downloads: "Popular",
      sort_relevance: "Relevance",
      sort_newest: "Newest",
    },
  };

  const S = {
    view: "play",
    contentTab: "mods",
    contentFilter: "",
    exploreType: "mod",
    exploreSrc: "all",
    exploreSort: "downloads",
    exploreLoadedKey: "",
    shortcutExists: false,
    shortcutSeq: 0,
    shortcutKey: "",
    verCat: "all",
    settings: {
      lang: "pt", memory_gb: 4, close_on_launch: true, allow_pre: false,
      vanilla_mode: false, mod_loader: "fabric", jvm_profile: "auto", fullscreen: false, resolution: "default",
      theme_mode: "dark", theme_preset: "default", custom_themes: [], reduced_motion: false,
      low_end_mode: false, auto_update: true, ui_scale: "auto",
    },
    ctMode: "dark",
    maxRam: 16,
    offline: false,
    busy: false,
    launchKind: "java",
    _extraPending: false,
    _qpSeq: 0,
    _accSeq: 0,
    account: { status: "none", name: "", uuid: "", saved: [] },
    entries: [],
    bedrock: null,
    selectedBase: "",
    content: { mods: [], shaders: [], packs: [], worlds: [], servers: [] },
    quickWorlds: [],
    quickServers: [],
    logs: [],
    loginUri: "",
    loginCode: "",
  };

  const $ = (id) => document.getElementById(id);
  const tr = (k) => (I18N[S.settings.lang] || I18N.pt)[k] || I18N.pt[k] || k;
  const api = () => window.pywebview && window.pywebview.api;

  let toastTimer = null;
  function showToast(msg, kind = "") {
    const el = $("toast");
    el.textContent = msg;
    el.className = "toast show " + kind;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  let consolePaintQueued = false;
  function scheduleConsolePaint() {
    if (consolePaintQueued) return;
    consolePaintQueued = true;
    requestAnimationFrame(() => {
      consolePaintQueued = false;
      const pre = $("console-pre");
      if (!pre) return;
      pre.textContent = S.logs.slice(-180).join("\n");
      pre.scrollTop = pre.scrollHeight;
    });
  }

  let modalReturnFocus = null;
  function openModal(id, focusId) {
    modalReturnFocus = document.activeElement;
    const app = document.querySelector(".app");
    if (app) app.inert = true;
    $(id).classList.add("open");
    if (focusId) setTimeout(() => { const el = $(focusId); if (el && $(id).classList.contains("open")) el.focus(); }, 0);
  }
  function closeModal(id) {
    $(id).classList.remove("open");
    if (!document.querySelector(".modal-backdrop.open")) {
      const app = document.querySelector(".app");
      if (app) app.inert = false;
      const el = modalReturnFocus;
      modalReturnFocus = null;
      if (el && typeof el.focus === "function") { try { el.focus(); } catch (e) {} }
    }
  }
  // Fecha o modal so quando o clique comeca e termina no backdrop (evita fechar ao arrastar texto de dentro).
  function bindBackdropClose(backdrop, onClose) {
    let pid = null;
    backdrop.addEventListener("pointerdown", (ev) => {
      pid = (ev.isPrimary && ev.button === 0 && ev.target === backdrop) ? ev.pointerId : null;
    });
    backdrop.addEventListener("pointerup", (ev) => {
      const shouldClose = pid !== null && ev.pointerId === pid && ev.target === backdrop;
      pid = null;
      if (shouldClose) onClose();
    });
    backdrop.addEventListener("pointercancel", () => { pid = null; });
  }

  function fmtDownloads(n) {
    if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
    return String(n);
  }

  // Novidades em linguagem de usuario comum; ordem: mais recente primeiro.
  const NEWS = [
    {
      date: "21/12/2026",
      version: { pt: "v1.1.2", en: "v1.1.2" },
      title: { pt: "Abertura instantânea sem tela preta e 0% CPU em idle", en: "Zero-flash startup & 0% idle CPU" },
      items: [
        { type: "imp", pt: "A janela agora só aparece depois que o primeiro frame está pintado — acabou a tela cinza/preta vazia ao abrir.", en: "The window now appears only after the first UI frame is painted — no more blank flash on startup." },
        { type: "imp", pt: "Abertura muito mais lisa: removida trava síncrona na escala de tela e adiadas checagens secundárias para fora do primeiro frame.", en: "Much smoother startup: removed synchronous UI-scale blocking and deferred secondary checks out of the first frame." },
        { type: "imp", pt: "Prévia 3D da Skin agora consome 0% de CPU/GPU parada e gira liso só quando você arrasta ou clica em Girar.", en: "3D Skin preview now uses 0% CPU/GPU while idle and renders smoothly on drag or Spin." },
      ],
    },
    {
      date: "21/12/2026",
      version: { pt: "v1.1.1", en: "v1.1.1" },
      title: { pt: "Atalho instantâneo, Explorar com populares e polimento visual", en: "Instant shortcut splash, Explore popular feed & UI polish" },
      items: [
        { type: "imp", pt: "Atalho direto muito mais rápido: nova tela de carregamento nativa Win32 (abre em ~30 ms, sem carregar WebView2).", en: "Much faster direct shortcuts: new native Win32 loading card (opens in ~30 ms without booting WebView2)." },
        { type: "new", pt: "Explorar agora abre já mostrando os mods/modpacks/shaders mais populares, com ordenação por Populares, Relevância e Recentes.", en: "Explore now auto-loads popular mods/modpacks/shaders with Popular, Relevance and Newest sorting." },
        { type: "imp", pt: "Otimização padrão mais enxuta no Fabric (6 essenciais) e auto-otimização automática no NeoForge (4 essenciais, sempre na build mais recente).", en: "Leaner default optimization set on Fabric (6 essentials) and automatic NeoForge optimization (4 essentials, always newest compatible build)." },
        { type: "fix", pt: "Corrigidos capa 3D, detecção automática de skin Slim, botão Instalar arquivo, indicador de RAM em PCs 32–64 GB e limpeza visual da Home/Explorar/Skin.", en: "Fixed 3D cape orientation/UV, automatic Slim skin detection, Install file dialog, RAM pill on 32–64 GB PCs and visual cleanup across Home/Explore/Skin." },
      ],
    },
    {
      date: "20/12/2026",
      version: { pt: "v1.1.0", en: "v1.1.0" },
      title: { pt: "NeoForge, Skin 3D + Capas, Perfis isolados e Modpacks", en: "NeoForge, 3D Skin + Capes, Isolated Profiles & Modpacks" },
      items: [
        { type: "new", pt: "Suporte completo ao NeoForge (1.20.2+): escolha Fabric, NeoForge ou Vanilla na Home, instale o loader oficial com verificação SHA-256 e baixe mods NeoForge no Explorar sem misturar com o Fabric.", en: "Full NeoForge support (1.20.2+): pick Fabric, NeoForge or Vanilla right on Home, install the official SHA-256 verified loader and download NeoForge mods in Explore isolated from Fabric." },
        { type: "new", pt: "Prévia 3D interativa da sua Skin (arraste para girar em <canvas> leve, sem peso extra) e gerenciador de Capas oficiais da conta Microsoft.", en: "Interactive 3D Skin preview (drag to rotate on a lightweight <canvas>, zero bloat) plus official Microsoft account Capes manager." },
        { type: "new", pt: "Perfis isolados por versão (ex.: Survival, PvP, Técnico): troque de conjunto de mods em 1 clique sem perder a simplicidade da Home.", en: "Isolated per-version profiles (e.g., Survival, PvP, Technical): switch mod sets in 1 click while keeping the Home clean." },
        { type: "new", pt: "Nova aba Modpacks no Explorar: busque e instale pacotes .mrpack do Modrinth (ex.: Fabulously Optimized) em um perfil próprio com 1 clique.", en: "New Modpacks tab in Explore: search and install Modrinth .mrpack packs (e.g., Fabulously Optimized) into a dedicated profile in 1 click." },
        { type: "new", pt: "Cura de crash em 1 clique (Fabric e NeoForge): identifica o .jar culpado e oferece o botão \"Desativar e abrir\", além de tempo jogado automático e auto-update SHA-256 in-app.", en: "1-click crash fix (Fabric & NeoForge): identifies the culprit .jar with a \"Disable & launch\" button, plus automatic playtime tracking and SHA-256 verified in-app auto-update." },
        { type: "imp", pt: "Manifestos oficiais de empacotamento para winget e Scoop incluídos no repositório.", en: "Official winget and Scoop packaging manifests included in the repository." },
      ],
    },
    {
      date: "20/12/2026",
      version: { pt: "v1.0.2", en: "v1.0.2" },
      title: { pt: "Janela livre, Home renovada e aviso de atualizações", en: "Free window sizing, refreshed Home & update alerts" },
      items: [
        { type: "new", pt: "Redimensionamento nativo pelos cantos/bordas e arraste livre da janela para qualquer tela (com memória automática de posição e tamanho).", en: "Native corner/edge window resizing and smooth dragging to any monitor (remembers position and size automatically)." },
        { type: "new", pt: "Home em 2 colunas com prévia da sua skin, resumo rápido (Mods, RAM, Java), ícones maiores e ícones reais dos mundos no Quick Play.", en: "2-column Home with your player skin preview, quick status (Mods, RAM, Java), larger icons and real world icons in Quick Play." },
        { type: "new", pt: "Aviso discreto automático quando sair uma versão nova do MCNX no GitHub Releases.", en: "Discreet automatic alert whenever a new MCNX release is published on GitHub." },
        { type: "imp", pt: "Tela de carregamento limpa e centralizada no atalho direto, com trava anti-duplo-clique, cancelamento real e botão para abrir o MCNX em caso de erro.", en: "Clean centered loading screen on direct shortcuts with double-click protection, real cancellation and an Open MCNX button on errors." },
        { type: "imp", pt: "Versões antigas em Novidades agora vêm recolhidas com seta para manter a lista limpa.", en: "Past releases in What's New now start collapsed with a toggle arrow to keep the list tidy." },
      ],
    },
    {
      date: "20/12/2026",
      version: { pt: "v1.0.1", en: "v1.0.1" },
      title: { pt: "Bedrock, Novidades na barra e mais leveza", en: "Bedrock, sidebar news and a lighter app" },
      items: [
        { type: "new", pt: "Aba Bedrock separada: jogue o Minecraft Bedrock em 1 clique, só no modo Vanilla.", en: "Dedicated Bedrock tab: launch Minecraft Bedrock in 1 click, Vanilla only." },
        { type: "new", pt: "Botão Novidades na barra lateral com selo \"!\": abre o catálogo do que mudou em um modal, sem lotar as Configurações.", en: "What's New button in the sidebar with a \"!\" badge: opens the changelog catalog in a modal, keeping Settings clean." },
        { type: "new", pt: "Modo leve nas Configurações: menos desfoques, sombras e animações para PCs mais fracos (liga sozinho em PCs com pouca RAM/CPU).", en: "Light mode in Settings: fewer blurs, shadows and animations for slower PCs (auto-enabled on low RAM/CPU)." },
        { type: "imp", pt: "Abertura mais suave: tema salvo já no primeiro frame, carregamento em 2 fases e botão Jogar bloqueado até tudo carregar.", en: "Smoother startup: saved theme from the first frame, 2-phase loading and Play disabled until ready." },
        { type: "fix", pt: "Clicar fora fecha as janelas de versão, login, confirmação e Novidades — sem precisar clicar no X.", en: "Clicking outside closes version, login, confirm and What's New dialogs — no need to click the X." },
        { type: "fix", pt: "Correções no seletor de versões, login, exclusão de versão e troca rápida de tela durante o carregamento.", en: "Fixes in the version picker, sign-in, version deletion and quick view switching while loading." },
        { type: "imp", pt: "Código limpo e mais leve: menos arquivos inúteis e verificação automática no PC real.", en: "Cleaner, lighter code: fewer unused files and automated real-PC verification." },
        { type: "new", pt: "Instalador com visual próprio do MCNX (arte, boas-vindas e opção de abrir o GitHub).", en: "Installer with MCNX's own look (artwork, welcome text and a GitHub link)." },
        { type: "fix", pt: "Maximizar agora respeita a barra de tarefas e o MCNX lembra o tamanho e a posição em que você deixar a janela.", en: "Maximizing now respects the taskbar and MCNX remembers the window size and position you leave." },
        { type: "new", pt: "Tamanho da interface nas Configurações: Automático, Pequeno, Médio ou Grande.", en: "Interface size in Settings: Auto, Small, Medium or Large." },
        { type: "new", pt: "Atalho direto por versão (Área de trabalho/Menu Iniciar) com ícone próprio: o MCNX roda em segundo plano para conferir/consertar os mods e abre o Minecraft direto.", en: "Direct per-version shortcut (Desktop/Start Menu) with its own icon: MCNX runs in the background to check/repair mods and opens Minecraft directly." },
        { type: "new", pt: "Tela de carregamento limpa no atalho direto: mostra o progresso real (mods, conflitos, abertura) no centro da tela e fecha assim que o Minecraft inicia.", en: "Clean loading screen on the direct shortcut: shows real progress (mods, conflicts, launch) centered on screen and closes as soon as Minecraft starts." },
        { type: "imp", pt: "Atalho direto mais rápido: os mods só são revalidados na primeira vez, quando algo muda (mod novo/removido/alterado) ou após 6h; depois o jogo abre direto.", en: "Faster direct shortcut: mods are only re-checked on first launch, when something changes (mod added/removed/changed) or after 6h; after that the game opens straight away." },
      ],
    },
    {
      date: "19/12/2026",
      version: { pt: "v1.0.0", en: "v1.0.0" },
      title: { pt: "MCNX v1.0.0 — novo visual", en: "MCNX v1.0.0 — new look" },
      items: [
        { type: "new", pt: "Interface nova em WebView2, mais rápida e bonita.", en: "New WebView2 interface, faster and cleaner." },
        { type: "new", pt: "Temas Sakura, Armadura Tech, Esmeralda e temas personalizados.", en: "Sakura, Tech Armor, Emerald themes and custom themes." },
        { type: "new", pt: "Conteúdo, Explorar, Skin e Quick Play integrados.", en: "Content, Explore, Skin and Quick Play integrated." },
      ],
    },
  ];

  function renderNews() {
    const list = $("news-list");
    if (!list) return;
    const lang = S.settings.lang === "en" ? "en" : "pt";
    list.textContent = "";
    NEWS.forEach((n, idx) => {
      const item = document.createElement("div");
      const collapsed = idx > 0;
      item.className = "news-item" + (collapsed ? " collapsed" : "");

      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "news-toggle";
      toggle.setAttribute("aria-expanded", collapsed ? "false" : "true");

      const head = document.createElement("div");
      head.className = "news-head";
      const date = document.createElement("span");
      date.className = "news-date";
      date.textContent = n.date;
      const right = document.createElement("div");
      right.className = "news-head-right";
      const ver = document.createElement("span");
      ver.className = "news-ver";
      ver.textContent = n.version[lang];
      const chev = document.createElement("span");
      chev.className = "news-chev";
      chev.innerHTML = `<svg width="14" height="14" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="5 8 10 13 15 8"/></svg>`;
      right.append(ver, chev);
      head.append(date, right);

      const title = document.createElement("div");
      title.className = "news-title";
      title.textContent = n.title[lang];
      toggle.append(head, title);

      const body = document.createElement("div");
      body.className = "news-body";
      n.items.forEach((it) => {
        const entry = document.createElement("div");
        entry.className = "news-entry";
        const tag = document.createElement("span");
        tag.className = "news-tag " + it.type;
        tag.textContent = tr("news_tag_" + it.type);
        entry.append(tag, document.createTextNode(" " + it[lang]));
        body.appendChild(entry);
      });

      toggle.onclick = () => {
        const isCollapsed = item.classList.toggle("collapsed");
        toggle.setAttribute("aria-expanded", isCollapsed ? "false" : "true");
      };

      item.append(toggle, body);
      list.appendChild(item);
    });
    updateNewsBadge();
  }

  const NEWS_SEEN_KEY = "mcnx.news_seen";
  function updateNewsBadge() {
    const badge = $("news-badge");
    if (!badge) return;
    const latest = (NEWS[0] && NEWS[0].date) || "";
    let seen = "";
    try { seen = localStorage.getItem(NEWS_SEEN_KEY) || ""; } catch (e) {}
    badge.style.display = seen === latest ? "none" : "";
  }
  function markNewsSeen() {
    const latest = (NEWS[0] && NEWS[0].date) || "";
    try { localStorage.setItem(NEWS_SEEN_KEY, latest); } catch (e) {}
    updateNewsBadge();
  }

  function applyI18n() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (k) el.textContent = tr(k);
    });
    const titles = { play: tr("nav_play"), bedrock: tr("nav_bedrock"), content: tr("nav_content"), explore: tr("nav_explore"), skin: tr("nav_skin"), settings: tr("nav_settings") };
    $("topbar-title").textContent = titles[S.view] || "MCNX";
    renderPlayHero();
    renderBedrockView();
    renderAccountUI();
    renderSettingsUI();
    renderNews();
    if (S.view === "content") renderContentView();
  }

  function switchView(name) {
    S.view = name;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + name));
    const titles = { play: tr("nav_play"), bedrock: tr("nav_bedrock"), content: tr("nav_content"), explore: tr("nav_explore"), skin: tr("nav_skin"), settings: tr("nav_settings") };
    $("topbar-title").textContent = titles[name] || "MCNX";
    if (name === "bedrock") renderBedrockView();
    if (name === "content") refreshContent();
    if (name === "explore") ensureExploreLoaded();
    if (name === "skin") {
      refreshSkin();
      if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onSkinViewOpen) window.__MCNX_FEATURES.onSkinViewOpen();
    }
    if (name === "settings") renderSettingsUI();
  }

  function selectedEntry() {
    return S.entries.find((e) => e.base === S.selectedBase) || S.entries[0] || null;
  }

  function renderAccountUI() {
    const acc = S.account || { status: "none", name: "", saved: [] };
    const pt = S.settings.lang === "pt";
    const pending = Boolean(S._extraPending) && !S.offline && acc.status === "none" && !acc.name;
    const dot = $("sidebar-dot");
    dot.className = "status-dot " + (S.offline ? "" : (acc.status === "ok" ? "ok" : acc.status === "renew" ? "renew" : ""));
    $("sidebar-acc-name").textContent = S.offline ? "Offline" : (pending ? "···" : (acc.name || "Microsoft"));
    $("sidebar-acc-sub").textContent = S.offline
      ? "Singleplayer"
      : (pending ? (pt ? "Carregando…" : "Loading…")
        : (acc.status === "ok" ? "Microsoft · Online" : acc.status === "renew" ? (pt ? "Renova ao jogar" : "Renews on launch") : (pt ? "Não conectado" : "Not signed in")));

    // Settings card
    const stLbl = $("set-acc-status");
    const stSub = $("set-acc-sub");
    if (pending) {
      stLbl.textContent = pt ? "Carregando conta…" : "Loading account…";
      stSub.textContent = "";
      $("btn-set-logout").style.display = "none";
    } else if (acc.status === "ok" || acc.status === "renew") {
      stLbl.textContent = (S.settings.lang === "pt" ? "Conectado como " : "Signed in as ") + (acc.name || "?");
      stSub.textContent = S.offline
        ? (S.settings.lang === "pt" ? "Modo Offline ativo no momento" : "Offline mode currently active")
        : (acc.status === "ok" ? "Token válido (DPAPI)" : (S.settings.lang === "pt" ? "Sessão renova automaticamente ao jogar" : "Session refreshes automatically"));
      $("btn-set-logout").style.display = "";
    } else {
      stLbl.textContent = S.settings.lang === "pt" ? "Nenhuma conta conectada" : "No account signed in";
      stSub.textContent = S.settings.lang === "pt" ? "Entre com sua conta Microsoft ou use modo Offline" : "Sign in with Microsoft or play Offline";
      $("btn-set-logout").style.display = "none";
    }

    const savedWrap = $("set-saved-accounts");
    savedWrap.innerHTML = "";
    if (acc.saved && acc.saved.length > 1) {
      savedWrap.style.display = "flex";
      acc.saved.forEach((sa) => {
        const b = document.createElement("button");
        b.className = "btn btn-sm " + (sa.active ? "btn-primary" : "");
        b.textContent = sa.name;
        b.onclick = async () => {
          const r = await api().switch_account(sa.uuid);
          if (r && r.ok) {
            S.offline = false;
            S._accSeq = (S._accSeq || 0) + 1;
            S.account = r.account;
            if (r.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + r.avatar_b64;
            renderAccountUI();
            showToast((S.settings.lang === "pt" ? "Conta: " : "Account: ") + sa.name, "ok");
          }
        };
        savedWrap.appendChild(b);
      });
    } else {
      savedWrap.style.display = "none";
    }
  }

  function activeLoader() {
    const ml = String((S.settings && S.settings.mod_loader) || "").toLowerCase();
    if (ml === "fabric" || ml === "neoforge" || ml === "vanilla") return ml;
    return S.settings && S.settings.vanilla_mode ? "vanilla" : "fabric";
  }

  function renderPlayHero() {
    const e = selectedEntry();
    const loader = activeLoader();
    const vm = loader === "vanilla";
    const nf = loader === "neoforge";
    document.querySelectorAll("#mode-segment button").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === loader);
    });
    if (!e) {
      $("play-v-title").textContent = S.settings.lang === "pt" ? "Nenhuma versão" : "No version";
      $("play-v-meta").textContent = "";
      $("play-v-dot").className = "v-dot off";
      $("nav-mods-badge").textContent = "0";
    } else {
      $("play-v-title").textContent = e.base;
      const ready = vm ? e.vanilla_ready : (nf ? Boolean(e.neoforge_ready) : e.installed);
      const nMods = vm ? 0 : (nf ? Number(e.neoforge_mod_count || 0) : Number(e.mod_count || 0));
      $("play-v-dot").className = "v-dot " + (ready ? "on" : "off");
      if (vm) {
        $("play-v-meta").textContent = ready
          ? "Vanilla"
          : (S.settings.lang === "pt" ? "Vanilla · não instalada" : "Vanilla · not installed");
      } else if (nf) {
        $("play-v-meta").textContent = ready
          ? `NeoForge · ${nMods} mods`
          : (S.settings.lang === "pt" ? "NeoForge · não instalada" : "NeoForge · not installed");
      } else {
        const k = e.kind === "vanilla" ? "Vanilla" : e.kind;
        $("play-v-meta").textContent = ready
          ? `${k} · ${nMods} mods`
          : (S.settings.lang === "pt" ? "Não instalada" : "Not installed");
      }
      const badge = $("nav-mods-badge");
      if (badge) {
        badge.textContent = String(nMods);
        badge.style.display = (vm || nMods <= 0) ? "none" : "";
      }
    }
    $("btn-play").disabled = S.busy || !e;
    $("btn-play-label").textContent = S.busy ? tr("working") : (vm ? tr("play_vanilla") : (nf ? tr("play_neoforge") : tr("play")));
    $("btn-delete-ver").disabled = S.busy || !e || !e.installed;
    const btnSc = $("btn-create-shortcut");
    if (btnSc) {
      btnSc.disabled = S.busy || !e;
      refreshShortcutButton(e ? e.base : "", loader);
    }
    const stMods = $("home-stat-mods");
    if (stMods) stMods.textContent = vm ? "Vanilla" : String(nf ? ((e && e.neoforge_mod_count) || 0) : ((e && e.mod_count) || 0));
    const stRam = $("home-stat-ram");
    if (stRam) stRam.textContent = `${(S.settings && S.settings.memory_gb) || 4} GB`;
    const stJava = $("home-stat-java");
    if (stJava) {
      let jv = "21";
      const bv = String((e && e.base) || "");
      const m = /^(\d+)\.(\d+)/.exec(bv);
      if (m) {
        const maj = parseInt(m[1], 10), min = parseInt(m[2], 10);
        if (maj === 1 && min <= 16) jv = min <= 12 ? "8" : "17";
        else if (maj === 1 && min <= 20) jv = "17";
        else jv = "21";
      }
      stJava.textContent = jv;
    }
    const skinName = $("home-skin-name");
    if (skinName) {
      const nm = (S.account && S.account.name) || (S.settings.lang === "pt" ? "Jogador" : "Player");
      skinName.textContent = nm;
    }
    if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onVersionChange) {
      window.__MCNX_FEATURES.onVersionChange();
    }
  }

  function paintShortcutButton(exists) {
    S.shortcutExists = Boolean(exists);
    const btnSc = $("btn-create-shortcut");
    if (!btnSc) return;
    btnSc.classList.toggle("shortcut-active", S.shortcutExists);
    btnSc.textContent = S.shortcutExists ? tr("shortcut_active") : tr("shortcut_btn");
    btnSc.title = S.shortcutExists ? tr("shortcut_remove_tip") : tr("shortcut_title");
  }

  async function refreshShortcutButton(base, mode, force = false) {
    const key = `${base || ""}|${mode || "fabric"}`;
    if (!force && key === S.shortcutKey) return;
    S.shortcutKey = key;
    const seq = ++S.shortcutSeq;
    if (!base || !api() || !api().get_shortcut_status) {
      paintShortcutButton(false);
      return;
    }
    try {
      const r = await api().get_shortcut_status(base, mode || "fabric");
      if (seq !== S.shortcutSeq) return;
      paintShortcutButton(Boolean(r && r.exists));
    } catch (err) {
      if (seq === S.shortcutSeq) paintShortcutButton(false);
    }
  }

  function bedrockEntry() {
    return S.bedrock && S.bedrock.base ? S.bedrock : null;
  }

  function renderBedrockView() {
    const b = bedrockEntry();
    const navBed = document.querySelector('.nav-item[data-view="bedrock"]');
    if (navBed) navBed.style.display = b ? "" : "none";
    $("bedrock-title").textContent = b ? (b.label || b.base) : tr("bedrock_not_found");
    $("bedrock-meta").textContent = b ? tr("bedrock_ready") : "";
    $("bedrock-dot").className = "v-dot " + (b ? "on" : "off");
    $("btn-bedrock-play").disabled = S.busy || !b;
    $("btn-bedrock-play-label").textContent = S.busy ? tr("working") : tr("play_bedrock");
    const det = $("bedrock-details");
    det.innerHTML = "";
    if (b) {
      const rows = [
        `${tr("bedrock_version_label")}: ${b.version || ""}${b.version_raw && b.version_raw !== b.version ? " (" + b.version_raw + ")" : ""}`,
        `${tr("bedrock_package")}: Microsoft.MinecraftUWP`,
      ];
      rows.forEach((line) => {
        const d = document.createElement("div");
        d.textContent = line;
        det.appendChild(d);
      });
    } else {
      det.textContent = tr("bedrock_not_found_hint");
    }
  }

  async function launchBedrock() {
    const b = bedrockEntry();
    if (!b || S.busy) return;
    S.launchKind = "bedrock";
    S.busy = true;
    renderBedrockView();
    $("bedrock-error-banner").classList.remove("visible");
    $("bedrock-progress-box").classList.remove("visible");
    try {
      const r = await api().play(b.base, null);
      if (r && r.ok === false && r.error) {
        S.busy = false;
        renderBedrockView();
        if (r.error === "busy") return;
        $("bedrock-error-msg").textContent = r.error;
        $("bedrock-error-banner").classList.add("visible");
        showToast(r.error, "err");
      }
    } catch (err) {
      S.busy = false;
      renderBedrockView();
      const msg = S.settings.lang === "pt" ? "Falha ao iniciar o Bedrock." : "Failed to launch Bedrock.";
      $("bedrock-error-msg").textContent = msg;
      $("bedrock-error-banner").classList.add("visible");
      showToast(msg, "err");
    }
  }

  async function refreshBedrock(showMsg = true) {
    const btn = $("btn-bedrock-refresh");
    if (btn.disabled) return;
    btn.disabled = true;
    try {
      const r = await api().detect_bedrock();
      if (r && "entry" in r) S.bedrock = r.entry || null;
      if (showMsg) showToast(S.bedrock ? tr("bedrock_installed") : tr("bedrock_not_found"), S.bedrock ? "ok" : "err");
    } catch (err) {
      if (showMsg) showToast(S.settings.lang === "pt" ? "Não foi possível verificar o Bedrock." : "Could not check Bedrock.", "err");
    } finally {
      btn.disabled = false;
      renderBedrockView();
    }
  }

  function renderQuickPlayHome() {
    const grid = $("qp-grid");
    grid.innerHTML = "";
    const list = [];
    (S.quickServers || []).slice(0, 2).forEach((sv) => list.push({ kind: "server", title: sv.name, sub: sv.ip, target: sv.ip, icon_b64: "" }));
    (S.quickWorlds || []).slice(0, 4 - list.length).forEach((wd) => list.push({ kind: "world", title: wd.name, sub: `${wd.size} · ${wd.date}`, target: wd.folder, icon_b64: wd.icon_b64 || "" }));
    if (!list.length) {
      const msg = S._extraPending ? tr("working") : tr("empty_qp");
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1; padding:18px">${msg}</div>`;
      return;
    }
    list.forEach((it) => {
      const card = document.createElement("div");
      card.className = "qp-item";
      const left = document.createElement("div");
      left.style.cssText = "display:flex;align-items:center;gap:12px;min-width:0;flex:1";
      const ico = document.createElement("div");
      ico.className = "qp-icon " + (it.kind === "world" ? "world" : "server");
      if (it.icon_b64) {
        const img = document.createElement("img");
        img.src = "data:image/png;base64," + it.icon_b64;
        img.alt = "";
        ico.appendChild(img);
      } else {
        ico.innerHTML = it.kind === "world"
          ? `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>`
          : `<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>`;
      }
      const info = document.createElement("div");
      info.className = "qp-info";
      const nm = document.createElement("div");
      nm.className = "qp-name";
      nm.textContent = it.title;
      const sb = document.createElement("div");
      sb.className = "qp-sub";
      sb.textContent = it.sub;
      info.append(nm, sb);
      left.append(ico, info);
      card.appendChild(left);
      const btn = document.createElement("button");
      btn.className = "btn btn-sm btn-qp-join";
      btn.textContent = tr("join_btn");
      btn.disabled = S.busy;
      btn.onclick = () => launchGame({ kind: it.kind, target: it.target });
      card.appendChild(btn);
      grid.appendChild(card);
    });
  }

  function renderVersionModal() {
    const q = ($("ver-search").value || "").trim().toLowerCase();
    const list = $("ver-list");
    const filtered = S.entries.filter((e) => {
      const nm = (e.label || e.base).toLowerCase();
      if (q && !nm.includes(q) && !e.kind.toLowerCase().includes(q)) return false;
      if (S.verCat === "installed") return e.installed;
      if (S.verCat === "fabric") return e.installed && e.kind.toLowerCase().includes("fabric");
      if (S.verCat === "neoforge") return e.installed && e.kind.toLowerCase().includes("neoforge");
      if (S.verCat === "vanilla") return e.installed && e.kind.toLowerCase() === "vanilla";
      return true;
    });
    if (!filtered.length) {
      list.innerHTML = `<div class="empty-state">${S.settings.lang === "pt" ? "Nenhuma versão encontrada." : "No versions found."}</div>`;
      return;
    }
    const frag = document.createDocumentFragment();
    filtered.forEach((e) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ver-row" + (e.base === S.selectedBase ? " selected" : "");
      if (e.base === S.selectedBase) btn.setAttribute("aria-current", "true");
      const left = document.createElement("div");
      left.style.cssText = "display:flex;align-items:center;gap:9px";
      const dot = document.createElement("span");
      dot.className = "v-dot " + (e.installed ? "on" : "off");
      const name = document.createElement("span");
      name.style.fontWeight = "600";
      name.textContent = e.label || e.base;
      left.append(dot, name);
      const sub = document.createElement("span");
      sub.style.cssText = "font-size:12px;color:var(--txt-2)";
      sub.textContent = e.installed
        ? `${e.kind} · ${e.mod_count} mods`
        : (S.settings.lang === "pt" ? "Não instalada" : "Not installed");
      btn.append(left, sub);
      btn.onclick = async () => {
        if (btn.disabled) return;
        btn.disabled = true;
        try {
          const r = await api().select_version(e.base);
          S.selectedBase = (r && r.selected_base) || e.base;
        } catch (err) {
          btn.disabled = false;
          showToast(S.settings.lang === "pt" ? "Não foi possível selecionar a versão." : "Could not select the version.", "err");
          return;
        }
        closeModal("modal-versions");
        renderPlayHero();
        renderQuickPlayHome();
        if (S.view === "content") refreshContent();
      };
      frag.appendChild(btn);
    });
    list.replaceChildren(frag);
  }

  function applyEntriesPayload(d) {
    S.entries = (d && d.entries) || [];
    if (d && d.selected_base) S.selectedBase = d.selected_base;
    if (!S.entries.some((e) => e.base === S.selectedBase)) S.selectedBase = S.entries[0] ? S.entries[0].base : "";
    if (d && "bedrock" in d) S.bedrock = d.bedrock || null;
    S.content = { _base: "", mods: [], shaders: [], packs: [], worlds: [], servers: [] };
    S.quickWorlds = [];
    S.quickServers = [];
    S._qpSeq = (S._qpSeq || 0) + 1;
    renderPlayHero();
    renderBedrockView();
    renderQuickPlayHome();
    if (selectedEntry()) refreshContent();
    else if (S.view === "content") renderContentView();
  }

  async function launchGame(quickPlay = null) {
    const e = selectedEntry();
    if (!e || S.busy) return;
    S.launchKind = "java";
    S.busy = true;
    renderPlayHero();
    renderQuickPlayHome();
    $("error-banner").classList.remove("visible");
    try {
      const r = await api().play(e.base, quickPlay);
      if (r && r.ok === false && r.error) {
        S.busy = false;
        renderPlayHero();
        renderQuickPlayHome();
        if (r.error !== "busy") showToast(r.error, "err");
      }
    } catch (err) {
      S.busy = false;
      renderPlayHero();
      renderQuickPlayHome();
      showToast(S.settings.lang === "pt" ? "Falha ao iniciar o jogo." : "Failed to launch the game.", "err");
    }
  }

  // ---- CONTEÚDO (Mods / Shaders / Texturas / Mundos) ----
  async function refreshContent() {
    const e = selectedEntry();
    const base = e ? e.base : "";
    if (S.content && S.content._base === base) renderContentView();
    const res = await api().list_content(base);
    const cur = selectedEntry();
    if (!res || !cur || cur.base !== base) return;  // selecao mudou durante o await
    res._base = base;
    S.content = res;
    S.quickWorlds = res.worlds || [];
    S.quickServers = res.servers || [];
    S._qpSeq = (S._qpSeq || 0) + 1;
    cur.mod_count = (res.mods || []).filter((m) => m.enabled).length;
    renderPlayHero();
    renderQuickPlayHome();
    renderContentView();
  }

  function renderContentView() {
    const tab = S.contentTab;
    document.querySelectorAll("#content-tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
    const bar = $("content-toolbar");
    const list = $("content-list");
    const e = selectedEntry();
    const base = e ? e.base : "";
    bar.innerHTML = "";
    list.innerHTML = "";

    if (tab === "mods") {
      const mods = S.content.mods || [];
      const activeN = mods.filter((m) => m.enabled).length;
      $("content-summary").textContent = `${base} · ${activeN} ativo(s), ${mods.length - activeN} desativado(s)`;

      const inp = document.createElement("input");
      inp.className = "search-input";
      inp.placeholder = S.settings.lang === "pt" ? "Filtrar mods instalados…" : "Filter installed mods…";
      inp.value = S.contentFilter;
      inp.oninput = () => { S.contentFilter = inp.value; renderContentListMods(); };
      bar.appendChild(inp);

      const bToggleAll = document.createElement("button");
      bToggleAll.className = "btn btn-sm";
      bToggleAll.id = "btn-toggle-all-mods";
      bToggleAll.textContent = activeN > 0 ? tr("disable_all") : tr("enable_all");
      bToggleAll.disabled = !mods.length;
      bToggleAll.onclick = async () => {
        if (S.busy) return;
        const want = !mods.some((m) => m.enabled);
        const r = await api().toggle_all_mods(base, want);
        if (r && r.ok) {
          S.content.mods = r.mods;
          // Atualiza linhas no lugar sem perder scroll!
          renderContentListMods();
          const na = S.content.mods.filter((m) => m.enabled).length;
          $("content-summary").textContent = `${base} · ${na} ativo(s), ${S.content.mods.length - na} desativado(s)`;
          bToggleAll.textContent = na > 0 ? tr("disable_all") : tr("enable_all");
          if (e) { e.mod_count = na; renderPlayHero(); }
        } else if (r && r.error) showToast(r.error, "err");
      };
      bar.appendChild(bToggleAll);

      const bUpd = document.createElement("button");
      bUpd.className = "btn btn-sm";
      bUpd.textContent = tr("update_btn");
      bUpd.disabled = !mods.length;
      bUpd.onclick = async () => {
        if (S.busy) return;
        bUpd.disabled = true;
        showToast(S.settings.lang === "pt" ? "Verificando atualizações…" : "Checking updates…");
        const r = await api().check_and_apply_updates(base);
        bUpd.disabled = false;
        if (r && r.ok) {
          if (r.updated > 0) {
            if (r.mods) S.content.mods = r.mods;
            renderContentView();
            showToast(`${r.updated} mod(s) atualizado(s)!`, "ok");
          } else {
            showToast(S.settings.lang === "pt" ? "Todos os mods já estão atualizados!" : "All mods up to date!", "ok");
          }
        } else if (r && r.error) showToast(r.error, "err");
      };
      bar.appendChild(bUpd);

      const bExp = document.createElement("button");
      bExp.className = "btn btn-sm";
      bExp.textContent = tr("export_btn");
      bExp.disabled = activeN === 0;
      bExp.onclick = async () => {
        if (S.busy) return;
        const r = await api().export_mrpack(base);
        if (r && r.ok) showToast((S.settings.lang === "pt" ? "Modpack salvo: " : "Modpack saved: ") + r.filename, "ok");
        else if (r && r.error) showToast(r.error, "err");
      };
      bar.appendChild(bExp);

      const bProf = document.createElement("button");
      bProf.className = "btn btn-sm";
      bProf.textContent = "+ " + tr("profile_label");
      bProf.title = tr("profile_new");
      bProf.onclick = () => {
        if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.openNewProfileModal) {
          window.__MCNX_FEATURES.openNewProfileModal();
        }
      };
      if (activeLoader() === "fabric") bar.appendChild(bProf);

      const bDir = document.createElement("button");
      bDir.className = "btn btn-sm";
      bDir.textContent = tr("open_folder");
      bDir.onclick = () => api().open_folder("version_mods", base);
      bar.appendChild(bDir);

      renderContentListMods();
    } else if (tab === "shaders" || tab === "packs") {
      const kind = tab === "shaders" ? "shader" : "resourcepack";
      const arr = tab === "shaders" ? (S.content.shaders || []) : (S.content.packs || []);
      $("content-summary").textContent = `${arr.filter((x) => x.enabled).length} / ${arr.length}`;

      const bAdd = document.createElement("button");
      bAdd.className = "btn btn-sm btn-primary";
      bAdd.textContent = tr("install_file");
      bAdd.onclick = async () => {
        if (S.busy) return;
        const r = await api().pick_install_files(base);
        if (r && r.ok) { showToast(r.installed.join(", "), "ok"); refreshContent(); }
      };
      bar.appendChild(bAdd);

      const bDir = document.createElement("button");
      bDir.className = "btn btn-sm";
      bDir.textContent = tr("open_folder");
      bDir.onclick = () => api().open_folder(tab, base);
      bar.appendChild(bDir);

      if (!arr.length) {
        list.innerHTML = `<div class="empty-state">${tr(tab === "shaders" ? "empty_shaders" : "empty_packs")}</div>`;
        return;
      }
      arr.forEach((p) => {
        const row = document.createElement("div");
        row.className = "item-row" + (p.enabled ? "" : " disabled");
        row.innerHTML = `<div class="item-info"><div class="item-title"></div><div class="item-sub"></div></div><div style="display:flex;align-items:center;gap:8px"></div>`;
        row.querySelector(".item-title").textContent = p.display;
        row.querySelector(".item-sub").textContent = p.size || "";
        const ctrls = row.lastElementChild;
        const sw = document.createElement("button");
        sw.className = "switch" + (p.enabled ? " on" : "");
        sw.onclick = async () => {
          const want = !p.enabled;
          const r = await api().toggle_pack(kind, p.name, want);
          if (r && r.ok) {
            p.enabled = r.enabled; p.name = r.name;
            sw.classList.toggle("on", p.enabled);
            row.classList.toggle("disabled", !p.enabled);
            $("content-summary").textContent = `${arr.filter((x) => x.enabled).length} / ${arr.length}`;
          }
        };
        const rm = document.createElement("button");
        rm.className = "btn btn-sm btn-danger-ghost";
        rm.textContent = "✕";
        rm.onclick = async () => {
          const r = await api().remove_pack(kind, p.name);
          if (r && r.ok) refreshContent();
        };
        ctrls.appendChild(sw);
        ctrls.appendChild(rm);
        list.appendChild(row);
      });
    } else {
      // Mundos & Servidores (Quick Play + Backup)
      const worlds = S.content.worlds || [];
      const servers = S.content.servers || [];
      $("content-summary").textContent = `${worlds.length} mundos · ${servers.length} servidores`;
      const bBkDir = document.createElement("button");
      bBkDir.className = "btn btn-sm";
      bBkDir.textContent = tr("backups_btn");
      bBkDir.onclick = () => api().open_folder("backups");
      bar.appendChild(bBkDir);

      if (!worlds.length && !servers.length) {
        list.innerHTML = `<div class="empty-state">${tr("empty_worlds")}</div>`;
        return;
      }
      if (servers.length) {
        const lbl = document.createElement("div");
        lbl.className = "section-label";
        lbl.textContent = "Servidores (Quick Play)";
        list.appendChild(lbl);
        servers.forEach((sv) => {
          const row = document.createElement("div");
          row.className = "item-row";
          row.innerHTML = `<div class="item-info"><div class="item-title"></div><div class="item-sub" style="font-family:var(--mono)"></div></div>`;
          row.querySelector(".item-title").textContent = sv.name;
          row.querySelector(".item-sub").textContent = sv.ip;
          const b = document.createElement("button");
          b.className = "btn btn-sm btn-primary";
          b.textContent = tr("join_btn");
          b.onclick = () => { switchView("play"); launchGame({ kind: "server", target: sv.ip }); };
          row.appendChild(b);
          list.appendChild(row);
        });
      }
      if (worlds.length) {
        const lbl = document.createElement("div");
        lbl.className = "section-label";
        lbl.style.marginTop = servers.length ? "10px" : "0";
        lbl.textContent = "Mundos (Singleplayer)";
        list.appendChild(lbl);
        worlds.forEach((wd) => {
          const row = document.createElement("div");
          row.className = "item-row";
          row.innerHTML = `<div class="item-info"><div class="item-title"></div><div class="item-sub"></div></div><div style="display:flex;gap:6px"></div>`;
          row.querySelector(".item-title").textContent = wd.name;
          row.querySelector(".item-sub").textContent = `${wd.size} · ${wd.date}`;
          const ctrls = row.lastElementChild;
          const bBk = document.createElement("button");
          bBk.className = "btn btn-sm";
          bBk.textContent = tr("backup_btn");
          bBk.onclick = async () => {
            bBk.disabled = true;
            const r = await api().backup_world(wd.folder);
            bBk.disabled = false;
            if (r && r.ok) showToast("Backup: " + r.filename, "ok");
            else if (r && r.error) showToast(r.error, "err");
          };
          const bPlay = document.createElement("button");
          bPlay.className = "btn btn-sm btn-primary";
          bPlay.textContent = tr("join_btn");
          bPlay.onclick = () => { switchView("play"); launchGame({ kind: "world", target: wd.folder }); };
          ctrls.appendChild(bBk);
          ctrls.appendChild(bPlay);
          list.appendChild(row);
        });
      }
    }
  }

  function renderContentListMods() {
    const list = $("content-list");
    const e = selectedEntry();
    const base = e ? e.base : "";
    const q = (S.contentFilter || "").trim().toLowerCase();
    const mods = (S.content.mods || []).filter((m) => !q || m.display.toLowerCase().includes(q) || m.base_jar.toLowerCase().includes(q));
    list.innerHTML = "";
    if (!mods.length) {
      list.innerHTML = `<div class="empty-state">${tr("empty_mods")}</div>`;
      return;
    }
    mods.forEach((m) => {
      const row = document.createElement("div");
      row.className = "item-row" + (m.enabled ? "" : " disabled");
      row.innerHTML = `<div class="item-info"><div class="item-title"></div><div class="item-sub"></div></div><div style="display:flex;align-items:center;gap:8px"></div>`;
      row.querySelector(".item-title").textContent = m.display;
      const subEl = row.querySelector(".item-sub");
      const paintSub = () => {
        const tagCls = !m.enabled ? "" : (m.manual ? "man" : "opt");
        const tagTxt = !m.enabled ? tr("off_tag") : (m.manual ? tr("man_tag") : tr("opt_tag"));
        subEl.textContent = "";
        if (m.version) {
          const vs = document.createElement("span");
          vs.textContent = String(m.version);
          subEl.appendChild(vs);
        }
        const tg = document.createElement("span");
        tg.className = "tag " + tagCls;
        tg.textContent = tagTxt;
        subEl.appendChild(tg);
      };
      paintSub();
      const ctrls = row.lastElementChild;
      const sw = document.createElement("button");
      sw.className = "switch" + (m.enabled ? " on" : "");
      sw.onclick = async () => {
        if (S.busy) return;
        const want = !m.enabled;
        const r = await api().toggle_mod(base, m.base_jar, want);
        if (r && r.ok) {
          m.enabled = want;
          sw.classList.toggle("on", m.enabled);
          row.classList.toggle("disabled", !m.enabled);
          paintSub();
          const na = (S.content.mods || []).filter((x) => x.enabled).length;
          $("content-summary").textContent = `${base} · ${na} ativo(s), ${(S.content.mods || []).length - na} desativado(s)`;
          const tb = $("btn-toggle-all-mods");
          if (tb) tb.textContent = na > 0 ? tr("disable_all") : tr("enable_all");
          if (e) { e.mod_count = na; renderPlayHero(); }
        } else if (r && r.error) showToast(r.error, "err");
      };
      const rm = document.createElement("button");
      rm.className = "btn btn-sm btn-danger-ghost";
      rm.textContent = "✕";
      rm.onclick = async () => {
        if (S.busy) return;
        const r = await api().remove_mod(base, m.base_jar);
        if (r && r.ok) {
          S.content.mods = r.mods;
          renderContentListMods();
          const na = S.content.mods.filter((x) => x.enabled).length;
          $("content-summary").textContent = `${base} · ${na} ativo(s), ${S.content.mods.length - na} desativado(s)`;
          if (e) { e.mod_count = na; renderPlayHero(); }
        } else if (r && r.error) showToast(r.error, "err");
      };
      ctrls.appendChild(sw);
      ctrls.appendChild(rm);
      list.appendChild(row);
    });
  }

  // ---- EXPLORAR ----
  function ensureExploreLoaded() {
    const e = selectedEntry();
    const base = e ? e.base : "";
    const loader = activeLoader();
    const key = `${base}|${loader}|${S.exploreType}|${S.exploreSrc}|${S.exploreSort}`;
    if (S.exploreLoadedKey !== key) {
      runExploreSearch();
    }
  }

  async function runExploreSearch() {
    const q = ($("explore-query").value || "").trim();
    const list = $("explore-list");
    list.innerHTML = `<div class="empty-state">${S.settings.lang === "pt" ? "Carregando…" : "Loading…"}</div>`;
    const e = selectedEntry();
    const base = e ? e.base : "";
    const sortBy = S.exploreSort || "downloads";
    S.exploreLoadedKey = `${base}|${activeLoader()}|${S.exploreType}|${S.exploreSrc}|${sortBy}`;
    const res = await api().search_catalog(q, base, S.exploreSrc, S.exploreType, sortBy);
    list.innerHTML = "";
    const hits = (res && res.hits) || [];
    if (!hits.length) {
      list.innerHTML = `<div class="empty-state">${S.settings.lang === "pt" ? "Nenhum resultado encontrado." : "No results found."}</div>`;
      return;
    }
    hits.forEach((h) => {
      const row = document.createElement("div");
      row.className = "item-row";
      row.innerHTML = `<div class="item-info"><div class="item-title"></div><div class="item-sub"></div></div>`;
      row.querySelector(".item-title").textContent = h.title;
      const sub = row.querySelector(".item-sub");
      sub.textContent = "";
      const tag = document.createElement("span");
      tag.className = h.source === "curseforge" ? "tag cf" : "tag opt";
      tag.textContent = h.source === "curseforge" ? "CurseForge" : "Modrinth";
      const dl = document.createElement("span");
      dl.textContent = `${fmtDownloads(Number(h.downloads) || 0)} ↓`;
      const desc = document.createElement("span");
      desc.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
      desc.textContent = h.description || h.author || "";
      sub.append(tag, dl, desc);

      const b = document.createElement("button");
      b.className = "btn btn-sm btn-primary";
      b.textContent = tr("install_btn");
      b.onclick = async () => {
        if (S.busy) return;
        b.disabled = true;
        b.textContent = "…";
        const r = await api().install_catalog_item(h, base);
        if (r && r.ok) {
          b.textContent = tr("installed_tag");
          b.className = "btn btn-sm";
          if (h.project_type === "modpack") {
            showToast(`${h.title} (${r.installed_count || 0} mods) instalado no perfil!`, "ok");
            if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.refreshProfiles) window.__MCNX_FEATURES.refreshProfiles();
          } else {
            showToast(`${h.title} instalado!`, "ok");
          }
        } else {
          b.disabled = false;
          b.textContent = tr("install_btn");
          showToast((r && r.error) || "Erro ao instalar", "err");
        }
      };
      row.appendChild(b);
      list.appendChild(row);
    });
  }

  // ---- SKIN ----
  async function refreshSkin() {
    const st = await api().get_skin_state();
    paintSkinState(st);
  }
  function paintSkinState(st) {
    if (!st) return;
    if ($("skin-front-img") && st.front_b64) $("skin-front-img").src = "data:image/png;base64," + st.front_b64;
    if ($("skin-back-img") && st.back_b64) $("skin-back-img").src = "data:image/png;base64," + st.back_b64;
    document.querySelectorAll("#skin-variant-seg button").forEach((b) => b.classList.toggle("active", b.dataset.var === st.variant));
    $("skin-file-info").textContent = st.name ? `${st.name} · ${st.width}×${st.height}` : (st.source === "account" ? (S.settings.lang === "pt" ? "Skin atual da conta" : "Current account skin") : "");
    $("btn-skin-apply").disabled = !st.has_raw;
    if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onSkinUpdate) {
      window.__MCNX_FEATURES.onSkinUpdate(st.texture_b64, st.variant);
    }
  }

  // ---- TEMAS & REDUZIR ANIMAÇÕES (logica compartilhada em theme.js) ----
  const THEME = window.MCNXTheme || { BUILTIN_THEMES: {}, apply() { return {}; } };
  const BUILTIN_THEMES = THEME.BUILTIN_THEMES;

  function applyTheme(override = null, syncDwm = true) {
    return THEME.apply(S.settings, override, syncDwm, api());
  }

  function renderThemeCards() {
    const st = S.settings;
    const mode = st.theme_mode === "light" ? "light" : "dark";
    const cur = st.theme_preset || "default";
    document.querySelectorAll("#set-theme-mode-seg button").forEach((b) => b.classList.toggle("active", b.dataset.tmode === mode));
    $("sw-reduced-motion").classList.toggle("on", Boolean(st.reduced_motion));

    const pGrid = $("theme-presets-grid");
    pGrid.innerHTML = "";
    Object.keys(BUILTIN_THEMES).forEach((key) => {
      const th = BUILTIN_THEMES[key];
      const pal = th[mode];
      const card = document.createElement("button");
      card.type = "button";
      card.className = "theme-card" + (cur === key ? " active" : "");
      card.innerHTML = `<div class="theme-swatches" style="background:${pal.bg}">
          <span class="theme-dot" style="background:${pal.surface}"></span>
          <span class="theme-dot" style="background:${pal.accent}"></span>
        </div>
        <div class="theme-meta">
          <div class="theme-name">${tr(th.nameKey)}</div>
          <div class="theme-desc">${tr(th.descKey)}</div>
        </div>`;
      card.onclick = () => saveSetting("theme_preset", key);
      pGrid.appendChild(card);
    });

    const cGrid = $("theme-custom-grid");
    const customs = st.custom_themes || [];
    cGrid.innerHTML = "";
    cGrid.style.display = customs.length ? "grid" : "none";
    customs.forEach((ct) => {
      const card = document.createElement("div");
      card.className = "theme-card" + (cur === "custom:" + ct.id ? " active" : "");
      const sw = document.createElement("div");
      sw.className = "theme-swatches";
      sw.style.background = ct.bg;
      const d1 = document.createElement("span");
      d1.className = "theme-dot";
      d1.style.background = ct.surface;
      const d2 = document.createElement("span");
      d2.className = "theme-dot";
      d2.style.background = ct.accent;
      sw.append(d1, d2);
      const meta = document.createElement("div");
      meta.className = "theme-meta";
      const nm = document.createElement("div");
      nm.className = "theme-name";
      nm.textContent = ct.name;
      const ds = document.createElement("div");
      ds.className = "theme-desc";
      ds.textContent = `${ct.mode === "light" ? tr("theme_light") : tr("theme_dark")} · ${ct.accent}`;
      meta.append(nm, ds);
      card.append(sw, meta);
      card.onclick = async () => {
        await saveSetting("theme_mode", ct.mode);
        await saveSetting("theme_preset", "custom:" + ct.id);
      };
      const del = document.createElement("button");
      del.type = "button";
      del.className = "theme-del";
      del.textContent = "✕";
      del.title = S.settings.lang === "pt" ? "Remover tema" : "Delete theme";
      del.onclick = async (ev) => {
        ev.stopPropagation();
        const r = await api().delete_custom_theme(ct.id);
        if (r && r.ok) {
          S.settings = r.settings;
          applyTheme();
          renderThemeCards();
        }
      };
      card.appendChild(del);
      cGrid.appendChild(card);
    });
  }

  function updateRamPill(gb) {
    const pill = $("set-ram-pill");
    if (!pill) return;
    const val = Number(gb) || 4;
    const safeMax = Math.max(4, Math.floor(S.maxRam * 0.7));
    if (val > 16 || val > safeMax) {
      pill.textContent = tr("ram_high");
      pill.className = "ram-pill warn";
    } else if (val < 4) {
      pill.textContent = tr("ram_low");
      pill.className = "ram-pill low";
    } else if (val <= 8) {
      pill.textContent = tr("ram_ideal");
      pill.className = "ram-pill";
    } else {
      pill.textContent = tr("ram_heavy");
      pill.className = "ram-pill";
    }
  }

  // ---- CONFIGURAÇÕES ----
  function renderSettingsUI() {
    const st = S.settings;
    const slider = $("set-mem-slider");
    slider.max = String(Math.max(2, S.maxRam));
    slider.value = String(st.memory_gb || 4);
    const pct = S.maxRam <= 2 ? 0 : ((slider.value - 2) / (S.maxRam - 2)) * 100;
    slider.style.setProperty("--pct", pct + "%");
    $("set-mem-val").textContent = `${slider.value} GB`;
    updateRamPill(slider.value);
    $("set-max-ram").textContent = `${S.maxRam} GB`;
    $("set-pc-ram").textContent = (S.settings.lang === "pt" ? "PC: " : "PC: ") + `${S.maxRam} GB RAM`;

    document.querySelectorAll("#set-jvm-seg button").forEach((b) => b.classList.toggle("active", b.dataset.jvm === (st.jvm_profile || "auto")));
    document.querySelectorAll("#set-res-seg button").forEach((b) => b.classList.toggle("active", b.dataset.res === (st.resolution || "default")));
    document.querySelectorAll("#set-lang-seg button").forEach((b) => b.classList.toggle("active", b.dataset.lang === (st.lang || "pt")));
    $("sw-fullscreen").classList.toggle("on", Boolean(st.fullscreen));
    $("sw-close").classList.toggle("on", Boolean(st.close_on_launch));
    const swUpd = $("sw-auto-update");
    if (swUpd) swUpd.classList.toggle("on", st.auto_update !== false);
    $("sw-pre").classList.toggle("on", Boolean(st.allow_pre));
    $("sw-vanilla").classList.toggle("on", Boolean(st.vanilla_mode));
    const swLite = $("sw-lite");
    if (swLite) {
      swLite.classList.toggle("on", Boolean(st.low_end_mode));
      swLite.setAttribute("aria-checked", String(Boolean(st.low_end_mode)));
    }
    document.querySelectorAll("#set-ui-scale-seg button").forEach((b) => {
      b.classList.toggle("active", b.dataset.scale === (st.ui_scale || "auto"));
    });
    renderThemeCards();
  }

  function uiScaleFactor(mode) {
    if (mode === "small") return 0.86;
    if (mode === "large") return 1.16;
    if (mode === "medium") return 1.0;
    const w = window.outerWidth || (window.screen && window.screen.availWidth) || 1280;
    if (w <= 800) return 0.90;
    if (w >= 1420) return 1.08;
    return 1.0;
  }

  let uiScaleApplied = null;
  async function applyUiScale(force = false) {
    const mode = (S.settings && S.settings.ui_scale) || "auto";
    document.documentElement.setAttribute("data-ui-scale", mode);
    const f = uiScaleFactor(mode);
    if (api() && api().set_ui_scale) {
      if (!force && uiScaleApplied === f) return;
      uiScaleApplied = f;
      try { await api().set_ui_scale(f); } catch (e) {}
    }
  }

  async function saveSetting(key, val) {
    const r = await api().update_setting(key, val);
    if (r && r.ok) {
      S.settings = r.settings;
      if (key === "theme_mode" || key === "theme_preset" || key === "reduced_motion" || key === "low_end_mode") {
        applyTheme();
      }
      if (key === "ui_scale") applyUiScale(true);
      if (key === "auto_update") {
        if (val) checkAppUpdate();
        else { const b = $("btn-app-update"); if (b) b.style.display = "none"; }
      }
      if (key === "lang") applyI18n();
      else { renderSettingsUI(); renderPlayHero(); }
    }
  }

  // ---- EVENTOS DO PYTHON ----
  window.__mcnxEvent = (evt) => {
    if (!evt || !evt.type) return;
    const d = evt.data || {};
    if (evt.type === "log") {
      S.logs.push(d.line || "");
      if (S.logs.length > 800) S.logs = S.logs.slice(-450);
      scheduleConsolePaint();
    } else if (evt.type === "app_update") {
      handleAppUpdateEvent(d);
    } else if (evt.type === "busy") {
      S.busy = Boolean(d.busy);
      renderPlayHero();
      renderBedrockView();
      renderQuickPlayHome();
    } else if (evt.type === "progress") {
      const box = $("progress-box");
      const fill = $("progress-fill");
      const txt = $("progress-text");
      const stepsEl = $("launch-steps");
      const bBox = $("bedrock-progress-box");
      const bFill = $("bedrock-progress-fill");
      const bTxt = $("bedrock-progress-text");
      const stageOrder = ["version", "fabric", "java", "mods", "launch"];
      const stg = d.stage || "";
      const isBedLaunch = S.launchKind === "bedrock";
      if (d.mode === "hidden" && !d.text) {
        box.classList.remove("visible");
        if (stepsEl) stepsEl.style.display = "none";
        if (bBox) bBox.classList.remove("visible");
      } else if (isBedLaunch) {
        if (bBox) {
          bBox.classList.add("visible");
          bTxt.textContent = d.text || "";
          bTxt.className = "progress-text " + (d.tone || "");
          if (d.mode === "indeterminate") {
            bFill.className = "progress-fill indet";
            bFill.style.width = "";
          } else if (d.mode === "determinate") {
            bFill.className = "progress-fill";
            bFill.style.width = Math.round(Math.max(0, Math.min(1, d.frac || 0)) * 100) + "%";
          } else {
            bFill.className = "progress-fill";
            bFill.style.width = "100%";
          }
        }
      } else {
        box.classList.add("visible");
        txt.textContent = d.text || "";
        txt.className = "progress-text " + (d.tone || "");
        if (stepsEl && stg) {
          stepsEl.style.display = "flex";
          const curIdx = stg === "done" ? stageOrder.length : stageOrder.indexOf(stg);
          stepsEl.querySelectorAll(".l-step").forEach((el) => {
            const idx = stageOrder.indexOf(el.dataset.stage);
            el.classList.toggle("done", curIdx > idx);
            el.classList.toggle("active", curIdx === idx);
          });
        }
        if (d.mode === "indeterminate") {
          fill.className = "progress-fill indet";
          fill.style.width = "";
        } else if (d.mode === "determinate") {
          fill.className = "progress-fill";
          fill.style.width = Math.round(Math.max(0, Math.min(1, d.frac || 0)) * 100) + "%";
        } else {
          fill.className = "progress-fill";
          fill.style.width = "100%";
        }
      }
    } else if (evt.type === "playtime_updated") {
      if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onPlaytimeUpdated) window.__MCNX_FEATURES.onPlaytimeUpdated();
    } else if (evt.type === "play_error") {
      const ban = $("error-banner");
      const bBan = $("bedrock-error-banner");
      if (!evt.data) {
        ban.classList.remove("visible");
        if (bBan) bBan.classList.remove("visible");
        if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onPlayError) window.__MCNX_FEATURES.onPlayError(null);
        return;
      }
      const msg = d.message || "Erro ao iniciar.";
      if (S.launchKind === "bedrock") {
        if (bBan) {
          $("bedrock-error-msg").textContent = msg;
          bBan.classList.add("visible");
        }
        ban.classList.remove("visible");
      } else {
        $("error-msg").textContent = msg;
        ban.classList.add("visible");
        if (bBan) bBan.classList.remove("visible");
        $("console-box").style.display = "block";
        if (window.__MCNX_FEATURES && window.__MCNX_FEATURES.onPlayError) window.__MCNX_FEATURES.onPlayError(d);
      }
    } else if (evt.type === "manifest_updated") {
      applyEntriesPayload(d);
      if ($("modal-versions").classList.contains("open")) renderVersionModal();
    } else if (evt.type === "avatar_updated") {
      S._accSeq = (S._accSeq || 0) + 1;
      if (d.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + d.avatar_b64;
      if (d.skin_tex_b64 && window.__MCNX_FEATURES && window.__MCNX_FEATURES.onSkinUpdate) {
        window.__MCNX_FEATURES.onSkinUpdate(d.skin_tex_b64, d.skin_variant || "classic");
      }
      if (d.skin_variant && S.view === "skin") {
        document.querySelectorAll("#skin-variant-seg button").forEach((b) => b.classList.toggle("active", b.dataset.var === d.skin_variant));
      }
    } else if (evt.type === "content_changed") {
      if (S.view === "content") refreshContent();
      else {
        const e = selectedEntry();
        if (e) api().list_content(e.base).then((r) => {
          const cur = selectedEntry();
          if (r && cur && cur.base === e.base) {
            r._base = e.base;
            S.content = r;
            S.quickWorlds = r.worlds || [];
            S.quickServers = r.servers || [];
            S._qpSeq = (S._qpSeq || 0) + 1;
            cur.mod_count = (r.mods || []).filter((m) => m.enabled).length;
            renderPlayHero();
            renderQuickPlayHome();
          }
        });
      }
    } else if (evt.type === "files_dropped") {
      $("drop-overlay").classList.remove("active");
      const paths = d.paths || [];
      if (paths.length) {
        const e = selectedEntry();
        if (S.busy) return;
        api().install_files(paths, e ? e.base : "").then((r) => {
          if (r && r.ok) showToast((r.installed || []).join(", "), "ok");
          else if (r && r.errors && r.errors.length) showToast(r.errors[0], "err");
        });
      }
    } else if (evt.type === "login_state") {
      const loginOpen = $("modal-login").classList.contains("open");
      if (d.state === "waiting") {
        if (!loginOpen) return;
        S.loginCode = d.user_code || "";
        S.loginUri = d.verification_uri || "";
        $("login-desc").textContent = tr("login_wait");
        $("login-code").textContent = S.loginCode;
        $("login-code").style.display = "block";
        $("btn-login-copy").style.display = "";
        $("btn-login-open").style.display = "";
      } else if (d.state === "success") {
        closeModal("modal-login");
        S._accSeq = (S._accSeq || 0) + 1;
        S.account = d.account;
        S.offline = false;
        renderAccountUI();
        showToast((S.settings.lang === "pt" ? "Conectado como " : "Signed in as ") + (S.account.name || ""), "ok");
      } else if (d.state === "error") {
        $("login-desc").textContent = d.message || "Falha no login.";
        $("login-code").style.display = "none";
        $("btn-login-copy").style.display = "none";
        $("btn-login-open").style.display = "none";
      }
    }
  };

  // ---- BINDINGS ----
  function bindEvents() {
    document.querySelectorAll(".nav-item").forEach((b) => b.onclick = () => switchView(b.dataset.view));
    $("btn-min").onclick = () => api().minimize();
    $("btn-max").onclick = () => api().toggle_maximize();
    $("topbar").ondblclick = (ev) => {
      if (!ev.target.closest(".win-controls")) api().toggle_maximize();
    };
    $("btn-close").onclick = () => api().close();
    // Bloqueia menu de contexto padrao do browser exceto em inputs e console
    window.addEventListener("contextmenu", (ev) => {
      if (!ev.target.closest("input, textarea, .console-pre, .code-pill")) ev.preventDefault();
    });
    $("sidebar-account-btn").onclick = async () => {
      const r = await api().toggle_offline();
      if (r) { S._accSeq = (S._accSeq || 0) + 1; S.offline = r.offline; S.account = r.account; renderAccountUI(); }
    };
    document.querySelectorAll("#mode-segment button").forEach((b) => {
      b.onclick = () => saveSetting("mod_loader", b.dataset.mode);
    });
    $("btn-open-versions").onclick = () => {
      $("ver-search").value = "";
      renderVersionModal();
      openModal("modal-versions", "ver-search");
    };
    const closeVersions = () => closeModal("modal-versions");
    $("btn-close-versions").onclick = closeVersions;
    bindBackdropClose($("modal-versions"), closeVersions);
    const closeNews = () => closeModal("modal-news");
    $("btn-close-news").onclick = closeNews;
    bindBackdropClose($("modal-news"), closeNews);
    $("btn-open-news").onclick = () => {
      renderNews();
      openModal("modal-news", "btn-close-news");
      markNewsSeen();
    };
    const closeShortcut = () => closeModal("modal-shortcut");
    const btnCloseUpd = $("btn-close-update");
    if (btnCloseUpd) btnCloseUpd.onclick = () => $("modal-update").classList.remove("open");
    const btnUpdCancel = $("btn-upd-cancel");
    if (btnUpdCancel) btnUpdCancel.onclick = () => {
      if (api() && api().cancel_app_update) api().cancel_app_update();
      $("modal-update").classList.remove("open");
    };
    const btnUpdGithub = $("btn-upd-github");
    if (btnUpdGithub) btnUpdGithub.onclick = () => {
      if (S.appUpdate && S.appUpdate.url) api().open_url(S.appUpdate.url);
    };
    const btnUpdRetry = $("btn-upd-retry");
    if (btnUpdRetry) btnUpdRetry.onclick = () => beginAppUpdate();
    const btnUpdRestart = $("btn-upd-restart");
    if (btnUpdRestart) btnUpdRestart.onclick = async () => {
      btnUpdRestart.disabled = true;
      try {
        const r = await api().restart_to_update();
        if (r && r.ok === false && r.error) {
          btnUpdRestart.disabled = false;
          showToast(r.error, "err");
        }
      } catch (e) { btnUpdRestart.disabled = false; }
    };
    $("btn-close-shortcut").onclick = closeShortcut;
    $("btn-shortcut-cancel").onclick = closeShortcut;
    bindBackdropClose($("modal-shortcut"), closeShortcut);
    $("btn-create-shortcut").onclick = async () => {
      const e = selectedEntry();
      if (!e || S.busy) return;
      const mode = activeLoader();
      if (S.shortcutExists && api() && api().remove_shortcut) {
        const btn = $("btn-create-shortcut");
        btn.disabled = true;
        try {
          const r = await api().remove_shortcut(e.base, mode);
          if (r && r.ok) {
            paintShortcutButton(false);
            showToast(tr("shortcut_removed"), "ok");
          } else {
            showToast((r && r.error) || tr("shortcut_err"), "err");
          }
        } finally {
          btn.disabled = S.busy || !selectedEntry();
        }
        return;
      }
      const modeLbl = tr(mode === "vanilla" ? "mode_vanilla" : (mode === "neoforge" ? "mode_neoforge" : "mode_fabric"));
      const pt = S.settings.lang === "pt";
      $("shortcut-desc").textContent = pt
        ? `Abrir o Minecraft ${e.base} direto (${modeLbl}), sem abrir o MCNX. O MCNX confere e conserta os mods dessa versão em segundo plano, com uma tela de carregamento limpa.`
        : `Open Minecraft ${e.base} directly (${modeLbl}), without opening MCNX. MCNX checks and repairs this version's mods in the background, with a clean loading screen.`;
      $("sc-desktop").checked = true;
      $("sc-startmenu").checked = false;
      openModal("modal-shortcut", "btn-shortcut-create");
    };
    $("btn-shortcut-create").onclick = async () => {
      const e = selectedEntry();
      if (!e || S.busy) return;
      const dests = [];
      if ($("sc-desktop").checked) dests.push("desktop");
      if ($("sc-startmenu").checked) dests.push("startmenu");
      if (!dests.length) { showToast(tr("shortcut_need_dest"), "err"); return; }
      const btn = $("btn-shortcut-create");
      btn.disabled = true;
      btn.textContent = tr("shortcut_creating");
      try {
        const r = await api().create_shortcut(e.base, activeLoader(), dests);
        if (r && r.ok) {
          closeShortcut();
          paintShortcutButton(true);
          showToast(tr("shortcut_done") + " " + (r.name || ""), "ok");
        } else {
          showToast((r && r.error) || tr("shortcut_err"), "err");
        }
      } catch (err) {
        showToast(tr("shortcut_err"), "err");
      } finally {
        btn.disabled = false;
        btn.textContent = tr("shortcut_create");
      }
    };
    let verRenderQueued = false;
    $("ver-search").oninput = () => {
      if (verRenderQueued) return;
      verRenderQueued = true;
      requestAnimationFrame(() => { verRenderQueued = false; renderVersionModal(); });
    };
    document.querySelectorAll("#ver-chips button").forEach((b) => {
      b.onclick = () => {
        S.verCat = b.dataset.cat;
        document.querySelectorAll("#ver-chips button").forEach((x) => x.classList.toggle("active", x === b));
        renderVersionModal();
      };
    });
    $("btn-play").onclick = () => launchGame(null);
    $("btn-retry").onclick = () => launchGame(null);
    $("btn-bedrock-play").onclick = launchBedrock;
    $("btn-bedrock-refresh").onclick = () => refreshBedrock(true);
    $("btn-copy-err").onclick = async () => {
      const r = await api().copy_error();
      if (r && r.ok) showToast(S.settings.lang === "pt" ? "Resumo copiado!" : "Summary copied!", "ok");
    };
    $("btn-toggle-console").onclick = () => {
      const box = $("console-box");
      box.style.display = box.style.display === "none" ? "block" : "none";
    };
    $("btn-quick-install").onclick = async () => {
      const e = selectedEntry();
      if (S.busy) return;
      try {
        const r = await api().pick_install_files(e ? e.base : "");
        if (r && r.ok) showToast((r.installed || []).join(", "), "ok");
        else if (r && r.errors && r.errors.length) showToast(r.errors[0], "err");
        else if (r && r.error && !r.cancelled) showToast(r.error, "err");
      } catch (err) {
        showToast(S.settings.lang === "pt" ? "Não foi possível abrir o seletor de arquivos." : "Could not open file picker.", "err");
      }
    };
    let pendingDeleteBase = null;
    const closeConfirm = () => { pendingDeleteBase = null; closeModal("modal-confirm"); };
    $("btn-close-confirm").onclick = closeConfirm;
    $("btn-confirm-cancel").onclick = closeConfirm;
    bindBackdropClose($("modal-confirm"), closeConfirm);
    $("btn-confirm-ok").onclick = async () => {
      const base = pendingDeleteBase;
      closeConfirm();
      if (!base) return;
      const r = await api().delete_version(base);
      if (r && r.ok) {
        applyEntriesPayload(r);
        showToast(S.settings.lang === "pt" ? `Versão ${base} excluída.` : `Version ${base} deleted.`, "ok");
      } else if (r && r.error) showToast(r.error, "err");
    };
    $("btn-delete-ver").onclick = () => {
      const e = selectedEntry();
      if (!e || !e.installed) return;
      pendingDeleteBase = e.base;
      $("confirm-title").textContent = S.settings.lang === "pt" ? `Excluir Minecraft ${e.base}?` : `Delete Minecraft ${e.base}?`;
      $("confirm-body").textContent = S.settings.lang === "pt"
        ? `Isso remove os arquivos da versão ${e.base}, o perfil Fabric e os mods arquivados em Mods Ver/${e.base}. Você poderá baixá-la de novo quando quiser.`
        : `This removes ${e.base} game files, its Fabric profile, and archived mods in Mods Ver/${e.base}. You can re-download it anytime.`;
      openModal("modal-confirm", "btn-confirm-cancel");
    };
    $("btn-qp-all").onclick = () => { S.contentTab = "worlds"; switchView("content"); };

    document.querySelectorAll("#content-tabs button").forEach((b) => {
      b.onclick = () => { S.contentTab = b.dataset.tab; renderContentView(); };
    });

    // Explorar
    const srcSel = $("explore-source");
    const sortSel = $("explore-sort-sel");
    document.querySelectorAll("#explore-type button").forEach((b) => {
      b.onclick = () => {
        S.exploreType = b.dataset.ptype;
        document.querySelectorAll("#explore-type button").forEach((x) => x.classList.toggle("active", x === b));
        if (srcSel) srcSel.style.display = S.exploreType === "mod" ? "" : "none";
        runExploreSearch();
      };
    });
    if (sortSel) {
      sortSel.onchange = () => {
        S.exploreSort = sortSel.value || "downloads";
        runExploreSearch();
      };
    }
    if (srcSel) {
      srcSel.onchange = () => {
        S.exploreSrc = srcSel.value || "all";
        runExploreSearch();
      };
    }
    $("btn-explore-go").onclick = runExploreSearch;
    $("explore-query").onkeydown = (ev) => { if (ev.key === "Enter") runExploreSearch(); };
    document.querySelectorAll("#explore-chips .chip-btn").forEach((b) => {
      b.onclick = () => {
        const pt = b.dataset.t || "mod";
        S.exploreType = pt;
        document.querySelectorAll("#explore-type button").forEach((x) => x.classList.toggle("active", x.dataset.ptype === pt));
        $("explore-source").style.display = pt === "mod" ? "" : "none";
        $("explore-query").value = b.dataset.q || "";
        runExploreSearch();
      };
    });

    // Skin
    document.querySelectorAll("#skin-variant-seg button").forEach((b) => {
      b.onclick = async () => paintSkinState(await api().set_skin_variant(b.dataset.var));
    });
    $("btn-skin-pick").onclick = async () => {
      const r = await api().pick_skin_file();
      if (r && r.ok) { paintSkinState(r.state); showToast(S.settings.lang === "pt" ? "Skin carregada!" : "Skin loaded!", "ok"); }
      else if (r && r.error) showToast(r.error, "err");
    };
    $("btn-skin-apply").onclick = async () => {
      const b = $("btn-skin-apply");
      b.disabled = true;
      showToast(S.settings.lang === "pt" ? "Enviando skin para a conta…" : "Uploading skin…");
      const r = await api().apply_skin();
      b.disabled = false;
      if (r && r.ok) showToast(S.settings.lang === "pt" ? "Skin aplicada na conta!" : "Skin applied!", "ok");
      else showToast((r && r.error) || "Erro ao aplicar skin", "err");
    };

    // Configurações
    const memSlider = $("set-mem-slider");
    memSlider.oninput = () => {
      const pct = S.maxRam <= 2 ? 0 : ((memSlider.value - 2) / (S.maxRam - 2)) * 100;
      memSlider.style.setProperty("--pct", pct + "%");
      $("set-mem-val").textContent = `${memSlider.value} GB`;
      updateRamPill(memSlider.value);
    };
    memSlider.onchange = () => saveSetting("memory_gb", Number(memSlider.value));
    document.querySelectorAll("#set-jvm-seg button").forEach((b) => b.onclick = () => saveSetting("jvm_profile", b.dataset.jvm));
    document.querySelectorAll("#set-res-seg button").forEach((b) => b.onclick = () => saveSetting("resolution", b.dataset.res));
    document.querySelectorAll("#set-lang-seg button").forEach((b) => b.onclick = () => saveSetting("lang", b.dataset.lang));
    $("sw-fullscreen").onclick = () => saveSetting("fullscreen", !S.settings.fullscreen);
    $("sw-close").onclick = () => saveSetting("close_on_launch", !S.settings.close_on_launch);
    const swUpd = $("sw-auto-update");
    if (swUpd) swUpd.onclick = () => saveSetting("auto_update", S.settings.auto_update === false);
    $("sw-pre").onclick = () => saveSetting("allow_pre", !S.settings.allow_pre);
    $("sw-vanilla").onclick = () => saveSetting("vanilla_mode", !S.settings.vanilla_mode);
    $("sw-reduced-motion").onclick = () => saveSetting("reduced_motion", !S.settings.reduced_motion);
    const swLite = $("sw-lite");
    if (swLite) swLite.onclick = () => saveSetting("low_end_mode", !S.settings.low_end_mode);
    document.querySelectorAll(".win-resize[data-resize]").forEach((el) => {
      el.addEventListener("mousedown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        if (api() && api().start_resize) api().start_resize(el.dataset.resize);
      });
    });
    document.querySelectorAll(".pywebview-drag-region, .sidebar").forEach((el) => {
      el.addEventListener("mousedown", (e) => {
        if (e.button !== 0 || e.detail >= 2) return;
        if (e.target.closest("button, a, input, select, textarea, .nav-item, .news-trigger, .account-card, .win-resize")) return;
        e.preventDefault();
        if (api() && api().start_move) api().start_move();
      });
    });
    const btnHomeSkin = $("btn-home-skin");
    if (btnHomeSkin) btnHomeSkin.onclick = (ev) => {
      if (ev && ev.target && ev.target.id === "home-skin-canvas") return;
      switchView("skin");
    };
    let resizeScaleTimer = null;
    window.addEventListener("resize", () => {
      if (((S.settings && S.settings.ui_scale) || "auto") !== "auto") return;
      clearTimeout(resizeScaleTimer);
      resizeScaleTimer = setTimeout(() => applyUiScale(false), 180);
    });
    document.querySelectorAll("#set-ui-scale-seg button").forEach((b) => {
      b.onclick = () => saveSetting("ui_scale", b.dataset.scale);
    });
    $("btn-open-shots").onclick = () => api().open_folder("screenshots");

    // Aparência & Temas
    document.querySelectorAll("#set-theme-mode-seg button").forEach((b) => {
      b.onclick = async () => {
        const mode = b.dataset.tmode;
        if ((S.settings.theme_preset || "").startsWith("custom:")) {
          await saveSetting("theme_preset", "default");
        }
        await saveSetting("theme_mode", mode);
      };
    });
    const previewCustom = () => applyTheme({
      mode: S.ctMode,
      accent: $("ct-accent").value,
      bg: $("ct-bg").value,
      surface: $("ct-surface").value,
    }, false);
    $("btn-toggle-custom-theme").onclick = () => {
      const ed = $("custom-theme-editor");
      const open = ed.classList.toggle("open");
      if (open) previewCustom();
      else applyTheme();
    };
    document.querySelectorAll("#ct-mode-seg button").forEach((b) => {
      b.onclick = () => {
        S.ctMode = b.dataset.ctmode;
        document.querySelectorAll("#ct-mode-seg button").forEach((x) => x.classList.toggle("active", x === b));
        if (S.ctMode === "light") {
          $("ct-bg").value = "#f7f5fb";
          $("ct-surface").value = "#ffffff";
        } else {
          $("ct-bg").value = "#13111c";
          $("ct-surface").value = "#1e1a2e";
        }
        previewCustom();
      };
    });
    ["ct-accent", "ct-bg", "ct-surface"].forEach((id) => { $(id).oninput = previewCustom; });
    $("btn-ct-cancel").onclick = () => {
      $("custom-theme-editor").classList.remove("open");
      applyTheme();
    };
    $("btn-ct-save").onclick = async () => {
      const name = $("ct-name").value.trim() || (S.settings.lang === "pt" ? "Meu tema" : "My theme");
      const r = await api().save_custom_theme({
        name,
        mode: S.ctMode,
        accent: $("ct-accent").value,
        bg: $("ct-bg").value,
        surface: $("ct-surface").value,
      });
      if (r && r.ok) {
        S.settings = r.settings;
        $("ct-name").value = "";
        $("custom-theme-editor").classList.remove("open");
        applyTheme();
        renderThemeCards();
        showToast(S.settings.lang === "pt" ? `Tema "${name}" salvo!` : `Theme "${name}" saved!`, "ok");
      } else {
        showToast((r && r.error) || "Erro ao salvar tema", "err");
      }
    };

    // Login / Logout
    $("btn-set-login").onclick = async () => {
      $("login-desc").textContent = tr("login_starting");
      $("login-code").style.display = "none";
      $("btn-login-copy").style.display = "none";
      $("btn-login-open").style.display = "none";
      openModal("modal-login", "btn-login-cancel");
      await api().start_login();
    };
    const closeLogin = () => {
      closeModal("modal-login");
      if (api() && api().cancel_login) api().cancel_login();
    };
    $("btn-close-login").onclick = closeLogin;
    $("btn-login-cancel").onclick = closeLogin;
    bindBackdropClose($("modal-login"), closeLogin);
    $("btn-login-copy").onclick = () => {
      navigator.clipboard && navigator.clipboard.writeText(S.loginCode);
      showToast(S.settings.lang === "pt" ? "Código copiado!" : "Code copied!", "ok");
    };
    $("btn-login-open").onclick = () => S.loginUri && api().open_url(S.loginUri);
    $("btn-about-github").onclick = () => api().open_url("https://github.com/istefanexo/MCNX");
    $("btn-set-logout").onclick = async () => {
      const r = await api().logout_account();
      if (r && r.ok) {
        S._accSeq = (S._accSeq || 0) + 1;
        S.account = r.account;
        if (r.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + r.avatar_b64;
        renderAccountUI();
        showToast(S.settings.lang === "pt" ? "Conta removida." : "Signed out.", "ok");
      }
    };

    // Drag & Drop visual overlay
    let dragDepth = 0;
    window.addEventListener("dragenter", (e) => { e.preventDefault(); dragDepth++; $("drop-overlay").classList.add("active"); });
    window.addEventListener("dragover", (e) => { e.preventDefault(); });
    window.addEventListener("dragleave", () => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) $("drop-overlay").classList.remove("active"); });
    window.addEventListener("drop", (e) => { e.preventDefault(); dragDepth = 0; $("drop-overlay").classList.remove("active"); });

    // Atalhos de teclado globais
    window.addEventListener("keydown", (e) => {
      const openBd = document.querySelector(".modal-backdrop.open");
      if (e.key === "Escape") {
        if (!openBd) return;
        e.preventDefault();
        if (openBd.id === "modal-versions") closeVersions();
        else if (openBd.id === "modal-confirm") closeConfirm();
        else if (openBd.id === "modal-login") closeLogin();
        else if (openBd.id === "modal-news") closeNews();
        else if (openBd.id === "modal-shortcut") closeShortcut();
        return;
      }
      if (openBd) return;
      if (e.ctrlKey && e.key === ",") {
        e.preventDefault(); switchView(S.view === "settings" ? "play" : "settings");
      } else if (e.ctrlKey && e.key.toLowerCase() === "k") {
        e.preventDefault(); $("btn-open-versions").click();
      } else if (e.ctrlKey && e.key.toLowerCase() === "l") {
        e.preventDefault(); switchView("play"); $("btn-toggle-console").click();
      } else if (e.ctrlKey && e.key.toLowerCase() === "f") {
        e.preventDefault(); switchView("explore"); setTimeout(() => $("explore-query").focus(), 40);
      }
    });
  }

  async function refreshBootstrapExtra() {
    // Sequencias: se a conta/QP mudou enquanto o extra vinha, nao sobrescreve com snapshot antigo.
    S._extraPending = true;
    renderAccountUI();
    renderQuickPlayHome();
    const qpSeq = S._qpSeq || 0;
    const accSeq = S._accSeq || 0;
    try {
      const extra = await api().get_bootstrap_extra();
      if (!extra) return;
      if (accSeq === (S._accSeq || 0)) {
        if (extra.account) S.account = extra.account;
        if (extra.avatar_b64) {
          const av = $("sidebar-avatar");
          if (av) av.src = "data:image/png;base64," + extra.avatar_b64;
        }
        if (extra.skin_front_b64) {
          const hs = $("home-skin-img");
          if (hs) hs.src = "data:image/png;base64," + extra.skin_front_b64;
        }
        if (extra.skin_tex_b64 && window.__MCNX_FEATURES && window.__MCNX_FEATURES.onSkinUpdate) {
          window.__MCNX_FEATURES.onSkinUpdate(extra.skin_tex_b64, extra.skin_variant || "classic");
        }
      }
      if (qpSeq === (S._qpSeq || 0)) {
        if (Array.isArray(extra.quick_worlds)) S.quickWorlds = extra.quick_worlds;
        if (Array.isArray(extra.quick_servers)) S.quickServers = extra.quick_servers;
      }
    } catch (e) {
    } finally {
      S._extraPending = false;
      renderAccountUI();
      renderPlayHero();
      renderQuickPlayHome();
    }
  }

  let initialized = false;
  async function init() {
    if (initialized) return;
    initialized = true;
    bindEvents();
    let boot = null;
    try {
      const bootstrapPromise = api().get_bootstrap();
      const timeoutPromise = new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 20000));
      boot = await Promise.race([bootstrapPromise, timeoutPromise]);
    } catch (e) {
      boot = null;
    }
    if (!boot) {
      document.body.classList.remove("app-loading");
      if (api() && api().ui_ready) api().ui_ready();
      const vTitle = $("play-v-title");
      const vMeta = $("play-v-meta");
      if (vTitle) vTitle.textContent = tr("load_fail");
      if (vMeta) vMeta.textContent = tr("load_fail_hint");
      const lbl = $("btn-play-label");
      if (lbl) lbl.textContent = tr("load_fail");
      const btnPlay = $("btn-play");
      if (btnPlay) btnPlay.disabled = true;
      return;
    }
    S.settings = boot.settings || S.settings;
    if (S.settings.low_end_mode === undefined) S.settings.low_end_mode = false;
    S.maxRam = boot.max_ram_gb || 16;
    S.offline = Boolean(boot.offline);
    S.entries = boot.entries || [];
    S.bedrock = boot.bedrock || null;
    S.selectedBase = boot.selected_base || "";
    S.logs = boot.logs || [];
    // Compatibilidade com bootstrap antigo/mocks (dados agora vem de get_bootstrap_extra).
    if (boot.account) S.account = boot.account;
    if (boot.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + boot.avatar_b64;
    if (Array.isArray(boot.quick_worlds)) S.quickWorlds = boot.quick_worlds;
    if (Array.isArray(boot.quick_servers)) S.quickServers = boot.quick_servers;
    if (boot.app_version) $("brand-ver").textContent = "v" + boot.app_version;
    $("brand-portable").style.display = boot.portable ? "" : "none";
    if (boot.logo_b64) $("brand-logo").src = "data:image/png;base64," + boot.logo_b64;
    $("console-pre").textContent = S.logs.join("\n");
    applyTheme();
    applyI18n();
    renderBedrockView();
    renderQuickPlayHome();
    applyUiScale(true);
    document.body.classList.remove("app-loading");
    if (api() && api().ui_ready) {
      setTimeout(() => { try { api().ui_ready(); } catch (e) {} }, 0);
    }
    if (api() && api().get_bootstrap_extra) refreshBootstrapExtra();
    if (api() && api().check_app_update && S.settings.auto_update !== false) {
      setTimeout(() => checkAppUpdate(), 1600);
    }
    if (!S.bedrock) setTimeout(() => refreshBedrock(false), 900);  // Store-only: fora do primeiro frame
  }

  function handleAppUpdateEvent(d) {
    const stEl = $("upd-status");
    const pctEl = $("upd-pct");
    const fill = $("upd-bar-fill");
    const errBox = $("upd-error-box");
    const errMsg = $("upd-error-msg");
    const btnRestart = $("btn-upd-restart");
    const btnRetry = $("btn-upd-retry");
    const btnCancel = $("btn-upd-cancel");
    if (!stEl || !fill) return;
    const stage = String(d.stage || "");
    const pct = Math.max(0, Math.min(100, Math.round((Number(d.frac) || 0) * 100)));
    fill.style.width = pct + "%";
    if (pctEl) pctEl.textContent = pct + "%";
    if (errBox) errBox.classList.remove("visible");
    if (btnRetry) btnRetry.style.display = "none";

    if (stage === "ready") {
      stEl.textContent = tr("upd_ready");
      fill.style.width = "100%";
      if (pctEl) pctEl.textContent = "100%";
      if (btnRestart) { btnRestart.style.display = ""; btnRestart.disabled = false; }
      if (btnCancel) btnCancel.style.display = "none";
      const lbl = $("app-update-label");
      if (lbl) lbl.textContent = tr("upd_restart_btn");
    } else if (stage === "error") {
      stEl.textContent = tr("upd_err");
      if (errMsg) errMsg.textContent = d.error || tr("upd_err");
      if (errBox) errBox.classList.add("visible");
      if (btnRetry) btnRetry.style.display = "";
      if (btnRestart) btnRestart.style.display = "none";
      if (btnCancel) btnCancel.style.display = "";
    } else if (stage === "verifying") {
      stEl.textContent = tr("upd_verifying");
    } else if (stage === "extracting") {
      stEl.textContent = tr("upd_extracting");
    } else if (stage === "downloading" || stage === "sums") {
      let extra = "";
      if (d.total > 0) {
        const mbD = (d.done / (1024 * 1024)).toFixed(1);
        const mbT = (d.total / (1024 * 1024)).toFixed(1);
        extra = ` (${mbD} / ${mbT} MB)`;
      }
      stEl.textContent = tr("upd_downloading") + extra;
    }
  }

  async function beginAppUpdate() {
    const info = S.appUpdate;
    if (!info || !info.has_update) return;
    if (!info.can_self_update) {
      if (info.url) api().open_url(info.url);
      return;
    }
    const sub = $("upd-ver-sub");
    if (sub) sub.textContent = `v${info.current} → v${info.latest}`;
    const errBox = $("upd-error-box");
    if (errBox) errBox.classList.remove("visible");
    $("btn-upd-retry").style.display = "none";
    $("btn-upd-restart").style.display = "none";
    $("btn-upd-cancel").style.display = "";
    $("upd-bar-fill").style.width = "4%";
    $("upd-pct").textContent = "0%";
    $("upd-status").textContent = tr("upd_downloading");
    $("modal-update").classList.add("open");
    try {
      const r = await api().start_app_update();
      if (r && r.ok === false && r.error) {
        handleAppUpdateEvent({ stage: "error", frac: 0, error: r.error });
      }
    } catch (e) {
      handleAppUpdateEvent({ stage: "error", frac: 0, error: tr("upd_err") });
    }
  }

  async function checkAppUpdate() {
    try {
      const r = await api().check_app_update();
      const btn = $("btn-app-update");
      const lbl = $("app-update-label");
      if (!btn || !lbl) return;
      if (r && r.ok && r.has_update && r.latest && r.url) {
        S.appUpdate = r;
        lbl.textContent = r.ready ? tr("upd_restart_btn") : `${tr("app_update_avail")} v${r.latest}`;
        btn.onclick = () => beginAppUpdate();
        btn.style.display = "";
      } else {
        S.appUpdate = null;
        btn.style.display = "none";
      }
    } catch (e) {}
  }

  window.__MCNX_APP = {
    S, tr, api, showToast, selectedEntry, launchGame, renderPlayHero, switchView,
    refreshEntries: async () => {
      try {
        const b = await api().get_bootstrap();
        if (b && Array.isArray(b.entries)) {
          S.entries = b.entries;
          renderPlayHero();
        }
      } catch (e) {}
    },
  };

  if (window.pywebview && window.pywebview.api) init();
  else window.addEventListener("pywebviewready", init);
})();
