/* Riverside Gadgets: shared motion (smooth scroll, nav, buttons, page transition). */
(function () {
  "use strict";
  const RG = (window.RG = window.RG || {});
  const root = document.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const hasGsap = typeof window.gsap !== "undefined";
  Object.assign(RG, { reduce, fine, hasGsap });
  root.classList.add("js");
  if (reduce) root.classList.add("reduce-motion");
  if (hasGsap && window.ScrollTrigger) gsap.registerPlugin(ScrollTrigger);

  // ---------- support desk link (the Streamlit app) ----------
  const supportUrl = (document.querySelector('meta[name="rg-support-url"]') || {}).content;
  if (supportUrl) document.querySelectorAll("[data-support]").forEach((a) => (a.href = supportUrl));

  // ---------- smooth scroll ----------
  let lenis = null;
  if (hasGsap && window.Lenis && window.ScrollTrigger && !reduce && fine) {
    lenis = new Lenis({ lerp: 0.11, wheelMultiplier: 0.95 });
    lenis.on("scroll", ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  RG.lenis = lenis;
  RG.scrollTo = function (target) {
    const el = typeof target === "string" ? document.querySelector(target) : target;
    if (!el) return;
    if (lenis) lenis.scrollTo(el, { offset: el.id === "top" ? 0 : -64, duration: 1.3 });
    else el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  };

  // ---------- navigation ----------
  const nav = document.querySelector("[data-nav]");
  const menu = document.getElementById("mobile-menu");
  const toggle = document.querySelector(".nav-toggle");
  let menuOpen = false;

  function setMenu(open) {
    if (!menu || !toggle || open === menuOpen) return;
    menuOpen = open;
    toggle.setAttribute("aria-expanded", String(open));
    toggle.querySelector(".nav-toggle-label").textContent = open ? "Close" : "Menu";
    root.classList.toggle("menu-open", open);
    if (lenis) open ? lenis.stop() : lenis.start();
    if (open) {
      menu.hidden = false;
      if (hasGsap && !reduce) {
        gsap.fromTo(menu, { clipPath: "circle(0% at calc(100% - 44px) 36px)" }, { clipPath: "circle(150% at calc(100% - 44px) 36px)", duration: 0.7, ease: "power3.inOut" });
        gsap.from(menu.querySelectorAll(".mm-link"), { yPercent: 110, opacity: 0, stagger: 0.06, duration: 0.6, delay: 0.18, ease: "power3.out" });
      }
      const first = menu.querySelector("a");
      first && first.focus();
      document.addEventListener("keydown", onMenuKey);
    } else {
      document.removeEventListener("keydown", onMenuKey);
      const done = () => { menu.hidden = true; };
      if (hasGsap && !reduce) gsap.to(menu, { clipPath: "circle(0% at calc(100% - 44px) 36px)", duration: 0.5, ease: "power3.inOut", onComplete: done });
      else done();
      toggle.focus();
    }
  }
  function onMenuKey(e) { if (e.key === "Escape") setMenu(false); }
  if (toggle) toggle.addEventListener("click", () => setMenu(!menuOpen));

  // Hide on the way down, show on the way up, solid background once the page moves.
  if (nav) {
    let last = 0;
    const onScroll = (y) => {
      nav.classList.toggle("is-scrolled", y > 30);
      const down = y > last + 2 && y > 240;
      const up = y < last - 2;
      if (down && !menuOpen && !nav.contains(document.activeElement)) nav.classList.add("is-hidden");
      else if (up || y < 240) nav.classList.remove("is-hidden");
      last = y;
    };
    if (lenis) lenis.on("scroll", (l) => onScroll(l.scroll));
    else addEventListener("scroll", () => onScroll(scrollY), { passive: true });
    onScroll(scrollY);
  }

  // Active section indicator: a small wave that slides under the current link.
  const links = Array.from(document.querySelectorAll("[data-nav-link]"));
  const indicator = document.querySelector(".nav-indicator");
  function moveIndicator(link) {
    if (!indicator) return;
    if (!link) { indicator.style.opacity = "0"; return; }
    indicator.style.opacity = "1";
    indicator.style.transform = `translateX(${link.offsetLeft}px)`;
    indicator.style.width = link.offsetWidth + "px";
  }
  if (links.length && "IntersectionObserver" in window) {
    const byId = new Map(links.map((l) => [l.getAttribute("href").slice(1), l]));
    const seen = new Map();
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => seen.set(en.target.id, en.isIntersecting));
      let active = null;
      for (const [id, link] of byId) if (seen.get(id)) active = link;
      links.forEach((l) => l.classList.toggle("is-active", l === active));
      links.forEach((l) => (l === active ? l.setAttribute("aria-current", "true") : l.removeAttribute("aria-current")));
      moveIndicator(active);
    }, { rootMargin: "-45% 0px -50% 0px" });
    byId.forEach((_, id) => { const s = document.getElementById(id); s && io.observe(s); });
    addEventListener("resize", () => moveIndicator(links.find((l) => l.classList.contains("is-active"))));
  }

  // In-page anchors go through the smooth scroller and move focus for keyboard users.
  document.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const id = a.getAttribute("href");
    if (id.length < 2) return;
    const el = document.querySelector(id);
    if (!el) return;
    e.preventDefault();
    setMenu(false);
    RG.scrollTo(el);
    history.replaceState(null, "", id);
    if (!el.hasAttribute("tabindex")) el.setAttribute("tabindex", "-1");
    el.focus({ preventScroll: true });
  });

  // ---------- magnetic buttons + press ripple ----------
  RG.magnetic = function (scope) {
    if (!hasGsap || reduce || !fine) return;
    (scope || document).querySelectorAll(".magnetic").forEach((el) => {
      if (el._magnetic) return;
      el._magnetic = true;
      const pull = parseFloat(el.dataset.pull || "0.32");
      const label = el.querySelector(".btn-label");
      const ease = { duration: 0.7, ease: "elastic.out(1, 0.45)" };
      const x = gsap.quickTo(el, "x", ease), y = gsap.quickTo(el, "y", ease);
      const lx = label && gsap.quickTo(label, "x", { duration: 0.45, ease: "power3.out" });
      const ly = label && gsap.quickTo(label, "y", { duration: 0.45, ease: "power3.out" });
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
        x(dx * pull); y(dy * pull);
        if (label) { lx(dx * pull * 0.45); ly(dy * pull * 0.45); }
      });
      el.addEventListener("pointerleave", () => { x(0); y(0); if (label) { lx(0); ly(0); } });
    });
  };
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn");
    if (!b || reduce) return;
    const r = b.getBoundingClientRect();
    const s = document.createElement("span");
    s.className = "btn-ripple";
    s.style.left = e.clientX - r.left + "px";
    s.style.top = e.clientY - r.top + "px";
    b.appendChild(s);
    s.addEventListener("animationend", () => s.remove());
  });

  // ---------- liquid page transition ----------
  const curtain = document.querySelector(".curtain");
  function leave(href) {
    if (!hasGsap || reduce || !curtain) { location.href = href; return; }
    try { sessionStorage.setItem("rg-enter", "1"); } catch (err) { /* private mode: no enter animation */ }
    curtain.hidden = false;
    gsap.fromTo(curtain, { yPercent: 100 }, { yPercent: 0, duration: 0.8, ease: "power3.inOut", onComplete: () => { location.href = href; } });
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-transition]");
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    setMenu(false);
    leave(a.href);
  });
  RG.leave = leave;
  if (curtain) {
    let entering = false;
    try { entering = !!sessionStorage.getItem("rg-enter"); sessionStorage.removeItem("rg-enter"); } catch (err) { /* ignore */ }
    RG.entering = entering && hasGsap && !reduce;
    if (RG.entering) {
      curtain.hidden = false;
      gsap.set(curtain, { yPercent: 0 });
      root.classList.remove("is-entering");
      gsap.to(curtain, { yPercent: -100, duration: 0.9, ease: "power3.inOut", delay: 0.08, onComplete: () => { curtain.hidden = true; } });
    } else {
      root.classList.remove("is-entering");
    }
    addEventListener("pageshow", (e) => { if (e.persisted) { curtain.hidden = true; root.classList.remove("is-entering"); } });
  }

  // ---------- pause ambient loops offscreen ----------
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => en.target.classList.toggle("is-offscreen", !en.isIntersecting)), { rootMargin: "120px" });
    document.querySelectorAll("[data-pause]").forEach((el) => io.observe(el));
  }

  // ---------- split text into characters (for kinetic type) ----------
  RG.split = function (el) {
    if (el._split) return el._split;
    const text = el.textContent.replace(/\s+/g, " ").trim();
    el.setAttribute("aria-label", text);
    const lines = el.querySelectorAll(".line");
    const chars = [];
    const build = (container, str) => {
      container.textContent = "";
      str.split(" ").forEach((word, wi, words) => {
        const w = document.createElement("span");
        w.className = "word";
        w.setAttribute("aria-hidden", "true");
        for (const ch of word) {
          const c = document.createElement("span");
          c.className = "char";
          c.textContent = ch;
          w.appendChild(c);
          chars.push(c);
        }
        container.appendChild(w);
        if (wi < words.length - 1) container.appendChild(document.createTextNode(" "));
      });
    };
    if (lines.length) lines.forEach((ln) => build(ln, ln.textContent.trim()));
    else build(el, text);
    el._split = chars;
    return chars;
  };

  // ---------- price counter ----------
  RG.countTo = function (el, value) {
    if (!el) return;
    const from = parseFloat(el.dataset.value || value);
    el.dataset.value = value;
    if (!hasGsap || reduce || from === value) { el.textContent = "RM" + value; return; }
    const o = { v: from };
    gsap.to(o, { v: value, duration: 0.6, ease: "power2.out", onUpdate: () => { el.textContent = "RM" + Math.round(o.v); } });
  };

  document.addEventListener("DOMContentLoaded", () => RG.magnetic());
  if (document.readyState !== "loading") RG.magnetic();
})();
