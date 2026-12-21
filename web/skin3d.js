/* SPDX-License-Identifier: Apache-2.0
 * Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
 * Official project: MCNX — Renderizador 3D leve de Skin + Capa em <canvas> puro (zero dependencias).
 */
(() => {
  // Normaliza skin 64x32 (legacy) para 64x64 em um offscreen canvas
  function normalizeSkinToCanvas(img) {
    const c = document.createElement("canvas");
    c.width = 64;
    c.height = 64;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    if (img.width === img.height) {
      ctx.drawImage(img, 0, 0, img.width, img.height, 0, 0, 64, 64);
    } else {
      // 64x32 legacy -> espelha braco e perna direitos para o lado esquerdo
      ctx.drawImage(img, 0, 0, img.width, img.height, 0, 0, 64, 32);
      const copyMirror = (dx, dy, sx, sy, bw, bh) => {
        ctx.save();
        ctx.translate(dx + bw, dy);
        ctx.scale(-1, 1);
        ctx.drawImage(c, sx, sy, bw, bh, 0, 0, bw, bh);
        ctx.restore();
      };
      copyMirror(16, 48, 0, 16, 16, 16);
      copyMirror(32, 48, 40, 16, 16, 16);
    }
    return c;
  }

  function normalizeCapeToCanvas(img) {
    const c = document.createElement("canvas");
    c.width = 64;
    c.height = 32;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(img, 0, 0, img.width, img.height, 0, 0, 64, 32);
    return c;
  }

  // Constroi as 6 faces de uma caixa Minecraft com UV padrao (u, v, w, h, d)
  // Sistema de coordenadas: X direita do jogador, Y para cima, Z para frente (+Z = rosto).
  function makeBox(cx, cy, cz, w, h, d, u, v, expand, isOverlay, extraRotX, texKind) {
    const hw = w / 2 + expand;
    const hh = h / 2 + expand;
    const hd = d / 2 + expand;
    // 8 cantos locais em torno do centro da caixa
    const pts = [
      [-hw,  hh,  hd], // 0: FTL
      [ hw,  hh,  hd], // 1: FTR
      [-hw, -hh,  hd], // 2: FBL
      [ hw, -hh,  hd], // 3: FBR
      [ hw,  hh, -hd], // 4: BTL (olhando de tras)
      [-hw,  hh, -hd], // 5: BTR
      [ hw, -hh, -hd], // 6: BBL
      [-hw, -hh, -hd], // 7: BBR
    ];

    const rotX = extraRotX || 0;
    const cxR = Math.cos(rotX), sxR = Math.sin(rotX);
    const worldPts = pts.map(([x, y, z]) => {
      let yy = y, zz = z;
      if (rotX) {
        // pivota pelo topo da caixa (para capa inclinada ou balanco de bracos)
        const dy = y - hh;
        yy = hh + dy * cxR - z * sxR;
        zz = dy * sxR + z * cxR;
      }
      return [cx + x, cy + yy, cz + zz];
    });

    // Faces: [TL, TR, BL, uvRect [u, v, tw, th], normal [nx, ny, nz]]
    const isCape = texKind === "cape";
    const faces = [
      // Na capa: face traseira (-Z) e o lado externo com a arte (1,1,10,16), e +Z e o verso (12,1,10,16)
      { idx: [0, 1, 2], uv: isCape ? [u + d + w + d, v + d, w, h] : [u + d, v + d, w, h], n: [0, 0, 1] },
      { idx: [4, 5, 6], uv: isCape ? [u + d, v + d, w, h] : [u + d + w + d, v + d, w, h], n: [0, 0, -1] },
      { idx: [5, 0, 7], uv: [u, v + d, d, h], n: [-1, 0, 0] },                // right side (-X)
      { idx: [1, 4, 3], uv: [u + d + w, v + d, d, h], n: [1, 0, 0] },         // left side (+X)
      { idx: [5, 4, 0], uv: [u + d, v, w, d], n: [0, 1, 0] },                 // top (+Y)
      { idx: [2, 3, 7], uv: [u + d + w, v, w, d], n: [0, -1, 0] },            // bottom (-Y)
    ];

    return faces.map((f) => ({
      pts: [worldPts[f.idx[0]], worldPts[f.idx[1]], worldPts[f.idx[2]]],
      uv: f.uv,
      n: f.n,
      overlay: Boolean(isOverlay),
      texKind: texKind || "skin",
      bias: isOverlay ? 0.08 : 0.0,
    }));
  }

  function buildPlayerFaces(slim, hasCape, swingPhase) {
    const aw = slim ? 3 : 4;
    const armX = 4 + aw / 2;
    const swing = Math.sin(swingPhase || 0) * 0.06;
    const out = [];
    const add = (list) => { for (let i = 0; i < list.length; i++) out.push(list[i]); };

    // Pernas (y: 0..12, centro 6)
    add(makeBox(-2, 6, 0, 4, 12, 4, 0, 16, 0, false, swing * 0.6));      // right leg
    add(makeBox(-2, 6, 0, 4, 12, 4, 0, 32, 0.28, true, swing * 0.6));    // right pants
    add(makeBox( 2, 6, 0, 4, 12, 4, 16, 48, 0, false, -swing * 0.6));    // left leg
    add(makeBox( 2, 6, 0, 4, 12, 4, 0, 48, 0.28, true, -swing * 0.6));   // left pants

    // Tronco (y: 12..24, centro 18)
    add(makeBox(0, 18, 0, 8, 12, 4, 16, 16, 0, false, 0));               // body
    add(makeBox(0, 18, 0, 8, 12, 4, 16, 32, 0.28, true, 0));             // jacket

    // Bracos (y: 12..24, centro 18)
    add(makeBox(-armX, 18, 0, aw, 12, 4, 40, 16, 0, false, -swing));     // right arm
    add(makeBox(-armX, 18, 0, aw, 12, 4, 40, 32, 0.28, true, -swing));   // right sleeve
    add(makeBox( armX, 18, 0, aw, 12, 4, 32, 48, 0, false, swing));      // left arm
    add(makeBox( armX, 18, 0, aw, 12, 4, 48, 48, 0.28, true, swing));    // left sleeve

    // Cabeca (y: 24..32, centro 28)
    add(makeBox(0, 28, 0, 8, 8, 8, 0, 0, 0, false, 0));                  // head
    add(makeBox(0, 28, 0, 8, 8, 8, 32, 0, 0.48, true, 0));               // hat

    // Capa nas costas (se equipada): inclina para tras (+capeTilt afasta a barra para -Z)
    if (hasCape) {
      const capeTilt = 0.18 + Math.abs(swing) * 0.45;
      add(makeBox(0, 16, -2.65, 10, 16, 1, 0, 0, 0, false, capeTilt, "cape"));
    }

    return out;
  }

  class SkinViewer3D {
    constructor(canvas, opts = {}) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.skinCanvas = null;
      this.capeCanvas = null;
      this.variant = "classic";
      this.yaw = opts.yaw !== undefined ? opts.yaw : -0.44;
      this.pitch = opts.pitch !== undefined ? opts.pitch : 0.14;
      this.autoSpin = Boolean(opts.autoSpin);
      this.idleAnimate = opts.idleAnimate !== false;
      this.onQuickClick = opts.onQuickClick || null;
      this.dragging = false;
      this.moved = false;
      this._lastX = 0;
      this._lastY = 0;
      this._phase = 0;
      this._raf = 0;
      this._lastTs = 0;
      this._lastDraw = 0;
      this._bindPointer();
    }

    _animationsDisabled() {
      const b = document.body;
      return b && (b.classList.contains("lite-mode") || b.classList.contains("reduced-motion"));
    }

    _bindPointer() {
      const el = this.canvas;
      el.style.cursor = "grab";
      el.addEventListener("pointerdown", (ev) => {
        if (ev.button !== 0) return;
        this.dragging = true;
        this.moved = false;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;
        el.style.cursor = "grabbing";
        try { el.setPointerCapture(ev.pointerId); } catch (e) {}
      });
      el.addEventListener("pointermove", (ev) => {
        if (!this.dragging) return;
        const dx = ev.clientX - this._lastX;
        const dy = ev.clientY - this._lastY;
        if (Math.abs(dx) > 2 || Math.abs(dy) > 2) this.moved = true;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;
        this.yaw += dx * 0.013;
        this.pitch = Math.max(-0.62, Math.min(0.62, this.pitch + dy * 0.01));
        this.render();
      });
      const stopDrag = (ev) => {
        if (!this.dragging) return;
        const wasMoved = this.moved;
        this.dragging = false;
        el.style.cursor = "grab";
        try { el.releasePointerCapture(ev.pointerId); } catch (e) {}
        if (!wasMoved && typeof this.onQuickClick === "function") {
          this.onQuickClick();
        }
      };
      el.addEventListener("pointerup", stopDrag);
      el.addEventListener("pointercancel", stopDrag);
      el.addEventListener("dblclick", () => {
        this.yaw = -0.44;
        this.pitch = 0.14;
        this.render();
      });
    }

    setVariant(variant) {
      this.variant = String(variant || "classic").toLowerCase() === "slim" ? "slim" : "classic";
      this.render();
    }

    setView(yaw, pitch = 0.12) {
      this.yaw = yaw;
      this.pitch = pitch;
      this.render();
    }

    setSkinBase64(b64) {
      if (!b64) return;
      const img = new Image();
      img.onload = () => {
        this.skinCanvas = normalizeSkinToCanvas(img);
        this.render();
        if (this.idleAnimate || this.autoSpin) this.start();
      };
      img.src = "data:image/png;base64," + b64;
    }

    setCapeBase64(b64) {
      if (!b64) {
        this.capeCanvas = null;
        this.render();
        return;
      }
      const img = new Image();
      img.onload = () => {
        this.capeCanvas = normalizeCapeToCanvas(img);
        this.render();
      };
      img.src = "data:image/png;base64," + b64;
    }

    start() {
      if (this._raf) return;
      const tick = (ts) => {
        if (!this.idleAnimate && !this.autoSpin) {
          this._raf = 0;
          return;
        }
        this._raf = requestAnimationFrame(tick);
        if (!this.skinCanvas) return;
        if (document.hidden || !this.canvas.offsetParent) return;
        if (!this.dragging && !this.autoSpin && typeof document.hasFocus === "function" && !document.hasFocus()) {
          this._lastTs = ts;
          return;
        }
        // Em idle limita para ~24 FPS (economiza CPU/GPU); arrastando responde a 60+ FPS no pointermove
        if (!this.dragging && (ts - this._lastDraw) < 40) return;
        const dt = this._lastTs ? Math.min(0.08, (ts - this._lastTs) / 1000) : 0.04;
        this._lastTs = ts;
        this._lastDraw = ts;
        if (!this._animationsDisabled()) {
          this._phase += dt * 2.1;
          if (this.autoSpin && !this.dragging) {
            this.yaw += dt * 0.35;
          }
          this.render();
        }
      };
      this._raf = requestAnimationFrame(tick);
    }

    render() {
      const ctx = this.ctx;
      const c = this.canvas;
      if (!ctx || !this.skinCanvas) return;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const cssW = c.clientWidth || c.width || 160;
      const cssH = c.clientHeight || c.height || 220;
      const W = Math.round(cssW * dpr);
      const H = Math.round(cssH * dpr);
      if (c.width !== W || c.height !== H) {
        c.width = W;
        c.height = H;
      }
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, W, H);

      const scale = Math.min(W / 21.5, H / 38.0);
      const cx = W * 0.5;
      const cy = H * 0.52;

      // Sombra suave no chao
      const shadowY = cy + 16.5 * scale;
      ctx.save();
      const grad = ctx.createRadialGradient(cx, shadowY, scale * 0.5, cx, shadowY, scale * 7.8);
      grad.addColorStop(0, "rgba(0,0,0,0.28)");
      grad.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.ellipse(cx, shadowY, scale * 7.8, scale * 2.1, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const cyaw = Math.cos(this.yaw), syaw = Math.sin(this.yaw);
      const cpitch = Math.cos(this.pitch), spitch = Math.sin(this.pitch);

      const project = ([x, y, z]) => {
        // Centraliza o personagem em y = 16
        const yy = y - 16.0;
        const rx = x * cyaw + z * syaw;
        const rz1 = -x * syaw + z * cyaw;
        const ry = yy * cpitch - rz1 * spitch;
        const rz = yy * spitch + rz1 * cpitch;
        return [cx + rx * scale, cy - ry * scale, rz];
      };

      const swing = this._animationsDisabled() ? 0 : this._phase;
      const faces = buildPlayerFaces(this.variant === "slim", Boolean(this.capeCanvas), swing);
      const drawList = [];

      // Luz direcional suave (superior direita frontal)
      const lx = 0.35, ly = 0.65, lz = 0.67;

      for (let i = 0; i < faces.length; i++) {
        const f = faces[i];
        const p0 = project(f.pts[0]); // TL
        const p1 = project(f.pts[1]); // TR
        const p2 = project(f.pts[2]); // BL
        // Produto vetorial 2D (culling de faces traseiras evita linhas fantasmas nos overlays)
        const cross = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]);
        if (cross <= 0.05) continue;

        // Profundidade media da face (p3 = p1 + p2 - p0, centro = (p1 + p2)/2)
        const czMean = (p1[2] + p2[2]) * 0.5 + f.bias;

        // Normal rotacionada para shading
        const [nx, ny, nz] = f.n;
        const rnx = nx * cyaw + nz * syaw;
        const rnz1 = -nx * syaw + nz * cyaw;
        const rny = ny * cpitch - rnz1 * spitch;
        const rnz = ny * spitch + rnz1 * cpitch;
        const ndotl = Math.max(0, rnx * lx + rny * ly + Math.abs(rnz) * lz);
        const shade = Math.max(0, Math.min(0.32, (1 - ndotl) * 0.30));

        drawList.push({ p0, p1, p2, uv: f.uv, shade, z: czMean, texKind: f.texKind, overlay: f.overlay });
      }

      drawList.sort((a, b) => a.z - b.z);
      ctx.imageSmoothingEnabled = false;

      for (let i = 0; i < drawList.length; i++) {
        const item = drawList[i];
        const tex = item.texKind === "cape" ? this.capeCanvas : this.skinCanvas;
        if (!tex) continue;
        const [u, v, tw, th] = item.uv;
        const a = (item.p1[0] - item.p0[0]) / tw;
        const b = (item.p1[1] - item.p0[1]) / tw;
        const cc = (item.p2[0] - item.p0[0]) / th;
        const d = (item.p2[1] - item.p0[1]) / th;
        ctx.save();
        ctx.setTransform(a, b, cc, d, item.p0[0], item.p0[1]);
        ctx.drawImage(tex, u, v, tw, th, 0, 0, tw, th);
        if (item.shade > 0.02 && !item.overlay) {
          ctx.fillStyle = `rgba(0,0,0,${item.shade.toFixed(3)})`;
          ctx.fillRect(0, 0, tw, th);
        }
        ctx.restore();
      }
    }
  }

  window.MCNXSkin3D = { SkinViewer3D };
})();
