/* Riverside Gadgets: home page motion. */
(function () {
  "use strict";
  const RG = window.RG, G = RG.gadget;
  const { reduce, fine, hasGsap } = RG;
  const q = (s, r) => (r || document).querySelector(s);
  const qa = (s, r) => Array.from((r || document).querySelectorAll(s));
  const motion = hasGsap && !reduce;

  // ---------- gadgets ----------
  const HERO = {
    keyboard: { type: "keyboard", style: "pebble", color: "kingfisher", material: "gloss", features: { backlight: true } },
    hub: { type: "hub", style: "slate", color: "mist", material: "brushed", features: { led: true, puck: true } },
    webcam: { type: "webcam", style: "reed", color: "delta", material: "matte", features: { ring: true } },
  };
  const floats = qa(".float").map((el) => {
    const type = el.id.replace("hero-", "");
    const g = G.mount(q(".float-gadget", el), HERO[type], { reflection: true });
    return { el, g, holder: q(".float-gadget", el), depth: parseFloat(el.dataset.depth || "1") };
  });
  qa("[data-gadget]").forEach((el, i) => {
    el.style.setProperty("--i", i);
    el._g = G.mount(el, JSON.parse(el.dataset.gadget));
  });
  const matG = q(".materials-gadget") && G.mount(q(".materials-gadget"), { type: "hub", style: "pebble", color: "basalt", material: "matte", features: { led: true, puck: true }, name: "Riverside" });
  const makeG = q(".make-gadget") && G.mount(q(".make-gadget"), { type: "webcam", style: "pebble", color: "kingfisher", material: "gloss", features: { ring: true } });

  function sweep(g) {
    if (!motion) return;
    const o = { x: -0.3 };
    gsap.to(o, { x: 1.3, duration: 1, ease: "power2.inOut", onUpdate: () => g.setLight(o.x, 0.2), onComplete: () => g.setLight(0.3, 0.15) });
  }

  // ---------- materials story (works with or without GSAP) ----------
  const matLabel = q(".materials-label");
  const matSteps = qa(".mat-step");
  function setMaterial(step) {
    matSteps.forEach((s) => s.classList.toggle("is-active", s === step));
    if (!matG) return;
    const cfg = Object.assign({}, matG.cfg, { material: step.dataset.material, color: step.dataset.color });
    if (cfg.material === matG.cfg.material && cfg.color === matG.cfg.color) return;
    matG.update(cfg);
    if (matLabel) matLabel.textContent = `${G.MATERIALS[cfg.material].name} · ${G.COLORS[cfg.color].name}`;
    if (motion) {
      gsap.fromTo(matG.el, { scale: 0.93, rotation: -2.5 }, { scale: 1, rotation: 0, duration: 1.1, ease: "elastic.out(1, 0.5)" });
      sweep(matG);
    }
  }
  if ("IntersectionObserver" in window && matSteps.length) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => en.isIntersecting && setMaterial(en.target)), { rootMargin: "-45% 0px -45% 0px" });
    matSteps.forEach((s) => io.observe(s));
  }

  // ---------- hover tilt on the range ----------
  if (motion && fine) {
    qa("[data-tilt]").forEach((card) => {
      const stage = q(".product-stage", card);
      const g = q(".product-gadget", card)._g;
      const rx = gsap.quickTo(g.rig, "rotationX", { duration: 0.6, ease: "power3.out" });
      const ry = gsap.quickTo(g.rig, "rotationY", { duration: 0.6, ease: "power3.out" });
      card.addEventListener("pointermove", (e) => {
        const r = stage.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width, ny = (e.clientY - r.top) / r.height;
        ry((nx - 0.5) * 30); rx((0.5 - ny) * 20);
        g.setLight(Math.min(1, Math.max(0, nx)), Math.min(1, Math.max(0, ny)) * 0.6);
      });
      card.addEventListener("pointerleave", () => { rx(0); ry(0); g.setLight(0.3, 0.15); });
    });
  }

  // ---------- hero title split (also gives screen readers one clean label) ----------
  const title = q(".hero-title");
  const chars = title ? RG.split(title) : [];
  const currentChars = qa(".line-current .char", title || document);
  const makeTitle = q(".make-title");
  const makeChars = makeTitle ? RG.split(makeTitle) : [];

  // ---------- water ripples follow the cursor ----------
  const hero = q(".hero");
  const water = q(".hero-water");
  let lastRipple = 0, ripples = 0;
  function ripple(e) {
    if (reduce || !water) return;
    const now = performance.now();
    if (now - lastRipple < 110 || ripples >= 7) return;
    const r = water.getBoundingClientRect();
    if (e.clientY < r.top + 12) return;
    lastRipple = now; ripples++;
    const s = document.createElement("span");
    s.className = "ripple-ring";
    s.style.left = e.clientX - r.left + "px";
    s.style.top = e.clientY - r.top + "px";
    water.appendChild(s);
    s.addEventListener("animationend", () => { s.remove(); ripples--; });
  }

  // ---------- help: river order tracker + a sample conversation ----------
  // Sample orders mirror data/orders.json. The real check happens in the support desk.
  const SAMPLES = {
    "RG-1003": {
      stage: 2, status: "<b>Shipped</b> 4 days ago · on its way · tracking MYPOST-55821",
      chat: [
        ["user", "Where is RG-1003? My IC is {IC}."],
        ["note", "Order number and e-mail match"],
        ["note", "IC number removed before the AI reads it"],
        ["agent", "Hi Mei, your USB-C hub shipped and is on its way. Tracking number: MYPOST-55821."],
      ],
    },
    "RG-1005": {
      stage: 1, status: "<b>Being packed</b> · ordered 6 days ago",
      chat: [
        ["user", "Has RG-1005 left the warehouse yet?"],
        ["note", "Order number and e-mail match"],
        ["agent", "Hi Sara, your laptop stand is being packed. We'll e-mail the tracking number as soon as it ships."],
      ],
    },
    "RG-1001": {
      stage: 3, status: "<b>Delivered</b> 20 days ago · inside the 30-day return window",
      chat: [
        ["user", "Can I still return RG-1001?"],
        ["note", "Order number and e-mail match"],
        ["agent", "Hi Aisha, yes. Your keyboard was delivered 20 days ago, so it's inside our 30-day return window."],
      ],
    },
  };
  const STOP_NAMES = ["Ordered", "Packed", "Shipped", "Delivered"];
  const STOP_AT = [0.03, 0.35, 0.66, 0.97]; // where each stop sits along the river path
  const bed = q("#river-bed"), done = q("#river-done"), boat = q("#parcel-boat"), stopsEl = q("#river-stops");
  const chat = q("#chat"), status = q("#tracker-status"), track = q(".river-track");
  const chips = qa(".order-chip");
  const CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  const escHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  if (bed && chat) {
    const len = bed.getTotalLength();
    done.style.strokeDasharray = len;
    done.style.strokeDashoffset = len;
    STOP_NAMES.forEach((name, i) => {
      const pt = bed.getPointAtLength(len * STOP_AT[i]);
      stopsEl.insertAdjacentHTML("beforeend", `<span class="stop" style="left:${(pt.x / 6).toFixed(2)}%;top:${(pt.y / 1.3).toFixed(2)}%"><i></i><b>${name}</b></span>`);
    });
    const stops = qa(".stop", stopsEl);
    const boatState = { p: 0 };
    let lastWake = 0;
    const placeBoat = (p) => {
      const at = len * p;
      const a = bed.getPointAtLength(at), b = bed.getPointAtLength(Math.min(len, at + 3));
      const angle = (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;
      boat.style.left = (a.x / 6).toFixed(2) + "%";
      boat.style.top = (a.y / 1.3).toFixed(2) + "%";
      boat.style.transform = `translate(-50%, -86%) rotate(${(angle * 0.55).toFixed(1)}deg)`;
      done.style.strokeDashoffset = (len * (1 - p)).toFixed(1);
      stops.forEach((s, i) => s.classList.toggle("is-reached", p >= STOP_AT[i] - 0.01));
    };
    const wake = () => {
      const now = performance.now();
      if (reduce || now - lastWake < 170) return;
      lastWake = now;
      const w = document.createElement("span");
      w.className = "wake";
      w.style.left = boat.style.left;
      w.style.top = boat.style.top;
      track.appendChild(w);
      w.addEventListener("animationend", () => w.remove());
    };
    let sailTween = null;
    const sail = (stage) => {
      const target = STOP_AT[stage];
      if (sailTween) sailTween.kill();
      if (!motion) { boatState.p = target; placeBoat(target); return; }
      sailTween = gsap.to(boatState, { p: target, duration: 1.2 + Math.abs(target - boatState.p) * 1.6, ease: "power2.inOut", onUpdate: () => { placeBoat(boatState.p); wake(); } });
    };
    placeBoat(0);

    let timers = [];
    const later = (fn, ms) => timers.push(setTimeout(fn, ms));
    const add = (who, html) => {
      const li = document.createElement("li");
      li.className = "msg msg-" + who;
      li.innerHTML = html;
      chat.appendChild(li);
      return li;
    };
    const bubble = (who, text, masked) => {
      if (who === "note") return CHECK + escHtml(text);
      return escHtml(text).replace("{IC}", masked ? '<span class="ic is-masked">[IC number removed]</span>' : '<span class="ic">900101-14-5678</span>');
    };
    const play = (id) => {
      const s = SAMPLES[id];
      timers.forEach(clearTimeout);
      timers = [];
      chips.forEach((c) => {
        const on = c.dataset.order === id;
        c.setAttribute("aria-checked", String(on));
        c.tabIndex = on ? 0 : -1;
      });
      status.innerHTML = s.status;
      chat.innerHTML = "";
      sail(s.stage);
      if (!motion) { s.chat.forEach(([who, text]) => add(who, bubble(who, text, true))); return; }
      let t = 250;
      s.chat.forEach(([who, text]) => {
        if (who === "agent") {
          let dots;
          later(() => { dots = add("typing", "<span></span><span></span><span></span>"); dots.setAttribute("aria-label", "Support is typing"); }, t);
          t += 1200;
          later(() => { dots && dots.remove(); add(who, bubble(who, text)); }, t);
          return;
        }
        later(() => {
          const li = add(who, bubble(who, text));
          const ic = li.querySelector(".ic");
          if (ic) later(() => { ic.textContent = "[IC number removed]"; ic.classList.add("is-masked"); }, 850);
        }, t);
        t += who === "user" ? 1150 : 650;
      });
    };
    chips.forEach((c) => c.addEventListener("click", () => play(c.dataset.order)));
    q(".order-pick").addEventListener("keydown", (e) => {
      const dir = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!dir) return;
      e.preventDefault();
      const i = chips.findIndex((c) => c.getAttribute("aria-checked") === "true");
      const next = chips[(i + dir + chips.length) % chips.length];
      next.focus();
      play(next.dataset.order);
    });
    // start when the tracker comes into view, once
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((entries) => {
        if (entries.some((en) => en.isIntersecting)) { io.disconnect(); play("RG-1003"); }
      }, { threshold: 0.35 });
      io.observe(q(".tracker"));
    } else {
      play("RG-1003");
    }
  }

  // ---------- range: try a colour (the three you can make) ----------
  qa(".product").forEach((card) => {
    const g = q(".product-gadget", card)._g;
    const link = q(".link-arrow", card);
    if (!g || !link) return;
    const row = document.createElement("div");
    row.className = "swatch-row";
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", `Try ${q("h3", card).textContent} in another colour`);
    Object.keys(G.COLORS).forEach((id) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "dot";
      b.dataset.color = id;
      b.style.setProperty("--c", G.COLORS[id].base);
      b.setAttribute("aria-label", G.COLORS[id].name);
      b.setAttribute("aria-pressed", String(g.cfg.color === id));
      row.appendChild(b);
    });
    row.addEventListener("click", (e) => {
      const b = e.target.closest(".dot");
      if (!b || b.getAttribute("aria-pressed") === "true") return;
      g.update(Object.assign({}, g.cfg, { color: b.dataset.color }));
      row.querySelectorAll(".dot").forEach((d) => d.setAttribute("aria-pressed", String(d === b)));
      link.href = `make-one.html?type=${g.cfg.type}&color=${b.dataset.color}`; // carry the colour into Make One
      if (motion) {
        gsap.fromTo(g.el, { scale: 0.9, rotation: -4 }, { scale: 1, rotation: 0, duration: 0.95, ease: "elastic.out(1, 0.45)" });
        sweep(g);
      }
    });
    link.before(row);
  });

  // on phones the row is a native swipe: the card in the middle is the one in focus
  if ("IntersectionObserver" in window) {
    const vp = q(".range-viewport");
    const fio = new IntersectionObserver((entries) => entries.forEach((en) => en.target.classList.toggle("is-focus", en.intersectionRatio > 0.6)),
      { root: vp, threshold: [0, 0.6, 1] });
    qa(".product").forEach((p) => fio.observe(p));
  }

  if (!hasGsap) return; // everything below is motion only; the page is complete without it

  const mm = gsap.matchMedia();

  // pin first, so later triggers include its scroll distance
  // ---------- the range flows sideways (desktop) ----------
  mm.add("(min-width: 900px) and (prefers-reduced-motion: no-preference)", () => {
    const range = q(".range"), track = q(".range-track"), vp = q(".range-viewport");
    range.classList.add("is-pinned");
    const dist = () => Math.max(0, track.scrollWidth - vp.clientWidth);
    const slide = gsap.to(track, {
      x: () => -dist(), ease: "none",
      scrollTrigger: { trigger: range, start: "top top", end: () => "+=" + dist(), pin: true, scrub: 0.9, invalidateOnRefresh: true, anticipatePin: 1 },
    });
    const path = q(".range-path");
    const len = path.getTotalLength();
    gsap.set(path, { strokeDasharray: len });
    gsap.fromTo(path, { strokeDashoffset: len }, { strokeDashoffset: 0, ease: "none", scrollTrigger: { trigger: range, start: "top top", end: () => "+=" + dist(), scrub: true } });
    // The product nearest the middle takes focus: it grows, lifts and rides the river line;
    // the others shrink and fade. The counter follows it.
    const products = qa(".product", track);
    const infos = products.map((p) => q(".product-info", p));
    const names = products.map((p) => q("h3", p).textContent);
    const setScale = products.map((p) => gsap.quickSetter(p, "scale"));
    const setY = products.map((p) => gsap.quickSetter(p, "y", "px"));
    const setO = infos.map((el) => gsap.quickSetter(el, "opacity"));
    const hudNum = q("#hud-num"), hudName = q("#hud-name"), hudBar = q("#hud-bar");
    let current = -1;
    const focus = (st) => {
      const vw = innerWidth;
      const centres = products.map((p) => { const r = p.getBoundingClientRect(); return r.left + r.width / 2; }); // read all, then write
      let best = 0, bestA = 9;
      centres.forEach((c, i) => {
        const a = Math.min(1, Math.abs((c - vw / 2) / (vw * 0.55)));
        setScale[i](1.08 - 0.26 * Math.pow(a, 1.3));
        setY[i](Math.sin((c / vw) * Math.PI * 2 + 0.6) * 18 - (1 - a) * 16);
        setO[i](1 - 0.55 * a);
        if (a < bestA) { bestA = a; best = i; }
      });
      if (best !== current) {
        current = best;
        hudNum.textContent = String(best + 1).padStart(2, "0");
        hudName.textContent = names[best];
        gsap.fromTo([hudNum, hudName], { yPercent: 70, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.45, ease: "power3.out", overwrite: true });
      }
      if (st && st.progress !== undefined) hudBar.style.transform = `scaleX(${st.progress.toFixed(3)})`;
    };
    ScrollTrigger.create({ trigger: range, start: "top top", end: () => "+=" + dist(), onUpdate: focus, onRefresh: focus });
    focus();
    // giant outlined names drift behind at about half the speed of the products
    gsap.fromTo(".range-ghost span", { xPercent: 0 }, { xPercent: -36, ease: "none", scrollTrigger: { trigger: range, start: "top bottom", end: () => "+=" + (dist() + innerHeight * 2), scrub: true } });

    return () => {
      range.classList.remove("is-pinned");
      products.forEach((p) => gsap.set(p, { scale: 1, y: 0 }));
      infos.forEach((el) => gsap.set(el, { opacity: 1 }));
    };
  });

  mm.add("(prefers-reduced-motion: no-preference)", () => {
    // ---------- hero intro ----------
    const intro = gsap.timeline({ defaults: { ease: "power4.out" }, delay: RG.entering ? 0.55 : 0.15 });
    intro
      .from(".hero-water", { yPercent: 35, duration: 1.8, ease: "expo.out" }, 0)
      .from(".hero-moon", { scale: 0.4, opacity: 0, duration: 1.6, ease: "expo.out" }, 0.1)
      .from(".hero .kicker", { y: 20, opacity: 0, duration: 0.8 }, 0.15)
      .from(chars, { yPercent: 118, rotation: 7, duration: 1.15, stagger: 0.028 }, 0.2)
      .from(".hero-sub", { y: 26, opacity: 0, duration: 0.9 }, 0.7)
      .from(".hero-ctas > *", { y: 26, opacity: 0, duration: 0.85, stagger: 0.08 }, 0.8)
      .from(floats.map((f) => f.holder), { y: 140, opacity: 0, duration: 1.7, stagger: 0.13, ease: "expo.out" }, 0.45)
      .from(".scroll-cue", { opacity: 0, duration: 0.8 }, 1.4);

    // ambient: gadgets bob on the water, the word "current." rides a wave
    const ambient = [];
    intro.eventCallback("onComplete", () => {
      floats.forEach((f, i) => {
        ambient.push(gsap.to(f.holder, { y: -(6 + 8 * f.depth), rotation: i % 2 ? 1.2 : -1.2, duration: 2.4 + i * 0.55, ease: "sine.inOut", yoyo: true, repeat: -1 }));
      });
      ambient.push(gsap.to(currentChars, { yPercent: -9, duration: 0.9, ease: "sine.inOut", stagger: { each: 0.1, repeat: -1, yoyo: true } }));
    });
    ScrollTrigger.create({ trigger: hero, start: "top bottom", end: "bottom top", onToggle: (st) => ambient.forEach((t) => (st.isActive ? t.resume() : t.pause())) });

    // ---------- scroll hand-off: the gadgets drift downstream, the water rises ----------
    gsap.timeline({ scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: 0.7 } })
      .to(".hero-copy", { yPercent: -30, opacity: 0, ease: "none" }, 0)
      .to("#hero-keyboard", { xPercent: -30, yPercent: 26, scale: 1.28, ease: "none" }, 0)
      .to("#hero-hub", { xPercent: 22, yPercent: 30, scale: 1.12, ease: "none" }, 0)
      .to("#hero-webcam", { xPercent: 30, yPercent: 60, scale: 1.08, ease: "none" }, 0)
      .to(".hero-moon", { yPercent: 70, opacity: 0.4, ease: "none" }, 0)
      .to(".hero-water", { yPercent: -14, ease: "none" }, 0)
      .to(".scroll-cue", { opacity: 0, ease: "none" }, 0);

    // ---------- section entrances ----------
    gsap.from(".range-head > *", { y: 50, opacity: 0, duration: 1, stagger: 0.1, ease: "expo.out", scrollTrigger: { trigger: ".range", start: "top 75%" } });
    gsap.from(".materials-head > *", { y: 50, opacity: 0, duration: 1, stagger: 0.1, ease: "expo.out", scrollTrigger: { trigger: ".materials-head", start: "top 80%" } });
    gsap.from(".materials-stage", { scale: 0.9, borderRadius: 120, duration: 1.4, ease: "expo.out", scrollTrigger: { trigger: ".materials-grid", start: "top 80%" } });
    gsap.from(".help-copy > *, .tracker", { y: 60, opacity: 0, duration: 1.1, stagger: 0.08, ease: "expo.out", scrollTrigger: { trigger: ".help", start: "top 75%" } });
    gsap.from(".help-promises li", { x: -30, opacity: 0, duration: 0.9, stagger: 0.1, ease: "expo.out", scrollTrigger: { trigger: ".help-promises", start: "top 85%" } });

    // ---------- the waterline morphs as the light section rises ----------
    const wl = q("#waterline-path");
    if (wl) {
      const wave = (p) => {
        const amp = 46 * (1 - p) + 10, ph = p * Math.PI * 3;
        let d = "M0 80";
        for (let x = 0; x <= 1440; x += 40) {
          const y = 80 + Math.sin((x / 1440) * Math.PI * 3 + ph) * amp * Math.sin((x / 1440) * Math.PI);
          d += ` L${x} ${y.toFixed(1)}`;
        }
        return d + " V160 H0Z";
      };
      // a callback, not a tween, so matchMedia can revert it
      ScrollTrigger.create({ trigger: ".materials", start: "top bottom", end: "top 20%", onUpdate: (st) => wl.setAttribute("d", wave(st.progress)) });
    }

    // ---------- Make One portal ----------
    // the disc frames the title, then floods into the next section
    gsap.timeline({ scrollTrigger: { trigger: ".make", start: "top bottom", end: "bottom top", scrub: true } })
      .fromTo(".portal-disc", { scale: 0.2 }, { scale: 1, ease: "power2.out", duration: 1 })
      .to(".portal-disc", { scale: 3.2, ease: "power2.in", duration: 1 });
    const mid = (makeChars.length - 1) / 2;
    gsap.fromTo(makeChars, { x: (i) => (i - mid) * 42, opacity: 0.15 }, { x: 0, opacity: 1, ease: "power2.out", scrollTrigger: { trigger: ".make", start: "top 85%", end: "center 55%", scrub: true } });
    gsap.from(".make-sub, .make-steps li, .make .btn", { y: 30, opacity: 0, duration: 0.9, stagger: 0.05, ease: "expo.out", scrollTrigger: { trigger: ".make-inner", start: "top 60%" } });
    if (makeG) gsap.fromTo(makeG.el, { yPercent: 50, rotation: 8 }, { yPercent: -20, rotation: -4, ease: "none", scrollTrigger: { trigger: ".make", start: "top bottom", end: "bottom top", scrub: true } });
  });

  // ---------- pointer: parallax, tilt, light, ripples (fine pointers only) ----------
  if (fine && !reduce && hero) {
    const movers = floats.map((f) => ({
      f,
      x: gsap.quickTo(f.g.el, "x", { duration: 1.1, ease: "power3.out" }),
      y: gsap.quickTo(f.g.el, "y", { duration: 1.1, ease: "power3.out" }),
      rx: gsap.quickTo(f.g.rig, "rotationX", { duration: 0.9, ease: "power3.out" }),
      ry: gsap.quickTo(f.g.rig, "rotationY", { duration: 0.9, ease: "power3.out" }),
    }));
    const moon = q(".hero-moon");
    const mx = gsap.quickTo(moon, "x", { duration: 1.6, ease: "power3.out" });
    const my = gsap.quickTo(moon, "y", { duration: 1.6, ease: "power3.out" });
    let frame = 0, last = null;
    hero.addEventListener("pointermove", (e) => {
      last = e;
      ripple(e);
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        const nx = last.clientX / innerWidth - 0.5, ny = last.clientY / innerHeight - 0.5;
        movers.forEach((m) => {
          const d = m.f.depth;
          m.x(nx * 46 * d); m.y(ny * 22 * d);
          m.ry(nx * 22 * d); m.rx(-ny * 12 * d);
          m.f.g.setLight(0.5 + nx * 0.9, 0.18 + ny * 0.5);
        });
        mx(nx * -22); my(ny * -12);
      });
    });
    hero.addEventListener("pointerleave", () => movers.forEach((m) => { m.x(0); m.y(0); m.rx(0); m.ry(0); }));
  }

  // fonts change line lengths: re-measure pinned sections once they arrive
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (window.ScrollTrigger) { ScrollTrigger.sort(); ScrollTrigger.refresh(); } });
})();
