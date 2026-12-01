# Native-shell checks with a fake Capacitor bridge: reminders, haptics, and Daily Climb results posting.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json
from playwright.async_api import async_playwright
FAKE = """
window.__calls=[];
window.APP_CONFIG={native:true,dailyUrl:'https://daily.example/api/daily'};
window.Capacitor={isNativePlatform:()=>true,registerPlugin:(n)=>new Proxy({}, {get:(t,m)=>async(...a)=>{window.__calls.push([n,m,a]);return m==='requestPermissions'?{display:'granted'}:{};}})};
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844})
        await ctx.add_init_script(FAKE)
        pg = await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e))); posted=[]
        async def daily(route):
            if route.request.method == "POST":
                posted.append(json.loads(route.request.post_data)); await route.fulfill(status=200, content_type="application/json", body='{"ok":true,"counted":true}')
            else:
                await route.fulfill(status=200, content_type="application/json", body=json.dumps({"counts":[5,9,12,10,8,6,4,2,1,1,0]}))
        await pg.route("https://daily.example/**", daily)
        await pg.goto("http://127.0.0.1:8765/index.html?debug"); await pg.wait_for_selector(".hero")
        await pg.wait_for_function("!document.querySelector('[data-act=climb]').disabled", timeout=20000)
        await pg.click("[data-act=settings]"); await pg.wait_for_timeout(300)
        has = await pg.query_selector("input[name=remind][value='20']")
        print("reminder setting shown:", bool(has))
        if has: await has.check(); await pg.wait_for_timeout(500)
        print("plugin calls:", await pg.evaluate("window.__calls.map(c=>c[0]+'.'+c[1])"))
        await pg.click("[data-act=close]"); await pg.wait_for_timeout(300)
        # climb: one right, then a miss -> result posts and the chart says how everyone did
        await pg.click("[data-act=climb]"); await pg.wait_for_selector(".qcard")
        for right in (True, False):
            k = await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
            await pg.click(f".ch >> nth={k if right else (k+1)%5}"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(300)
            await pg.click("[data-act=next]"); await pg.wait_for_timeout(300)
        await pg.wait_for_timeout(1200)
        print("posted:", posted)
        print("chart:", (await pg.inner_text("#curvebox")).replace("\n"," | ")[-110:])
        calls = await pg.evaluate("window.__calls.map(c=>c[0]+'.'+c[1])")
        print("haptics used:", any(c.startswith("Haptics") for c in calls))
        print("errors:", errs)
        await b.close()
asyncio.run(main())
