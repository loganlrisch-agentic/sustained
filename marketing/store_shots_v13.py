"""App Store screenshots for the five-question climb and the new climber.

  7-daily-climb-mountain.png   the climber on the wall mid-pitch (Alpine Dawn day)
  9-climber.png                the climber customizer
  10-climb-and-village.png     the climber on a snowy mountain and the island village in holiday snow (Snowfall day)

Captured from the real app on a virtual clock (see app_preview_football.py), with the date set so each shot lands on the
mountain it needs. 8-tower-defense.png is unchanged from store_shots_v12.py.
Sizes: iPhone 6.9" 1320x2868, iPhone 6.3" 1206x2622, iPad 13" 2064x2752.
Usage: serve site/ on :8765, then python3 marketing/store_shots_v13.py OUT_DIR
"""
import asyncio, base64, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from app_preview_football import CLOCK  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "store-shots-v13"
URL = "http://127.0.0.1:8765/index.html?debug"
FONTS = os.path.join(os.path.dirname(__file__), "..", "site", "fonts")
SIZES = [("iPhone-6.9", 440, 956, 3), ("iPhone-6.3", 402, 874, 3), ("iPad-13", 1032, 1376, 2)]
HIDE = "(()=>{const s=document.createElement('style');s.textContent='#toast,.toast,#toasts{display:none!important}';document.head.appendChild(s);})()"
CLOSE = "(()=>{const m=document.querySelector('#modal:not([hidden]) [data-act=close]');if(m)m.click();})()"
RIGHT = "(()=>{const it=__t.sess.items[__t.sess.i];return it.perm.indexOf(__t.Q[it.id].ans);})()"
BUILD = open(os.path.join(os.path.dirname(__file__), "island_build.js")).read()


def date_shift(iso_utc):
    """Make new Date() and Date.now() start at iso_utc, nudged so the island's holiday snow is falling hard."""
    return r"""(()=>{const RD=Date;let T=RD.parse('%s');const ph=(T/480000)%%1;T-=(ph-.39)*480000;const off=T-RD.now();
 class D extends RD{constructor(...a){if(a.length===0)super(window.Date.now());else super(...a);}}
 D.now=()=>RD.now()+off;D.parse=RD.parse;D.UTC=RD.UTC;window.Date=D;})()""" % iso_utc


async def page(br, w, h, dsf, day, css=""):
    ctx = await br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, color_scheme="dark")
    await ctx.add_init_script("localStorage.setItem('sustained-auth-skip','1')")
    await ctx.add_init_script(date_shift(day))
    await ctx.add_init_script(CLOCK)
    pg = await ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    await pg.goto(URL)
    await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1000", timeout=30000)
    await pg.wait_for_timeout(500)
    await pg.evaluate(HIDE)
    if css:
        await pg.evaluate("(c=>{const s=document.createElement('style');s.textContent=c;document.head.appendChild(s);})", css)
    await pg.evaluate("window.__vc.freeze()")
    return ctx, pg


async def run(pg, ms, tick=33):
    for _ in range(int(ms / tick)):
        await pg.evaluate(f"window.__vc.step({tick})")


async def click(pg, sel):
    await pg.evaluate(f"(()=>{{const b=document.querySelector(\"{sel}\");if(b)b.click();}})()")


async def answer(pg):
    k = await pg.evaluate(RIGHT)
    await click(pg, f"[data-act=choose][data-k='{k}']")
    await run(pg, 200)
    await click(pg, "#act button")


async def climb_to(pg, camps):
    await click(pg, "[data-act=climb]")
    await run(pg, 400)
    for _ in range(camps):
        await answer(pg)
        await run(pg, 4600, 100)
        await pg.evaluate(CLOSE)
        await click(pg, "[data-act=next]")
        await run(pg, 400)
        await pg.evaluate(CLOSE)


async def shots(br, name, w, h, dsf):
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    # 7. On the wall, Alpine Dawn: climbing toward Camp 3, early in the pitch while the camera is close
    ctx, pg = await page(br, w, h, dsf, "2026-12-18T20:00:00Z")
    await climb_to(pg, 2)
    await answer(pg)
    await run(pg, 860, 33)
    await pg.evaluate("window.scrollTo(0,0)")
    await pg.screenshot(path=f"{OUT}/{name}/7-daily-climb-mountain.png")
    # 9. The climber customizer
    await run(pg, 3400, 100)
    await pg.evaluate(CLOSE)
    await click(pg, "[data-act=cl-style]")
    await run(pg, 300)
    await pg.wait_for_timeout(900)
    for kk, v in [("jacket", 2), ("helmet", 1), ("rope", 1)]:
        await click(pg, f"[data-act=cl-pick][data-k={kk}][data-v='{v}']")
        await run(pg, 60)
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=f"{OUT}/{name}/9-climber.png")
    print(name, "errors:", pg.errs[:3], flush=True)
    await ctx.close()


