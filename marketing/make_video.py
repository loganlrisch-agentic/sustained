#!/usr/bin/env python3
"""Render a "Can you climb it?" vertical promo video for Instagram Reels and TikTok.

1080x1920, 30 fps, about 20 seconds: hook, one question with a 10-second
countdown, the reveal (with the app's "Sustained" stamp), a short explanation,
and an end card. The background is that day's mountain from the app.

Usage:
  python3 marketing/make_video.py SPEC.json OUT.mp4            # full render
  python3 marketing/make_video.py SPEC.json OUT_DIR --stills   # key frames only

Needs: the app served at APP_URL (python3 -m http.server 8765 from site/),
Chrome, ffmpeg, numpy, and the app's fonts in FONT_DIR (npm i @fontsource/
atkinson-hyperlegible @fontsource/barlow-condensed @fontsource/caveat).
"""
import asyncio, base64, html, json, os, subprocess, sys, wave
import numpy as np
from playwright.async_api import async_playwright

W, H, FPS, DUR = 1080, 1920, 30, 20.0
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.environ.get("FONT_DIR", "/home/claude/promo-fonts/node_modules/@fontsource")
APP_URL = os.environ.get("APP_URL", "http://127.0.0.1:8765/index.html?debug")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
ICON = os.path.join(HERE, "..", "app/ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png")
LET = "ABCDE"

# Scene placement: the app's 360x220 scene, scaled so the summit sits at center.
SC = 3.8
SUMMIT_X = 230  # TRAIL[10] in the app
OFF_Y = H - 220 * SC


