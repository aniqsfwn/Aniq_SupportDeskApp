/* Riverside Gadgets: product renderer (layered SVG gadgets). */
(function () {
  "use strict";
  const RG = (window.RG = window.RG || {});

  const COLORS = {
    delta:      { name: "Delta teal", base: "#138A8A", shade: "#0B5C5D", hi: "#4FC2B9", cap: "#E9F2EF" },
    kingfisher: { name: "Kingfisher", base: "#F26B21", shade: "#B4450E", hi: "#FF9D60", cap: "#14272D" },
    mist:       { name: "Mist",       base: "#D9E6E1", shade: "#A3B8B1", hi: "#FFFFFF", cap: "#22343A" },
    basalt:     { name: "Basalt",     base: "#2A3337", shade: "#141A1D", hi: "#56646A", cap: "#D9E6E1" },
    reed:       { name: "Reed",       base: "#6B8C4A", shade: "#43592C", hi: "#9ABA74", cap: "#F1EEDF" },
  };
  const WOOD = { base: "#7A5234", shade: "#4B311E", hi: "#B08257" };
  const MATERIALS = {
    matte: { name: "Matte", price: 0, note: "Fine grain, no fingerprints" },
    gloss: { name: "Gloss", price: 5, note: "Clear coat, wet-stone shine" },
    brushed: { name: "Brushed", price: 10, note: "Aluminium with flow lines" },
    walnut: { name: "Walnut", price: 20, note: "Wood body, coloured details" },
  };
  const STYLES = {
    pebble: { name: "Pebble", note: "Soft, round edges" },
    slate: { name: "Slate", note: "Crisp corners" },
    reed: { name: "Reed", note: "Slim and light" },
  };
  // base prices from orders.json; add-ons are demo prices
  const TYPES = {
    keyboard: {
      name: "Current", kind: "Wireless keyboard", base: 89,
      features: [
        { id: "backlight", label: "Backlight", note: "Light under every key", price: 15 },
        { id: "knob", label: "Volume knob", note: "A brushed dial on the right", price: 19 },
        { id: "rest", label: "Wrist rest", note: "A matching pad in front", price: 25 },
      ],
    },
    hub: {
      name: "Ferry", kind: "USB-C hub", base: 129,
      features: [
        { id: "ports", label: "Two extra ports", note: "One USB-A, one USB-C", price: 19 },
        { id: "puck", label: "Charging puck", note: "Wireless charging for your phone", price: 29 },
        { id: "led", label: "Status light", note: "Glows while data moves", price: 5 },
      ],
    },
    webcam: {
      name: "Kingfisher", kind: "Webcam", base: 65,
      features: [
        { id: "wide", label: "Wide lens", note: "Fits the whole room in frame", price: 25 },
        { id: "ring", label: "Ring light", note: "Soft light around the frame", price: 19 },
        { id: "shutter", label: "Privacy shutter", note: "Slides over the lens when you hover", price: 9 },
      ],
    },
  };

  // ---------- colour helpers ----------
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const toHex = (a) => "#" + a.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
  const mix = (a, b, t) => { const x = hex(a), y = hex(b); return toHex(x.map((v, i) => v + (y[i] - v) * t)); };
  const lum = (h) => { const [r, g, b] = hex(h).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function rr(x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    return `M${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z`;
  }

  function palette(c) {
    const C = COLORS[c.color] || COLORS.delta;
    const wood = c.material === "walnut";
    const B = wood ? WOOD : C;
    const cap = wood ? C.base : C.cap;
    return {
      base: B.base, shade: B.shade, hi: B.hi, deep: mix(B.shade, "#000000", 0.45),
      cap, capShade: mix(cap, "#000000", 0.3),
      accent: c.color === "kingfisher" && !wood ? "#3FD0C6" : "#FF7A2F",
      engrave: lum(B.shade) < 0.18 ? "rgba(255,255,255,.72)" : "rgba(6,20,24,.6)",
      engraveTop: lum(B.base) < 0.25 ? "rgba(255,255,255,.75)" : "rgba(6,20,24,.62)",
      rest: wood ? WOOD.hi : mix(B.base, "#ffffff", 0.18), restShade: mix(B.shade, "#000000", 0.2),
      metal1: "#EEF3F2", metal2: "#8E9DA0",
    };
  }

  function defs(id, c, p, clip) {
    const m = c.material;
    let mat = "";
    if (m === "gloss") mat = `<linearGradient id="${id}-mat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/></linearGradient>`;
    if (m === "brushed") mat = `<pattern id="${id}-mat" width="7" height="3" patternUnits="userSpaceOnUse"><rect width="7" height="1" fill="#fff" opacity=".2"/></pattern>`;
    if (m === "matte") mat = `<filter id="${id}-grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="1" seed="3"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .12 0"/></filter>`;
    if (m === "walnut") mat = `<filter id="${id}-grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".005 .11" numOctaves="2" seed="9"/><feColorMatrix values="0 0 0 0 .16  0 0 0 0 .09  0 0 0 0 .04  0 0 0 1.6 -.62"/></filter>`;
    return `<defs>
      <linearGradient id="${id}-body" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${p.hi}"/><stop offset=".42" stop-color="${p.base}"/><stop offset="1" stop-color="${p.shade}"/></linearGradient>
      <linearGradient id="${id}-side" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${p.shade}"/><stop offset="1" stop-color="${p.deep}"/></linearGradient>
      <radialGradient id="${id}-metal" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="${p.metal1}"/><stop offset="1" stop-color="${p.metal2}"/></radialGradient>
      <filter id="${id}-glow" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>
      <clipPath id="${id}-clip"><path d="${clip}"/></clipPath>
      ${mat}
    </defs>`;
  }

  function overlay(id, c, box) {
    const { x, y, w, h } = box;
    const m = c.material;
    let s = "";
    if (m === "gloss") s = `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#${id}-mat)"/><path d="M${x + w * 0.08} ${y + h} L${x + w * 0.3} ${y} H${x + w * 0.38} L${x + w * 0.16} ${y + h}Z" fill="#fff" opacity=".14"/>`;
    if (m === "brushed") s = `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#${id}-mat)"/>`;
    if (m === "matte" || m === "walnut") s = `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#000" filter="url(#${id}-grain)"/>`;
    return `<g clip-path="url(#${id}-clip)" class="g-mat">${s}</g>`;
  }

  function engraving(text, x, y, size, fill) {
    if (!text) return "";
    return `<text x="${x}" y="${y}" text-anchor="middle" font-family="JetBrains Mono, ui-monospace, monospace" font-size="${size}" letter-spacing="${size * 0.3}" fill="${fill}">${esc(text.toUpperCase())}</text>`;
  }

  // ---------- products ----------
  function keyboard(c, p, id) {
    const s = c.style, f = c.features || {};
    const w = f.knob ? 470 : 420, x = 300 - w / 2;
    const h = s === "reed" ? 122 : 156, y = s === "reed" ? 152 : 132;
    const r = s === "pebble" ? 44 : s === "slate" ? 7 : 22;
    const d = s === "reed" ? 10 : 16;
    const top = rr(x, y, w, h, r), full = rr(x, y, w, h + d, r);
    let o = "";
    if (f.rest) {
      const ry = y + h + d + 18;
      o += `<path d="${rr(x + 28, ry + 9, w - 56, 40, 20)}" fill="${p.restShade}"/><path d="${rr(x + 28, ry, w - 56, 40, 20)}" fill="${p.rest}"/>`;
    }
    o += `<path d="${full}" fill="url(#${id}-side)"/><path d="${top}" fill="url(#${id}-body)"/>`;
    o += overlay(id, c, { x, y, w, h: h + d });
    const pad = s === "reed" ? 16 : 22, rows = s === "reed" ? 4 : 5, cols = 12, gap = s === "reed" ? 5 : 6;
    const kx = x + pad, ky = y + pad, kw = w - pad * 2 - (f.knob ? 76 : 0), kh = h - pad * 2;
    const uw = (kw - gap * (cols - 1)) / cols, uh = (kh - gap * (rows - 1)) / rows;
    const kr = s === "pebble" ? Math.min(uw, uh) * 0.42 : s === "slate" ? 2 : 5;
    if (f.backlight) o += `<rect class="g-glow" x="${kx - 8}" y="${ky - 8}" width="${kw + 16}" height="${kh + 16}" rx="14" fill="${p.accent}" opacity=".6" filter="url(#${id}-glow)"/>`;
    for (let row = 0; row < rows; row++) {
      const units = row === rows - 1 ? [1.5, 1.5, 6, 1.5, 1.5] : Array(cols).fill(1);
      let cx = kx;
      const cy = ky + row * (uh + gap);
      units.forEach((u, i) => {
        const kwid = u * uw + (u - 1) * gap;
        const accent = (row === 0 && i === 0) || (row === Math.min(2, rows - 2) && i === cols - 1);
        const fill = accent ? p.accent : p.cap;
        o += `<rect x="${cx.toFixed(1)}" y="${(cy + 2.5).toFixed(1)}" width="${kwid.toFixed(1)}" height="${uh.toFixed(1)}" rx="${kr.toFixed(1)}" fill="${f.backlight ? p.accent : p.capShade}" opacity="${f.backlight ? 0.85 : 1}"/>`;
        o += `<rect x="${cx.toFixed(1)}" y="${cy.toFixed(1)}" width="${kwid.toFixed(1)}" height="${(uh - 1).toFixed(1)}" rx="${kr.toFixed(1)}" fill="${fill}"/>`;
        cx += kwid + gap;
      });
    }
    if (f.knob) {
      const nx = x + w - pad - 34, ny = y + h / 2;
      o += `<circle cx="${nx}" cy="${ny + 5}" r="29" fill="${p.deep}"/><circle cx="${nx}" cy="${ny}" r="29" fill="url(#${id}-metal)"/><circle cx="${nx}" cy="${ny}" r="20" fill="${p.cap}" opacity=".18"/>
            <g class="g-knob" style="transform-origin:${nx}px ${ny}px"><line x1="${nx}" y1="${ny}" x2="${nx - 13}" y2="${ny - 15}" stroke="${p.accent}" stroke-width="4" stroke-linecap="round"/></g>`;
    }
    o += engraving(c.name, 300, y + h + d / 2 + (s === "reed" ? 3 : 4), s === "reed" ? 7.5 : 10, p.engrave);
    return { body: o, clip: full, ground: y + h + d + (f.rest ? 78 : 26), width: w };
  }

  function hub(c, p, id) {
    const s = c.style, f = c.features || {};
    let len = s === "reed" ? 392 : 330;
    if (f.ports) len += 58;
    const T = s === "reed" ? 22 : 30, H = s === "reed" ? 42 : 58;
    const x = 300 - len / 2 - (f.puck ? 48 : 0) + 30, y = 176;
    const r = s === "pebble" ? (T + H) / 2 : s === "slate" ? 6 : 14;
    const full = rr(x, y, len, T + H, r);
    const cy = y + T + H / 2;
    let o = "";
    // cable
    o += `<path d="M${x + 8} ${cy} C${x - 46} ${cy} ${x - 40} ${cy + 62} ${x - 92} ${cy + 70} S${x - 150} ${cy + 52} ${x - 168} ${cy + 86}" fill="none" stroke="${p.deep}" stroke-width="9" stroke-linecap="round"/>`;
    o += `<path d="${full}" fill="url(#${id}-side)"/>`;
    o += `<g clip-path="url(#${id}-clip)"><rect x="${x}" y="${y}" width="${len}" height="${T}" fill="url(#${id}-body)"/><rect x="${x}" y="${y + T - 2}" width="${len}" height="3" fill="#fff" opacity=".18"/></g>`;
    o += overlay(id, c, { x, y, w: len, h: T + H });
    const kinds = ["c", "c", "a", "hdmi", "sd"].concat(f.ports ? ["a", "c"] : []);
    const size = { c: [26, 10], a: [32, 12], hdmi: [36, 13], sd: [36, 5] };
    const gap = 15;
    const total = kinds.reduce((t, k) => t + size[k][0], 0) + gap * (kinds.length - 1);
    let px = x + len / 2 - total / 2;
    const py = y + T + H / 2 + 2;
    kinds.forEach((k) => {
      const [pw, ph] = size[k];
      if (k === "hdmi") o += `<path d="M${px} ${py - ph / 2} H${px + pw} V${py + 2} L${px + pw - 5} ${py + ph / 2} H${px + 5} L${px} ${py + 2}Z" fill="#081114"/>`;
      else o += `<path d="${rr(px, py - ph / 2, pw, ph, k === "c" ? ph / 2 : 2)}" fill="#081114"/>`;
      if (k === "a") o += `<rect x="${px + 4}" y="${py - 2}" width="${pw - 8}" height="4" fill="#2F6E74"/>`;
      if (k === "c") o += `<rect x="${px + 6}" y="${py - 1}" width="${pw - 12}" height="2" rx="1" fill="#3B4F54"/>`;
      px += pw + gap;
    });
    if (f.led) o += `<circle class="g-led-glow" cx="${x + len - 28}" cy="${y + T / 2}" r="10" fill="${p.accent}" opacity=".35"/><circle class="g-led" cx="${x + len - 28}" cy="${y + T / 2}" r="4" fill="${p.accent}"/>`;
    if (f.puck) {
      const qx = x + len + 76, qy = cy + 12;
      o += `<path d="M${x + len - 6} ${cy} C${x + len + 18} ${cy} ${qx - 50} ${qy} ${qx - 36} ${qy}" fill="none" stroke="${p.deep}" stroke-width="7"/>`;
      o += `<ellipse cx="${qx}" cy="${qy + 11}" rx="54" ry="22" fill="${p.deep}"/><ellipse cx="${qx}" cy="${qy}" rx="54" ry="22" fill="url(#${id}-body)"/>`;
      o += `<g class="g-coil"><ellipse cx="${qx}" cy="${qy}" rx="34" ry="13" fill="none" stroke="${p.accent}" stroke-width="2.5" opacity=".9"/><ellipse cx="${qx}" cy="${qy}" rx="20" ry="7.5" fill="none" stroke="${p.accent}" stroke-width="2" opacity=".6"/></g>`;
    }
    o += engraving(c.name, x + len / 2, y + T / 2 + 4, s === "reed" ? 8.5 : 10.5, p.engraveTop);
    return { body: o, clip: full, ground: y + T + H + 26, width: len + (f.puck ? 140 : 0) };
  }

  function webcam(c, p, id) {
    const s = c.style, f = c.features || {};
    const b = s === "pebble" ? { x: 180, y: 106, w: 240, h: 128, r: 64 }
      : s === "slate" ? { x: 176, y: 112, w: 248, h: 116, r: 10 }
      : { x: 236, y: 86, w: 128, h: 168, r: 64 };
    const cx = 300, cy = s === "reed" ? b.y + 70 : b.y + b.h / 2;
    const L = f.wide ? 44 : 34;
    const full = rr(b.x, b.y, b.w, b.h + 12, b.r);
    let o = "";
    // mount
    const my = b.y + b.h + 8;
    o += `<rect x="${cx - 13}" y="${my - 8}" width="26" height="40" rx="6" fill="${p.deep}"/>`;
    o += `<path d="${rr(cx - 74, my + 28, 148, 16, 8)}" fill="url(#${id}-side)"/><path d="${rr(cx + 44, my + 28, 26, 66, 9)}" fill="${p.deep}"/>`;
    if (f.ring) o += `<path class="g-glow" d="${rr(b.x - 12, b.y - 12, b.w + 24, b.h + 24, b.r + 12)}" fill="none" stroke="${p.accent}" stroke-width="14" opacity=".75" filter="url(#${id}-glow)"/>`;
    o += `<path d="${full}" fill="url(#${id}-side)"/><path d="${rr(b.x, b.y, b.w, b.h, b.r)}" fill="url(#${id}-body)"/>`;
    o += overlay(id, c, { x: b.x, y: b.y, w: b.w, h: b.h + 12 });
    if (f.ring) o += `<path d="${rr(b.x - 6, b.y - 6, b.w + 12, b.h + 12, b.r + 6)}" fill="none" stroke="${p.accent}" stroke-width="3"/>`;
    // lens
    o += `<circle cx="${cx}" cy="${cy}" r="${L + 11}" fill="${p.deep}"/><circle cx="${cx}" cy="${cy}" r="${L + 4}" fill="url(#${id}-metal)"/>`;
    o += `<circle cx="${cx}" cy="${cy}" r="${L - 3}" fill="#05090B"/><circle cx="${cx}" cy="${cy}" r="${L * 0.5}" fill="#0E2A33"/><circle cx="${cx}" cy="${cy}" r="${L * 0.2}" fill="${p.accent}" opacity=".85"/>`;
    o += `<path d="M${cx - L * 0.62} ${cy - L * 0.18} A${L * 0.66} ${L * 0.66} 0 0 1 ${cx - L * 0.1} ${cy - L * 0.64}" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".55"/>`;
    // mics and LED
    const mx = s === "reed" ? 0 : L + 34;
    if (mx) [-1, 1].forEach((side) => { for (let i = 0; i < 3; i++) o += `<circle cx="${cx + side * (mx + i * 7)}" cy="${cy}" r="1.8" fill="${p.deep}"/>`; });
    o += `<circle class="g-led" cx="${s === "reed" ? cx : cx + L + 40}" cy="${s === "reed" ? b.y + b.h - 26 : b.y + 22}" r="3.5" fill="${p.accent}"/>`;
    if (f.shutter) {
      const sw = L * 2 + 16;
      // parked inside the housing (clipped), slides across the lens on hover or focus
      o += `<g clip-path="url(#${id}-clip)"><g class="g-shutter" style="--shut:${L * 2.25}px"><path d="${rr(cx - L - 8 - L * 2.25, cy - L - 8, sw, L * 2 + 16, 10)}" fill="url(#${id}-body)" stroke="${p.deep}" stroke-width="2"/>`;
      for (let i = 0; i < 4; i++) o += `<rect x="${cx - L * 2.25 + 4 + i * 6}" y="${cy - 12}" width="2" height="24" rx="1" fill="${p.deep}" opacity=".6"/>`;
      o += `</g></g>`;
    }
    o += engraving(c.name, cx, s === "reed" ? b.y + b.h - 6 : b.y + b.h - 12, s === "reed" ? 7.5 : 9, p.engraveTop);
    return { body: o, clip: full, ground: my + 100, width: b.w + 40 };
  }

  function monitor(c, p, id) {
    const full = rr(108, 52, 384, 236, 12);
    let o = `<rect x="284" y="282" width="32" height="58" rx="6" fill="url(#${id}-side)"/><path d="${rr(214, 334, 172, 16, 8)}" fill="url(#${id}-body)"/>`;
    o += `<path d="${full}" fill="${p.deep}"/><path d="${rr(118, 62, 364, 210, 4)}" fill="#0B2E36"/>`;
    o += `<g clip-path="url(#${id}-clip)">
      <circle cx="400" cy="120" r="26" fill="#FF7A2F"/>
      <path class="g-screenwave" d="M60 200 C120 180 180 220 240 200 S360 180 420 200 S540 220 600 200 V290 H60Z" fill="#138A8A"/>
      <path class="g-screenwave g-screenwave-2" d="M60 226 C120 210 180 244 240 226 S360 210 420 226 S540 244 600 226 V290 H60Z" fill="#0F6E6E"/>
    </g>`;
    o += `<rect x="108" y="270" width="384" height="18" fill="${p.base}"/>` + engraving("Delta", 300, 283, 9, p.engraveTop);
    return { body: o, clip: rr(118, 62, 364, 210, 4), ground: 356, width: 384 };
  }

  function stand(c, p, id) {
    const full = "M150 250 L440 186 L462 200 L172 266Z";
    let o = `<path d="M402 200 L420 330 L436 330 L422 196Z" fill="${p.deep}"/><path d="M190 258 L204 330 L220 330 L208 254Z" fill="${p.deep}"/>`;
    o += `<path d="${rr(170, 326, 290, 12, 6)}" fill="url(#${id}-side)"/>`;
    o += `<path d="M150 250 L172 266 L172 276 L150 260Z" fill="${p.deep}"/><path d="M172 266 L462 200 L462 210 L172 276Z" fill="url(#${id}-side)"/><path d="${full}" fill="url(#${id}-body)"/>`;
    o += overlay(id, c, { x: 150, y: 186, w: 312, h: 90 });
    o += `<path d="M196 238 L414 190" stroke="#fff" stroke-width="2" opacity=".25"/>`;
    return { body: o, clip: full, ground: 344, width: 320 };
  }

  const DRAW = { keyboard, hub, webcam, monitor, stand };
  let counter = 0;

  function render(cfg, id) {
    const c = Object.assign({ style: "pebble", color: "delta", material: "matte", features: {}, name: "" }, cfg);
    id = id || "g" + (++counter).toString(36);
    const p = palette(c);
    const part = DRAW[c.type](c, p, id);
    const vb = `viewBox="0 0 600 420" preserveAspectRatio="xMidYMid meet"`;
    const shadow = `<svg class="g-layer g-shadow" ${vb} aria-hidden="true" focusable="false"><defs><filter id="${id}-sb" x="-30%" y="-200%" width="160%" height="500%"><feGaussianBlur stdDeviation="13"/></filter></defs><ellipse cx="300" cy="${part.ground}" rx="${part.width / 2}" ry="17" fill="#01080A" opacity=".6" filter="url(#${id}-sb)"/></svg>`;
    const body = `<svg class="g-layer g-body" ${vb} aria-hidden="true" focusable="false">${defs(id, c, p, part.clip)}${part.body}</svg>`;
    const light = `<svg class="g-layer g-light" ${vb} aria-hidden="true" focusable="false"><defs><radialGradient id="${id}-lg" cx=".3" cy=".15" r=".65"><stop offset="0" stop-color="#fff" stop-opacity=".42"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs><path d="${part.clip}" fill="url(#${id}-lg)"/></svg>`;
    return { shadow, body, light, id };
  }

  function mount(host, cfg, opts) {
    opts = opts || {};
    host.innerHTML = "";
    const el = document.createElement("div");
    el.className = "gadget";
    el.dataset.type = cfg.type;
    const rig = document.createElement("div");
    rig.className = "g-rig";
    el.appendChild(rig);
    host.appendChild(el);
    let current = cfg;
    let gradient = null;

    function paint(c, mode) {
      const out = render(c);
      const old = Array.from(rig.children);
      rig.insertAdjacentHTML("beforeend", out.shadow + out.body + out.light);
      gradient = rig.querySelector(`#${out.id}-lg`);
      const fresh = Array.from(rig.children).slice(old.length);
      old.forEach((n) => window.gsap && gsap.killTweensOf(n));
      if (mode === "swap" && old.length && window.gsap && !RG.reduce) {
        gsap.fromTo(fresh, { opacity: 0 }, { opacity: 1, duration: 0.38, ease: "power1.out" });
        gsap.to(old, { opacity: 0, duration: 0.38, ease: "power1.in", onComplete: () => old.forEach((n) => n.remove()) });
      } else {
        old.forEach((n) => n.remove());
      }
      if (opts.reflection) {
        let ref = el.querySelector(".g-reflection");
        if (!ref) { ref = document.createElement("div"); ref.className = "g-reflection"; ref.setAttribute("aria-hidden", "true"); el.appendChild(ref); }
        ref.innerHTML = render(c).body;
      }
      el.dataset.type = c.type;
    }
    paint(cfg, "instant");

    return {
      el, rig,
      get cfg() { return current; },
      update(c, mode) { current = c; paint(c, mode || "swap"); },
      setLight(nx, ny) {
        if (!gradient) return;
        gradient.setAttribute("cx", nx.toFixed(3));
        gradient.setAttribute("cy", ny.toFixed(3));
      },
    };
  }

  function price(cfg) {
    const t = TYPES[cfg.type];
    if (!t) return 0;
    let total = t.base + (MATERIALS[cfg.material] ? MATERIALS[cfg.material].price : 0);
    t.features.forEach((f) => { if (cfg.features && cfg.features[f.id]) total += f.price; });
    return total;
  }

  function describe(cfg) {
    const t = TYPES[cfg.type];
    const feats = t.features.filter((f) => cfg.features && cfg.features[f.id]).map((f) => f.label.toLowerCase());
    return `${t.name} ${t.kind.toLowerCase()} · ${STYLES[cfg.style].name} · ${COLORS[cfg.color].name} ${MATERIALS[cfg.material].name.toLowerCase()}` + (feats.length ? ` · ${feats.join(", ")}` : "");
  }

  RG.gadget = { COLORS, MATERIALS, STYLES, TYPES, render, mount, price, describe, rr };
})();