async def panels(br, tmp):
    """The two pictures for the combined shot, captured once at phone size and 3x so they stay sharp on iPad."""
    os.makedirs(tmp, exist_ok=True)
    # the climber on the ice of the Snowfall mountain, with a tall canvas so more of the wall shows
    ctx, pg = await page(br, 440, 956, 3, "2026-12-14T20:00:00Z", ".clcv{height:520px!important}")
    await climb_to(pg, 3)
    await answer(pg)
    await run(pg, 640, 33)
    await pg.evaluate("window.scrollTo(0,0)")
    await pg.locator("#clcv").screenshot(path=f"{tmp}/climb.png")
    print("climb panel errors:", pg.errs[:3], flush=True)
    await ctx.close()
    # the island village in holiday snow, mid-afternoon
    ctx, pg = await page(br, 440, 956, 3, "2026-12-14T20:00:00Z")
    await pg.evaluate("__t.isHour=15")
    await click(pg, "[data-go=island]")
    await run(pg, 800)
    print("island:", await pg.evaluate(BUILD))
    await click(pg, "[data-go=home]")
    await run(pg, 300)
    await click(pg, "[data-go=island]")
    await run(pg, 1200)
    for _ in range(3):
        await pg.evaluate("(()=>{const m=document.querySelector('#modal:not([hidden]) [data-act=close]');if(m)m.click();const c=[...document.querySelectorAll('[data-act=is-close]')].find(x=>x.offsetParent);if(c)c.click();const t=document.querySelector('[data-act=is-tutskip]');if(t&&t.offsetParent)t.click();})()")
        await run(pg, 250)
    await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-act=is-zoom]')].find(x=>x.dataset.d==='1');if(b)b.click();})()")
    await run(pg, 6000, 50)
    await pg.screenshot(path=f"{tmp}/island-full.png")
    print("island errors:", pg.errs[:3], flush=True)
    # keep the village, drop the app's top bar, side buttons and tab bar
    from PIL import Image
    im = Image.open(f"{tmp}/island-full.png")
    W, H = im.size
    im.crop((0, int(H * .1), int(W * .9), int(H * .84))).save(f"{tmp}/island.png")
    await ctx.close()


def font(fn):
    return base64.b64encode(open(os.path.join(FONTS, fn), "rb").read()).decode()


def img(path):
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


COMBO = """<!DOCTYPE html><html><head><style>
@font-face{font-family:B;src:url(data:font/woff2;base64,%(b700)s);font-weight:700}
@font-face{font-family:A;src:url(data:font/woff2;base64,%(a400)s);font-weight:400}
*{box-sizing:border-box;margin:0}
html,body{width:%(w)dpx;height:%(h)dpx;background:#14161D;color:#EEEADB;overflow:hidden}
body{display:flex;flex-direction:column;padding:%(pad)dpx;gap:%(gap)dpx}
h1{font:700 %(h1)dpx/1.02 B,sans-serif;letter-spacing:.2px}
p{font:400 %(p)dpx/1.35 A,sans-serif;color:#B8B5A8;margin-top:%(pm)dpx}
.grid{flex:1;display:grid;gap:%(gap)dpx;%(grid)s;min-height:0}
.panel{position:relative;border-radius:%(r)dpx;overflow:hidden;background:#000;min-height:0}
.panel img{position:absolute;inset:0;width:100%%;height:100%%;object-fit:cover}
.climb img{object-position:50%% 62%%}.isl img{object-position:50%% 52%%}
.tag{position:absolute;left:%(tp)dpx;bottom:%(tp)dpx;font:700 %(tag)dpx/1 B,sans-serif;color:#14161D;background:#EEEADB;padding:%(tpy)dpx %(tpx)dpx;border-radius:999px}
</style></head><body>
<div><h1>%(title)s</h1><p>%(sub)s</p></div>
<div class="grid"><div class="panel climb"><img src="%(climb)s"><span class="tag">Daily Climb</span></div>
<div class="panel isl"><img src="%(isl)s"><span class="tag">Your island</span></div></div>
</body></html>"""


async def combo(br, name, w, h, dsf, tmp):
    ipad = name.startswith("iPad")
    k = w / 440
    v = dict(w=w, h=h, b700=font("barlow-condensed-latin-700-normal.woff2"), a400=font("atkinson-hyperlegible-latin-400-normal.woff2"),
             pad=round(26 * k) if not ipad else 56, gap=round(16 * k) if not ipad else 28, h1=round(46 * k) if not ipad else 76,
             p=round(17 * k) if not ipad else 27, pm=round(8 * k) if not ipad else 12, r=round(22 * k) if not ipad else 30,
             tag=round(17 * k) if not ipad else 26, tp=round(14 * k) if not ipad else 22, tpy=round(7 * k) if not ipad else 10,
             tpx=round(12 * k) if not ipad else 18, grid="grid-template-columns:1.1fr 1fr" if ipad else "grid-template-rows:1.18fr 1fr",
             title="Climb a new mountain every day", sub="Then come home to an island village that grows with every answer.",
             climb=img(f"{tmp}/climb.png"), isl=img(f"{tmp}/island.png"))
    ctx = await br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf)
    pg = await ctx.new_page()
    await pg.set_content(COMBO % v)
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=f"{OUT}/{name}/10-climb-and-village.png")
    await ctx.close()


async def main():
    tmp = f"{OUT}/_panels"
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        await panels(br, tmp)
        for s in SIZES:
            await shots(br, *s)
            await combo(br, *s, tmp)
        await br.close()

if __name__ == "__main__":
    asyncio.run(main())
