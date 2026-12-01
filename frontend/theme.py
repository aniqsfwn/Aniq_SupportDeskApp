"""Animated riverside look. Colours live in .streamlit/config.toml."""

import base64
from html import escape

import streamlit as st

import accounts


def _uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


# One wave period, 1440 wide, so the tiles join without a seam.
def _wave(fill: str, flip: bool = False) -> str:
    path = ("M0 60 C240 100 480 20 720 60 C960 100 1200 20 1440 60 L1440 0 L0 0 Z" if flip else
            "M0 60 C240 20 480 100 720 60 C960 20 1200 100 1440 60 L1440 120 L0 120 Z")
    return _uri(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 120" preserveAspectRatio="none">'
                f'<path d="{path}" fill="{fill}"/></svg>')


_SCENE = _uri("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 400">
<style>
@keyframes bob{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-7px) rotate(2deg)}}
@keyframes sway{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(5deg)}}
@keyframes ripple{0%{transform:scale(.7);opacity:.6}100%{transform:scale(2.3);opacity:0}}
@keyframes flow{to{stroke-dashoffset:-40}}
.bob{animation:bob 5s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
.sway{animation:sway 4s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom center}
.ripple{animation:ripple 4s ease-out infinite;transform-box:fill-box;transform-origin:center}
.flow{stroke-dasharray:6 14;animation:flow 1.6s linear infinite;fill:none;stroke-linecap:round}
@media (prefers-reduced-motion: reduce){*{animation:none !important}}
</style>
<circle class="ripple" cx="410" cy="100" r="48" fill="none" stroke="#E2873B" stroke-width="2"/>
<circle class="ripple" style="animation-delay:2s" cx="410" cy="100" r="48" fill="none" stroke="#E2873B" stroke-width="2"/>
<circle cx="410" cy="100" r="48" fill="#E2873B"/>
<path d="M0 230 C 90 170, 170 182, 250 208 S 420 158, 560 196 L560 280 L0 280 Z" fill="#12392F"/>
<path d="M0 250 C 120 220, 220 232, 320 242 S 470 220, 560 236 L560 280 L0 280 Z" fill="#1B4D3E"/>
<rect x="0" y="264" width="560" height="136" fill="#0E4A57"/>
<line class="flow" x1="364" y1="284" x2="456" y2="284" stroke="#E2873B" stroke-width="4"/>
<line class="flow" x1="378" y1="300" x2="442" y2="300" stroke="#E2873B" stroke-width="3" style="animation-duration:2.2s"/>
<line class="flow" x1="392" y1="314" x2="428" y2="314" stroke="#E2873B" stroke-width="2" style="animation-duration:2.8s"/>
<path class="flow" d="M20 350 C 90 338, 150 362, 220 350" stroke="#5FB3B3" stroke-width="2.5" style="animation-duration:2.4s"/>
<path class="flow" d="M300 374 C 370 362, 430 386, 520 374" stroke="#5FB3B3" stroke-width="2.5" style="animation-duration:3s"/>
<path class="flow" d="M60 392 C 120 384, 170 400, 240 392" stroke="#3F8F96" stroke-width="2" style="animation-duration:3.4s"/>
<ellipse cx="256" cy="352" rx="84" ry="7" fill="#08303A" opacity=".7"/>
<g class="bob">
  <path d="M176 310 H336 L312 344 H200 Z" fill="#F2F6F4"/>
  <path d="M200 344 H312 L306 352 H206 Z" fill="#C9DEDB"/>
  <line x1="256" y1="310" x2="256" y2="212" stroke="#F2F6F4" stroke-width="4" stroke-linecap="round"/>
  <path d="M261 218 L261 304 L326 304 Z" fill="#E2873B"/>
  <path d="M251 232 L251 304 L200 304 Z" fill="#9FD3D0"/>
</g>
<g class="sway"><path d="M38 400 C 42 350, 36 310, 44 262" stroke="#4F7A4A" stroke-width="5" fill="none" stroke-linecap="round"/><rect x="38" y="254" width="12" height="34" rx="6" fill="#7A5230"/></g>
<g class="sway" style="animation-delay:-1.3s"><path d="M64 400 C 68 360, 60 330, 70 292" stroke="#5E8C57" stroke-width="4" fill="none" stroke-linecap="round"/><rect x="64" y="284" width="11" height="30" rx="5.5" fill="#8A6038"/></g>
<g class="sway" style="animation-delay:-2.4s"><path d="M18 400 C 20 370, 14 340, 22 310" stroke="#4F7A4A" stroke-width="4" fill="none" stroke-linecap="round"/></g>
<g class="sway" style="animation-delay:-.7s"><path d="M512 400 C 508 356, 516 316, 506 274" stroke="#4F7A4A" stroke-width="5" fill="none" stroke-linecap="round"/><rect x="500" y="266" width="12" height="34" rx="6" fill="#7A5230"/></g>
<g class="sway" style="animation-delay:-2s"><path d="M538 400 C 536 364, 542 336, 534 306" stroke="#5E8C57" stroke-width="4" fill="none" stroke-linecap="round"/></g>
</svg>""")

_LOGO = _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36" fill="none">'
             '<circle cx="18" cy="18" r="16.5" stroke="#E2873B" stroke-width="2"/>'
             '<path d="M6 17c3-3 6-3 9 0s6 3 9 0 4-2 6-2" stroke="#9FD3D0" stroke-width="2.5" stroke-linecap="round"/>'
             '<path d="M7 23c3-3 6-3 9 0s6 3 9 0" stroke="#5FB3B3" stroke-width="2.5" stroke-linecap="round"/></svg>')

_ARROW = _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#9FD3D0" '
              'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def _leaf(colour: str) -> str:
    return _uri(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M4 20C4 10 10 4 20 4c0 10-6 16-16 16z" '
                f'fill="{colour}"/><path d="M4 20L14 10" stroke="#0B2530" stroke-width="1.2"/></svg>')


_ICON = {
    "ok": _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="11" fill="#0E7C86"/>'
               '<path d="M7 12.5l3.5 3.5L17 9" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'),
    "bad": _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="11" fill="#E2873B"/>'
                '<path d="M12 7v6" stroke="#0B2530" stroke-width="2.4" stroke-linecap="round"/><circle cx="12" cy="16.5" r="1.4" fill="#0B2530"/></svg>'),
    "idle": _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="#7FA3A8" stroke-width="2"/>'
                 '<circle cx="12" cy="12" r="3" fill="#7FA3A8"/></svg>'),
}

_BOAT = _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 48"><path d="M4 32 H52 L44 44 H12 Z" fill="#E8F1EE"/>'
             '<line x1="28" y1="32" x2="28" y2="5" stroke="#E8F1EE" stroke-width="2.5"/><path d="M30 7 L30 30 L48 30 Z" fill="#FF7A2F"/>'
             '<path d="M26 12 L26 30 L12 30 Z" fill="#3FD0C6"/></svg>')

_STRIP = _uri('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="10" viewBox="0 0 240 10">'
              '<path d="M0 0H240V5C200 0 160 10 120 5C80 0 40 10 0 5Z" fill="#0E7C86"/></svg>')

_CSS = """
<style>
@keyframes rg-slide{from{background-position-x:0}to{background-position-x:-1440px}}
@keyframes rg-slide-back{from{background-position-x:0}to{background-position-x:1440px}}
@keyframes rg-twinkle{0%,100%{opacity:.15}50%{opacity:.95}}
@keyframes rg-up{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
@keyframes rg-float{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
@keyframes rg-strip{to{background-position-x:-240px}}
@keyframes rg-drift{from{transform:translateX(-40px) rotate(0deg)}to{transform:translateX(1500px) rotate(320deg)}}

.rg-up{animation:rg-up .8s cubic-bezier(.2,.7,.2,1) both}

/* ---- hero ---- */
.rg-hero{position:relative;overflow:hidden;background:#0B2530;color:#FFFFFF;border-radius:28px;padding:32px 40px 120px;font-family:Inter,system-ui,sans-serif}
.rg-hero-grid{position:relative;z-index:2;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:32px;align-items:center}
.rg-eyebrow{margin:0 0 14px !important;font-size:13px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#F2C38B}
.rg-hero h1{margin:0;padding:0;font-family:'Space Grotesk',Inter,sans-serif;font-size:clamp(34px,4.2vw,56px);line-height:1.04;letter-spacing:-.02em;color:#FFFFFF;font-weight:700}
.rg-lead{margin:16px 0 0 !important;max-width:560px;font-size:17px;line-height:1.6;color:#C9DEDB}
.rg-hero ol.rg-flow{list-style:none;margin:22px 0 0 !important;padding:0 !important;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.rg-hero ol.rg-flow li{display:flex;align-items:center;gap:8px;margin:0 !important;padding:0 !important;font-size:13px;font-weight:600;color:#0B2530}
.rg-step{padding:7px 12px;border-radius:999px;background:#DDEDEB;animation:rg-up .6s ease-out both}
.rg-step.rg-person{background:#F2C38B}
.rg-arrow{display:inline-block;width:14px;height:14px;background:url(__ARROW__) center/contain no-repeat}
.rg-scene{position:relative}
.rg-scene-art{width:100%;aspect-ratio:560/400;background:url(__SCENE__) center/contain no-repeat}
.rg-bubble{position:absolute;max-width:230px;padding:10px 14px;font-size:14px;line-height:1.45;box-shadow:0 18px 36px -18px rgba(0,0,0,.6);animation:rg-up .5s ease-out both,rg-float 4.5s ease-in-out infinite}
.rg-bubble.a{left:0;top:4%;background:#FFFFFF;color:#0B2530;border-radius:18px 18px 18px 4px;animation-delay:.9s,1.4s}
.rg-bubble.b{right:0;top:44%;background:#9FD3D0;color:#0B2530;font-weight:500;border-radius:18px 18px 4px 18px;animation-delay:2s,2.5s}
.rg-twinkle{position:absolute;border-radius:50%;background:#F2C38B;animation:rg-twinkle 3s ease-in-out infinite}
.rg-leaf{position:absolute;left:0;z-index:2;width:20px;height:20px;background:center/contain no-repeat;animation:rg-drift linear infinite}
.rg-leaf.o{background-image:url(__LEAF_O__)}.rg-leaf.t{background-image:url(__LEAF_T__)}.rg-leaf.s{background-image:url(__LEAF_S__)}
.rg-waves{position:absolute;left:0;right:0;bottom:0;height:130px;overflow:hidden;z-index:1}
.rg-w{position:absolute;left:0;right:0;background-repeat:repeat-x;background-size:1440px 100%;animation:rg-slide linear infinite}
.rg-w.back{animation-name:rg-slide-back}
.rg-w.deep{background-image:url(__W_DEEP__)}.rg-w.teal{background-image:url(__W_TEAL__);opacity:.75}
.rg-w.mist{background-image:url(__W_MIST__)}.rg-w.panel{background-image:url(__W_PANEL__)}

/* ---- sidebar brand ---- */
.rg-brand{display:flex;align-items:center;gap:12px;font-family:Inter,system-ui,sans-serif}
.rg-logo{flex:none;width:40px;height:40px;background:url(__LOGO__) center/contain no-repeat}
.rg-brand b{display:block;font-family:'Space Grotesk',Inter,sans-serif;font-size:19px;color:#FFFFFF}
.rg-brand span.rg-tag{display:block;font-size:13px;color:#B8D2CF}
.rg-strip{height:12px;margin-top:12px;border-radius:6px;background:url(__W_TEAL__) repeat-x;background-size:480px 12px;animation:rg-slide 12s linear infinite}

/* ---- live safeguards ---- */
.rg-guard{position:relative;overflow:hidden;background:#12394A;border-radius:22px;padding:20px 18px 70px;color:#FFFFFF;font-family:Inter,system-ui,sans-serif}
.rg-guard h3{margin:0 0 4px;padding:0;font-family:'Space Grotesk',Inter,sans-serif;font-size:19px;color:#FFFFFF}
.rg-guard .rg-sub{margin:0 0 14px !important;font-size:13px;line-height:1.5;color:#B8D2CF}
.rg-guard ul{list-style:none;margin:0 !important;padding:0 !important;display:flex;flex-direction:column;gap:12px}
.rg-guard li{display:flex;gap:10px;align-items:flex-start;margin:0 !important;padding:0 !important}
.rg-ic{flex:none;width:22px;height:22px;margin-top:1px;background:center/contain no-repeat}
.rg-ic.ok{background-image:url(__I_OK__)}.rg-ic.bad{background-image:url(__I_BAD__)}.rg-ic.idle{background-image:url(__I_IDLE__)}
.rg-guard .t{margin:0 !important;font-weight:600;font-size:14px;color:#FFFFFF}
.rg-guard .d{margin:2px 0 0 !important;font-size:13px;line-height:1.45;color:#B8D2CF}
.rg-guard .rg-waves{height:60px}

/* ---- white cards with a moving wave strip (keyed containers) ---- */
.st-key-ticket_card,.st-key-case_card{background:#FFFFFF;border-radius:24px;padding:30px 24px 24px;box-shadow:0 30px 60px -40px rgba(11,37,48,.45);position:relative;overflow:hidden}
.st-key-ticket_card::before,.st-key-case_card::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;background:url(__STRIP__) repeat-x;background-size:240px 10px;animation:rg-strip 6s linear infinite}
.st-key-case_card::before{animation-direction:reverse}

/* ---- compact hero (log-in page) ---- */
.rg-hero.rg-compact{padding:28px 32px 110px}
.rg-hero.rg-compact h1{font-size:clamp(30px,3.4vw,46px)}

/* ---- page band: chat and staff headers ---- */
.rg-band{position:relative;overflow:hidden;background:#0B2530;color:#FFFFFF;border-radius:24px;padding:22px 28px 58px;font-family:Inter,system-ui,sans-serif}
.rg-band .rg-eyebrow{margin:0 0 8px !important}
.rg-band h1{margin:0;padding:0;font-family:'Space Grotesk',Inter,sans-serif;font-size:clamp(26px,3vw,40px);line-height:1.08;letter-spacing:-.02em;color:#FFFFFF;font-weight:700}
.rg-band p.rg-sub{margin:8px 0 0 !important;color:#C9DEDB;font-size:15px;max-width:640px}
.rg-band .rg-waves{height:56px}
.rg-band .rg-boat{position:absolute;right:6%;bottom:20px;width:64px;height:54px;z-index:2;background:url(__BOAT__) center/contain no-repeat;animation:rg-boatbob 4.5s ease-in-out infinite,rg-sail 30s ease-in-out infinite}
@keyframes rg-boatbob{0%,100%{translate:0 0;rotate:-3deg}50%{translate:0 -5px;rotate:3deg}}
@keyframes rg-sail{0%,100%{right:4%}50%{right:40%}}
.rg-band .rg-pill{display:inline-flex;align-items:center;gap:8px;margin-top:12px;padding:6px 14px;border-radius:999px;background:rgba(255,122,47,.16);color:#FFB27A;font-size:13px;font-weight:600}
.rg-band .rg-pill.calm{background:rgba(63,208,198,.14);color:#9FD3D0}

/* ---- more white cards with a moving wave strip (keyed containers) ---- */
.st-key-login_card,.st-key-chat_card,.st-key-requests_card,.st-key-try_card,.st-key-try_result{background:#FFFFFF;border-radius:24px;padding:30px 24px 24px;box-shadow:0 30px 60px -40px rgba(11,37,48,.45);position:relative;overflow:hidden}
.st-key-login_card::before,.st-key-chat_card::before,.st-key-requests_card::before,.st-key-try_card::before,.st-key-try_result::before{content:"";position:absolute;left:0;right:0;top:0;height:10px;background:url(__STRIP__) repeat-x;background-size:240px 10px;animation:rg-strip 6s linear infinite}
[class*="st-key-pending_"]{background:#FFFFFF;border-radius:20px;padding:20px 22px;box-shadow:0 24px 50px -40px rgba(11,37,48,.5);border-left:6px solid #FF7A2F;animation:rg-up .6s cubic-bezier(.2,.7,.2,1) both}
[class*="st-key-metric_"]{background:#FFFFFF;border-radius:20px;padding:14px 18px;box-shadow:0 20px 40px -34px rgba(11,37,48,.5);animation:rg-up .7s cubic-bezier(.2,.7,.2,1) both}
.st-key-metric_today{animation-delay:.05s}.st-key-metric_yesterday{animation-delay:.12s}.st-key-metric_week{animation-delay:.19s}.st-key-metric_pending{animation-delay:.26s;border-left:6px solid #FF7A2F}

/* ---- request status rail (customer) ---- */
.rg-req{display:grid;gap:6px;padding:12px 0;border-top:1px solid #DCE7E3;font-family:Inter,system-ui,sans-serif}
.rg-req:first-of-type{border-top:0}
.rg-req .rg-req-top{display:flex;justify-content:space-between;gap:10px;align-items:center}
.rg-req b{font-size:14px;color:#0B2530;font-weight:600}
.rg-req small{color:#48636A;font-size:12px}
.rg-chip{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.rg-chip.replied,.rg-chip.sent{background:#DDF1E4;color:#14532D}
.rg-chip.pending,.rg-chip.failed{background:#FDF0E3;color:#7A3E0C}
.rg-chip.escalated{background:#E9E4F7;color:#3B2A7A}
.rg-rail{display:flex;align-items:center;gap:6px}
.rg-rail span{height:4px;flex:1;border-radius:4px;background:#DCE7E3}
.rg-rail span.on{background:#0E7C86}
.rg-rail span.now{background:#FF7A2F;animation:rg-pulse 1.6s ease-in-out infinite}
@keyframes rg-pulse{50%{opacity:.35}}

@media (max-width: 640px){
  .rg-hero{padding:24px 20px 110px;border-radius:22px}
  .rg-bubble{font-size:13px;max-width:58%;padding:8px 12px}
  .rg-bubble.a{top:0}
  .rg-bubble.b{top:30%}
}

@media (prefers-reduced-motion: reduce){
  .rg-hero,.rg-hero *,.rg-guard *,.rg-strip,.st-key-ticket_card::before,.st-key-case_card::before{animation:none !important}
}
</style>
"""

for _name, _value in {
    "__SCENE__": _SCENE, "__LOGO__": _LOGO, "__ARROW__": _ARROW, "__STRIP__": _STRIP,
    "__LEAF_O__": _leaf("#E2873B"), "__LEAF_T__": _leaf("#9FD3D0"), "__LEAF_S__": _leaf("#F2C38B"),
    "__W_DEEP__": _wave("#0E4A57"), "__W_TEAL__": _wave("#0E7C86"), "__W_MIST__": _wave("#F2F6F4"),
    "__W_PANEL__": _wave("#0E4A57"),
    "__BOAT__": _BOAT,
    "__I_OK__": _ICON["ok"], "__I_BAD__": _ICON["bad"], "__I_IDLE__": _ICON["idle"],
}.items():
    _CSS = _CSS.replace(_name, f'"{_value}"')

STEPS = ["Check input", "Hide personal data", "Triage", "Choose route", "Chat or e-mail", "Quality check", "Staff approval"]


def _waves(layers) -> str:
    """Layered waves that slide sideways forever. layers: (kind, bottom px, height px, seconds, back)."""
    rows = "".join(
        f'<div class="rg-w {kind}{" back" if back else ""}" '
        f'style="bottom:{bottom}px;height:{height}px;animation-duration:{seconds}s"></div>'
        for kind, bottom, height, seconds, back in layers)
    return f'<div class="rg-waves" aria-hidden="true">{rows}</div>'


def style():
    """Animations and card styles. Call once, right after st.set_page_config."""
    st.html(_CSS)


def hero(eyebrow="Riverside Gadgets · Support desk", title="Customer ticket support desk",
         lead="A LangGraph agent triages each ticket, drafts a reply from order and policy facts, and pauses for a person when the case is risky.",
         steps_on=True, compact=False):
    sparkles = "".join(
        f'<span class="rg-twinkle" aria-hidden="true" style="top:{6 + (i * 37) % 44}%;left:{2 + (i * 53) % 96}%;'
        f'width:{2 + i % 3}px;height:{2 + i % 3}px;animation-delay:-{i * 0.7:.1f}s"></span>'
        for i in range(14))
    leaves = "".join(
        f'<span class="rg-leaf {kind}" aria-hidden="true" style="top:{top};animation-duration:{dur}s;animation-delay:{delay}s"></span>'
        for kind, top, dur, delay in [("o", "74%", 26, 0), ("t", "82%", 34, -12), ("s", "78%", 40, -22)])
    arrow = '<span class="rg-arrow" aria-hidden="true"></span>'
    steps = "".join(
        f'<li><span class="rg-step{" rg-person" if name == "Human review" else ""}" '
        f'style="animation-delay:{0.35 + i * 0.08:.2f}s">{escape(name)}</span>'
        f'{arrow if i < len(STEPS) - 1 else ""}</li>'
        for i, name in enumerate(STEPS))
    flow = f'<ol class="rg-flow" aria-label="Steps the agent follows">{steps}</ol>' if steps_on else ""
    st.html(f"""
<section class="rg-hero{' rg-compact' if compact else ''}" aria-label="{escape(title)}">
  {sparkles}
  <div class="rg-hero-grid">
    <div>
      <p class="rg-eyebrow rg-up">{escape(eyebrow)}</p>
      <h1 class="rg-up" style="animation-delay:.08s">{escape(title)}</h1>
      <p class="rg-lead rg-up" style="animation-delay:.16s">{escape(lead)}</p>
      {flow}
    </div>
    <div class="rg-scene rg-up" style="animation-delay:.2s">
      <div class="rg-scene-art" role="img" aria-label="A small boat with an orange sail drifting on a river at dusk, reeds swaying on the banks"></div>
      <div class="rg-bubble a">Where is order RG-1003?</div>
      <div class="rg-bubble b">Shipped and on its way. Tracking MYPOST-55821.</div>
    </div>
  </div>
  {leaves}
  {_waves([("deep", 44, 100, 30, False), ("teal", 18, 92, 21, True), ("mist", 0, 70, 15, False)])}
</section>""")


def sidebar_brand():
    st.html("""
<div class="rg-brand"><span class="rg-logo" aria-hidden="true"></span><div><b>Riverside Gadgets</b><span class="rg-tag">Support desk agent</span></div></div>
<div class="rg-strip" aria-hidden="true"></div>""")


def safeguards(https: bool, signed_in: bool):
    """Dark panel listing the log-in protections, with their real limits from accounts.py."""
    items = [
        ("ok" if https else "bad", "Encrypted connection",
         "Passwords travel over HTTPS." if https else
         "This page is on plain HTTP. Start the app with HTTPS before real customers use it."),
        ("ok", "E-mail format check", "Every e-mail is checked before a code or link is sent."),
        ("ok", "Password length", f"{accounts.MIN_PASSWORD} to {accounts.MAX_PASSWORD} characters, with an eye button to check what you typed."),
        ("ok", "Wrong-password lock", f"{accounts.LOGIN_LIMIT} wrong passwords in 1 minute lock that e-mail for {accounts.LOCK_MINUTES} minutes."),
        ("ok", "Reset links", f"Work once, expire after {accounts.RESET_MINUTES} minutes, at most {accounts.RESET_LIMIT} a day."),
        ("ok", "Private numbers masked", "IC numbers, card numbers and passwords are removed before the AI reads a ticket."),
        ("ok" if signed_in else "idle", "Session clean-up",
         "Logging out or 15 idle minutes wipes this session." if signed_in else
         "Nothing from a logged-out session stays on screen."),
    ]
    rows = "".join(
        f'<li><span class="rg-ic {status}" aria-hidden="true"></span>'
        f'<div><p class="t">{escape(title)}</p><p class="d">{escape(detail)}</p></div></li>'
        for status, title, detail in items)
    st.html(f"""
<div class="rg-guard" role="region" aria-label="Live safeguards">
  <h3>Live safeguards</h3>
  <p class="rg-sub">The rules this sign-in follows, checked on every page load.</p>
  <ul>{rows}</ul>
  {_waves([("panel", 14, 50, 18, False), ("teal", 0, 40, 11, True)])}
</div>""")


def band(eyebrow: str, title: str, sub: str = "", pill: str = "", calm: bool = False):
    """A compact animated river header for the chat and staff pages: waves slide, a boat sails along."""
    pill_html = f'<span class="rg-pill{" calm" if calm else ""}">{escape(pill)}</span>' if pill else ""
    sub_html = f'<p class="rg-sub">{escape(sub)}</p>' if sub else ""
    st.html(f"""
<section class="rg-band" aria-label="{escape(title)}">
  <p class="rg-eyebrow rg-up">{escape(eyebrow)}</p>
  <h1 class="rg-up" style="animation-delay:.06s">{escape(title)}</h1>
  {sub_html}{pill_html}
  <span class="rg-boat" aria-hidden="true"></span>
  {_waves([("deep", 18, 44, 24, False), ("teal", 0, 36, 15, True)])}
</section>""")


STATUS_LABELS = {"replied": "Answered in chat", "sent": "E-mail sent", "pending": "With our team",
                 "followup": "Acknowledged", "failed": "With our team", "escalated": "With a team lead"}


def requests_list(items: list):
    """A customer's own requests, each with a three-step rail: received, with the team, answered."""
    if not items:
        st.html('<p style="margin:0;color:#48636A;font-family:Inter,system-ui,sans-serif;font-size:14px">'
                'No requests yet. Ask anything in the chat.</p>')
        return
    rows = []
    for c in items:
        step = 3 if c["status"] in ("replied", "sent") else 2
        rail = "".join(f'<span class="{"on" if i < step else ""}{" now" if i == step - 1 and step < 3 else ""}"></span>'
                       for i in range(3))
        when = c["created_at"].astimezone().strftime("%Y-%m-%d %H:%M")
        title = escape((c.get("summary") or c.get("ticket") or "Request")[:80])
        rows.append(f'<div class="rg-req"><div class="rg-req-top"><b>{title}</b>'
                    f'<span class="rg-chip {c["status"]}">{STATUS_LABELS.get(c["status"], c["status"])}</span></div>'
                    f'<div class="rg-rail" aria-hidden="true">{rail}</div><small>{when}</small></div>')
    st.html("".join(rows))
