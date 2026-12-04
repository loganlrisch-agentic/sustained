"""Island flow test: tab dot, shells from questions, the first-visit tour, a newcomer by ferry,
upgrade, move, store and re-place, wishes and gifts, paths, rank up, clearing land, rename,
villager panels, music toggle, the Stats/Official log switch, and saving across a reload.
Run with the site served at http://127.0.0.1:8765 (python3 -m http.server 8765 in site/)."""
import asyncio, os, sys
from playwright.async_api import async_playwright
URL = "http://127.0.0.1:8765/index.html?debug"
OUT = os.path.join(os.path.dirname(__file__), "..", "review", "isle")
fails = []
def check(ok, what):
    print(("   ok   " if ok else "   FAIL ") + what)
    if not ok: fails.append(what)
async def closemodal(pg):
    for _ in range(3):
        if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
            await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(150)
async def clk(pg, sel):
    for _ in range(5):
        await closemodal(pg)
        try:
            await pg.click(sel, timeout=2000); return
        except Exception:
            await pg.wait_for_timeout(300)
    await pg.click(sel)
async def open_build(pg):
    if not await pg.evaluate("__t.isEng.ui.open==='build'"): await clk(pg, "#isbuildbtn")
    await pg.wait_for_selector("#issheet .iscats")
async def answer(pg, n):
    for _ in range(n):
        await closemodal(pg)
        k = await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
        await pg.click(f".ch >> nth={k}"); await pg.click("[data-act=check]"); await pg.wait_for_timeout(200); await closemodal(pg)
        await pg.click("[data-act=next]"); await pg.wait_for_timeout(200)
# screen position of a world point, after centering the camera on it
TOSCREEN = """([wx,wy,center])=>{const E=__t.isEng,cam=E.cam,cv=document.querySelector('.iscv');if(center){cam.x=wx;cam.y=wy-20;}
  const r=cv.getBoundingClientRect(),x0=Math.round(cam.x-cv.width/2),y0=Math.round(cam.y-cv.height/2);
  return [r.left+(wx-x0+.5)/cv.width*r.width, r.top+(wy-y0+.5)/cv.height*r.height];}"""
async def tap_world(pg, wx, wy, center=True):
    x, y = await pg.evaluate(TOSCREEN, [wx, wy, center]); await pg.wait_for_timeout(60)
    if center: x, y = await pg.evaluate(TOSCREEN, [wx, wy, False])
    await pg.mouse.click(x, y); await pg.wait_for_timeout(250)
async def tap_obj(pg, oid):
    for _ in range(6):
        wx, wy = await pg.evaluate("(id)=>{const E=__t.isEng,o=__t.is.objs.find(x=>x.id===id),C=E.IS_CAT[o.k];return[(o.x+C.w/2)*16,(o.y+C.h)*16-5]}", oid)
        await tap_world(pg, wx, wy)
        if await pg.evaluate("(id)=>__t.isEng.ui.open==='obj'&&__t.isEng.ui.pick===id", oid): return True
        await pg.evaluate("document.querySelector('#issheet [data-act=is-close]')&&document.querySelector('#issheet [data-act=is-close]').click()")
        await pg.wait_for_timeout(700)   # a villager may have walked in front; try again
    return False
