# Accounts, paywall and free tier, with a fake iOS bridge and a fake Supabase.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json, sys
from playwright.async_api import async_playwright
SHOTS = "/home/claude/sustained/review/shots/"
INTRO = "--intro" in sys.argv
FAKE = """
window.APP_CONFIG={native:true,supabaseUrl:'https://sb.example',supabaseKey:'anon-key',siteUrl:'https://sustained.example'};
window.__calls=[];
const products=[{id:'sustained.pro.monthly',title:'Monthly',price:'$19.99',priceValue:19.99,currency:'USD',period:{unit:'month',value:1},intro:{mode:'freeTrial',price:'$0.00',priceValue:0,unit:'week',value:1,periods:1,eligible:true}},
 {id:'sustained.pro.yearly',title:'Yearly',price:'$119.99',priceValue:119.99,currency:'USD',period:{unit:'year',value:1}%INTRO%}];
const impl={Sustained:{getProducts:async()=>({products}),purchase:async a=>({status:'purchased',active:[{id:a.id,expires:Date.now()+30*864e5}]}),
 entitlements:async()=>({active:[]}),restore:async()=>({active:[]}),signInWithApple:async a=>({identityToken:'apple-token',nonce:a.nonce}),manageSubscriptions:async()=>({}),addListener:async()=>({remove(){}})}};
window.Capacitor={isNativePlatform:()=>true,registerPlugin:(n)=>new Proxy({}, {get:(t,m)=>async(...a)=>{window.__calls.push([n,m,a]);const f=impl[n]&&impl[n][m];return f?f(...a):(m==='requestPermissions'?{display:'granted'}:{});}})};
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2)
        intro = ",intro:{mode:'payUpFront',price:'$39.99',priceValue:39.99,unit:'year',value:1,periods:1,eligible:true}" if INTRO else ""
        await ctx.add_init_script(FAKE.replace("%INTRO%", intro).replace("price:'$39.99',priceValue:39.99,currency:'USD',period:{unit:'year'", "price:'$79.99',priceValue:79.99,currency:'USD',period:{unit:'year'" if INTRO else "price:'$39.99',priceValue:39.99,currency:'USD',period:{unit:'year'"))
        pg = await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e))); hits=[]
        db = {"progress": None}
        async def sb(route):
            u, m = route.request.url, route.request.method
            body = route.request.post_data
            hits.append(f"{m} {u.split('sb.example')[1].split('?')[0]}")
            session = {"access_token":"at","refresh_token":"rt","expires_in":3600,"user":{"id":"u1","email":"logan@example.com"}}
            if "/auth/v1/otp" in u: return await route.fulfill(status=200, body="{}", content_type="application/json")
            if "/auth/v1/verify" in u or "grant_type=id_token" in u:
                if "/verify" in u and json.loads(body).get("token") != "123456": return await route.fulfill(status=403, body='{"msg":"Token has expired or is invalid"}', content_type="application/json")
                return await route.fulfill(status=200, body=json.dumps(session), content_type="application/json")
            if "/rest/v1/progress" in u:
                if m == "GET": return await route.fulfill(status=200, body=json.dumps([db["progress"]] if db["progress"] else []), content_type="application/json")
                db["progress"] = {"state": json.loads(body)["state"]}; return await route.fulfill(status=201, body="")
            if "/rest/v1/climb_results" in u: return await route.fulfill(status=201, body="")
            if "/rpc/climb_counts" in u: return await route.fulfill(status=200, body=json.dumps([3,5,9,12,10,7,5,3,2,1,1]), content_type="application/json")
            if "/rpc/delete_my_account" in u: return await route.fulfill(status=204, body="")
            if "/auth/v1/logout" in u: return await route.fulfill(status=204, body="")
            return await route.fulfill(status=404, body="{}")
        await pg.route("https://sb.example/**", sb)
        await pg.goto("http://127.0.0.1:8765/index.html?debug"); await pg.wait_for_selector(".auth")
        await pg.screenshot(path=SHOTS+"80-auth.png")
        await pg.click("[data-act=auth-email]"); await pg.fill("input[name=email]", "logan@example.com"); await pg.click("#authform [type=submit]")
        await pg.wait_for_selector("input[name=code]"); await pg.fill("input[name=code]", "111111"); await pg.click("#authform [type=submit]")
        await pg.wait_for_selector(".autherr"); print("bad code:", await pg.inner_text(".autherr"))
        await pg.fill("input[name=code]", "123456"); await pg.click("#authform [type=submit]")
        await pg.wait_for_selector(".hero:not(.auth)"); await pg.wait_for_timeout(600)
        print("home warm-up:", (await pg.inner_text("[data-act=start-lr]")).replace("\n"," | "))
        await pg.evaluate("__t.state.free={d:new Date().toLocaleDateString('en-CA'),n:15}")
        await pg.click("[data-act=start-lr]"); await pg.wait_for_selector("#plans .plan"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=SHOTS+("82-paywall-intro.png" if INTRO else "81-paywall.png"))
        print("plans:", (await pg.inner_text("#plans")).replace("\n"," | "))
        await pg.click("[data-act=plan][data-id='sustained.pro.monthly']"); await pg.click("#buybtn"); await pg.wait_for_timeout(800)
        print("after buy, warm-up:", (await pg.inner_text("[data-act=start-lr]")).replace("\n"," | "))
        await pg.click("[data-act=settings]"); await pg.wait_for_timeout(300)
        print("settings account:", (await pg.inner_text(".setacct")).replace("\n"," | "))
        await pg.click("[data-act=delete-account]"); await pg.click("[data-act=delete-yes]"); await pg.wait_for_selector(".auth"); await pg.wait_for_timeout(300)
        await pg.click("[data-act=auth-apple]"); await pg.wait_for_selector(".hero:not(.auth)")
        # optional sign-in: a fresh visitor can skip, and isn't asked again
        p3 = await ctx.new_page(); await p3.route("https://sb.example/**", sb)
        await p3.goto("http://127.0.0.1:8765/index.html?debug")
        await p3.evaluate("localStorage.clear()"); await p3.reload(); await p3.wait_for_selector(".auth")
        await p3.click("[data-act=auth-skip]"); await p3.wait_for_selector(".hero:not(.auth)"); await p3.reload(); await p3.wait_for_selector(".hero")
        print("after skip and reload, sign-in screen shown again:", await p3.evaluate("!!document.querySelector('.auth')"))
        print("apple sign-in ok; supabase calls:", hits)
        print("errors:", errs); await b.close()
asyncio.run(main())
