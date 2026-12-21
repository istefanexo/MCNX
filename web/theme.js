/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Attribution notice must be preserved in all copies and derivatives (see LICENSE and NOTICE).
 */
(() => {
  const BUILTIN_THEMES = {
    default: {
      nameKey: "theme_default_name", descKey: "theme_default_desc",
      dark:  { accent: "#0a84ff", bg: "#121215", sidebar: "#18181c", surface: "#1d1d22", glow2: "transparent", border: "#2f2f36" },
      light: { accent: "#0066e6", bg: "#eef0f5", sidebar: "#e4e7ef", surface: "#ffffff", glow2: "rgba(0, 102, 230, 0.08)", border: "#cbd2e0" },
    },
    sakura: {
      nameKey: "theme_sakura_name", descKey: "theme_sakura_desc",
      dark:  { accent: "#ff5c93", bg: "#151018", sidebar: "#1c1420", surface: "#241a29", glow2: "rgba(255, 166, 201, 0.12)", border: "#422a40" },
      light: { accent: "#d6286a", bg: "#fdf2f6", sidebar: "#f7e2eb", surface: "#ffffff", glow2: "rgba(214, 40, 106, 0.12)", border: "#e7bfd0" },
    },
    crimson: {
      nameKey: "theme_crimson_name", descKey: "theme_crimson_desc",
      dark:  { accent: "#e63946", bg: "#141013", sidebar: "#1c1417", surface: "#23191d", glow2: "rgba(255, 183, 3, 0.13)", border: "#4a242a" },
      light: { accent: "#c1121f", bg: "#faf2f2", sidebar: "#f1e1e2", surface: "#ffffff", glow2: "rgba(234, 154, 0, 0.13)", border: "#ddb9bd" },
    },
    emerald: {
      nameKey: "theme_emerald_name", descKey: "theme_emerald_desc",
      dark:  { accent: "#10b981", bg: "#0f1513", sidebar: "#151d1a", surface: "#1b2622", glow2: "rgba(52, 211, 153, 0.10)", border: "#254036" },
      light: { accent: "#047857", bg: "#eff8f3", sidebar: "#e0f0e7", surface: "#ffffff", glow2: "rgba(4, 120, 87, 0.11)", border: "#b5d8c8" },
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

  function resolveTokens(st, override) {
    st = st || {};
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
      if (found) return resolveTokens(st, found);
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

  function applyTokens(t, reducedMotion, syncDwm, bridge) {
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
    root.classList.toggle("reduced-motion", Boolean(reducedMotion));
    if (syncDwm && bridge && bridge.apply_window_theme) {
      bridge.apply_window_theme(t.mode === "dark", t.border);
    }
    return t;
  }

  window.MCNXTheme = {
    BUILTIN_THEMES,
    resolveTokens,
    apply(settings, override, syncDwm, bridge) {
      const st = settings || {};
      document.documentElement.classList.toggle("lite-mode", Boolean(st.low_end_mode));
      const t = resolveTokens(st, override);
      return applyTokens(t, st.reduced_motion, syncDwm, bridge);
    },
  };

  // Tema gravado pelo Python no startup (theme-boot.js) aplicado antes do primeiro paint.
  const boot = window.__MCNX_BOOT_SETTINGS;
  if (boot && typeof boot === "object") {
    applyTokens(resolveTokens(boot, null), boot.reduced_motion, false, null);
    document.documentElement.classList.toggle("lite-mode", Boolean(boot.low_end_mode));
  }
})();
