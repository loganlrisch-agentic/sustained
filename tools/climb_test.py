# Daily Climb checks: miss, summit, global results (mocked server), pause and resume, stale climbs, dark mode.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json, sys
from playwright.async_api import async_playwright
SHOTS="/home/claude/sustained/review/shots/"
COUNTS=[40,62,75,81,70,55,38,24,14,7,3]
async def setup(p, scheme="light", global_=False):
    b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = await b.new_context(viewport={"width":390,"height":844}, color_scheme=scheme)
    if global_:
        await ctx.add_init_script("""window.APP_CONFIG={supabaseUrl:'https://sb.example',supabaseKey:'anon'};
          localStorage.setItem('sustained-auth',JSON.stringify({access_token:'at',refresh_token:'rt',expires_at:Date.now()+36e5,user:{id:'u1',email:'t@example.com'}}));""")
    pg = await ctx.new_page(); pg.errs=[]; pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.posted=[]
    async def sb(route):
        u, m = route.request.url, route.request.method
        if "/rest/v1/climb_results" in u:
            pg.posted.append(json.loads(route.request.post_data)); return await route.fulfill(status=201, body="")
        if "/rpc/climb_counts" in u:
            c=list(COUNTS)
            for x in pg.posted: c[x["steps"]]+=1
            return await route.fulfill(status=200, content_type="application/json", body=json.dumps(c))
        if "/rest/v1/progress" in u:
            return await route.fulfill(status=200 if m=="GET" else 201, content_type="application/json", body="[]" if m=="GET" else "")
        return await route.fulfill(status=204, body="")
    await pg.route("https://sb.example/**", sb)
    await pg.goto("http://127.0.0.1:8765/index.html?debug"); await pg.wait_for_selector(".hero")
    await pg.wait_for_function("document.querySelector('[data-act=climb]') && !document.querySelector('[data-act=climb]').disabled", timeout=20000)
    return b, pg
async def closemodal(pg):
    if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
        await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(200)
async def answer(pg, right=True):
    await closemodal(pg)
    k = await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
    await pg.click(f".ch >> nth={k if right else (k+1)%5}"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(250); await closemodal(pg)
async def hero(pg): return (await pg.inner_text(".hero")).replace("\n"," | ")[:230]

async def run_miss(p, scheme):
    b,pg = await setup(p, scheme)
    await pg.screenshot(path=SHOTS+f"40-home-{scheme}.png")
    await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
    await pg.screenshot(path=SHOTS+f"41-step1-{scheme}.png")
    for i in range(3): await answer(pg); await pg.click("[data-act=next]"); await pg.wait_for_timeout(250)
    await pg.screenshot(path=SHOTS+f"42-step4-{scheme}.png")
    await answer(pg, False); lbl = await pg.inner_text("[data-act=next]"); await pg.click("[data-act=next]")
    await pg.wait_for_timeout(3800); await pg.screenshot(path=SHOTS+f"43-out-{scheme}.png", full_page=True)
    print(f"[miss/{scheme}] next label:", lbl, "| results:", await hero(pg))
    await pg.click("[data-act=tab][data-go=home]"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=SHOTS+f"44-home-done-{scheme}.png")
    print(f"[miss/{scheme}] home:", await hero(pg), "| buttons on page:", await pg.evaluate("document.querySelectorAll('#view button').length"))
    print(f"[miss/{scheme}] errors:", pg.errs); await b.close()

async def run_summit(p):
    b,pg = await setup(p, "light", True)
    ids = await pg.evaluate("__t.climbIds(new Date().toLocaleDateString('en-CA')).map(id=>__t.Q[id].type+'/'+__t.Q[id].diff)")
    print("[summit] ladder:", ids)
    await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
    for i in range(10):
        await answer(pg); lbl = await pg.inner_text("[data-act=next]"); await pg.click("[data-act=next]"); await pg.wait_for_timeout(250)
    await pg.wait_for_timeout(3800); await pg.screenshot(path=SHOTS+"45-summit.png", full_page=True)
    print("[summit] last label:", lbl, "| results:", await hero(pg))
    print("[summit] posted:", pg.posted, "| state:", await pg.evaluate("JSON.stringify(__t.state.climb)"), "| xp:", await pg.evaluate("__t.state.xp"))
    print("[summit] errors:", pg.errs); await b.close()

async def run_global_mid(p):
    b,pg = await setup(p, "light", True)
    await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
    for i in range(5): await answer(pg); await pg.click("[data-act=next]"); await pg.wait_for_timeout(200)
    await answer(pg, False); await pg.click("[data-act=next]"); await pg.wait_for_timeout(3800)
    await pg.screenshot(path=SHOTS+"46-global-out5.png", full_page=True)
    print("[global] results:", await hero(pg)); print("[global] posted:", pg.posted, "errors:", pg.errs); await b.close()

async def run_pause(p):
    b,pg = await setup(p)
    await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
    first = await pg.evaluate("__t.sess.items.map(x=>x.id)")
    for i in range(2): await answer(pg); await pg.click("[data-act=next]"); await pg.wait_for_timeout(200)
    await pg.click("[data-act=quit]"); await pg.wait_for_timeout(500)
    print("[pause] after back:", await hero(pg))
    await pg.screenshot(path=SHOTS+"47-paused.png")
    await pg.reload(); await pg.wait_for_selector(".hero"); await pg.wait_for_function("!document.querySelector('[data-act=climb]').disabled", timeout=20000)
    print("[pause] after reload:", await hero(pg))
    await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
    s = await pg.evaluate("({i:__t.sess.i,ids:__t.sess.items.map(x=>x.id),res:__t.sess.res.length})")
    print("[pause] resumed at index", s["i"], "same ladder:", s["ids"]==first, "res:", s["res"], "| header:", (await pg.inner_text(".chm")).strip())
    await answer(pg, False); await pg.click("[data-act=next]"); await pg.wait_for_timeout(1500)
    print("[pause] results:", await hero(pg))
    # missed, then the app closes before results: must be settled on next load
    await pg.evaluate("""(()=>{const k='lsat-reps-v2',s=JSON.parse(localStorage.getItem(k));const y=new Date(Date.now()-864e5).toLocaleDateString('en-CA');s.climb={d:y,steps:4,done:false,won:false,out:false};s.climbHist=[];localStorage.setItem(k,JSON.stringify(s));})()""")
    await pg.reload(); await pg.wait_for_selector(".hero"); await pg.wait_for_timeout(800)
    print("[stale] hist:", await pg.evaluate("JSON.stringify(__t.state.climbHist)"), "| climb:", await pg.evaluate("JSON.stringify(__t.state.climb)"), "| hero:", await hero(pg))
    print("[pause] errors:", pg.errs); await b.close()

async def main():
    async with async_playwright() as p:
        which = sys.argv[1:] or ["miss","summit","global","pause","dark"]
        if "miss" in which: await run_miss(p, "light")
        if "dark" in which: await run_miss(p, "dark")
        if "summit" in which: await run_summit(p)
        if "global" in which: await run_global_mid(p)
        if "pause" in which: await run_pause(p)
asyncio.run(main())
