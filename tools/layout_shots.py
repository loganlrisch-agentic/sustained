#!/usr/bin/env python3
"""Screenshot the main screens at phone, phone-landscape, iPad and laptop sizes.

Usage: python3 tools/layout_shots.py OUT_DIR [size ...]
Sizes: phone, land, landmax, ipad, ipadland, ipad13, split, laptop, small
Needs the app served at APP_URL (python3 -m http.server 8765 from site/).
"""
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "marketing"))
from capture_screens import seed_state, close_modal, answer_key_js  # noqa: E402
from playwright.async_api import async_playwright

APP = os.environ.get("APP_URL", "http://127.0.0.1:8765/index.html?debug")
SIZES = {
    "phone": (390, 844), "land": (844, 390), "landmax": (932, 430), "small": (375, 667),
    "ipad": (820, 1180), "ipadland": (1180, 820), "ipad13": (1032, 1376), "split": (507, 820),
    "laptop": (1440, 900),
}


async def shoot(b, out, name, w, h, dsf):
    ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, color_scheme="light")
    state = json.dumps(seed_state())
    await ctx.add_init_script(f"if(!sessionStorage.getItem('seeded')){{localStorage.setItem('lsat-reps-v2', JSON.stringify({state}));localStorage.setItem('sustained-auth-skip','1');sessionStorage.setItem('seeded','1');}}")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(APP)
    await pg.wait_for_selector(".hero", timeout=10000)
    await pg.wait_for_function("window.__t && Object.keys(window.__t.Q).length > 200", timeout=10000)
    await pg.evaluate("document.fonts.ready")
    await pg.wait_for_timeout(600)
    await close_modal(pg)
    await pg.screenshot(path=f"{out}/{name}-home.png")
    await pg.click("[data-act=climb]")
    await pg.wait_for_selector(".qcard", timeout=5000)
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=f"{out}/{name}-q.png")
    k = await pg.evaluate(answer_key_js())
    await pg.click(f".ch >> nth={(k + 1) % 5}")
    await pg.wait_for_timeout(150)
    await pg.screenshot(path=f"{out}/{name}-picked.png")
    await pg.click("[data-act=check]")
    await pg.wait_for_timeout(1400)
    await close_modal(pg)
    await pg.evaluate("window.scrollTo(0,0)")
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=f"{out}/{name}-checked.png")
    await pg.screenshot(path=f"{out}/{name}-checked-full.png", full_page=True)
    await pg.goto(APP)
    await pg.wait_for_selector(".hero", timeout=10000)
    await pg.wait_for_timeout(500)
    await close_modal(pg)
    await pg.click("#tabs [data-go=drill]")
    await pg.wait_for_timeout(700)
    await pg.screenshot(path=f"{out}/{name}-drill.png")
    await pg.click("#tabs [data-go=stats]") if await pg.query_selector("#tabs [data-go=stats]") else None
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=f"{out}/{name}-tab3.png")
    await ctx.close()
    return errs


async def main():
    out = sys.argv[1]
    names = sys.argv[2:] or list(SIZES)
    dsf = float(os.environ.get("DSF", "1"))
    os.makedirs(out, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for n in names:
            w, h = SIZES[n]
            errs = await shoot(b, out, n, w, h, dsf)
            print(n, w, h, "errors:" if errs else "ok", "; ".join(errs)[:300])
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
