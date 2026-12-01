import asyncio, sys, json
from playwright.async_api import async_playwright
OUT = "/home/claude/sustained/review/shots"
async def main():
    import os; os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=sys.argv[1] if len(sys.argv) > 1 else "light")
        pg = await ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
        await pg.goto("http://127.0.0.1:8765/index.html")
        await pg.wait_for_selector(".hero", timeout=8000)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=f"{OUT}/01-home.png", full_page=True)
        # rapid fire
        await pg.click("[data-act=start-lr]")
        await pg.wait_for_selector(".qcard")
        await pg.click(".sen >> nth=0")
        await pg.click(".x >> nth=4")
        await pg.screenshot(path=f"{OUT}/02-question.png", full_page=False)
        await pg.click(".ch >> nth=1")
        await pg.click("[data-act=check]")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=f"{OUT}/03-checked.png", full_page=False)
        await pg.screenshot(path=f"{OUT}/03b-checked-full.png", full_page=True)
        # finish set quickly
        for i in range(10):
            nxt = await pg.query_selector("[data-act=next]")
            if not nxt: break
            await nxt.click(); await pg.wait_for_timeout(150)
            if await pg.query_selector(".resh"): break
            await pg.click(".ch >> nth=0"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(200)
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f"{OUT}/04-results.png", full_page=True)
        # close any modal
        if await pg.is_visible("#modal"):
            await pg.click("#modal [data-act=close]")
        # logic drill
        await pg.click("[data-act=tab][data-go=home] >> nth=0") if await pg.query_selector(".resh [data-act=tab]") else None
        await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero")
        await pg.click("#tabs [data-go=drill]"); await pg.wait_for_selector(".typecard")
        await pg.click("[data-act=drill][data-d=translate]"); await pg.wait_for_selector(".drill")
        await pg.screenshot(path=f"{OUT}/05-drill.png")
        await pg.click(".ch >> nth=0"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/06-drill-checked.png")
        # blitz
        await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero")
        await pg.click("#tabs [data-go=drill]"); await pg.wait_for_selector(".typecard")
        await pg.click("[data-act=blitz]"); await pg.wait_for_selector(".bhead")
        for i in range(4):
            await pg.click(".ch >> nth=0"); await pg.wait_for_timeout(950)
        await pg.screenshot(path=f"{OUT}/07-blitz.png")
        await pg.click("[data-act=quit] >> nth=0"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=f"{OUT}/08-blitz-results.png", full_page=True)
        # drill tab
        await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero"); await pg.click("[data-go=drill]"); await pg.wait_for_selector(".typecard")
        await pg.click("[data-act=type][data-t=flaw]"); await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/09-drilltab.png", full_page=True)
        await pg.click("[data-go=learn]"); await pg.wait_for_selector(".lrow")
        await pg.click("[data-act=lesson][data-l=conditional]"); await pg.wait_for_selector(".lesson")
        await pg.screenshot(path=f"{OUT}/10-lesson.png", full_page=True)
        await pg.click("[data-go=stats]"); await pg.wait_for_selector(".trophies")
        await pg.screenshot(path=f"{OUT}/11-stats.png", full_page=True)
        await pg.click("[data-go=log]"); await pg.wait_for_selector("#logform")
        await pg.fill("[name=pt]", "140"); await pg.fill("[name=sec]", "2"); await pg.fill("[name=qn]", "17")
        await pg.click("#logform [type=submit]"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=f"{OUT}/12-log.png", full_page=True)
        await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero")
        await pg.click("[data-act=settings]"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/13-settings.png")
        # new question families: open Drill tab types and run one question from several sub-types
        await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero")
        await pg.wait_for_timeout(1500)
        await pg.click("[data-go=drill]"); await pg.wait_for_selector(".typecard")
        await pg.screenshot(path=f"{OUT}/14-drilltab-all.png", full_page=True)
        for i, sub in enumerate(["exp-except", "method-reply", "agr", "mbf-cond", "prc-nec", "wkn-measure", "mss"]):
            await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_selector(".hero"); await pg.wait_for_timeout(1200)
            await pg.click("[data-go=drill]"); await pg.wait_for_selector(".typecard")
            t = {"exp-except": "par", "method-reply": "method", "agr": "agr", "mbf-cond": "mbf", "prc-nec": "prc", "wkn-measure": "wkn", "mss": "mss"}[sub]
            await pg.click(f"[data-act=type][data-t={t}]"); await pg.wait_for_timeout(200)
            btn = await pg.query_selector(f"[data-act=drill-sub][data-s='{sub}']")
            if not btn:
                errs.append(f"no drill button for {sub}"); continue
            await btn.click(); await pg.wait_for_selector(".qcard")
            await pg.screenshot(path=f"{OUT}/15-{i}-{sub}.png", full_page=True)
            await pg.click(".ch >> nth=2"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{OUT}/16-{i}-{sub}-checked.png", full_page=True)
        print("ERRORS:", json.dumps(errs, indent=1) if errs else "none")
        await b.close()
asyncio.run(main())
