"""25-second App Store preview of Football mode, 886x1920 at 30 fps.

The page runs on a virtual clock (requestAnimationFrame, timers, performance.now and Date.now), so every frame is
captured at full resolution and the play animation stays smooth however long a screenshot takes. Short captions are
drawn over the app; a quiet music bed goes under it (previews autoplay muted, so nothing depends on sound).

Usage: serve site/ on :8765, then python3 marketing/app_preview_football.py OUT.mp4
"""
import asyncio, os, subprocess, sys, wave
import numpy as np
from playwright.async_api import async_playwright

sys.path.insert(0, os.path.dirname(__file__))
from make_promo import music  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "football-preview.mp4"
WORK = "/home/claude/promo-out/preview-fb"
FPS, DUR = 30, 25.0
URL = "http://127.0.0.1:8765/index.html?debug"

CLOCK = r"""(()=>{const R={now:performance.now.bind(performance),raf:window.requestAnimationFrame.bind(window),caf:window.cancelAnimationFrame.bind(window),
 st:window.setTimeout.bind(window),ct:window.clearTimeout.bind(window),si:window.setInterval.bind(window),ci:window.clearInterval.bind(window),dn:Date.now};
 const V={on:false,t:0,d0:0,t0:0,id:1e7,raf:[],tm:[]};window.__vc=V;
 performance.now=()=>V.on?V.t:R.now();Date.now=()=>V.on?V.d0+(V.t-V.t0):R.dn();
 window.requestAnimationFrame=cb=>{if(!V.on)return R.raf(cb);const id=++V.id;V.raf.push({id,cb});return id;};
 window.cancelAnimationFrame=id=>{if(id>1e7)V.raf=V.raf.filter(x=>x.id!==id);else R.caf(id);};
 window.setTimeout=(fn,ms,...a)=>{if(!V.on)return R.st(fn,ms,...a);const id=++V.id;V.tm.push({id,at:V.t+(+ms||0),fn,a});return id;};
 window.clearTimeout=id=>{if(id>1e7)V.tm=V.tm.filter(x=>x.id!==id);else R.ct(id);};
 window.setInterval=(fn,ms,...a)=>{if(!V.on)return R.si(fn,ms,...a);const id=++V.id;V.tm.push({id,at:V.t+(+ms||0),fn,a,every:Math.max(1,+ms||0)});return id;};
 window.clearInterval=id=>{if(id>1e7)V.tm=V.tm.filter(x=>x.id!==id);else R.ci(id);};
 V.freeze=()=>{V.t0=V.t=R.now();V.d0=R.dn();V.on=true;};
 V.step=ms=>{const end=V.t+ms;for(;;){V.tm.sort((a,b)=>a.at-b.at);const x=V.tm[0];if(!x||x.at>end)break;V.t=Math.max(V.t,x.at);if(x.every)x.at+=x.every;else V.tm.shift();try{typeof x.fn==='function'?x.fn(...x.a):0;}catch(e){console.error(e);}}
  V.t=end;const q=V.raf;V.raf=[];for(const r of q){try{r.cb(V.t);}catch(e){console.error(e);}}};})();"""

CAPS = [  # (from, to, text)
    (0.3, 4.6, "Every play is a real LSAT question"),
    (4.8, 10.0, "Get it right and the play works"),
    (10.2, 17.5, "Miss it, and the play falls apart"),
    (17.7, 19.4, "Every answer, explained"),
    (19.6, 25.0, "LSAT practice that plays like a game"),
]
CAP_JS = r"""([txt,on])=>{let c=document.getElementById('pvcap');if(!c){c=document.createElement('div');c.id='pvcap';
 c.style.cssText='position:fixed;left:6%;right:6%;bottom:104px;z-index:99999;padding:12px 18px;border-radius:16px;background:rgba(10,12,24,.86);color:#fff;font:700 26px/1.12 "Barlow Condensed","Arial Narrow",sans-serif;text-align:center;letter-spacing:.01em;box-shadow:0 6px 24px rgba(0,0,0,.35);pointer-events:none;transition:none';
 document.body.appendChild(c);}c.textContent=txt;c.style.opacity=on;}"""


async def main():
    os.makedirs(WORK, exist_ok=True)
    for f in os.listdir(WORK):
        if f.endswith(".jpg"):
            os.remove(os.path.join(WORK, f))
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 443, "height": 960}, device_scale_factor=2, color_scheme="dark")
        await ctx.add_init_script("localStorage.setItem('sustained-auth-skip','1')")
        await ctx.add_init_script(CLOCK)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL)
        await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1000", timeout=30000)
        await pg.wait_for_timeout(500)
        await pg.evaluate("document.querySelector('[data-act=fb-setup]').click()")
        await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-act=fb-diff]')].find(x=>/Medium/.test(x.textContent));if(b)b.click();})()")
        await pg.evaluate("document.querySelector('[data-act=fb-go]').click()")
        await pg.wait_for_selector("[data-act=choose]")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("window.__vc.freeze()")

        async def right():
            return await pg.evaluate("(()=>{const it=__t.sess.items[__t.sess.i];return it.perm.indexOf(__t.Q[it.id].ans);})()")

        async def act(sel):
            await pg.evaluate(f"(()=>{{const b=document.querySelector(\"{sel}\");if(b)b.click();}})()")

        # what happens when, in seconds of video
        plan = {}
        def at(t, fn):
            plan.setdefault(int(round(t * FPS)), []).append(fn)

        async def pick(ok=True):
            k = await right()
            await act(f"[data-act=choose][data-k='{k if ok else (k + 1) % 5}']")
        at(1.6, pick)
        at(2.9, lambda: act("#act button"))
        at(10.0, lambda: act("#act button"))       # next play
        at(11.2, lambda: pick(False))              # a miss, to show a play falling apart
        at(12.2, lambda: act("#act button"))
        at(19.4, lambda: act("#act button"))       # next play
        at(20.4, pick)
        at(21.2, lambda: act("#act button"))
        n = int(DUR * FPS)
        cap_state = None
        for i in range(n):
            t = i / FPS
            for fn in plan.get(i, []):
                await fn()
            cap = next((c for c in CAPS if c[0] <= t < c[1]), None)
            key = cap[2] if cap else None
            if key != cap_state:
                await pg.evaluate(CAP_JS, [key or "", 1 if key else 0])
                cap_state = key
            await pg.screenshot(path=f"{WORK}/f{i:04d}.jpg", type="jpeg", quality=92)
            await pg.evaluate("window.__vc.step(1000/30)")
            if i % 150 == 0:
                print("frame", i, flush=True)
        print("errors:", errs[:5])
        await br.close()

    sr = 44100
    a = music(DUR, sr) * .55
    a = np.clip(a, -1, 1)
    st = (np.stack([a, a], 1) * 32767).astype(np.int16)
    with wave.open(f"{WORK}/music.wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(st.tobytes())
    tmp = OUT + ".part.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{WORK}/f%04d.jpg", "-i", f"{WORK}/music.wav",
                    "-vf", "scale=886:1920:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0",
                    "-preset", "medium", "-b:v", "11M", "-maxrate", "12M", "-bufsize", "24M", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "256k", "-ar", str(sr), "-ac", "2", "-t", str(DUR), "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    asyncio.run(main())
