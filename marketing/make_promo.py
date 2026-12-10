#!/usr/bin/env python3
"""Render a problem-and-solution promo (1080x1920, 30 fps) with voiceover and captions.

The script (marketing/scripts/*.json) lists the voiceover lines and what each one shows:
  hook      a three-hour study timer that barely moves
  problem   the pain points, crossed out when the app arrives
  phone:a,b real app screens in a phone (a, then b halfway through the line)
  score     the phone zooms in on the projected score
  fit       the two ways to use it: quick prep on the go, or the fun extra
  end       name, tagline, App Store line, LSAC notice, climber on the summit

Usage: python3 marketing/make_promo.py SCRIPT.json OUT.mp4 [--stills]
Needs voice.py output in the same work folder (WORK env or /home/claude/promo-out/<id>),
captured screens (capture_screens.py), the app served at APP_URL, Chrome, ffmpeg, numpy.
"""
import asyncio, base64, html, json, os, subprocess, sys, wave
import numpy as np
from playwright.async_api import async_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_video import scene_offset, SC, OFF_Y, SUMMIT_X, FONT_DIR, APP_URL, CHROME, ICON  # noqa: E402

W, H, FPS = 1080, 1920, 30
SCREENS = os.environ.get("SCREENS", "/home/claude/promo-out/screens")

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:AH;font-weight:400;src:url(%FONT%/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-400-normal.woff2)}
@font-face{font-family:AH;font-weight:700;src:url(%FONT%/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-700-normal.woff2)}
@font-face{font-family:BC;font-weight:700;src:url(%FONT%/barlow-condensed/files/barlow-condensed-latin-700-normal.woff2)}
*{box-sizing:border-box}
html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:var(--sky)}
body{font-family:AH,sans-serif;-webkit-font-smoothing:antialiased}
#stage{position:absolute;inset:0;overflow:hidden;background:var(--sky)}
#sky i{position:absolute;border-radius:50%;background:#fff}
#scn{position:absolute;left:%OFFX%px;top:%OFFY%px;width:%SW%px;height:%SH%px;transform-origin:%ORX%px 100%}
#scn svg{position:absolute;inset:0;width:100%;height:100%;display:block}
#shade{position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,0),rgba(0,0,0,0))}
#cap{position:absolute;left:64px;right:64px;top:176px;font:700 86px/1.04 BC;color:var(--ink);letter-spacing:-.005em;text-wrap:balance}
#cap span{opacity:.18}
#cap span.on{opacity:1}
#cap span.now{color:var(--acc)}
.mod{position:absolute;inset:0;opacity:0}
.timer{position:absolute;left:150px;right:150px;top:700px;background:#fff;border-radius:40px;padding:34px 40px 40px;box-shadow:0 12px 0 rgba(0,0,0,.18),0 30px 60px rgba(0,0,0,.3);text-align:center}
.timer small{display:block;font:700 30px/1 BC;letter-spacing:.14em;color:#575E78}
.timer b{display:block;font:700 150px/1 BC;color:#141A33;margin:16px 0 22px;font-variant-numeric:tabular-nums}
.bar{height:22px;border-radius:99px;background:#DFE2EB;overflow:hidden}.bar i{display:block;height:100%;background:#E0392F;width:1%}
.pains{position:absolute;left:120px;right:120px;top:690px;display:grid;gap:30px;justify-items:center}
.pain{position:relative;font:700 72px/1 BC;color:#141A33;background:#fff;border-radius:999px;padding:26px 52px 22px;box-shadow:0 10px 0 rgba(0,0,0,.18)}
.pain:after{content:"";position:absolute;left:30px;right:30px;top:50%;height:10px;margin-top:-5px;background:#E0392F;border-radius:6px;transform:scaleX(var(--x,0));transform-origin:left center}
.phone{position:absolute;left:50%;top:646px;width:560px;height:1212px;margin-left:-280px;border-radius:76px;background:#0E1222;padding:16px;box-shadow:0 30px 90px rgba(0,0,0,.5);transform-origin:50% 0}
.phone .scr{position:relative;width:100%;height:100%;border-radius:60px;overflow:hidden;background:%PBG%}
.phone img{position:absolute;left:0;top:58px;width:100%;height:auto;opacity:0}
.phone .sb{position:absolute;left:0;right:0;top:0;height:58px;background:%PBG%;z-index:2;display:flex;justify-content:space-between;align-items:center;padding:0 46px 0 54px;font:700 25px/1 AH;color:%PINK%}
.phone .sb i{display:inline-block;width:40px;height:19px;border:2.5px solid %PINK%;border-radius:6px;position:relative}.phone .sb i:after{content:"";position:absolute;left:2px;top:2px;bottom:2px;width:70%;background:%PINK%;border-radius:2px}
.phone .isl{position:absolute;left:50%;top:10px;width:150px;height:40px;margin-left:-75px;border-radius:30px;background:#0E1222;z-index:3}
.fits{position:absolute;left:84px;right:84px;top:700px;display:grid;gap:34px}
.fit{display:flex;gap:34px;align-items:center;background:#fff;border-radius:40px;padding:38px 44px;box-shadow:0 10px 0 rgba(0,0,0,.18),0 26px 50px rgba(0,0,0,.25)}
.fit svg{flex:none;width:110px;height:110px}
.fit b{display:block;font:700 66px/1 BC;color:#141A33}
.fit span{display:block;font:400 36px/1.3 AH;color:#575E78;margin-top:10px}
#end{text-align:center;color:var(--ink)}
#end .blk{position:absolute;left:60px;right:60px;top:210px}
#end img{width:210px;height:210px;border-radius:48px;box-shadow:0 14px 34px rgba(0,0,0,.4);display:block;margin:0 auto}
#end h2{font:700 136px/.92 BC;margin:36px 0 22px}
#end .l1{font:700 50px/1.25 AH}
#end .pill{display:inline-block;margin-top:44px;background:var(--btn);color:var(--btnInk);font:700 42px/1 AH;padding:28px 46px;border-radius:999px;box-shadow:0 8px 0 rgba(0,0,0,.28)}
#end .fine{font:400 23px/1.35 AH;opacity:.8;margin:36px auto 0;max-width:820px}
#burst b{position:absolute;width:18px;height:18px;border-radius:4px}
</style></head><body><div id="stage" style="%VARS%">
<div id="sky">%SKY%</div>
<div id="scn"><div id="s0">%SVG0%</div><div id="s1" style="opacity:0">%SVG1%</div></div>
<div id="burst">%BURST%</div>
<div class="mod" id="m-hook"><div class="timer"><small>%TLABEL%</small><b id="clock">0:00</b><div class="bar"><i id="tbar"></i></div></div></div>
<div class="mod" id="m-problem"><div class="pains">%PAINS%</div></div>
<div class="mod" id="m-phone"><div class="phone" id="phone"><div class="scr"><div class="sb"><span>9:41</span><i></i></div><div class="isl"></div>%IMGS%</div></div></div>
<div class="mod" id="m-fit"><div class="fits">
<div class="fit"><svg viewBox="0 0 110 110"><rect x="30" y="8" width="50" height="94" rx="12" fill="none" stroke="#2A52EC" stroke-width="8"/><rect x="45" y="18" width="20" height="6" rx="3" fill="#2A52EC"/><path d="M42 62l10 10 18-22" fill="none" stroke="#2A52EC" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg><div><b>%F1B%</b><span>%F1S%</span></div></div>
<div class="fit"><svg viewBox="0 0 110 110"><circle cx="55" cy="55" r="46" fill="none" stroke="#E0392F" stroke-width="8"/><path d="M55 33v44M33 55h44" stroke="#E0392F" stroke-width="9" stroke-linecap="round"/></svg><div><b>%F2B%</b><span>%F2S%</span></div></div>
</div></div>
<div class="mod" id="m-end"><div id="end"><div class="blk"><img src="data:image/png;base64,%ICON%" alt=""><h2>SustainedPrep</h2><div class="l1">%TAG%</div><div class="pill">%CTA%</div><div class="fine">LSAT® is a registered trademark of the Law School Admission Council, which is not affiliated with and does not endorse SustainedPrep.</div></div></div></div>
<div id="cap"></div>
</div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const T=%TIMINGS%,cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),seg=(t,a,b)=>cl((t-a)/(b-a)),eo=x=>1-Math.pow(1-x,3),eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const back=x=>{const c1=1.7,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);};
const TS=%TSTART%,TD=%TDIR%,TR=%TRATE%,L=T.lines,stars=$$('#sky i'),bits=$$('#burst b'),imgs=$$('.phone img');
let capLine=-1;
function lineAt(t){let k=0;for(let i=0;i<L.length;i++)if(t>=L[i].start-.12)k=i;return k;}
function startOf(show){const l=L.find(x=>x.show.split(':')[0]===show);return l?l:null;}
function span(show){const i=L.findIndex(x=>x.show.split(':')[0]===show);if(i<0)return null;let j=i;while(j+1<L.length&&L[j+1].show.split(':')[0]===show)j++;return [L[i].start-.15,j+1<L.length?L[j+1].start-.15:T.total+1];}
function vis(id,t,sp,fin=.3,fout=.3){const e=$(id);if(!sp){e.style.opacity=0;return 0;}const v=seg(t,sp[0],sp[0]+fin)*(1-seg(t,sp[1]-fout*.5,sp[1]+fout*.5));e.style.opacity=v.toFixed(3);return v;}
function frame(t){
  $('#scn').style.transform=`scale(${1+.05*t/T.total})`;
  stars.forEach((s,i)=>{s.style.opacity=(.35+.45*(.5+.5*Math.sin(t*(1.3+i%5*.37)+i*1.7))).toFixed(3);});
  // captions
  const k=lineAt(t),ln=L[k];
  if(k!==capLine){capLine=k;$('#cap').innerHTML=ln.cap?ln.words.map(w=>`<span>${w[0]}</span>`).join(' '):'';}
  const sp=$$('#cap span');ln.words.forEach((w,i)=>{if(!sp[i])return;sp[i].classList.toggle('on',t>=w[1]-.05);sp[i].classList.toggle('now',t>=w[1]-.05&&t<w[2]+.05&&i<ln.words.length);});
  const capIn=seg(t,ln.start-.12,ln.start+.1);$('#cap').style.transform=`translateY(${(1-eo(capIn))*24}px)`;
  // hook: timer that barely moves
  const sh=span('hook');vis('#m-hook',t,sh,.35);if(sh){const el=Math.max(0,t-sh[0]),s=Math.max(0,TS+TD*Math.floor(el*TR));$('#clock').textContent=s>=3600?`${Math.floor(s/3600)}:${String(Math.floor(s%3600/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}`:`${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;$('#tbar').style.width=(1+el*.15)+'%';$('.timer').style.transform=`translateY(${(1-eo(seg(t,sh[0],sh[0]+.5)))*60}px)`;}
  // problem: pills, crossed out right before the app arrives
  const sp2=span('problem');vis('#m-problem',t,sp2,.25,.4);if(sp2){$$('.pain').forEach((p,i)=>{const a=seg(t,sp2[0]+.15+i*.42,sp2[0]+.45+i*.42);p.style.opacity=a;p.style.transform=`scale(${.7+.3*back(a)})`;p.style.setProperty('--x',eo(seg(t,sp2[1]-.55+i*.12,sp2[1]-.3+i*.12)).toFixed(3));});}
  // phone: screens per line
  const shows=L.map((l,i)=>[l,i]).filter(([l])=>/^(phone|score)/.test(l.show));
  let pv=0;if(shows.length){const a=shows[0][0].start-.2,last=shows[shows.length-1],li=last[1],b=li+1<L.length?L[li+1].start-.15:T.total;pv=seg(t,a,a+.45)*(1-seg(t,b-.2,b+.2));
    $('#m-phone').style.opacity=pv.toFixed(3);$('#phone').style.transform=`translateY(${(1-eo(seg(t,a,a+.55)))*700+eio(seg(t,b-.2,b+.25))*900}px) scale(${1})`;
    let cur=null,nxt=null,mix=0;
    for(const [l,i] of shows){const nm=l.show.includes(':')?l.show.split(':')[1].split(','):['home'];const st=l.start-.15,en=i+1<L.length?L[i+1].start-.15:T.total;
      if(t>=st-.3){if(nm.length>1){const mid=st+(en-st)*.48;cur=t<mid?nm[0]:nm[1];}else cur=nm[0];}}
    imgs.forEach(im=>{if(im.dataset.clip&&im.dataset.n===cur){window.__c0=window.__c0||{};if(window.__c0[cur]==null)window.__c0[cur]=t;const k=Math.min(+im.dataset.nf,1+Math.floor((t-window.__c0[cur])*30)),f=im.dataset.clip+'/f'+String(k).padStart(5,'0')+'.jpg';if(im.dataset.cf!==f){im.dataset.cf=f;im.src=f;}}});imgs.forEach(im=>{const on=im.dataset.n===cur;const o=+im.style.opacity||0;im.style.opacity=on?Math.min(1,o+.34).toFixed(2):Math.max(0,o-.34).toFixed(2);});
    const sc=startOf('score');if(sc){const z=eio(seg(t,sc.start-.1,sc.start+.5))*(1-eio(seg(t,sc.start+sc.dur+.05,sc.start+sc.dur+.4)));$('#phone').style.transform+=` scale(${1+.62*z}) translateY(${-60*z}px)`;}
  }
  // fit
  const sf=span('fit');vis('#m-fit',t,sf,.3);if(sf){$$('.fit').forEach((f,i)=>{const a=seg(t,sf[0]+.1+i*.9,sf[0]+.5+i*.9);f.style.opacity=a;f.style.transform=`translateY(${(1-eo(a))*80}px)`;});}
  // end
  const se=span('end');if(se){const v=seg(t,se[0],se[0]+.35);$('#m-end').style.opacity=v;['#end img','#end h2','#end .l1','#end .pill','#end .fine'].forEach((s,i)=>{const a=seg(t,se[0]+i*.14,se[0]+.4+i*.14);const e=$(s);e.style.opacity=a;e.style.transform=`translateY(${(1-eo(a))*40}px)`+(i===0?` scale(${.7+.3*back(a)})`:'');});
    const w=seg(t,se[0]+.1,se[0]+.4);$('#s1').style.opacity=w;$('#s0').style.opacity=1-w;
    const bt=t-se[0]-.3;bits.forEach(e=>{if(bt<0||bt>1.6){e.style.opacity=0;return;}e.style.opacity=(1-seg(bt,1,1.6)).toFixed(3);e.style.transform=`translate(${e.dataset.vx*bt}px,${e.dataset.vy*bt+620*bt*bt}px) rotate(${bt*e.dataset.r}deg)`;});}
  else{$('#m-end').style.opacity=0;}
}
window.frame=frame;
</script></body></html>"""


def esc(s):
    return html.escape(s, quote=False)


async def build_page(pg, spec, tim):
    await pg.goto(APP_URL)
    await pg.wait_for_function("window.__t && window.__t.SCENES && window.__t.SCENES.length")
    info = await pg.evaluate(
        """(day)=>{const L=__t.SCENES,n=L.length,t=Date.parse(day+'T12:00:00Z');const S=L[((Math.floor(t/864e5)%n)+n)%n];
        return {S,a:__t.sceneSVG(S,3),b:__t.sceneSVG(S,10,{won:true})};}""", spec["date"])
    S = info["S"]
    off_x = scene_offset(S)
    rng = np.random.default_rng(5)
    sky = ""
    if S.get("stars") or S.get("aurora") or S.get("moon"):
        for _ in range(80):
            sky += (f'<i style="left:{rng.uniform(0, W):.0f}px;top:{rng.uniform(40, OFF_Y + 120):.0f}px;'
                    f'width:{(r := int(rng.choice([3, 3, 4, 5, 6])))}px;height:{r}px"></i>')
    sx, sy = off_x + SUMMIT_X * SC, OFF_Y + 33 * SC - 30
    colors = [S["acc"], S["hot"], "#ffffff", S.get("trail", S["acc"]), S["btn"]]
    burst = ""
    for i in range(34):
        ang, sp = rng.uniform(-np.pi * .95, -np.pi * .05), rng.uniform(380, 900)
        burst += (f'<b style="left:{sx:.0f}px;top:{sy:.0f}px;background:{colors[i % 5]}" data-vx="{np.cos(ang) * sp:.0f}" '
                  f'data-vy="{np.sin(ang) * sp:.0f}" data-r="{rng.uniform(-720, 720):.0f}"></b>')
    names = sorted({n for l in spec["lines"] if l["show"].startswith("phone:") for n in l["show"].split(":")[1].split(",")} | {"home"})
    clips = spec.get("clips", {})
    imgs = ""
    for n in names:
        if n in clips:
            d = clip_frames(spec["id"], n, clips[n])
            nf = len([f for f in os.listdir(d) if f.endswith(".jpg")])
            imgs += f'<img data-n="{n}" data-clip="file://{d}" data-nf="{nf}" src="file://{d}/f00001.jpg" alt="">'
        else:
            imgs += f'<img data-n="{n}" src="file://{SCREENS}/{n}.png" alt="">'

    with open(ICON, "rb") as f:
        icon = base64.b64encode(f.read()).decode()
    fits = spec.get("fits") or [["Quick prep on the go", "A few questions in line, on the bus, between classes"], ["The fun extra", "Next to whatever main prep you already use"]]
    rep = {"%FONT%": "file://" + FONT_DIR, "%VARS%": ";".join(f"--{k}:{S[k]}" for k in ("sky", "fg", "ink", "hot", "btn", "btnInk", "acc")),
           "%SKY%": sky, "%OFFX%": f"{off_x:.1f}", "%OFFY%": f"{OFF_Y:.1f}", "%SW%": f"{360 * SC:.1f}", "%SH%": f"{220 * SC:.1f}",
           "%SVG0%": info["a"], "%ORX%": f"{SUMMIT_X * SC:.1f}", "%SVG1%": info["b"], "%BURST%": burst, "%IMGS%": imgs, "%ICON%": icon,
           "%F1B%": esc(fits[0][0]), "%F1S%": esc(fits[0][1]), "%F2B%": esc(fits[1][0]), "%F2S%": esc(fits[1][1]), "%TAG%": esc(spec.get("tagline", "LSAT prep that keeps your attention.")), "%PBG%": spec.get("phoneBg", "#FDE776"), "%PINK%": spec.get("phoneInk", "#141A33"),
           "%CTA%": esc(spec.get("cta", "Coming soon to the App Store")),
           "%TLABEL%": esc(spec.get("timer", {}).get("label", "STUDY SESSION")),
           "%TSTART%": str(spec.get("timer", {}).get("start", 10800)), "%TDIR%": str(spec.get("timer", {}).get("dir", -1)),
           "%TRATE%": str(spec.get("timer", {}).get("rate", 1)),
           "%PAINS%": "".join(f'<div class="pain">{esc(x)}</div>' for x in spec.get("pains", ["Long", "Dry", "Stuck on your laptop"])), "%TIMINGS%": json.dumps(tim)}
    doc = PAGE
    for k, v in rep.items():
        doc = doc.replace(k, v)
    with open("/tmp/promo_page2.html", "w") as f:
        f.write(doc)
    await pg.goto("file:///tmp/promo_page2.html")
    await pg.evaluate("document.fonts.ready")
    await pg.wait_for_function("[...document.images].every(i=>i.complete)")
    await pg.wait_for_timeout(200)


def clip_frames(rid, name, c):
    """Cut a gameplay recording into 30 fps JPEG frames for the phone screen (cached)."""
    d = f"/home/claude/promo-out/clips/{rid}-{name}"
    key = json.dumps(c, sort_keys=True)
    if os.path.exists(f"{d}/key.json") and open(f"{d}/key.json").read() == key:
        return d
    subprocess.run(["rm", "-rf", d])
    os.makedirs(d)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["from"]), "-to", str(c["to"]), "-i", c["src"],
                    "-vf", (f"crop={c['crop']}," if c.get("crop") else "") + "fps=30,scale=640:-2:flags=lanczos", "-q:v", "3", f"{d}/f%05d.jpg"], check=True)
    open(f"{d}/key.json", "w").write(key)
    return d


def music(dur, sr=44100, bpm=96):
    """Soft lo-fi bed: electric-piano chords, round bass, light kick and hat."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    beat = 60 / bpm
    bar = beat * 4
    chords = [(65.41, [261.63, 329.63, 392.0, 493.88]),   # Cmaj7
              (55.0, [220.0, 261.63, 329.63, 392.0]),     # Am7
              (43.65, [174.61, 220.0, 261.63, 329.63]),   # Fmaj7
              (49.0, [196.0, 246.94, 293.66, 349.23])]    # G7
    rng = np.random.default_rng(1)

    def place(sig, at):
        i = int(at * sr)
        j = min(n, i + len(sig))
        if i < n:
            out[i:j] += sig[: j - i]

    k = 0
    tb = 0.0
    while tb < dur:
        root, notes = chords[k % 4]
        L = int(bar * sr)
        tt = np.arange(L) / sr
        env = np.exp(-tt / 1.6) * (1 - np.exp(-tt / .01))
        ch = sum(np.sin(2 * np.pi * f * tt) + .25 * np.sin(4 * np.pi * f * tt) * np.exp(-tt / .3) for f in notes)
        place(.05 * ch * env, tb)
        place(.05 * ch * env * .55, tb + beat * 2.5)
        bass = np.sin(2 * np.pi * root * tt) * np.exp(-tt / .9)
        place(.16 * bass[: int(beat * 2 * sr)], tb)
        place(.12 * bass[: int(beat * 1.5 * sr)], tb + beat * 2)
        for b in range(4):
            if b in (0, 2):
                kt = np.arange(int(.22 * sr)) / sr
                place(.30 * np.sin(2 * np.pi * (52 + 90 * np.exp(-kt / .04)) * kt) * np.exp(-kt / .09), tb + b * beat)
            ht = np.arange(int(.05 * sr)) / sr
            hat = rng.standard_normal(len(ht))
            hat = np.diff(np.concatenate([[0], hat])) * np.exp(-ht / .012)
            place(.05 * hat, tb + b * beat + beat / 2)
        tb += bar
        k += 1
    fade = np.clip(t / 1.0, 0, 1) * np.clip((dur - t) / 1.8, 0, 1)
    return out * fade


def mix_audio(work, tim, out_wav, sr=44100):
    import soundfile as sf
    v, vsr = sf.read(f"{work}/voice.wav")
    if vsr != sr:
        idx = np.arange(int(len(v) * sr / vsr)) * vsr / sr
        v = np.interp(idx, np.arange(len(v)), v)
    dur = tim["total"]
    n = int(dur * sr)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    m = music(dur, sr)
    # duck the music under the voice
    env = np.convolve(np.abs(v), np.ones(int(.12 * sr)) / int(.12 * sr), "same")
    duck = 1 - .55 * np.clip(env / (env.max() * .25 + 1e-9), 0, 1)
    rng = np.random.default_rng(9)
    sfx = np.zeros(n)
    for ln in tim["lines"][1:]:
        i = int((ln["start"] - .2) * sr)
        L = int(.35 * sr)
        x = np.convolve(rng.standard_normal(L), np.ones(30) / 30, "same") * np.sin(np.pi * np.linspace(0, 1, L)) ** 2
        if 0 <= i < n - L:
            sfx[i:i + L] += .10 * x
    mix = 1.0 * v / (np.abs(v).max() + 1e-9) * .8 + m * duck * .55 + sfx
    mix /= max(1e-9, np.abs(mix).max()) / .9
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


async def main():
    spec_path, out = sys.argv[1], sys.argv[2]
    stills = "--stills" in sys.argv
    spec = json.load(open(spec_path))
    work = os.environ.get("WORK", f"/home/claude/promo-out/{spec['id']}")
    tim = json.load(open(f"{work}/timings.json"))
    dur = tim["total"]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--force-color-profile=srgb", "--allow-file-access-from-files"])
        pg = await (await b.new_context(viewport={"width": W, "height": H})).new_page()
        await build_page(pg, spec, tim)
        if stills:
            os.makedirs(out, exist_ok=True)
            marks = [l["start"] + l["dur"] * .7 for l in tim["lines"]]
            for t in marks:
                # play up to t so the screen crossfades settle
                for tt in np.arange(max(0, t - 1.2), t, 1 / FPS):
                    await pg.evaluate(f"frame({tt})")
                await pg.evaluate(f"frame({t})")
                await pg.wait_for_function("[...document.images].every(i=>i.complete)")
                await pg.screenshot(path=f"{out}/t{t:05.2f}.jpg", type="jpeg", quality=88)
            await b.close()
            return
        tmp = out[:-4] + ".video.tmp.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                              stdin=subprocess.PIPE)
        total = int(dur * FPS)
        for i in range(total):
            await pg.evaluate(f"frame({i / FPS})")
            await pg.wait_for_function("[...document.images].every(i=>i.complete)")
            ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
        ff.stdin.close()
        if ff.wait() != 0:
            raise SystemExit("ffmpeg failed")
        await b.close()
    wav = out[:-4] + ".wav"
    mix_audio(work, tim, wav)
    tmp2 = out[:-4] + ".tmp.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11",
                        "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp2])
    if r.returncode:
        raise SystemExit("mux failed")
    os.replace(tmp2, out)
    os.remove(tmp)
    os.remove(wav)
    print("wrote", out)


if __name__ == "__main__":
    asyncio.run(main())
