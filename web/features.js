/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Modulo de Perfis Isolados, Tempo Jogado e Crash-Fix em 1 clique.
 */
(() => {
  const $ = (id) => document.getElementById(id);
  let lastVersion = "";
  let currentCulprit = null;
  let profilesCache = [];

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
    if (!base) {
      bar.style.display = "none";
      return;
    }
    if (!force && base === lastVersion && profilesCache.length) return;
    lastVersion = base;
    bar.style.display = "";
    try {
      const r = await A.api().list_profiles(base);
      if (!r || !r.ok) return;
      profilesCache = r.profiles || [];
      renderProfileBar(profilesCache, r.playtime_text || "");
    } catch (err) {}
  }

  function renderProfileBar(list, playtimeText) {
    const sel = $("home-profile-select");
    const delBtn = $("btn-profile-del");
    const ptPill = $("home-playtime-pill");
    if (!sel) return;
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
  }

  window.__MCNX_FEATURES = {
    onVersionChange: () => refreshProfiles(false),
    refreshProfiles: () => refreshProfiles(true),
    onPlayError,
    onPlaytimeUpdated: () => refreshProfiles(true),
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindFeatureEvents);
  } else {
    bindFeatureEvents();
  }
})();
