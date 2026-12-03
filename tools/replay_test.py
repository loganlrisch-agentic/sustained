# Climb again (Pro): fresh ladders on the same mountain, pause and resume, once-a-day summit bonus,
# nothing extra posted to the leaderboard, and the paywall for free users.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json
from playwright.async_api import async_playwright
SHOTS="/home/claude/sustained/review/shots/"
async def setup(p, w=390, h=844):
    b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = await b.new_context(viewport={"width":w,"height":h})
    await ctx.add_init_script("""window.APP_CONFIG={supabaseUrl:'https://sb.example',supabaseKey:'anon'};
      localStorage.setItem('sustained-auth',JSON.stringify({access_token:'at',refresh_token:'rt',expires_at:Date.now()+36e5,user:{id:'u1',email:'t@example.com'}}));""")
    pg = await ctx.new_page(); pg.errs=[]; pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.posted=[]
    async def sb(route):
        u, m = route.request.url, route.request.method
        if "/rest/v1/climb_results" in u: pg.posted.append(json.loads(route.request.post_data)); return await route.fulfill(status=201, body="")
        if "/rpc/climb_counts" in u: return await route.fulfill(status=200, content_type="application/json", body=json.dumps([40,62,75,81,70,55,38,24,14,7,3]))
        if "/rest/v1/progress" in u: return await route.fulfill(status=200 if m=="GET" else 201, content_type="application/json", body="[]" if m=="GET" else "")
        return await route.fulfill(status=204, body="")
    await pg.route("https://sb.example/**", sb)
    await pg.goto("http://127.0.0.1:8765/index.html?debug"); await pg.wait_for_selector(".hero")
    await pg.wait_for_function("document.querySelector('[data-act=climb]') && !document.querySelector('[data-act=climb]').disabled", timeout=20000)
    return b, pg
async def closemodal(pg):
    if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
        await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(200)
async def nxt(pg):
    await pg.wait_for_timeout(150); await closemodal(pg); await pg.click("[data-act=next]"); await pg.wait_for_timeout(200)
async def answer(pg, right=True):
    await closemodal(pg)
    k = await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
    await pg.click(f".ch >> nth={k if right else (k+1)%5}"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(250); await closemodal(pg)
async def again(pg):
    for _ in range(3): await pg.wait_for_timeout(300); await closemodal(pg)
    await pg.click("[data-act=climb-again]")
async def kicker(pg): return await pg.inner_text(".chm .kicker")
async def main():
    async with async_playwright() as p:
        b, pg = await setup(p)
        daily = await pg.evaluate("__t.climbIds(new Date().toLocaleDateString('en-CA'))")
        # official climb: out at camp 3
        await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
        for i in range(3): await answer(pg); await nxt(pg)
        await answer(pg, False); await nxt(pg); await pg.wait_for_timeout(1200)
        print("official results has Climb again:", await pg.evaluate("!!document.querySelector('[data-act=climb-again]')"))
        await pg.screenshot(path=SHOTS+"60-official-results.png", full_page=True)
        # climb 2
        await again(pg); await pg.wait_for_selector(".qcard")
        r1 = await pg.evaluate("__t.sess.items.map(x=>x.id)")
        print("climb 2 kicker:", await kicker(pg), "| ladder:", await pg.evaluate("__t.sess.items.map(x=>__t.Q[x.id].type+'/'+__t.Q[x.id].diff).join(' ')"))
        print("climb 2 overlap with daily:", len(set(r1)&set(daily)), "| distinct stimuli:", await pg.evaluate("new Set(__t.sess.items.map(x=>__t.Q[x.id].stim)).size"))
        await pg.screenshot(path=SHOTS+"61-climb2-q1.png")
        for i in range(2): await answer(pg); await nxt(pg)
        await pg.click("[data-act=quit]"); await pg.wait_for_timeout(500)
        btn = await pg.inner_text("[data-act=climb-again]")
        print("home after pause:", btn.replace("\n"," | "))
        await pg.screenshot(path=SHOTS+"62-home-paused.png", full_page=True)
        await pg.reload(); await pg.wait_for_selector("[data-act=climb-again]")
        await again(pg); await pg.wait_for_selector(".qcard")
        print("resumed:", await kicker(pg), "| same ladder:", (await pg.evaluate("__t.sess.items.map(x=>x.id)"))==r1)
        xp0 = await pg.evaluate("__t.state.xp")
        for i in range(8): await answer(pg); await nxt(pg)
        await pg.wait_for_timeout(1500)
        print("climb 2 results:", (await pg.inner_text(".hero")).replace("\n"," | ")[:330])
        print("climb state:", await pg.evaluate("JSON.stringify(__t.state.climb)"), "| replay:", await pg.evaluate("JSON.stringify({...__t.state.climbX,ids:undefined})"))
        await pg.screenshot(path=SHOTS+"63-climb2-summit.png", full_page=True)
        # climb 3: summit again, no second bonus
        await again(pg); await pg.wait_for_selector(".qcard")
        r2 = await pg.evaluate("__t.sess.items.map(x=>x.id)")
        print("climb 3 kicker:", await kicker(pg), "| overlap with daily/climb 2:", len(set(r2)&set(daily)), len(set(r2)&set(r1)))
        for i in range(10): await answer(pg); await nxt(pg)
        await pg.wait_for_timeout(1500)
        print("climb 3 xp line:", await pg.inner_text(".xpline"), "| bonus paid:", await pg.evaluate("JSON.stringify({paid:__t.state.climbX.paid,paidN:__t.state.climbX.paidN,n:__t.state.climbX.n,best:__t.state.climbX.best})"))
        await closemodal(pg); await pg.click("[data-act=tab][data-go=home]"); await pg.wait_for_timeout(600)
        print("home hero:", (await pg.inner_text(".hero")).replace("\n"," | ")[-160:])
        await pg.screenshot(path=SHOTS+"64-home-after.png", full_page=True)
        print("hist:", await pg.evaluate("JSON.stringify(__t.state.climbHist)"), "| posted:", pg.posted)
        # free user
        await pg.evaluate("__t.free=true"); await pg.click("[data-act=tab][data-go=home]"); await pg.wait_for_timeout(400)
        print("free button:", (await pg.inner_text("[data-act=climb-again]")).replace("\n"," | "))
        await pg.screenshot(path=SHOTS+"65-home-free.png", full_page=True)
        await again(pg); await pg.wait_for_timeout(500)
        print("paywall:", (await pg.inner_text("#modal h2")), "|", (await pg.inner_text("#modal .pwl")).replace("\n"," / "))
        await pg.screenshot(path=SHOTS+"66-paywall.png")
        print("errors:", pg.errs); await b.close()
        # wide layout look
        b, pg = await setup(p, 1280, 800)
        await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
        await answer(pg, False); await nxt(pg); await pg.wait_for_timeout(1200)
        await pg.click("[data-act=tab][data-go=home]"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=SHOTS+"67-home-wide.png")
        await again(pg); await pg.wait_for_selector(".qcard"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=SHOTS+"68-climb2-wide.png")
        print("wide errors:", pg.errs); await b.close()
asyncio.run(main())
