/* Riverside Gadgets: Make One configurator. */
(function () {
  "use strict";
  const RG = window.RG, G = RG.gadget;
  const { reduce, fine, hasGsap } = RG;
  const motion = hasGsap && !reduce;
  const $ = (id) => document.getElementById(id);
  const qa = (s, r) => Array.from((r || document).querySelectorAll(s));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // ---------- state ----------
  const params = new URLSearchParams(location.search);
  const state = {
    step: 0,
    type: G.TYPES[params.get("type")] ? params.get("type") : "keyboard",
    style: "pebble", color: G.COLORS[params.get("color")] ? params.get("color") : "kingfisher", material: "gloss", features: {}, name: "",
  };
  const cfg = () => ({ type: state.type, style: state.style, color: state.color, material: state.material, features: Object.assign({}, state.features), name: state.name });
  const STEP_NAMES = ["Type", "Style", "Finish", "Features", "Name", "Make"];
  // camera angle and zoom for each step
  const CAMERA = [
    { rx: 12, ry: -18, s: 1 }, { rx: 8, ry: 16, s: 1.02 }, { rx: 22, ry: -8, s: 1.16 },
    { rx: 12, ry: 26, s: 1.04 }, { rx: 8, ry: 0, s: 1 }, { rx: 10, ry: -12, s: 1.03 },
  ];

  // ---------- stage ----------
  const stage = $("stage");
  let gad = G.mount(stage, cfg());
  const cam = Object.assign({}, CAMERA[0]);
  const drag = { rx: 0, ry: 0 }, hover = { rx: 0, ry: 0 }, sway = { ry: 0 };
  let lastT = "";
  function renderCam() {
    const t = `rotateX(${(cam.rx + drag.rx + hover.rx).toFixed(2)}deg) rotateY(${(cam.ry + drag.ry + hover.ry + sway.ry).toFixed(2)}deg) scale(${cam.s.toFixed(3)})`;
    if (t !== lastT) { gad.rig.style.transform = t; lastT = t; }
  }
  const schedule = () => { if (!hasGsap) renderCam(); };
  if (hasGsap) gsap.ticker.add(renderCam);
  renderCam();

  function tweenCamera(n) {
    const c = CAMERA[n];
    if (!motion) { Object.assign(cam, c); drag.rx = drag.ry = 0; schedule(); return; }
    gsap.to(cam, { rx: c.rx, ry: c.ry, s: c.s, duration: 1.2, ease: "power3.inOut" });
    gsap.to(drag, { rx: 0, ry: 0, duration: 1, ease: "power3.inOut" });
  }
  let swayTween = null;
  function setSway(on) {
    if (swayTween) { swayTween.kill(); swayTween = null; }
    if (!motion) return;
    if (on) swayTween = gsap.fromTo(sway, { ry: -18 }, { ry: 18, duration: 3.2, ease: "sine.inOut", yoyo: true, repeat: -1 });
    else gsap.to(sway, { ry: 0, duration: 0.8, ease: "power2.out" });
  }

  // drag to turn, with a little inertia
  let dragging = null;
  stage.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    dragging = { x: e.clientX, y: e.clientY, rx: drag.rx, ry: drag.ry, vx: 0, lx: e.clientX, lt: performance.now() };
    stage.setPointerCapture(e.pointerId);
    stage.classList.add("is-dragging");
    if (hasGsap) gsap.killTweensOf(drag);
  });
  stage.addEventListener("pointermove", (e) => {
    const r = stage.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width, ny = (e.clientY - r.top) / r.height;
    gad.setLight(clamp(nx, 0, 1), clamp(ny, 0, 1) * 0.7);
    if (dragging) {
      const now = performance.now();
      dragging.vx = (e.clientX - dragging.lx) / Math.max(1, now - dragging.lt);
      dragging.lx = e.clientX; dragging.lt = now;
      drag.ry = clamp(dragging.ry + (e.clientX - dragging.x) * 0.35, -55, 55);
      drag.rx = clamp(dragging.rx - (e.clientY - dragging.y) * 0.2, -24, 24);
      schedule();
    } else if (motion && fine) {
      hoverRx((0.5 - ny) * 8); hoverRy((nx - 0.5) * 12);
    }
  });
  function endDrag() {
    if (!dragging) return;
    const v = dragging.vx;
    dragging = null;
    stage.classList.remove("is-dragging");
    if (motion) gsap.to(drag, { ry: clamp(drag.ry + v * 180, -55, 55), duration: 0.9, ease: "power3.out" });
  }
  stage.addEventListener("pointerup", endDrag);
  stage.addEventListener("pointercancel", endDrag);
  stage.addEventListener("pointerleave", () => { if (motion && fine) { hoverRx(0); hoverRy(0); } gad.setLight(0.3, 0.15); });
  const hoverRx = motion ? gsap.quickTo(hover, "rx", { duration: 0.8, ease: "power3.out" }) : () => {};
  const hoverRy = motion ? gsap.quickTo(hover, "ry", { duration: 0.8, ease: "power3.out" }) : () => {};
  stage.addEventListener("keydown", (e) => {
    const turns = { ArrowLeft: ["ry", -12], ArrowRight: ["ry", 12], ArrowUp: ["rx", 8], ArrowDown: ["rx", -8] };
    if (e.key === "Home") { e.preventDefault(); motion ? gsap.to(drag, { rx: 0, ry: 0, duration: 0.8, ease: "power3.out" }) : (drag.rx = drag.ry = 0, schedule()); return; }
    const t = turns[e.key];
    if (!t) return;
    e.preventDefault();
    const target = clamp(drag[t[0]] + t[1], t[0] === "ry" ? -55 : -24, t[0] === "ry" ? 55 : 24);
    if (motion) gsap.to(drag, { [t[0]]: target, duration: 0.5, ease: "power3.out" });
    else { drag[t[0]] = target; schedule(); }
  });

  // ---------- stage effects ----------
  const burstEl = document.querySelector(".burst");
  function splash(colors) {
    if (reduce || !burstEl) return;
    (colors || ["", "", "orange"]).forEach((c, i) => {
      const s = document.createElement("span");
      s.className = "splash-ring " + c;
      s.style.animationDelay = i * 0.14 + "s";
      burstEl.appendChild(s);
      s.addEventListener("animationend", () => s.remove());
    });
  }
  function flash() {
    if (reduce || !burstEl) return;
    const f = document.createElement("span");
    f.className = "flash";
    burstEl.appendChild(f);
    f.addEventListener("animationend", () => f.remove());
  }
  function sweep() {
    if (!motion) return;
    const o = { x: -0.3 };
    gsap.to(o, { x: 1.3, duration: 0.9, ease: "power2.inOut", onUpdate: () => gad.setLight(o.x, 0.2), onComplete: () => gad.setLight(0.3, 0.15) });
  }
  function squash(amount) {
    if (!motion) return;
    const a = amount || 1;
    gsap.fromTo(gad.el, { scaleX: 1 + 0.06 * a, scaleY: 1 - 0.1 * a }, { scaleX: 1, scaleY: 1, duration: 1, ease: "elastic.out(1, 0.38)" });
  }

  const stageName = $("stage-name");
  function setStageName(text, animate) {
    stageName.textContent = text;
    stageName._split = null;
    if (!animate || !motion) return;
    const chars = RG.split(stageName);
    gsap.from(chars, { yPercent: 100, opacity: 0, rotation: 8, duration: 0.8, stagger: 0.035, ease: "power4.out" });
  }

  // ---------- controls ----------
  const form = $("steps");
  const typeTiles = $("type-tiles");
  Object.keys(G.TYPES).forEach((id) => {
    const t = G.TYPES[id];
    const label = document.createElement("label");
    label.className = "tile";
    label.innerHTML = `<input type="radio" name="type" value="${id}"><span class="tile-body"><span class="tile-gadget"></span><b>${t.name}</b><span>${t.kind}</span><span class="tile-price">from RM${t.base}</span></span>`;
    typeTiles.appendChild(label);
    G.mount(label.querySelector(".tile-gadget"), { type: id, style: "pebble", color: id === "hub" ? "mist" : id === "webcam" ? "delta" : "kingfisher", material: "matte", features: {} });
  });

  const swatches = $("swatches");
  Object.keys(G.COLORS).forEach((id) => {
    const c = G.COLORS[id];
    const label = document.createElement("label");
    label.className = "swatch";
    label.title = c.name;
    label.innerHTML = `<input type="radio" name="color" value="${id}" aria-label="${c.name}"><span class="swatch-dot" style="--c:${c.base}"></span>`;
    swatches.appendChild(label);
  });

  const materials = $("materials");
  Object.keys(G.MATERIALS).forEach((id) => {
    const m = G.MATERIALS[id];
    const label = document.createElement("label");
    label.className = "tile";
    label.innerHTML = `<input type="radio" name="material" value="${id}"><span class="tile-body"><span class="mat-sample mat-${id}" aria-hidden="true"></span><b>${m.name}</b><span>${m.note}</span><span class="tile-add">${m.price ? "+RM" + m.price : "Included"}</span></span>`;
    materials.appendChild(label);
  });

  const featureBox = $("features");
  function buildFeatures() {
    featureBox.innerHTML = "";
    G.TYPES[state.type].features.forEach((f) => {
      const label = document.createElement("label");
      label.className = "feature";
      label.innerHTML = `<input type="checkbox" role="switch" name="feature" value="${f.id}" ${state.features[f.id] ? "checked" : ""}><span class="switch" aria-hidden="true"></span><span class="feature-text"><b>${f.label}</b><span>${f.note}</span></span><span class="feature-price">+RM${f.price}</span>`;
      featureBox.appendChild(label);
    });
  }

  // named "shape": a control named "style" would shadow form.style
  const KEY = { shape: "style" };
  function syncInputs() {
    qa('input[type="radio"]', form).forEach((i) => { i.checked = state[KEY[i.name] || i.name] === i.value; });
    buildFeatures();
    $("name").value = state.name;
  }

  // ---------- reactions ----------
  const spec = $("spec"), price = $("price");
  function afterChange() {
    const c = cfg();
    const text = G.describe(c);
    spec.textContent = text + (c.name ? ` · "${c.name.toUpperCase()}"` : "");
    stage.setAttribute("aria-label", `Preview of your ${text}. Drag, or use the arrow keys, to turn it.`);
    RG.countTo(price, G.price(c));
    $("color-name").textContent = G.COLORS[c.color].name;
    $("material-name").textContent = G.MATERIALS[c.material].name;
    $("name-count").textContent = `${c.name.length} / 12`;
    buildSummary();
  }

  function setType(t) {
    if (t === state.type) return;
    state.type = t;
    state.features = {};
    buildFeatures();
    setStageName(G.TYPES[t].name, true);
    afterChange();
    const next = cfg();
    if (!motion) { gad = G.mount(stage, next); lastT = ""; renderCam(); return; }
    const old = gad;
    gsap.to(old.el, {
      y: 110, opacity: 0, scale: 0.9, duration: 0.42, ease: "power2.in",
      onComplete: () => {
        gad = G.mount(stage, next);
        lastT = "";
        renderCam();
        gsap.fromTo(gad.el, { y: 150, opacity: 0, scale: 0.9 }, { y: 0, opacity: 1, scale: 1, duration: 1.1, ease: "expo.out" });
        splash();
      },
    });
  }

  form.addEventListener("change", (e) => {
    const i = e.target;
    if (i.name === "type") return setType(i.value);
    if (i.name === "shape") { state.style = i.value; gad.update(cfg()); squash(1); }
    if (i.name === "color" || i.name === "material") { state[i.name] = i.value; gad.update(cfg()); sweep(); squash(0.3); }
    if (i.name === "feature") {
      state.features[i.value] = i.checked;
      gad.update(cfg());
      squash(i.checked ? 0.5 : 0.25);
      if (i.checked) splash(["", "orange"]);
    }
    afterChange();
  });
  $("name").addEventListener("input", (e) => {
    state.name = e.target.value.replace(/[^\w '&.-]/g, "").slice(0, 12);
    if (state.name !== e.target.value) e.target.value = state.name;
    gad.update(cfg(), "instant");
    afterChange();
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); go(state.step + 1, true); });

  // ---------- steps ----------
  const stepEls = qa(".step");
  const progBtns = qa(".prog");
  const back = $("back"), next = $("next"), nextLabel = $("next-label");
  function updateChrome() {
    const n = state.step;
    progBtns.forEach((b, i) => {
      b.classList.toggle("is-done", i < n);
      if (i === n) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
    });
    $("progress-fill").style.transform = `scaleX(${n / 5})`;
    back.disabled = n === 0;
    next.hidden = n === 5;
    if (n < 5) nextLabel.textContent = `Next: ${STEP_NAMES[n + 1]}`;
    $("stage-num").textContent = String(n + 1).padStart(2, "0");
  }
  function go(n, focus) {
    n = clamp(n, 0, 5);
    if (n === state.step) return;
    const dir = n > state.step ? 1 : -1;
    const from = stepEls[state.step], to = stepEls[n];
    state.step = n;
    updateChrome();
    tweenCamera(n);
    setSway(n === 4);
    const show = () => {
      to.hidden = false;
      if (focus) {
        const target = to.querySelector("input:checked") || to.querySelector("input, button");
        if (target) target.focus({ preventScroll: true });
      }
      if (!motion) return;
      gsap.fromTo(to, { x: 46 * dir, opacity: 0 }, { x: 0, opacity: 1, duration: 0.6, ease: "expo.out" });
      gsap.fromTo(to.querySelectorAll(".tile, .swatch, .feature, .field, .summary > div, .make-btn"), { y: 16, opacity: 0 }, { y: 0, opacity: 1, duration: 0.5, stagger: 0.035, ease: "power3.out", delay: 0.05 });
    };
    if (!motion) { from.hidden = true; show(); return; }
    // explicit values: clearProps throws here in GSAP 3.12
    gsap.to(from, { x: -36 * dir, opacity: 0, duration: 0.22, ease: "power2.in", onComplete: () => { from.hidden = true; gsap.set(from, { x: 0, opacity: 1 }); show(); } });
  }
  back.addEventListener("click", () => go(state.step - 1, true));
  next.addEventListener("click", () => go(state.step + 1, true));
  progBtns.forEach((b) => b.addEventListener("click", () => go(parseInt(b.dataset.go, 10), true)));

  function buildSummary() {
    const c = cfg(), t = G.TYPES[c.type];
    const feats = t.features.filter((f) => c.features[f.id]).map((f) => f.label);
    const rows = [
      ["Gadget", `${t.name} ${t.kind.toLowerCase()}`],
      ["Shape", G.STYLES[c.style].name],
      ["Finish", `${G.COLORS[c.color].name}, ${G.MATERIALS[c.material].name.toLowerCase()}`],
      ["Features", feats.length ? feats.join(", ") : "None"],
      ["Engraving", c.name ? c.name.toUpperCase() : "None"],
      ["Demo price", "RM" + G.price(c)],
    ];
    $("summary").innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd></dd></div>`).join("");
    qa("#summary dd").forEach((dd, i) => (dd.textContent = rows[i][1]));
  }

  // ---------- make ----------
  const dialog = $("made"), makeBtn = $("make-btn"), panel = document.querySelector(".panel");
  function openMade() {
    const c = cfg();
    $("made-code").textContent = "RG-" + { keyboard: "CU", hub: "FE", webcam: "KF" }[c.type] + "-" + (1000 + Math.floor(Math.random() * 9000));
    $("made-desc").textContent = G.describe(c) + (c.name ? `, engraved "${c.name.toUpperCase()}".` : ".");
    $("made-price").textContent = "RM" + G.price(c);
    if (dialog.showModal) dialog.showModal(); else dialog.setAttribute("open", "");
    if (motion) {
      const chars = RG.split($("made-title"));
      gsap.from(chars, { yPercent: 110, rotation: 10, opacity: 0, duration: 1, stagger: 0.06, ease: "power4.out" });
      gsap.from(".made-inner > :not(.made-title)", { y: 24, opacity: 0, duration: 0.8, stagger: 0.07, delay: 0.25, ease: "expo.out" });
    }
  }
  function closeMade() {
    if (dialog.open && dialog.close) dialog.close();
    makeBtn.disabled = false;
    if (motion) gsap.to(panel, { opacity: 1, duration: 0.4 });
    else panel.style.opacity = "";
  }
  makeBtn.addEventListener("click", () => {
    makeBtn.disabled = true;
    if (!motion) { openMade(); return; }
    setSway(false);
    gsap.timeline({ onComplete: openMade })
      .to(panel, { opacity: 0.25, duration: 0.4 }, 0)
      .to(cam, { rx: 6, ry: 0, s: 1.12, duration: 1, ease: "power3.inOut" }, 0)
      .to(drag, { rx: 0, ry: 0, duration: 0.8, ease: "power3.inOut" }, 0)
      .to(gad.el, { y: -70, duration: 0.85, ease: "power2.out" }, 0.25)
      .add(() => { flash(); splash(["", "orange", "", "orange"]); sweep(); }, 1.05)
      .to(gad.el, { y: 0, duration: 1.1, ease: "bounce.out" }, 1.1)
      .to({}, { duration: 0.2 });
  });
  $("again").addEventListener("click", () => { closeMade(); go(0, true); });
  dialog.addEventListener("cancel", () => { makeBtn.disabled = false; if (motion) gsap.to(panel, { opacity: 1, duration: 0.4 }); });
  dialog.addEventListener("close", () => { makeBtn.disabled = false; panel.style.opacity = ""; });

  // ---------- start ----------
  syncInputs();
  setStageName(G.TYPES[state.type].name, false);
  updateChrome();
  afterChange();
  if (motion) {
    gsap.from(gad.el, { y: 160, opacity: 0, scale: 0.9, duration: 1.4, ease: "expo.out", delay: RG.entering ? 0.6 : 0.2, onStart: () => splash() });
    gsap.from(".panel > *", { x: 40, opacity: 0, duration: 0.9, stagger: 0.06, ease: "expo.out", delay: RG.entering ? 0.5 : 0.1 });
    gsap.from(RG.split(stageName), { yPercent: 100, opacity: 0, duration: 1, stagger: 0.04, ease: "power4.out", delay: 0.3 });
  }
  RG.magnetic();
})();