FREE_SPOT = """([k,nx,ny])=>{const E=__t.isEng,I=__t.is;for(let r=1;r<20;r++)for(let dy=-r;dy<=r;dy++)for(let dx=-r;dx<=r;dx++){const x=nx+dx,y=ny+dy;if(Math.max(Math.abs(dx),Math.abs(dy))===r&&E.isCanPlace(I,k,x,y)&&!__t.is.vill.some(v=>false))return[x,y];}return null;}"""
async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2); pg = await ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        await pg.goto(URL); await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300", timeout=20000)
        await pg.evaluate("__t.isHour=13")

        print("== A: a new user sees a dot on the Island tab")
        check(await pg.evaluate("!document.querySelector('.isltab .tabdot').hidden"), "dot shows before the first visit")
        check(await pg.evaluate("[...document.querySelectorAll('nav [data-act=tab]')].map(b=>b.dataset.go).join(',')") == "home,island,drill,learn,stats", "Island is the second tab")

        print("== B: questions anywhere earn shells")
        await clk(pg, "[data-act=climb]"); await pg.wait_for_selector(".qcard"); await answer(pg, 3)
        I = await pg.evaluate("({sh:__t.is.shells,earned:__t.is.earned,pend:__t.is.pend,gift:__t.is.gift})")
        check(I["earned"] >= 24 and I["pend"] == I["earned"], f"3 right answers earned {I['earned']} shells (pending {I['pend']}, starting gift {I['gift']})")
        await clk(pg, "[data-act=quit]"); await pg.wait_for_timeout(600); await closemodal(pg)
        if await pg.evaluate("!!document.querySelector('[data-act=tab][data-go=home]')"):
            await clk(pg, "[data-act=tab][data-go=home]"); await pg.wait_for_timeout(400)
        check(await pg.evaluate("!document.querySelector('.isltab .tabdot').hidden"), "dot still shows with shells waiting")

        print("== C: first visit tour, first home, first newcomer")
        await clk(pg, "[data-go=island]"); await pg.wait_for_selector(".isle"); await pg.wait_for_timeout(500)
        check(await pg.evaluate("document.querySelector('.isltab .tabdot').hidden"), "dot clears on the Island tab")
        check(await pg.evaluate("!document.querySelector('#istut').hidden"), "tour opens on the first visit")
        check(await pg.evaluate("__t.is.pend") == 0, "pending shells are collected")
        await pg.screenshot(path=os.path.join(OUT, "t1-tour.png"))
        await clk(pg, "[data-act=is-tutnext]"); await clk(pg, "[data-act=is-tutnext]")
        check(await pg.evaluate("document.querySelector('#isbuildbtn').classList.contains('istuthi')"), "tour points at Build")
        await open_build(pg); await pg.wait_for_selector(".iscard[data-k=house]")
        check(await pg.evaluate("document.querySelector('.iscard[data-k=house]').classList.contains('istuthi')"), "tour points at the home card")
        sh0 = await pg.evaluate("__t.is.shells")
        await clk(pg, ".iscard[data-k=house]"); await pg.wait_for_selector("[data-act=is-place]")
        await clk(pg, "[data-act=is-place]"); await pg.wait_for_timeout(300)
        check(await pg.evaluate("__t.is.shells") == sh0 - 60, "the first home costs 60 shells")
        newest = await pg.evaluate("__t.is.objs[__t.is.objs.length-1].id")
        txt = await pg.inner_text("#issheet")
        check("Home to 0 of 1" in txt, "the new home's panel opens empty")
        await pg.wait_for_function("__t.is.vill.length>=2", timeout=15000); await pg.wait_for_timeout(400)
        txt = await pg.inner_text("#issheet")
        check("Home to 1 of 1" in txt, "the panel updates when the newcomer moves in")
        check(await pg.evaluate("__t.is.vill[1].home") == newest, "the newcomer lives in the new home")
        await pg.screenshot(path=os.path.join(OUT, "t2-newcomer.png"))
        await clk(pg, "[data-act=is-tutnext]"); await clk(pg, "[data-act=is-tutnext]")
        check(await pg.evaluate("__t.is.tut===1&&document.querySelector('#istut').hidden"), "tour finishes and stays finished")

        print("== D: upgrade")
        await pg.evaluate("(()=>{__t.is.shells=30000;})()"); await pg.wait_for_timeout(500)
        if not await pg.evaluate("__t.isEng.ui.open==='obj'"): await tap_obj(pg, newest)
        await clk(pg, "[data-act=is-up]"); await pg.wait_for_timeout(300)
        o = await pg.evaluate("(id)=>__t.is.objs.find(x=>x.id===id)", newest)
        check(o["lv"] == 2 and "Hut" in await pg.inner_text("#issheet"), "the tent becomes a hut")
        await clk(pg, "[data-act=is-up]"); await pg.wait_for_timeout(300)
        check(await pg.evaluate("(id)=>__t.is.objs.find(x=>x.id===id).lv", newest) == 3 and await pg.evaluate("__t.isEng.isCap(__t.is)") == 3, "a cottage holds two villagers")

        print("== E: move")
        await clk(pg, "[data-act=is-move]"); await pg.wait_for_selector("[data-act=is-place]")
        spot = await pg.evaluate(FREE_SPOT, ["house", o["x"] + 5, o["y"]])
        await tap_world(pg, spot[0] * 16 + 8, spot[1] * 16 + 8, center=True)
        gx = await pg.evaluate("[__t.isEng.ui.gx,__t.isEng.ui.gy]")
        await clk(pg, "[data-act=is-place]"); await pg.wait_for_timeout(300)
        o2 = await pg.evaluate("(id)=>__t.is.objs.find(x=>x.id===id)", newest)
        check((o2["x"], o2["y"]) == tuple(gx) and (o2["x"], o2["y"]) != (o["x"], o["y"]), f"the cottage moved from {o['x']},{o['y']} to {o2['x']},{o2['y']}")
        check(o2["lv"] == 3, "moving keeps the level")

        print("== F: store and place again")
        if not await pg.evaluate("__t.isEng.ui.open==='obj'"): await tap_obj(pg, newest)
        await clk(pg, "#issheet [data-act=is-store]"); await pg.wait_for_selector("#modal:not([hidden]) [data-act=is-store]")
        check("need another home" in await pg.inner_text("#modal"), "storing a lived-in home asks first")
        await pg.click("#modal [data-act=is-store]"); await pg.wait_for_timeout(300)
        check(await pg.evaluate("(id)=>!__t.is.objs.some(x=>x.id===id)&&__t.is.inv.house===1", newest), "the cottage is stored")
        await open_build(pg); await clk(pg, "[data-act=is-cat][data-k=homes]"); await pg.wait_for_timeout(150)
        check("Free · 1 saved" in await pg.inner_text(".iscard[data-k=house]"), "Build shows the stored home as free")
        sh1 = await pg.evaluate("__t.is.shells")
        await clk(pg, ".iscard[data-k=house]"); await clk(pg, "[data-act=is-place]"); await pg.wait_for_timeout(300)
        last = await pg.evaluate("__t.is.objs[__t.is.objs.length-1]")
        check(last["k"] == "house" and last["lv"] == 3 and await pg.evaluate("__t.is.shells") == sh1, "it comes back free, still a cottage")
        await pg.evaluate("document.querySelector('#issheet [data-act=is-close]')&&document.querySelector('#issheet [data-act=is-close]').click()")
        check(await pg.evaluate("__t.is.vill.every(v=>v.home)"), "everyone has a home again")

        print("== G: wishes and gifts")
        await pg.evaluate("(()=>{const v=__t.is.vill[0];v.wish={type:'near',k:'bench',t:Date.now()};})()"); await pg.wait_for_timeout(500)
        check(await pg.evaluate("document.querySelector('[data-act=is-wishes] b')&&document.querySelector('[data-act=is-wishes] b').textContent") == "1", "the wishes button shows a count")
        await clk(pg, "[data-act=is-wishes]"); await pg.wait_for_selector("#issheet .isrow")
        check("a bench near home" in await pg.inner_text("#issheet"), "the wish list explains the wish")
        await clk(pg, "#issheet [data-act=is-wishgo]"); await pg.wait_for_selector("[data-act=is-place]")
        await clk(pg, "[data-act=is-place]")
        await pg.wait_for_function("__t.is.wishes===1", timeout=8000)
        gifts = await pg.evaluate("Object.entries(__t.is.inv).filter(([k,n])=>n>0&&__t.isEng.IS_CAT[k].gift).map(([k])=>k)")
        check(len(gifts) == 1, f"granting the wish gives a gift ({gifts})")
        await pg.wait_for_timeout(300)
        await open_build(pg); await clk(pg, "[data-act=is-cat][data-k=gifts]"); await pg.wait_for_timeout(150)
        await clk(pg, f".iscard[data-k={gifts[0]}]"); await clk(pg, "[data-act=is-place]"); await pg.wait_for_timeout(300)
        check(await pg.evaluate("(k)=>__t.is.objs.some(o=>o.k===k)&&!__t.is.inv[k]", gifts[0]), "the gift is placed from the Gifts tab")
        await pg.evaluate("(()=>{const I=__t.is;for(const v of I.vill)v.wt=0;})()")
        await pg.wait_for_timeout(2600)
        nw = await pg.evaluate("__t.is.vill.filter(v=>v.wish).length")
        check(nw <= 2, f"only a few wishes at a time ({nw} with {await pg.evaluate('__t.is.vill.length')} villagers)")
        await pg.evaluate("document.querySelector('#issheet [data-act=is-close]')&&document.querySelector('#issheet [data-act=is-close]').click()")

        print("== H: paths")
        await open_build(pg); await clk(pg, "[data-act=is-cat][data-k=paths]"); await pg.wait_for_timeout(150)
        await clk(pg, ".iscard[data-k=p_stone]"); await pg.wait_for_selector("#issheet [data-act=is-cancel]")
        start = await pg.evaluate(FREE_SPOT, ["p_stone", 28, 25])
        sh2 = await pg.evaluate("__t.is.shells"); laid = 0
        for i in range(4):
            x, y = start[0] + i, start[1]
            if await pg.evaluate("([x,y])=>__t.isEng.isCanPlace(__t.is,'p_stone',x,y)", [x, y]):
                await tap_world(pg, x * 16 + 8, y * 16 + 8, center=(i == 0)); laid += 1
        npaths = await pg.evaluate("Object.keys(__t.is.paths).length")
        check(npaths == laid and laid >= 3, f"tapping lays path tiles ({npaths})")
        check(await pg.evaluate("__t.is.shells") == sh2 - laid * await pg.evaluate("__t.isEng.IS_CAT.p_stone.c"), "each tile costs shells")
        await tap_world(pg, start[0] * 16 + 8, start[1] * 16 + 8, center=False)
        check(await pg.evaluate("Object.keys(__t.is.paths).length") == npaths - 1, "tapping a path again removes it")
        await pg.screenshot(path=os.path.join(OUT, "t3-paths.png"))
        await clk(pg, "#issheet [data-act=is-cancel]"); await pg.wait_for_timeout(200)

        print("== I: rank up and new land")
        await closemodal(pg)
        r0 = await pg.evaluate("__t.isEng.isRankOf(__t.is)")
        await pg.evaluate("(()=>{const E=__t.isEng,I=__t.is,r=E.isRankOf(I);let need=0;while(E.isRankOf(Object.assign({},I,{spent:I.spent+need}))<=r)need+=50;I.spent+=need;})()")
        await pg.wait_for_selector("#modal:not([hidden]) .isrank", timeout=4000)
        h2 = await pg.inner_text("#modal h2")
        check(await pg.evaluate("__t.isEng.isRankOf(__t.is)") == r0 + 1 and "is now a" in h2, "a rank-up card shows: " + h2)
        await pg.screenshot(path=os.path.join(OUT, "t4-rankup.png"))
        await closemodal(pg)
        await clk(pg, "[data-act=is-rank]"); await pg.wait_for_selector("#issheet [data-act=is-buyplot]")
        sh3 = await pg.evaluate("__t.is.shells")
        await clk(pg, "#issheet [data-act=is-buyplot][data-n='1']"); await pg.wait_for_timeout(400)
        check(await pg.evaluate("__t.is.plots.includes(1)") and await pg.evaluate("__t.is.shells") == sh3 - 900, "North Meadow is cleared for 900 shells")
        await pg.screenshot(path=os.path.join(OUT, "t5-newland.png"))
        await pg.evaluate("document.querySelector('#issheet [data-act=is-close]')&&document.querySelector('#issheet [data-act=is-close]').click()")
        # tapping a locked plot sign explains what it needs
        sign = await pg.evaluate("(()=>{const W=__t.isEng.isWorld();return W.signs[7]})()")
        if sign:
            await tap_world(pg, sign[0] * 16 + 8, sign[1] * 16 + 4)
            m = await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''")
            check("Coral Bay" in m and "opens up" in m, "a locked plot explains when it opens")
            await closemodal(pg)

        print("== J: rename, villagers, music")
        await clk(pg, "[data-act=is-menu]"); await pg.fill("#isnamein", "Pelican Key"); await clk(pg, "[data-act=is-rename]"); await pg.wait_for_timeout(600)
        check(await pg.evaluate("__t.is.name") == "Pelican Key" and "Pelican Key" in await pg.inner_text("#ishud"), "renaming updates the HUD")
        m0 = await pg.evaluate("__t.state.settings.isMusic!==false")
        await clk(pg, "[data-act=is-music]"); m1 = await pg.evaluate("__t.state.settings.isMusic!==false")
        await clk(pg, "[data-act=is-music]"); m2 = await pg.evaluate("__t.state.settings.isMusic!==false")
        check(m0 and not m1 and m2, "the music button turns music off and on")
        await clk(pg, "#issheet [data-act=is-close]")
        await clk(pg, "[data-act=is-people]"); await pg.wait_for_selector("#issheet .isrow")
        n = await pg.evaluate("document.querySelectorAll('#issheet .isrow').length")
        check(n == await pg.evaluate("__t.is.vill.length"), f"the villager list shows all {n}")
        await clk(pg, "#issheet .isrow >> nth=0"); await pg.wait_for_timeout(200)
        check(await pg.evaluate("!!document.querySelector('#issheet .isquote')"), "a villager panel shows their quote and meters")
        await pg.screenshot(path=os.path.join(OUT, "t6-villager.png"))
        await clk(pg, "#issheet [data-act=is-close]")

        print("== K: night")
        await pg.evaluate("__t.isHour=22.5"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(OUT, "t7-night.png"))
        await pg.evaluate("__t.isHour=13")

        print("== L: Stats has the official log inside it")
        await clk(pg, "[data-act=tab][data-go=stats]"); await pg.wait_for_timeout(400)
        check(await pg.evaluate("!!document.querySelector('.statseg')"), "Stats shows the Stats / Official log switch")
        await clk(pg, ".statseg button >> nth=1"); await pg.wait_for_timeout(400)
        hsh = await pg.evaluate("location.hash"); cur = await pg.evaluate("document.querySelector('nav [data-go=stats]').getAttribute('aria-current')")
        check(hsh.endswith("log") and cur == "page", f"the log opens with the Stats tab still lit ({hsh}, {cur})")
        check(await pg.evaluate("!document.querySelector('.isle')"), "the island closes when you leave it")

        print("== M: everything is saved")
        before = await pg.evaluate("JSON.stringify({n:__t.is.objs.length,v:__t.is.vill.length,name:__t.is.name,p:__t.is.plots,paths:Object.keys(__t.is.paths).length})")
        await pg.reload(); await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300", timeout=20000)
        after = await pg.evaluate("JSON.stringify({n:__t.is.objs.length,v:__t.is.vill.length,name:__t.is.name,p:__t.is.plots,paths:Object.keys(__t.is.paths).length})")
        check(before == after, f"the island survives a reload {after}")
        await clk(pg, "[data-go=island]"); await pg.wait_for_selector(".isle"); await pg.wait_for_timeout(600)
        check(await pg.evaluate("document.querySelector('#istut').hidden"), "no tour on later visits")
        ft = await pg.evaluate("__t.isEng.ft")
        check(ft < 8, f"a frame takes {ft:.1f} ms of script")

        check(not errs, "no page errors " + (str(errs[:3]) if errs else ""))
        await br.close()
    print("\nFAILED:" if fails else "\nALL PASSED", *fails, sep="\n  ")
    sys.exit(1 if fails else 0)
asyncio.run(main())
