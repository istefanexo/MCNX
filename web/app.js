/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
 */
(() => {
  const I18N = {
    pt: {
      subtitle: "Minecraft sem launcher", nav_play: "Jogar", nav_content: "Conteúdo",
      nav_explore: "Explorar", nav_skin: "Skin", nav_settings: "Configurações",
      version_label: "Versão selecionada", mode_fabric: "Fabric + Mods", mode_vanilla: "Vanilla",
      play: "Jogar", play_vanilla: "Jogar (Vanilla)", working: "Preparando…",
      copy_error: "Copiar erro", retry: "Tentar novamente", install_file: "Instalar .jar / .zip / .mrpack",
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
      theme_default_desc: "Apple neutro · Azul",
      theme_sakura_name: "Sakura Anime",
      theme_sakura_desc: "Cerejeira · Rosa suave",
      theme_crimson_name: "Armadura Tech",
      theme_crimson_desc: "Carmesim · Dourado",
      theme_emerald_name: "Esmeralda Craft",
      theme_emerald_desc: "Obsidiana · Esmeralda",
      portable_badge: "Portátil",
      step_version: "Versão",
      step_launch: "Abrir",
      chip_fps: "⚡ Otimização FPS",
      chip_shaders: "✨ Shaders Populares",
      chip_map: "🗺️ Minimapa",
      chip_qol: "🔍 Zoom & QoL",
      ram_ideal: "Ideal · Recomendado",
      ram_low: "Econômico",
      ram_high: "Alto · deixe folga p/ Windows",
      confirm_saves_safe: "Seus mundos (saves) e servidores não serão apagados.",
      delete_confirm_btn: "Excluir versão",
    },
    en: {
      subtitle: "Minecraft without launcher", nav_play: "Play", nav_content: "Content",
      nav_explore: "Explore", nav_skin: "Skin", nav_settings: "Settings",
      version_label: "Selected version", mode_fabric: "Fabric + Mods", mode_vanilla: "Vanilla",
      play: "Play", play_vanilla: "Play (Vanilla)", working: "Working…",
      copy_error: "Copy error", retry: "Try again", install_file: "Install .jar / .zip / .mrpack",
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
      theme_default_desc: "Apple neutral · Blue",
      theme_sakura_name: "Sakura Anime",
      theme_sakura_desc: "Cherry blossom · Pink",
      theme_crimson_name: "Tech Armor",
      theme_crimson_desc: "Crimson · Gold glow",
      theme_emerald_name: "Craft Emerald",
      theme_emerald_desc: "Obsidian · Emerald",
      portable_badge: "Portable",
      step_version: "Version",
      step_launch: "Launch",
      chip_fps: "⚡ FPS Boost",
      chip_shaders: "✨ Popular Shaders",
      chip_map: "🗺️ Minimap",
      chip_qol: "🔍 Zoom & QoL",
      ram_ideal: "Ideal · Recommended",
      ram_low: "Light",
      ram_high: "High · leave room for Windows",
      confirm_saves_safe: "Your worlds (saves) and servers will NOT be deleted.",
      delete_confirm_btn: "Delete version",
    },
  };

  const S = {
    view: "play",
    contentTab: "mods",
    contentFilter: "",
    exploreType: "mod",
    exploreSrc: "all",
    verCat: "all",
    settings: {
      lang: "pt", memory_gb: 4, close_on_launch: true, allow_pre: false,
      vanilla_mode: false, jvm_profile: "auto", fullscreen: false, resolution: "default",
      theme_mode: "dark", theme_preset: "default", custom_themes: [], reduced_motion: false,
    },
    ctMode: "dark",
    maxRam: 16,
    offline: false,
    busy: false,
    account: { status: "none", name: "", uuid: "", saved: [] },
    entries: [],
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

  function fmtDownloads(n) {
    if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
    if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
    return String(n);
  }

  function applyI18n() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (k) el.textContent = tr(k);
    });
    const titles = { play: tr("nav_play"), content: tr("nav_content"), explore: tr("nav_explore"), skin: tr("nav_skin"), settings: tr("nav_settings") };
    $("topbar-title").textContent = titles[S.view] || "MCNX";
    renderPlayHero();
    renderAccountUI();
    renderSettingsUI();
    if (S.view === "content") renderContentView();
  }

  function switchView(name) {
    S.view = name;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + name));
    const titles = { play: tr("nav_play"), content: tr("nav_content"), explore: tr("nav_explore"), skin: tr("nav_skin"), settings: tr("nav_settings") };
    $("topbar-title").textContent = titles[name] || "MCNX";
    if (name === "content") refreshContent();
    if (name === "skin") refreshSkin();
    if (name === "settings") renderSettingsUI();
  }

  function selectedEntry() {
    return S.entries.find((e) => e.base === S.selectedBase) || S.entries[0] || null;
  }

  function renderAccountUI() {
    const acc = S.account || { status: "none", name: "", saved: [] };
    const dot = $("sidebar-dot");
    dot.className = "status-dot " + (S.offline ? "" : (acc.status === "ok" ? "ok" : acc.status === "renew" ? "renew" : ""));
    $("sidebar-acc-name").textContent = S.offline ? "Offline" : (acc.name || "Microsoft");
    $("sidebar-acc-sub").textContent = S.offline
      ? (S.settings.lang === "pt" ? "Singleplayer" : "Singleplayer")
      : (acc.status === "ok" ? "Microsoft · Online" : acc.status === "renew" ? (S.settings.lang === "pt" ? "Renova ao jogar" : "Renews on launch") : (S.settings.lang === "pt" ? "Não conectado" : "Not signed in"));

    // Settings card
    const stLbl = $("set-acc-status");
    const stSub = $("set-acc-sub");
    if (acc.status === "ok" || acc.status === "renew") {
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

  function renderPlayHero() {
    const e = selectedEntry();
    const vm = Boolean(S.settings.vanilla_mode);
    document.querySelectorAll("#mode-segment button").forEach((b) => {
      b.classList.toggle("active", (b.dataset.mode === "vanilla") === vm);
    });
    if (!e) {
      $("play-v-title").textContent = S.settings.lang === "pt" ? "Nenhuma versão" : "No version";
      $("play-v-meta").textContent = "";
      $("play-v-dot").className = "v-dot off";
      $("nav-mods-badge").textContent = "0";
    } else {
      $("play-v-title").textContent = e.base;
      const ready = vm ? e.vanilla_ready : e.installed;
      $("play-v-dot").className = "v-dot " + (ready ? "on" : "off");
      if (vm) {
        $("play-v-meta").textContent = ready
          ? (S.settings.lang === "pt" ? "Vanilla · pronta (sem mods)" : "Vanilla · ready (no mods)")
          : (S.settings.lang === "pt" ? "Vanilla · baixa em 1 clique" : "Vanilla · 1-click download");
      } else {
        const k = e.kind === "vanilla" ? "Vanilla" : e.kind;
        $("play-v-meta").textContent = ready
          ? `${k} · ${e.mod_count} mods`
          : (S.settings.lang === "pt" ? "Não instalada · 1 clique" : "Not installed · 1-click");
      }
      $("nav-mods-badge").textContent = String(e.mod_count || 0);
    }
    $("btn-play").disabled = S.busy || !e;
    $("btn-play-label").textContent = S.busy ? tr("working") : (vm ? tr("play_vanilla") : tr("play"));
    $("btn-delete-ver").disabled = S.busy || !e || !e.installed;
  }

  function renderQuickPlayHome() {
    const grid = $("qp-grid");
    grid.innerHTML = "";
    const list = [];
    (S.quickServers || []).slice(0, 2).forEach((sv) => list.push({ kind: "server", title: sv.name, sub: sv.ip, target: sv.ip }));
    (S.quickWorlds || []).slice(0, 4 - list.length).forEach((wd) => list.push({ kind: "world", title: wd.name, sub: `${wd.size} · ${wd.date}`, target: wd.folder }));
    if (!list.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1; padding:18px">${tr("empty_qp")}</div>`;
      return;
    }
    list.forEach((it) => {
      const card = document.createElement("div");
      card.className = "qp-item";
      const left = document.createElement("div");
      left.style.cssText = "display:flex;align-items:center;gap:10px;min-width:0;flex:1";
      const ico = document.createElement("div");
      ico.className = "qp-icon " + (it.kind === "world" ? "world" : "server");
      ico.innerHTML = it.kind === "world"
        ? `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>`
        : `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>`;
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
      btn.className = "btn btn-sm btn-primary";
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
    list.innerHTML = "";
    const filtered = S.entries.filter((e) => {
      if (q && !e.base.toLowerCase().includes(q) && !e.kind.toLowerCase().includes(q)) return false;
      if (S.verCat === "installed") return e.installed;
      if (S.verCat === "fabric") return e.installed && e.kind.toLowerCase().includes("fabric");
      if (S.verCat === "vanilla") return e.installed && e.kind.toLowerCase() === "vanilla";
      return true;
    });
    if (!filtered.length) {
      list.innerHTML = `<div class="empty-state">${S.settings.lang === "pt" ? "Nenhuma versão encontrada." : "No versions found."}</div>`;
      return;
    }
    filtered.forEach((e) => {
      const btn = document.createElement("button");
      btn.className = "ver-row" + (e.base === S.selectedBase ? " selected" : "");
      btn.innerHTML = `<div style="display:flex;align-items:center;gap:9px"><span class="v-dot ${e.installed ? "on" : "off"}"></span><span style="font-weight:600"></span></div><span style="font-size:12px;color:var(--txt-2)"></span>`;
      btn.querySelector("span:nth-child(2)").textContent = e.base;
      btn.querySelector(":scope > span").textContent = e.installed ? `${e.kind} · ${e.mod_count} mods` : (S.settings.lang === "pt" ? "Não instalada" : "Not installed");
      btn.onclick = async () => {
        S.selectedBase = e.base;
        await api().select_version(e.base);
        $("modal-versions").classList.remove("open");
        renderPlayHero();
        if (S.view === "content") refreshContent();
      };
      list.appendChild(btn);
    });
  }

  async function launchGame(quickPlay = null) {
    const e = selectedEntry();
    if (!e || S.busy) return;
    $("error-banner").classList.remove("visible");
    await api().play(e.base, quickPlay);
  }

  // ---- CONTEÚDO (Mods / Shaders / Texturas / Mundos) ----
  async function refreshContent() {
    const e = selectedEntry();
    const base = e ? e.base : "";
    if (S.content && S.content._base === base) renderContentView();
    const res = await api().list_content(base);
    if (res) {
      res._base = base;
      S.content = res;
      S.quickWorlds = res.worlds || [];
      S.quickServers = res.servers || [];
      if (e) {
        e.mod_count = (res.mods || []).filter((m) => m.enabled).length;
        renderPlayHero();
      }
      renderQuickPlayHome();
      renderContentView();
    }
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
        const r = await api().export_mrpack(base);
        if (r && r.ok) showToast((S.settings.lang === "pt" ? "Modpack salvo: " : "Modpack saved: ") + r.filename, "ok");
        else if (r && r.error) showToast(r.error, "err");
      };
      bar.appendChild(bExp);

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
  async function runExploreSearch() {
    const q = ($("explore-query").value || "").trim();
    if (!q) return;
    const list = $("explore-list");
    list.innerHTML = `<div class="empty-state">${S.settings.lang === "pt" ? "Buscando…" : "Searching…"}</div>`;
    const e = selectedEntry();
    const base = e ? e.base : "";
    const res = await api().search_catalog(q, base, S.exploreSrc, S.exploreType);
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
        b.disabled = true;
        b.textContent = "…";
        const r = await api().install_catalog_item(h, base);
        if (r && r.ok) {
          b.textContent = tr("installed_tag");
          b.className = "btn btn-sm";
          showToast(`${h.title} instalado!`, "ok");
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
    $("skin-front-img").src = "data:image/png;base64," + st.front_b64;
    $("skin-back-img").src = "data:image/png;base64," + st.back_b64;
    document.querySelectorAll("#skin-variant-seg button").forEach((b) => b.classList.toggle("active", b.dataset.var === st.variant));
    $("skin-file-info").textContent = st.name ? `${st.name} · ${st.width}×${st.height}` : (st.source === "account" ? (S.settings.lang === "pt" ? "Skin atual da conta" : "Current account skin") : "");
    $("btn-skin-apply").disabled = !st.has_raw;
  }

  // ---- TEMAS & REDUZIR ANIMAÇÕES ----
  const BUILTIN_THEMES = {
    default: {
      nameKey: "theme_default_name", descKey: "theme_default_desc",
      dark:  { accent: "#0a84ff", bg: "#121215", sidebar: "#18181c", surface: "#1d1d22", glow2: "transparent", border: "#2f2f36" },
      light: { accent: "#007aff", bg: "#f5f5f7", sidebar: "#ececf0", surface: "#ffffff", glow2: "transparent", border: "#d0d0d8" },
    },
    sakura: {
      nameKey: "theme_sakura_name", descKey: "theme_sakura_desc",
      dark:  { accent: "#ff5c93", bg: "#151018", sidebar: "#1c1420", surface: "#241a29", glow2: "rgba(255, 166, 201, 0.12)", border: "#422a40" },
      light: { accent: "#e03e78", bg: "#fff6f9", sidebar: "#fceaf1", surface: "#ffffff", glow2: "rgba(255, 148, 188, 0.16)", border: "#ecc5d4" },
    },
    crimson: {
      nameKey: "theme_crimson_name", descKey: "theme_crimson_desc",
      dark:  { accent: "#e63946", bg: "#141013", sidebar: "#1c1417", surface: "#23191d", glow2: "rgba(255, 183, 3, 0.13)", border: "#4a242a" },
      light: { accent: "#c81e2b", bg: "#f9f4f4", sidebar: "#f0e5e6", surface: "#ffffff", glow2: "rgba(255, 183, 3, 0.14)", border: "#dfbfc3" },
    },
    emerald: {
      nameKey: "theme_emerald_name", descKey: "theme_emerald_desc",
      dark:  { accent: "#10b981", bg: "#0f1513", sidebar: "#151d1a", surface: "#1b2622", glow2: "rgba(52, 211, 153, 0.10)", border: "#254036" },
      light: { accent: "#059669", bg: "#f2faf6", sidebar: "#e5f3ec", surface: "#ffffff", glow2: "rgba(16, 185, 129, 0.12)", border: "#bcdccf" },
    },
  };

  function hexToRgb(hex) {
    const h = String(hex || "#0a84ff").replace("#", "");
    if (h.length !== 6) return [10, 132, 255];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }
  function shiftHex(hex, amt) {
    const [r, g, b] = hexToRgb(hex);
    const cl = (v) => Math.max(0, Math.min(255, Math.round(v)));
    return "#" + [cl(r + amt), cl(g + amt), cl(b + amt)].map((v) => v.toString(16).padStart(2, "0")).join("");
  }
  function mixHex(h1, h2, t) {
    const a = hexToRgb(h1), b = hexToRgb(h2);
    const m = (i) => Math.round(a[i] + (b[i] - a[i]) * t).toString(16).padStart(2, "0");
    return "#" + m(0) + m(1) + m(2);
  }

  function resolveThemeTokens(override) {
    const st = S.settings;
    if (override) {
      const dark = override.mode !== "light";
      return {
        mode: dark ? "dark" : "light",
        accent: override.accent,
        bg: override.bg,
        sidebar: mixHex(override.bg, override.surface, 0.55),
        surface: override.surface,
        surface2: shiftHex(override.surface, dark ? 11 : -10),
        surfaceHv: shiftHex(override.surface, dark ? 20 : -18),
        glow2: "transparent",
        border: shiftHex(override.surface, dark ? 24 : -26),
      };
    }
    const preset = st.theme_preset || "default";
    if (preset.startsWith("custom:")) {
      const id = preset.slice(7);
      const found = (st.custom_themes || []).find((x) => x.id === id);
      if (found) return resolveThemeTokens(found);
    }
    const mode = st.theme_mode === "light" ? "light" : "dark";
    const def = (BUILTIN_THEMES[preset] || BUILTIN_THEMES.default)[mode];
    const dark = mode === "dark";
    return {
      mode,
      accent: def.accent,
      bg: def.bg,
      sidebar: def.sidebar,
      surface: def.surface,
      surface2: shiftHex(def.surface, dark ? 10 : -11),
      surfaceHv: shiftHex(def.surface, dark ? 19 : -19),
      glow2: def.glow2 || "transparent",
      border: def.border,
    };
  }

  function applyTheme(override = null, syncDwm = true) {
    const t = resolveThemeTokens(override);
    const root = document.documentElement;
    root.setAttribute("data-mode", t.mode);
    const rgb = hexToRgb(t.accent);
    root.style.setProperty("--bg", t.bg);
    root.style.setProperty("--sidebar", t.sidebar);
    root.style.setProperty("--surface", t.surface);
    root.style.setProperty("--surface-2", t.surface2);
    root.style.setProperty("--surface-hover", t.surfaceHv);
    root.style.setProperty("--accent", t.accent);
    root.style.setProperty("--accent-rgb", `${rgb[0]}, ${rgb[1]}, ${rgb[2]}`);
    root.style.setProperty("--accent-hv", shiftHex(t.accent, 22));
    root.style.setProperty("--accent-pr", shiftHex(t.accent, -22));
    root.style.setProperty("--hero-glow-2", t.glow2);
    root.style.setProperty("--modal-bg", t.mode === "dark" ? shiftHex(t.bg, 10) : "#ffffff");
    root.style.setProperty("--toast-bg", t.mode === "dark" ? t.surface2 : "#ffffff");
    document.body.classList.toggle("reduced-motion", Boolean(S.settings.reduced_motion));
    if (syncDwm && api() && api().apply_window_theme) {
      api().apply_window_theme(t.mode === "dark", t.border);
    }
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
    if (val > Math.max(8, Math.floor(S.maxRam * 0.65))) {
      pill.textContent = tr("ram_high");
      pill.className = "ram-pill warn";
    } else if (val >= 4 && val <= 8) {
      pill.textContent = tr("ram_ideal");
      pill.className = "ram-pill";
    } else {
      pill.textContent = tr("ram_low");
      pill.className = "ram-pill low";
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
    $("sw-pre").classList.toggle("on", Boolean(st.allow_pre));
    $("sw-vanilla").classList.toggle("on", Boolean(st.vanilla_mode));
    renderThemeCards();
  }

  async function saveSetting(key, val) {
    const r = await api().update_setting(key, val);
    if (r && r.ok) {
      S.settings = r.settings;
      if (key === "theme_mode" || key === "theme_preset" || key === "reduced_motion") {
        applyTheme();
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
      const pre = $("console-pre");
      pre.textContent = S.logs.slice(-180).join("\n");
      pre.scrollTop = pre.scrollHeight;
    } else if (evt.type === "busy") {
      S.busy = Boolean(d.busy);
      renderPlayHero();
      renderQuickPlayHome();
    } else if (evt.type === "progress") {
      const box = $("progress-box");
      const fill = $("progress-fill");
      const txt = $("progress-text");
      const stepsEl = $("launch-steps");
      const stageOrder = ["version", "fabric", "java", "mods", "launch"];
      const stg = d.stage || "";
      if (d.mode === "hidden" && !d.text) {
        box.classList.remove("visible");
        if (stepsEl) stepsEl.style.display = "none";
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
    } else if (evt.type === "play_error") {
      const ban = $("error-banner");
      if (!evt.data) { ban.classList.remove("visible"); return; }
      $("error-msg").textContent = d.message || "Erro ao iniciar.";
      ban.classList.add("visible");
      $("console-box").style.display = "block";
    } else if (evt.type === "manifest_updated") {
      S.entries = d.entries || [];
      renderPlayHero();
      if ($("modal-versions").classList.contains("open")) renderVersionModal();
    } else if (evt.type === "avatar_updated") {
      if (d.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + d.avatar_b64;
    } else if (evt.type === "content_changed") {
      if (S.view === "content") refreshContent();
      else {
        const e = selectedEntry();
        if (e) api().list_content(e.base).then((r) => {
          if (r) { S.content = r; e.mod_count = (r.mods || []).filter((m) => m.enabled).length; renderPlayHero(); }
        });
      }
    } else if (evt.type === "files_dropped") {
      $("drop-overlay").classList.remove("active");
      const paths = d.paths || [];
      if (paths.length) {
        const e = selectedEntry();
        api().install_files(paths, e ? e.base : "").then((r) => {
          if (r && r.ok) showToast((r.installed || []).join(", "), "ok");
          else if (r && r.errors && r.errors.length) showToast(r.errors[0], "err");
        });
      }
    } else if (evt.type === "login_state") {
      if (d.state === "waiting") {
        S.loginCode = d.user_code || "";
        S.loginUri = d.verification_uri || "";
        $("login-desc").textContent = tr("login_wait");
        $("login-code").textContent = S.loginCode;
        $("login-code").style.display = "block";
        $("btn-login-copy").style.display = "";
        $("btn-login-open").style.display = "";
      } else if (d.state === "success") {
        $("modal-login").classList.remove("open");
        S.account = d.account;
        S.offline = false;
        renderAccountUI();
        showToast((S.settings.lang === "pt" ? "Conectado como " : "Signed in as ") + (S.account.name || ""), "ok");
      } else if (d.state === "error") {
        $("login-desc").textContent = d.message || "Falha no login.";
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
      if (r) { S.offline = r.offline; S.account = r.account; renderAccountUI(); }
    };
    document.querySelectorAll("#mode-segment button").forEach((b) => {
      b.onclick = () => saveSetting("vanilla_mode", b.dataset.mode === "vanilla");
    });
    $("btn-open-versions").onclick = () => {
      $("modal-versions").classList.add("open");
      $("ver-search").value = "";
      renderVersionModal();
      setTimeout(() => $("ver-search").focus(), 40);
    };
    $("btn-close-versions").onclick = () => $("modal-versions").classList.remove("open");
    $("ver-search").oninput = renderVersionModal;
    document.querySelectorAll("#ver-chips button").forEach((b) => {
      b.onclick = () => {
        S.verCat = b.dataset.cat;
        document.querySelectorAll("#ver-chips button").forEach((x) => x.classList.toggle("active", x === b));
        renderVersionModal();
      };
    });
    $("btn-play").onclick = () => launchGame(null);
    $("btn-retry").onclick = () => launchGame(null);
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
      const r = await api().pick_install_files(e ? e.base : "");
      if (r && r.ok) showToast((r.installed || []).join(", "), "ok");
      else if (r && r.errors && r.errors.length) showToast(r.errors[0], "err");
    };
    let pendingDeleteBase = null;
    const closeConfirm = () => { pendingDeleteBase = null; $("modal-confirm").classList.remove("open"); };
    $("btn-close-confirm").onclick = closeConfirm;
    $("btn-confirm-cancel").onclick = closeConfirm;
    $("btn-confirm-ok").onclick = async () => {
      const base = pendingDeleteBase;
      closeConfirm();
      if (!base) return;
      const r = await api().delete_version(base);
      if (r && r.ok) {
        S.entries = r.entries;
        renderPlayHero();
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
      $("modal-confirm").classList.add("open");
    };
    $("btn-qp-all").onclick = () => { S.contentTab = "worlds"; switchView("content"); };

    document.querySelectorAll("#content-tabs button").forEach((b) => {
      b.onclick = () => { S.contentTab = b.dataset.tab; renderContentView(); };
    });

    // Explorar
    document.querySelectorAll("#explore-type button").forEach((b) => {
      b.onclick = () => {
        S.exploreType = b.dataset.ptype;
        document.querySelectorAll("#explore-type button").forEach((x) => x.classList.toggle("active", x === b));
        $("explore-source").style.display = S.exploreType === "mod" ? "inline-flex" : "none";
      };
    });
    document.querySelectorAll("#explore-source button").forEach((b) => {
      b.onclick = () => {
        S.exploreSrc = b.dataset.src;
        document.querySelectorAll("#explore-source button").forEach((x) => x.classList.toggle("active", x === b));
      };
    });
    $("btn-explore-go").onclick = runExploreSearch;
    $("explore-query").onkeydown = (ev) => { if (ev.key === "Enter") runExploreSearch(); };
    document.querySelectorAll("#explore-chips .chip-btn").forEach((b) => {
      b.onclick = () => {
        const pt = b.dataset.t || "mod";
        S.exploreType = pt;
        document.querySelectorAll("#explore-type button").forEach((x) => x.classList.toggle("active", x.dataset.ptype === pt));
        $("explore-source").style.display = pt === "mod" ? "inline-flex" : "none";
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
    $("sw-pre").onclick = () => saveSetting("allow_pre", !S.settings.allow_pre);
    $("sw-vanilla").onclick = () => saveSetting("vanilla_mode", !S.settings.vanilla_mode);
    $("sw-reduced-motion").onclick = () => saveSetting("reduced_motion", !S.settings.reduced_motion);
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
      $("modal-login").classList.add("open");
      await api().start_login();
    };
    const closeLogin = () => { $("modal-login").classList.remove("open"); api().cancel_login(); };
    $("btn-close-login").onclick = closeLogin;
    $("btn-login-cancel").onclick = closeLogin;
    $("btn-login-copy").onclick = () => {
      navigator.clipboard && navigator.clipboard.writeText(S.loginCode);
      showToast(S.settings.lang === "pt" ? "Código copiado!" : "Code copied!", "ok");
    };
    $("btn-login-open").onclick = () => S.loginUri && api().open_url(S.loginUri);
    $("btn-about-github").onclick = () => api().open_url("https://github.com/istefanexo/MCNX");
    $("btn-set-logout").onclick = async () => {
      const r = await api().logout_account();
      if (r && r.ok) {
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

    // Atalhos de teclado estilo macOS
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        $("modal-versions").classList.remove("open");
        $("modal-confirm").classList.remove("open");
        if ($("modal-login").classList.contains("open")) closeLogin();
      } else if (e.ctrlKey && e.key === ",") {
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

  async function init() {
    bindEvents();
    const boot = await api().get_bootstrap();
    if (!boot) return;
    S.settings = boot.settings || S.settings;
    S.maxRam = boot.max_ram_gb || 16;
    S.offline = Boolean(boot.offline);
    S.account = boot.account || S.account;
    S.entries = boot.entries || [];
    S.selectedBase = boot.selected_base || "";
    S.quickWorlds = boot.quick_worlds || [];
    S.quickServers = boot.quick_servers || [];
    S.logs = boot.logs || [];
    if (boot.app_version) $("brand-ver").textContent = "v" + boot.app_version;
    $("brand-portable").style.display = boot.portable ? "" : "none";
    if (boot.logo_b64) $("brand-logo").src = "data:image/png;base64," + boot.logo_b64;
    if (boot.avatar_b64) $("sidebar-avatar").src = "data:image/png;base64," + boot.avatar_b64;
    $("console-pre").textContent = S.logs.join("\n");
    applyTheme();
    applyI18n();
    renderQuickPlayHome();
  }

  window.addEventListener("pywebviewready", init);
})();
