#!/usr/bin/env python3
"""Capture real app screens (390x844 at 3x) for the promo videos.

Seeds a believable practice history (bank questions only, so it loads instantly),
then saves: home, climb question, checked question with explanations, climb results,
and the Drill tab. Needs the app served at APP (python3 -m http.server 8765 from site/).
"""
import asyncio, json, os, random, sys, datetime
from playwright.async_api import async_playwright

APP = os.environ.get("APP_URL", "http://127.0.0.1:8765/index.html?debug")
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/promo-out/screens"
DAY = 86400000


def seed_state():
    rnd = random.Random(4)
    now = int(datetime.datetime.now().timestamp() * 1000)
    ids = [f"q{n:02d}" for n in range(1, 46)]
    att, q = [], {}
    for i in range(46):
        qid = ids[i % len(ids)]
        ok = 1 if rnd.random() < 0.76 else 0
        t = now - (45 - i) * DAY // 5
        att.append([t, "lr", qid, ok, 60000 + rnd.randint(-20000, 40000)])
        s = q.setdefault(qid, {"n": 0, "c": 0, "box": 0, "due": now + 3 * DAY, "miss": 0, "flag": 0, "last": t})
        s["n"] += 1
        s["c"] += ok
    today = datetime.date.today()
    days = {(today - datetime.timedelta(days=d)).isoformat(): 1 for d in range(1, 12)}
    hist = [{"d": (today - datetime.timedelta(days=d)).isoformat(), "steps": s}
            for d, s in zip(range(2, 32), [3, 5, 4, 6, 2, 7, 4, 5, 8, 3, 6, 4, 5, 10, 6, 3, 5, 7, 4, 6, 2, 5, 9, 4, 6, 5, 3, 7, 5, 4])]
    proj = [{"d": (today - datetime.timedelta(days=d)).isoformat(), "sc": sc} for d, sc in zip(range(14, 0, -1),
            [144, 145, 145, 146, 147, 147, 148, 149, 149, 150, 151, 151, 152, 152])]
    ach = {k: now - DAY for k in ["first", "streak3", "streak7", "sets10", "why10", "perfect"]}
    return {"v": 2, "created": now - 40 * DAY, "att": att, "q": q, "days": days, "xp": 2380,
            "climbHist": hist, "projHist": proj, "projSeen": now, "ach": ach,
            "settings": {"pace": "off", "setLen": 5, "focus": "cc", "notation": "slash", "autoNext": True,
                         "sound": False, "goal": 60, "remind": "off", "allexp": False, "expTap": 1}}


async def close_modal(pg):
    await pg.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())")
    for _ in range(3):
        b = await pg.query_selector("[data-act=closemodal]:visible")
        if not b:
            return
        await b.click()
        await pg.wait_for_timeout(250)


def answer_key_js():
    return "(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans);})()"


async def main():
    os.makedirs(OUT, exist_ok=True)
    state = json.dumps(seed_state())
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, color_scheme="light")
        await ctx.add_init_script(f"if(!sessionStorage.getItem('seeded')){{localStorage.setItem('lsat-reps-v2', JSON.stringify({state}));localStorage.setItem('sustained-auth-skip','1');sessionStorage.setItem('seeded','1');}}")
        pg = await ctx.new_page()
        await pg.goto(APP)
        await pg.wait_for_selector(".hero", timeout=10000)
        await pg.wait_for_function("window.__t && Object.keys(window.__t.Q).length > 200", timeout=10000)
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(700)
        await close_modal(pg)
        await pg.screenshot(path=f"{OUT}/home.png")
        # Daily Climb: first question, then answer it correctly and show the explanation
        await pg.click("[data-act=climb]")
        await pg.wait_for_selector(".qcard", timeout=5000)
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/climbq.png")
        k = await pg.evaluate(answer_key_js())
        await pg.click(f".ch >> nth={k}")
        await pg.click("[data-act=check]")
        await pg.wait_for_timeout(2600)
        await close_modal(pg)
        await pg.evaluate("window.scrollTo(0, 0)")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/explain-top.png")
        await pg.evaluate("(()=>{const v=document.querySelector('.vrow')||document.querySelector('.cwrap');window.scrollTo(0,v.getBoundingClientRect().top+scrollY-70);})()")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=f"{OUT}/explain.png")
        # climb four more camps, then miss one on purpose to reach the results screen
        for step in range(5):
            await close_modal(pg)
            await pg.click("[data-act=next]")
            await pg.wait_for_timeout(500)
            k = await pg.evaluate(answer_key_js())
            await pg.click(f".ch >> nth={k if step < 4 else (k + 1) % 5}")
            await pg.click("[data-act=check]")
            await pg.wait_for_timeout(700)
        await close_modal(pg)
        await pg.click("[data-act=next]")
        await pg.wait_for_timeout(1500)
        await close_modal(pg)
        await pg.evaluate("window.scrollTo(0, 0)")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/results.png")
        await pg.screenshot(path=f"{OUT}/results-full.png", full_page=True)
        await pg.goto(APP)
        await pg.wait_for_selector(".hero", timeout=10000)
        await pg.wait_for_timeout(800)
        await close_modal(pg)
        await pg.screenshot(path=f"{OUT}/home-after.png")
        await pg.click("#tabs [data-go=drill]")
        await pg.wait_for_timeout(1000)
        await pg.screenshot(path=f"{OUT}/drill.png")
        await b.close()
    print("saved to", OUT)


if __name__ == "__main__":
    asyncio.run(main())