def scene_offset(S):
    """Left edge of the scaled scene: summit as central as possible, the sun or
    moon fully in frame, and no gap at either edge."""
    lo, hi = W - 360 * SC, 0.0
    if not S.get("noOrb"):
        ox = (S.get("orbAt") or [296, 50])[0]
        r = 14 if S.get("crescent") else (S.get("orbR") or (13 if S.get("moon") else 17)) + 11
        lo, hi = max(lo, 12 - (ox - r) * SC), min(hi, W - 12 - (ox + r) * SC)
    want = W / 2 - SUMMIT_X * SC
    return want if lo > hi else min(hi, max(lo, want))

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:AH;font-weight:400;src:url(%FONT%/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-400-normal.woff2)}
@font-face{font-family:AH;font-weight:700;src:url(%FONT%/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-700-normal.woff2)}
@font-face{font-family:BC;font-weight:700;src:url(%FONT%/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2)}
@font-face{font-family:CV;font-weight:700;src:url(%FONT%/caveat/files/caveat-latin-700-normal.woff2)}
*{box-sizing:border-box}
html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:var(--sky)}
body{font-family:AH,sans-serif;color:#141A33;-webkit-font-smoothing:antialiased}
#stage{position:absolute;inset:0;overflow:hidden;background:var(--sky)}
#sky{position:absolute;inset:0}
#sky i{position:absolute;border-radius:50%;background:#fff}
#sky .cl{position:absolute;height:64px;border-radius:40px;background:#fff;opacity:.92}
#sky .cl:before,#sky .cl:after{content:"";position:absolute;background:#fff;border-radius:50%}
#sky .cl:before{width:96px;height:96px;left:34px;top:-46px}
#sky .cl:after{width:70px;height:70px;left:104px;top:-28px}
#scn{position:absolute;left:%OFFX%px;top:%OFFY%px;width:%SW%px;height:%SH%px;transform-origin:%ORX%px 100%}
#scn svg{position:absolute;inset:0;width:100%;height:100%;display:block}
#burst{position:absolute;inset:0;pointer-events:none}
#burst b{position:absolute;width:18px;height:18px;border-radius:4px}
#hook{position:absolute;left:60px;right:60px;top:290px;text-align:center;color:var(--ink)}
.kick{font:700 40px/1 BC;letter-spacing:.16em;text-transform:uppercase;color:var(--acc)}
#hook h1{font:700 156px/.92 BC;margin:22px 0 30px;letter-spacing:-.005em;transform-origin:50% 60%}
#hook p{font:700 48px/1.25 AH;margin:0}
#top{position:absolute;left:62px;right:62px;top:168px;height:156px;display:flex;align-items:center;justify-content:space-between;color:var(--ink)}
#top .t1{font:700 34px/1 BC;letter-spacing:.14em;text-transform:uppercase;color:var(--acc)}
#top .t2{font:700 80px/1 BC;margin-top:10px}
#ring{position:relative;width:150px;height:150px;flex:none}
#ring svg{position:absolute;inset:0;transform:rotate(-90deg)}
#ring b{position:absolute;inset:0;display:grid;place-items:center;font:700 78px/1 BC;color:var(--ink);padding-top:4px}
#card{position:absolute;left:54px;width:912px;top:352px;background:#fff;border-radius:36px;box-shadow:0 10px 0 rgba(0,0,0,.2),0 30px 70px rgba(0,0,0,.3)}
#qv{padding:44px 44px 42px}
.stim{font:400 41px/1.42 AH;margin:0;text-wrap:pretty}
.stem{font:700 41px/1.35 AH;margin:26px 0 24px;text-wrap:balance}
.chs{display:grid;gap:16px}
.ch{position:relative;display:flex;gap:20px;align-items:flex-start;border:3px solid #DFE2EB;border-radius:24px;padding:17px 22px 17px 18px;font:400 36px/1.3 AH;box-shadow:0 5px 0 #DFE2EB;background:#fff}
.bub{flex:none;width:58px;height:58px;border-radius:50%;border:3px solid #141A33;display:grid;place-items:center;font:700 31px/1 AH;margin-top:-5px}
.ch.right{border-color:#2A52EC;background:#E6ECFF;box-shadow:0 5px 0 #1A37AE}
.ch.right .bub{background:#2A52EC;border-color:#2A52EC;color:#fff}
.tag{position:absolute;right:18px;top:-22px;font:700 28px/1 BC;letter-spacing:.12em;color:#fff;background:#E0392F;border-radius:999px;padding:9px 18px 7px;opacity:0}
.stamp{position:absolute;right:22px;top:-98px;padding:13px 22px 9px;border:5px solid #2A52EC;outline:3px solid #2A52EC;outline-offset:5px;border-radius:10px;background:#fff;font:700 54px/1 BC;letter-spacing:.07em;text-transform:uppercase;color:#2A52EC;opacity:0;z-index:4}
#ev{position:absolute;inset:0;padding:42px 44px 40px;opacity:0;display:flex;flex-direction:column;justify-content:center}
#ev .ah{display:flex;align-items:baseline;gap:18px;margin:0 0 20px}
#ev .ah span{font:700 40px/1 BC;letter-spacing:.14em;text-transform:uppercase;color:#575E78}
#ev .ah b{font:700 120px/.8 BC;color:#2A52EC}
#ev h4{font:700 34px/1 BC;letter-spacing:.12em;text-transform:uppercase;margin:30px 0 10px;color:#2A52EC}
#ev .ch{font-size:34px;padding:14px 20px 14px 16px}
#ev .ch.trap{border-color:#E0392F;background:#FDE8E5;box-shadow:0 5px 0 #A7231B}
#ev .ch.trap .bub{border-color:#E0392F;color:#E0392F}
#ev h4.r{color:#E0392F}
#ev p{font:400 38px/1.4 AH;margin:0;text-wrap:pretty}
.take{margin-top:30px;background:#FFF5BF;border:3px dashed #141A33;border-radius:24px;padding:18px 26px 22px}
.take span{font:700 46px/1 CV;color:#141A33}
.take p{font:700 40px/1.3 AH!important;margin:6px 0 0!important}
#end{position:absolute;left:60px;right:60px;top:196px;text-align:center;color:var(--ink)}
#end img{width:200px;height:200px;border-radius:46px;box-shadow:0 14px 34px rgba(0,0,0,.4);display:block;margin:0 auto}
#end h2{font:700 132px/.92 BC;margin:34px 0 20px}
#end .l1{font:700 48px/1.25 AH}
#end .l2{font:400 38px/1.4 AH;margin:20px auto 0;max-width:880px}
#end .pill{display:inline-block;margin-top:42px;background:var(--btn);color:var(--btnInk);font:700 40px/1 AH;padding:26px 44px;border-radius:999px;box-shadow:0 8px 0 rgba(0,0,0,.28)}
#fine{margin:34px auto 0;max-width:820px;font:400 23px/1.35 AH;color:var(--ink);opacity:0}
</style></head><body><div id="stage" style="%VARS%">
<div id="sky">%SKY%</div>
<div id="scn"><div id="s0">%SVG0%</div><div id="s1">%SVG1%</div><div id="s2">%SVG2%</div></div>
<div id="burst">%BURST%</div>
<div id="hook"><div class="kick">The Daily Climb</div><h1>Can you<br>climb it?</h1><p>One LSAT question.<br>Ten seconds.</p></div>
<div id="top"><div><div class="t1">The Daily Climb · Camp %CAMP%</div><div class="t2">Can you climb it?</div></div>
<div id="ring"><svg viewBox="0 0 150 150"><circle cx="75" cy="75" r="64" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="12"/><circle id="arc" cx="75" cy="75" r="64" fill="none" stroke="var(--acc)" stroke-width="12" stroke-linecap="round" stroke-dasharray="402.1" stroke-dashoffset="0"/></svg><b id="num">10</b></div></div>
<div id="card"><div id="qv"><p class="stim">%STIM%</p><p class="stem">%STEM%</p><div class="chs">%CHOICES%</div></div>
<div id="ev"><div class="ah"><span>The answer</span><b>%ANSL%</b></div>
<div class="ch right"><span class="bub">%ANSL%</span><span>%ANSTEXT%</span></div>
<h4>Why it’s right</h4><p>%WHY%</p><h4 class="r">The trap</h4><div class="ch trap"><span class="bub">%TRAPL%</span><span>%TRAPTEXT%</span></div><p style="margin-top:14px">%TRAPWHY%</p>
<div class="take"><span>Takeaway</span><p>%TAKE%</p></div></div></div>
<div id="end"><img src="data:image/png;base64,%ICON%" alt=""><h2>SustainedPrep</h2><div class="l1">LSAT prep that keeps your attention.</div>
<div class="l2">A new climb every day: 10 questions that get harder. One miss and you’re off the mountain.</div><div class="pill">Coming soon to the App Store</div><div id="fine">LSAT® is a registered trademark of the Law School Admission Council, which is not affiliated with and does not endorse SustainedPrep.</div></div>
</div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const ANS=%ANS%,TRAP=%TRAP%,C=402.1,HOT='%HOT%',ACC=getComputedStyle($('#stage')).getPropertyValue('--acc');
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),seg=(t,a,b)=>cl((t-a)/(b-a));
const eo=x=>1-Math.pow(1-x,3),eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,back=x=>{const c1=1.9,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);};
const stars=$$('#sky i'),clouds=$$('#sky .cl'),bits=$$('#burst b'),chs=$$('#qv .ch');
function frame(t){
  const z=1.07-.07*eo(seg(t,0,1.5));$('#scn').style.transform=`scale(${z})`;
  const a=seg(t,12.25,12.6),b=seg(t,17.45,17.8);
  $('#s0').style.opacity=1-a;$('#s1').style.opacity=a*(1-b);$('#s2').style.opacity=b;
  stars.forEach((s,i)=>{s.style.opacity=(.35+.45*(.5+.5*Math.sin(t*(1.3+i%5*.37)+i*1.7))).toFixed(3);});
  clouds.forEach((c,i)=>{c.style.transform=`translateX(${(t*(9+i*5))%1400-200}px)`;});
  // hook
  const ho=1-seg(t,1.5,1.9),hk=seg(t,.1,.55);
  $('#hook .kick').style.opacity=seg(t,.3,.6)*ho;
  $('#hook h1').style.opacity=Math.min(1,hk*4)*ho;$('#hook h1').style.transform=`scale(${.5+.5*back(hk)})`;
  const hp=seg(t,.7,1.05);$('#hook p').style.opacity=hp*ho;$('#hook p').style.transform=`translateY(${36*(1-eo(hp))}px)`;
  // card in / out
  const ci=eo(seg(t,1.45,2.05)),co=eio(seg(t,17.1,17.6));
  $('#card').style.transform=`translateY(${(1-ci)*1780+co*1800}px)`;
  $('#top').style.opacity=seg(t,1.75,2.15)*(1-seg(t,17.0,17.35));
  // countdown 10 -> 0 between 2s and 12s
  const rem=cl(12-t,0,10);$('#arc').style.strokeDashoffset=(C*(1-rem/10)).toFixed(2);
  const n=t<12?Math.ceil(rem-1e-6):0,hot=t>=9&&t<12.6;$('#num').textContent=n;
  $('#arc').style.stroke=hot?HOT:ACC;$('#num').style.color=hot?HOT:'';
  const ph=t>=9&&t<12?(t-Math.floor(t)):1;$('#ring').style.transform=`scale(${1+.12*Math.max(0,1-ph*4)})`;
  $('#ring').style.opacity=1-seg(t,12.5,12.9);
  // reveal at 12s
  const rv=t>=12;chs.forEach((c,i)=>{c.classList.toggle('right',rv&&i===ANS);
    c.style.opacity=i===ANS?1:1-(i===TRAP?.22:.62)*seg(t,12,12.3);
    c.style.transform=i===ANS&&rv?`scale(${1+.035*Math.sin(Math.PI*seg(t,12,12.3))})`:'';});
  const tg=$('.tag');if(tg){const k=seg(t,12.45,12.75);tg.style.opacity=k;tg.style.transform=`scale(${.6+.4*back(k)})`;}
  const st=$('.stamp'),sk=seg(t,12.12,12.42);st.style.opacity=sk>0?1:0;st.style.transform=`rotate(-8deg) scale(${1.9-.9*eo(sk)})`;
  // explanation
  const ex=eo(seg(t,14.3,14.75));$('#qv').style.opacity=1-ex;$('#ev').style.opacity=ex;$('#ev').style.transform=`translateY(${(1-ex)*30}px)`;
  // summit burst
  const bt=t-17.75;bits.forEach(e=>{if(bt<0||bt>1.5){e.style.opacity=0;return;}const vx=+e.dataset.vx,vy=+e.dataset.vy;
    e.style.opacity=(1-seg(bt,.9,1.5)).toFixed(3);e.style.transform=`translate(${vx*bt}px,${vy*bt+620*bt*bt}px) rotate(${bt*+e.dataset.r}deg)`;});
  // end card
  const st0=17.6;[['#end img',0],['#end h2',.12],['#end .l1',.26],['#end .l2',.4],['#end .pill',.55]].forEach(([s,d])=>{const k=seg(t,st0+d,st0+d+.4);const e=$(s);e.style.opacity=k;e.style.transform=`translateY(${(1-eo(k))*40}px) scale(${s==='#end img'?.7+.3*back(k):1})`;});
  $('#fine').style.opacity=.8*seg(t,18.3,18.7);
}
window.frame=frame;
</script></body></html>"""


def esc(s):
    return html.escape(s, quote=False)


async def build_page(pg, spec):
    await pg.goto(APP_URL)
    await pg.wait_for_function("window.__t && window.__t.SCENES && window.__t.SCENES.length")
    camp = int(spec.get("camp", 7))
    info = await pg.evaluate(
        """([day,camp])=>{const L=__t.SCENES,n=L.length,t=Date.parse(day+'T12:00:00Z');
        const S=L[((Math.floor(t/864e5)%n)+n)%n];
        return {S, a:__t.sceneSVG(S,camp-1), b:__t.sceneSVG(S,camp), c:__t.sceneSVG(S,10,{won:true})};}""",
        [spec["date"], camp])
    S = info["S"]
    off_x = scene_offset(S)
    rng = np.random.default_rng(7)
    sky = ""
    if S.get("stars") or S.get("aurora") or S.get("moon"):
        for _ in range(80):
            x, y, r = rng.uniform(0, W), rng.uniform(40, OFF_Y + 120), rng.choice([3, 3, 4, 5, 6])
            sky += f'<i style="left:{x:.0f}px;top:{y:.0f}px;width:{r}px;height:{r}px"></i>'
    elif S.get("clouds"):
        for i, (y, w) in enumerate([(140, 230), (560, 300), (930, 250)]):
            sky += f'<div class="cl" style="top:{y}px;width:{w}px;left:0"></div>'
    colors = [S["acc"], S["hot"], "#ffffff", S.get("trail", S["acc"]), S["btn"]]
    sx, sy = off_x + SUMMIT_X * SC, OFF_Y + 33 * SC - 30
    burst = ""
    for i in range(34):
        ang = rng.uniform(-np.pi * 0.95, -np.pi * 0.05)
        sp = rng.uniform(380, 900)
        burst += (f'<b style="left:{sx:.0f}px;top:{sy:.0f}px;background:{colors[i % 5]}" '
                  f'data-vx="{np.cos(ang) * sp:.0f}" data-vy="{np.sin(ang) * sp:.0f}" data-r="{rng.uniform(-720, 720):.0f}"></b>')
    chs = ""
    for i, c in enumerate(spec["choices"]):
        extra = '<span class="stamp">Sustained</span>' if i == spec["ans"] else ""
        extra += '<span class="tag">TRAP</span>' if i == spec.get("trap") else ""
        chs += f'<div class="ch"><span class="bub">{LET[i]}</span><span>{esc(c)}</span>{extra}</div>'
    vars_ = ";".join(f"--{k}:{S[k]}" for k in ("sky", "fg", "ink", "hot", "btn", "btnInk", "acc"))
    with open(ICON, "rb") as f:
        icon = base64.b64encode(f.read()).decode()
    rep = {
        "%FONT%": "file://" + FONT_DIR, "%VARS%": vars_, "%SKY%": sky, "%BURST%": burst,
        "%OFFX%": f"{off_x:.1f}", "%OFFY%": f"{OFF_Y:.1f}", "%SW%": f"{360 * SC:.1f}", "%SH%": f"{220 * SC:.1f}",
        "%ORX%": f"{SUMMIT_X * SC:.1f}", "%SVG0%": info["a"], "%SVG1%": info["b"], "%SVG2%": info["c"],
        "%CAMP%": str(camp), "%STIM%": esc(spec["stim"]), "%STEM%": esc(spec["stem"]), "%CHOICES%": chs,
        "%ANS%": str(spec["ans"]), "%TRAP%": str(spec.get("trap", -1)), "%ANSL%": LET[spec["ans"]],
        "%TRAPL%": LET[spec.get("trap", 0)], "%WHY%": esc(spec["why"]), "%TRAPWHY%": esc(spec["trapWhy"]),
        "%TAKE%": esc(spec["take"]), "%ANSTEXT%": esc(spec["choices"][spec["ans"]]), "%TRAPTEXT%": esc(spec["choices"][spec.get("trap", 0)]), "%HOT%": S["hot"], "%ICON%": icon,
    }
    doc = PAGE
    for k, v in rep.items():
        doc = doc.replace(k, v)
    path = "/tmp/promo_page.html"
    with open(path, "w") as f:
        f.write(doc)
    await pg.goto("file://" + path)
    await pg.evaluate("document.fonts.ready")
    await pg.wait_for_timeout(200)
    return S


def tone(sr, dur, f, decay, amp=1.0, partials=((1, 1.0),)):
    t = np.arange(int(sr * dur)) / sr
    out = np.zeros_like(t)
    for m, a in partials:
        out += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (decay / m ** 0.5))
    return amp * out


def make_audio(path, sr=44100):
    n = int(sr * DUR)
    mix = np.zeros(n)
    rng = np.random.default_rng(3)

    def add(sig, at):
        i = int(at * sr)
        j = min(n, i + len(sig))
        mix[i:j] += sig[: j - i]

    t = np.arange(n) / sr
    # soft pad (C major add9), slow swell, tucked under everything
    pad = np.zeros(n)
    for f, a in ((130.81, .5), (196.0, .35), (261.63, .3), (293.66, .18), (329.63, .22)):
        pad += a * (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.003 * t))
    pad *= (.55 + .45 * np.sin(2 * np.pi * .23 * t)) * np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 1.5, 0, 1)
    mix += .045 * pad

    def whoosh(dur=.45, amp=.25):
        m = int(sr * dur)
        x = rng.standard_normal(m)
        k = np.ones(24) / 24
        x = np.convolve(x, k, "same")
        env = np.sin(np.pi * np.linspace(0, 1, m)) ** 2
        return amp * x * env

    def click(f, amp):
        c = tone(sr, .09, f, .018, amp, ((1, 1), (2.01, .3)))
        c[:120] += amp * .6 * rng.standard_normal(120) * np.linspace(1, 0, 120)
        return c

    add(tone(sr, .25, 1, 1, 0) + 0, 0)
    sweep_t = np.arange(int(sr * .16)) / sr
    add(.35 * np.sin(2 * np.pi * (420 * sweep_t + 1600 * sweep_t ** 2)) * np.exp(-sweep_t / .07), .12)  # hook pop
    add(whoosh(), 1.4)
    for s in range(2, 12):
        last = s >= 9
        add(click(1500 if last else 1050, .42 if last else .3), s)
    add(tone(sr, 2.2, 880, .55, .32, ((1, 1), (2, .5), (2.76, .35), (5.4, .12))), 12.0)  # reveal bell
    th = tone(sr, .3, 82, .07, .7)
    th[:300] += .3 * rng.standard_normal(300) * np.linspace(1, 0, 300)
    add(th, 12.14)  # stamp thud
    add(whoosh(.4, .18), 14.25)
    add(whoosh(.5, .22), 17.05)
    for k, f in enumerate((523.25, 659.25, 783.99, 1046.5)):  # summit arpeggio
        add(tone(sr, 1.6, f, .45, .22, ((1, 1), (2, .35), (3, .12))), 17.7 + k * .09)
    mix /= max(1e-9, np.max(np.abs(mix))) / .89
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


async def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    stills = "--stills" in sys.argv
    spec = json.load(open(spec_path))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--force-color-profile=srgb"])
        pg = await (await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)).new_page()
        await build_page(pg, spec)
        if stills:
            os.makedirs(out, exist_ok=True)
            for t in (1.0, 6.0, 10.4, 12.7, 15.6, 18.0, 19.5):
                await pg.evaluate(f"frame({t})")
                await pg.screenshot(path=f"{out}/t{t:05.2f}.jpg", type="jpeg", quality=92)
            ch = await pg.evaluate("document.querySelector('#card').getBoundingClientRect().bottom")
            print("card bottom", ch)
            await b.close()
            return
        tmp = out[:-4] + ".video.tmp.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                               "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
        total = int(DUR * FPS)
        for i in range(total):
            await pg.evaluate(f"frame({i / FPS})")
            ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
            if i % 60 == 0:
                print(f"frame {i}/{total}", flush=True)
        ff.stdin.close()
        if ff.wait() != 0:
            raise SystemExit("ffmpeg failed")
        await b.close()
    wav = out[:-4] + ".wav"
    make_audio(wav)
    tmp2 = out[:-4] + ".tmp.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-af", "acompressor=threshold=-22dB:ratio=4:attack=4:release=150:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp2])
    if r.returncode != 0:
        raise SystemExit("mux failed")
    os.replace(tmp2, out)
    os.remove(tmp)
    os.remove(wav)
    print("wrote", out)


if __name__ == "__main__":
    asyncio.run(main())
