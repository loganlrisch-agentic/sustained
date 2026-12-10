"""Three new App Store screenshots: the Daily Climb mountain, Tower Defense, and the climber customizer.

Captured from the real app on a virtual clock (see app_preview_football.py) so animations can be frozen mid-move.
Sizes: iPhone 6.9" 1320x2868, iPhone 6.3" 1206x2622, iPad 13" 2064x2752.
Usage: serve site/ on :8765, then python3 marketing/store_shots_v12.py OUT_DIR
"""
import asyncio, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from app_preview_football import CLOCK  # noqa: E402  (importing runs nothing heavy: main is guarded below)

OUT = sys.argv[1] if len(sys.argv) > 1 else "store-shots-v12"
URL = "http://127.0.0.1:8765/index.html?debug"
SIZES = [("iPhone-6.9", 440, 956, 3), ("iPhone-6.3", 402, 874, 3), ("iPad-13", 1032, 1376, 2)]
HIDE = "(()=>{const s=document.createElement('style');s.textContent='#toast,.toast,#toasts{display:none!important}';document.head.appendChild(s);})()"
CLOSE = "(()=>{const m=document.querySelector('#modal:not([hidden]) [data-act=close]');if(m)m.click();})()"
RIGHT = "(()=>{const it=__t.sess.items[__t.sess.i];return it.perm.indexOf(__t.Q[it.id].ans);})()"


async def page(br, w, h, dsf):
    ctx = await br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, color_scheme="dark")
    await ctx.add_init_script("localStorage.setItem('sustained-auth-skip','1')")
    await ctx.add_init_script(CLOCK)
    pg = await ctx.new_page()
    await pg.goto(URL)
    await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1000", timeout=30000)
    await pg.wait_for_timeout(500)
    await pg.evaluate(HIDE)
    await pg.evaluate("window.__vc.freeze()")
    return ctx, pg


async def run(pg, ms, tick=33):
    for _ in range(int(ms / tick)):
        await pg.evaluate(f"window.__vc.step({tick})")


async def click(pg, sel):
    await pg.evaluate(f"(()=>{{const b=document.querySelector(\"{sel}\");if(b)b.click();}})()")


async def climb_to(pg, camps):
    await click(pg, "[data-act=climb]")
    await run(pg, 400)
    for _ in range(camps):
        k = await pg.evaluate(RIGHT)
        await click(pg, f"[data-act=choose][data-k='{k}']")
        await run(pg, 200)
        await click(pg, "#act button")
        await run(pg, 3800, 100)
        await pg.evaluate(CLOSE)
        await click(pg, "[data-act=next]")
        await run(pg, 400)
        await pg.evaluate(CLOSE)


async def shots(br, name, w, h, dsf):
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    # 1. The Daily Climb, frozen as the climber reaches a camp
    ctx, pg = await page(br, w, h, dsf)
    await climb_to(pg, 4)
    k = await pg.evaluate(RIGHT)
    await click(pg, f"[data-act=choose][data-k='{k}']")
    await run(pg, 200)
    await click(pg, "#act button")
    await run(pg, 2300, 33)
    await pg.evaluate("window.scrollTo(0,0)")
    await pg.screenshot(path=f"{OUT}/{name}/7-daily-climb-mountain.png")
    # 3. The climber customizer, opened from the climb
    await run(pg, 1500, 100)
    await click(pg, "[data-act=next]")
    await run(pg, 400)
    await pg.evaluate(CLOSE)
    await run(pg, 4000, 100)
    await pg.evaluate(CLOSE)
    await click(pg, "[data-act=cl-style]")
    await run(pg, 300)
    await pg.wait_for_timeout(900)
    for kk, v in [("jacket", 2), ("helmet", 1), ("rope", 1)]:
        await click(pg, f"[data-act=cl-pick][data-k={kk}][data-v='{v}']")
        await run(pg, 60)
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=f"{OUT}/{name}/9-climber.png")
    await ctx.close()
    # 2. Tower Defense, mid-wave
    ctx, pg = await page(br, w, h, dsf)
    await click(pg, "[data-act=td-setup]")
    await run(pg, 500)
    await click(pg, "[data-act=td-go]")
    await run(pg, 800)
    for _ in range(2):
        k = await pg.evaluate(RIGHT)
        await click(pg, f"[data-act=choose][data-k='{k}']")
        await run(pg, 200)
        await click(pg, "#act button")
        await run(pg, 1500, 100)
        await click(pg, "#act button")
        await run(pg, 600)
    await pg.evaluate("""(()=>{const E=__t.tdEng,T=__t.td.T;T.cash+=4000;
      [['archer',3,3,2],['frost',5,4,1],['cannon',4,7,1],['mage',6,6,2],['archer',2,10,1],['blade',6,10,1]].forEach(([k,c,r,lv])=>{const w=E.tdBuild(T,k,c,r);if(w)for(let i=0;i<lv;i++)E.tdUpgrade(T,w);});})()""")
    await run(pg, 600)
    await click(pg, "[data-act=td-wave]")
    await run(pg, 200)
    await click(pg, "[data-act=td-speed]")
    await run(pg, 4600, 33)
    await pg.evaluate("window.scrollTo(0,0)")
    await pg.screenshot(path=f"{OUT}/{name}/8-tower-defense.png")
    await ctx.close()
    print(name, "done", flush=True)


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for s in SIZES:
            await shots(br, *s)
        await br.close()

if __name__ == "__main__":
    asyncio.run(main())
