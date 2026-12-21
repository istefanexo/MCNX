/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Modulo de Perfis Isolados, Tempo Jogado e Crash-Fix em 1 clique.
 */
(() => {
  const $ = (id) => document.getElementById(id);
  let lastVersion = "";
  let currentCulprit = null;
  let profilesCache = [];
  let homeSkin3D = null;
  let tabSkin3D = null;
  let lastSkinTex = "";
  let lastSkinVar = "classic";
  let lastCapeTex = "";
  let capesLoaded = false;

  function ensureSkin3D() {
    const Lib = window.MCNXSkin3D;
    if (!Lib || !Lib.SkinViewer3D) return;
    if (!homeSkin3D && $("home-skin-canvas")) {
      homeSkin3D = new Lib.SkinViewer3D($("home-skin-canvas"), {
        yaw: -0.42,
        pitch: 0.14,
        idleAnimate: false,
        onQuickClick: () => {
          const A = app();
          if (A && A.switchView) A.switchView("skin");
        },
      });
      const btn = $("btn-home-skin");
      if (btn) btn.classList.add("has-3d");
    }
    if (!tabSkin3D && $("skin-3d-canvas")) {
      tabSkin3D = new Lib.SkinViewer3D($("skin-3d-canvas"), {
        yaw: -0.44,
        pitch: 0.14,
        idleAnimate: false,
      });
    }
  }

  function applySkinTo3D(texB64, variant) {
    ensureSkin3D();
    if (texB64) lastSkinTex = texB64;
    if (variant) lastSkinVar = variant;
    [homeSkin3D, tabSkin3D].forEach((v) => {
      if (!v) return;
      if (lastSkinVar) v.setVariant(lastSkinVar);
      if (lastSkinTex) v.setSkinBase64(lastSkinTex);
      if (lastCapeTex) v.setCapeBase64(lastCapeTex);
    });
  }

  function applyCapeTo3D(texB64) {
    ensureSkin3D();
    lastCapeTex = texB64 || "";
    [homeSkin3D, tabSkin3D].forEach((v) => {
      if (v) v.setCapeBase64(lastCapeTex);
    });
  }

  async function refreshCapes(force = false) {
    const A = app();
    const grid = $("capes-grid");
    if (!A || !A.api || !A.api() || !grid) return;
    if (capesLoaded && !force) return;
    grid.innerHTML = `<div class="capes-msg">${A.S.settings.lang === "pt" ? "Carregando capas…" : "Loading capes…"}</div>`;
    try {
      const r = await A.api().get_capes();
      if (!r || !r.ok) {
        capesLoaded = false;
        const msg = (r && (r.error === "offline" || r.error === "no_account"))
          ? A.tr("capes_login_hint")
          : ((r && r.error) || A.tr("capes_login_hint"));
        grid.innerHTML = `<div class="capes-msg">${msg}</div>`;
        return;
      }
      capesLoaded = true;
      renderCapes(r.capes || []);
    } catch (err) {
      grid.innerHTML = `<div class="capes-msg">${A.tr("capes_login_hint")}</div>`;
    }
  }

  function renderCapes(capes) {
    const A = app();
    const grid = $("capes-grid");
    if (!A || !grid) return;
    grid.innerHTML = "";
    const activeCape = (capes || []).find((c) => c.active);
    applyCapeTo3D(activeCape ? activeCape.texture_b64 : "");
    if (!capes || !capes.length) {
      grid.innerHTML = `<div class="capes-msg">${A.tr("capes_empty")}</div>`;
      return;
    }

    const mkTile = (id, name, previewB64, active) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cape-tile" + (active ? " active" : "");
      if (previewB64) {
        const img = document.createElement("img");
        img.className = "cape-preview";
        img.alt = name;
        img.src = "data:image/png;base64," + previewB64;
        btn.appendChild(img);
      } else {
        const box = document.createElement("div");
        box.className = "cape-none-box";
        box.textContent = "∅";
        btn.appendChild(box);
      }
      const lbl = document.createElement("span");
      lbl.className = "cape-name";
      lbl.textContent = name;
      btn.appendChild(lbl);
      btn.onclick = async () => {
        btn.disabled = true;
        try {
          const res = await A.api().set_cape(id);
          if (res && res.ok) {
            renderCapes(res.capes || []);
            A.showToast(
              id
                ? (A.S.settings.lang === "pt" ? `Capa "${name}" equipada!` : `Cape "${name}" equipped!`)
                : (A.S.settings.lang === "pt" ? "Capa ocultada." : "Cape hidden."),
              "ok"
            );
          } else {
            A.showToast((res && res.error) || "Erro ao alterar capa", "err");
          }
        } finally {
          btn.disabled = false;
        }
      };
      return btn;
    };

    grid.appendChild(mkTile("", A.tr("capes_none"), "", !activeCape));
    capes.forEach((c) => {
      grid.appendChild(mkTile(c.id, c.alias || "Cape", c.preview_b64 || "", Boolean(c.active)));
    });
  }

  function app() {
    return window.__MCNX_APP || null;
  }

  async function refreshProfiles(force = false) {
    const A = app();
    if (!A || !A.api || !A.api()) return;
    const e = A.selectedEntry();
    const base = e ? e.base : "";
    const bar = $("home-profile-bar");
    if (!bar) return;
    const loader = String((A.S && A.S.settings && A.S.settings.mod_loader) || (A.S && A.S.settings && A.S.settings.vanilla_mode ? "vanilla" : "fabric")).toLowerCase();
    if (!base || loader !== "fabric") {
      bar.style.display = "none";
      return;
    }
    if (!force && base === lastVersion && profilesCache.length) {
      bar.style.display = profilesCache.length > 1 ? "" : "none";
      return;
    }
    lastVersion = base;
    try {
      const r = await A.api().list_profiles(base);
      if (!r || !r.ok) return;
      profilesCache = r.profiles || [];
      renderProfileBar(profilesCache, r.playtime_text || "");
    } catch (err) {}
  }

  function renderProfileBar(list, playtimeText) {
    const bar = $("home-profile-bar");
    const sel = $("home-profile-select");
    const delBtn = $("btn-profile-del");
    const ptPill = $("home-playtime-pill");
    if (!sel) return;
    if (bar) {
      bar.style.display = (list && list.length > 1) ? "" : "none";
    }
    sel.innerHTML = "";
    let active = null;
    (list || []).forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = p.mod_count ? `${p.name} (${p.mod_count})` : p.name;
      if (p.active) {
        opt.selected = true;
        active = p;
      }
      sel.appendChild(opt);
    });
    if (delBtn) {
      delBtn.style.display = active && !active.builtin ? "" : "none";
    }
    if (ptPill) {
      if (playtimeText) {
        const A = app();
        ptPill.textContent = playtimeText + (A ? " " + A.tr("playtime_suffix") : "");
        ptPill.style.display = "";
      } else {
        ptPill.style.display = "none";
      }
    }
  }

  function onPlayError(data) {
    const btn = $("btn-fix-culprit");
    if (!btn) return;
    const cul = data && data.culprit_mod;
    if (cul && cul.jar) {
      currentCulprit = cul;
      const A = app();
      const tpl = A ? A.tr("fix_culprit_btn") : "Desativar {jar} e abrir";
      btn.textContent = tpl.replace("{jar}", cul.jar);
      btn.style.display = "";
      btn.disabled = false;
    } else {
      currentCulprit = null;
      btn.style.display = "none";
    }
  }

  function bindFeatureEvents() {
    const sel = $("home-profile-select");
    if (sel) {
      sel.onchange = async () => {
        const A = app();
        if (!A) return;
        const e = A.selectedEntry();
        if (!e || A.S.busy) return;
        const pid = sel.value;
        try {
          const r = await A.api().select_profile(e.base, pid);
          if (r && r.ok) {
            A.showToast(
              A.S.settings.lang === "pt" ? "Perfil ativado!" : "Profile switched!",
              "ok"
            );
            await refreshProfiles(true);
            if (A.refreshEntries) A.refreshEntries();
          } else if (r && r.error) {
            A.showToast(r.error, "err");
            await refreshProfiles(true);
          }
        } catch (err) {}
      };
    }

    const btnNew = $("btn-profile-new");
    if (btnNew) {
      btnNew.onclick = () => {
        const inp = $("profile-name-input");
        const cp = $("profile-copy-check");
        if (inp) inp.value = "";
        if (cp) cp.checked = false;
        $("modal-profile").classList.add("open");
        if (inp) setTimeout(() => inp.focus(), 40);
      };
    }

    const closeProfModal = () => $("modal-profile").classList.remove("open");
    const btnCloseP = $("btn-close-profile");
    if (btnCloseP) btnCloseP.onclick = closeProfModal;
    const btnCancelP = $("btn-profile-cancel");
    if (btnCancelP) btnCancelP.onclick = closeProfModal;
    const mp = $("modal-profile");
    if (mp) mp.addEventListener("click", (ev) => { if (ev.target === mp) closeProfModal(); });

    const btnSaveP = $("btn-profile-save");
    if (btnSaveP) {
      btnSaveP.onclick = async () => {
        const A = app();
        if (!A) return;
        const e = A.selectedEntry();
        const name = ($("profile-name-input").value || "").trim();
        const copy = Boolean($("profile-copy-check") && $("profile-copy-check").checked);
        if (!e || !name) return;
        btnSaveP.disabled = true;
        try {
          const r = await A.api().create_profile(e.base, name, copy);
          if (r && r.ok) {
            closeProfModal();
            A.showToast(
              A.S.settings.lang === "pt" ? `Perfil "${name}" criado!` : `Profile "${name}" created!`,
              "ok"
            );
            await refreshProfiles(true);
            if (A.refreshEntries) A.refreshEntries();
          } else {
            A.showToast((r && r.error) || "Erro ao criar perfil", "err");
          }
        } finally {
          btnSaveP.disabled = false;
        }
      };
    }

    const btnDel = $("btn-profile-del");
    if (btnDel) {
      btnDel.onclick = async () => {
        const A = app();
        if (!A) return;
        const e = A.selectedEntry();
        const pid = sel ? sel.value : "default";
        if (!e || pid === "default" || A.S.busy) return;
        try {
          const r = await A.api().delete_profile(e.base, pid);
          if (r && r.ok) {
            A.showToast(
              A.S.settings.lang === "pt" ? "Perfil removido." : "Profile deleted.",
              "ok"
            );
            await refreshProfiles(true);
            if (A.refreshEntries) A.refreshEntries();
          } else if (r && r.error) {
            A.showToast(r.error, "err");
          }
        } catch (err) {}
      };
    }

    const btnFix = $("btn-fix-culprit");
    if (btnFix) {
      btnFix.onclick = async () => {
        const A = app();
        if (!A || !currentCulprit || !currentCulprit.jar) return;
        const e = A.selectedEntry();
        if (!e) return;
        btnFix.disabled = true;
        try {
          const r = await A.api().disable_culprit_mod(e.base, currentCulprit.jar);
          if (r && r.ok) {
            A.showToast(
              A.S.settings.lang === "pt"
                ? `${currentCulprit.jar} desativado! Reabrindo…`
                : `${currentCulprit.jar} disabled! Relaunching…`,
              "ok"
            );
            currentCulprit = null;
            btnFix.style.display = "none";
            await refreshProfiles(true);
            A.launchGame(null);
          } else {
            btnFix.disabled = false;
            A.showToast((r && r.error) || "Erro ao desativar mod", "err");
          }
        } catch (err) {
          btnFix.disabled = false;
        }
      };
    }

    const btnFront = $("btn-skin-front");
    if (btnFront) btnFront.onclick = () => { ensureSkin3D(); if (tabSkin3D) { tabSkin3D.autoSpin = false; tabSkin3D.setView(-0.35, 0.12); } const sp = $("btn-skin-spin"); if (sp) sp.classList.remove("active"); };
    const btnBack = $("btn-skin-back");
    if (btnBack) btnBack.onclick = () => { ensureSkin3D(); if (tabSkin3D) { tabSkin3D.autoSpin = false; tabSkin3D.setView(Math.PI - 0.35, 0.12); } const sp = $("btn-skin-spin"); if (sp) sp.classList.remove("active"); };
    const btnSpin = $("btn-skin-spin");
    if (btnSpin) btnSpin.onclick = () => {
      ensureSkin3D();
      if (!tabSkin3D) return;
      tabSkin3D.autoSpin = !tabSkin3D.autoSpin;
      btnSpin.classList.toggle("active", tabSkin3D.autoSpin);
      tabSkin3D.start();
    };
    const btnCapesRef = $("btn-capes-refresh");
    if (btnCapesRef) btnCapesRef.onclick = () => refreshCapes(true);

    // Garante que clicar no botao da skin da Home (fora do arraste) ainda funciona via teclado
    const btnHomeSkin = $("btn-home-skin");
    if (btnHomeSkin) {
      btnHomeSkin.onclick = (ev) => {
        if (ev.target && ev.target.id === "home-skin-canvas") return;
        const A = app();
        if (A && A.switchView) A.switchView("skin");
      };
      btnHomeSkin.onkeydown = (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          const A = app();
          if (A && A.switchView) A.switchView("skin");
        }
      };
    }
  }

  function openNewProfileModal() {
    const inp = $("profile-name-input");
    const cp = $("profile-copy-check");
    if (inp) inp.value = "";
    if (cp) cp.checked = false;
    $("modal-profile").classList.add("open");
    if (inp) setTimeout(() => inp.focus(), 40);
  }

  window.__MCNX_FEATURES = {
    onVersionChange: () => refreshProfiles(false),
    refreshProfiles: () => refreshProfiles(true),
    openNewProfileModal,
    onPlayError,
    onPlaytimeUpdated: () => refreshProfiles(true),
    onSkinUpdate: (texB64, variant) => applySkinTo3D(texB64, variant),
    onSkinViewOpen: () => {
      ensureSkin3D();
      if (tabSkin3D) tabSkin3D.render();
      refreshCapes(false);
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindFeatureEvents);
  } else {
    bindFeatureEvents();
  }
})();
