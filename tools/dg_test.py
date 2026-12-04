"""Wizard's Dungeon flow test: paywall, setup, a full run with fights, chests and fountains,
a failed cast, a timed-out question, the boss, results and the saved record.
Run with the site served at http://127.0.0.1:8765 (python3 -m http.server 8765 in site/)."""
import asyncio, os, sys
from playwright.async_api import async_playwright
URL = "http://127.0.0.1:8765/index.html?debug"
OUT = os.path.join(os.path.dirname(__file__), "..", "review", "dg")
os.makedirs(OUT, exist_ok=True)
fails = []
def check(ok, what):
    print(("   ok   " if ok else "   FAIL ") + what)
    if not ok: fails.append(what)
async def closemodal(pg):
    for _ in range(3):
        if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
            await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(120)
async def clk(pg, sel):
    for _ in range(5):
        await closemodal(pg)
        try:
            await pg.click(sel, timeout=2000); return
        except Exception:
            await pg.wait_for_timeout(300)
    await pg.click(sel)
async def answer(pg, right=True):
    await closemodal(pg)
    k = await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
    if not right: k = (k + 1) % 5
    await clk(pg, f".ch >> nth={k}"); await clk(pg, "[data-act=check]"); await pg.wait_for_timeout(80); await closemodal(pg)
async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await (await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)).new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        await pg.goto(URL); await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300", timeout=20000)
        print("== A: the card, the paywall and the setup screen")
        check(await pg.evaluate("!!document.querySelector('.dgcard')"), "the Play tab shows the dungeon card")
        await pg.evaluate("__t.free=true"); await clk(pg, ".dgcard"); await pg.wait_for_timeout(300)
        pw = await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''")
        check("Wizard’s Dungeon is part of Pro" in pw, "free users see the paywall")
        await pg.evaluate("__t.free=false"); await closemodal(pg)
        await clk(pg, ".dgcard"); await pg.wait_for_selector(".dgsetup"); await pg.wait_for_timeout(2500)
        check("12 of 30" in await pg.inner_text(".dgbookbtn"), "the spellbook starts with 12 of 30 spells")
        costs = await pg.evaluate("__t.dgEng.DG_ORDER.map(k=>{const s=__t.dgEng.DG_SP[k];return s.q+'x'+s.L+'@'+s.t})")
        check(len(set(costs)) == 30, "all 30 spells cost something different")
        pows = await pg.evaluate("__t.dgEng.DG_ORDER.map(k=>__t.dgEng.DG_SP[k].pow)")
        check(all(b > a for a, b in zip(pows, pows[1:])), f"each pricier spell hits harder ({pows[0]} up to {pows[-1]})")
        check(await pg.evaluate("__t.dgEng.DG_ORDER.every(k=>__t.dgEng.DG_FX[k]&&__t.dgEng.DG_FX[k].f)"), "every spell has its own animation")
        await pg.screenshot(path=os.path.join(OUT, "01-setup.png"))
        await clk(pg, "[data-act=dg-book]"); await pg.wait_for_timeout(200)
        check(await pg.evaluate("document.querySelectorAll('#modal .dgsp').length") == 30, "the spellbook lists all 30 spells")
        await closemodal(pg)
        print("== B: an endless run")
        await clk(pg, "[data-act=dg-go]"); await pg.wait_for_selector(".dgboard")
        await pg.screenshot(path=os.path.join(OUT, "02-map.png"))
        fights = 0; failed = False; timed = False; shots = set(); steps = 0; hp0 = None; deep_jump = False
        while steps < 160:
            steps += 1
            ph = await pg.evaluate("__t.dg&&__t.dg.phase")
            if ph in ("dead", "won") or ph is None: break
            if ph == "map" and not deep_jump and await pg.evaluate("__t.dg.fl>=1"):
                mx = await pg.evaluate("__t.dg.max"); check(mx >= 120, f"beating the first boss raises max health (now {mx})")
                await pg.evaluate("(()=>{const D=__t.dg;D.fl=9;D.ri=-1;D.rooms=__t.dgEng.dgRooms(D.R,9);})()"); deep_jump = True
            if ph == "map": await clk(pg, "[data-act=dg-enter]")
            elif ph == "fight":
                if "fight" not in shots: shots.add("fight"); await pg.wait_for_timeout(500); await pg.screenshot(path=os.path.join(OUT, "03-fight.png"))
                fights += 1
                n = await pg.evaluate("__t.dg.offers.length"); check(n == 3, f"fight {fights}: three spells offered") if fights < 3 else None
                pick = 1 if fights % 3 else 0
                if await pg.evaluate("__t.dg.E.hp<=20"): pick = 0
                await clk(pg, f".dgsp >> nth={pick}"); await pg.wait_for_selector(".qcard, .lrcard, .ch", timeout=5000)
                if "q" not in shots: shots.add("q"); await pg.screenshot(path=os.path.join(OUT, "04-question.png"))
                nq = await pg.evaluate("__t.dg.cast.n")
                for qi in range(nq):
                    if fights == 2 and not failed:
                        hp0 = await pg.evaluate("__t.dg.hp"); await answer(pg, False); failed = True
                        await clk(pg, "[data-act=next]"); break
                    if fights == 4 and not timed:
                        hp1 = await pg.evaluate("__t.dg.hp"); await pg.evaluate("__t.dg.cast.t=1.2"); await pg.wait_for_timeout(1800); timed = True
                        check(await pg.evaluate("__t.dg.phase") in ("anim", "fled", "fight", "dead"), "running out of time fizzles the spell")
                        break
                    await answer(pg, True); await clk(pg, "[data-act=next]")
                await pg.wait_for_timeout(200)
                if failed and hp0 is not None and fights == 2:
                    await pg.wait_for_function("['fled','fight','dead'].includes(__t.dg.phase)", timeout=6000)
                    check(await pg.evaluate("__t.dg.hp") < hp0, f"a missed question costs health ({hp0} -> {await pg.evaluate('__t.dg.hp')})")
            elif ph == "anim": await pg.wait_for_timeout(300)
            elif ph == "chest":
                await clk(pg, "[data-act=dg-open]"); await pg.wait_for_timeout(500)
                if "chest" not in shots: shots.add("chest"); await pg.screenshot(path=os.path.join(OUT, "05-chest.png"))
            elif ph == "fountain": await clk(pg, "[data-act=dg-drink]")
            elif ph in ("loot", "opened", "drank", "fled"):
                if ph == "loot" and "loot" not in shots: shots.add("loot"); await pg.wait_for_timeout(300); await pg.screenshot(path=os.path.join(OUT, "06-loot.png"))
                await clk(pg, "[data-act=dg-onward]")
            elif ph == "q":
                await answer(pg, True); await clk(pg, "[data-act=next]")
            await pg.wait_for_timeout(120)
        D = await pg.evaluate("JSON.stringify({ph:__t.dg.phase,fl:__t.dg.fl,ri:__t.dg.ri,hp:__t.dg.hp,max:__t.dg.max,gold:__t.dg.gold,kills:__t.dg.kills,fails:__t.dg.fails,bosses:__t.dg.bosses,found:__t.dg.found,log:__t.dg.log.length})")
        print("   end of run:", D)
        check(deep_jump and await pg.evaluate("__t.dg.phase==='dead'"), "on floor 10 the run ends in death")
        check(failed and timed, "both the miss and the time-out paths ran")
        await pg.screenshot(path=os.path.join(OUT, "07-end.png"))
        await clk(pg, "[data-act=dg-end]"); await pg.wait_for_selector(".dgfinal"); await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(OUT, "08-results.png"), full_page=True)
        R = await pg.evaluate("JSON.stringify(__t.state.dg)")
        check(await pg.evaluate("__t.state.dg.g") == 1 and await pg.evaluate("__t.state.dg.deep") >= 46, "the record keeps the deepest room " + R[:90])
        check("floor 10" in await pg.inner_text(".dgfinal .htitle"), "results say how deep you got")
        print("== C: leaving mid-run")
        await clk(pg, "[data-act=dg-again]"); await pg.wait_for_selector(".dgboard")
        await clk(pg, "[data-act=dg-enter]"); await pg.wait_for_timeout(300)
        await clk(pg, ".dghud [data-act=quit]"); await pg.wait_for_selector("#modal:not([hidden]) [data-act=dg-leave]")
        await pg.click("#modal [data-act=dg-leave]"); await pg.wait_for_timeout(400)
        check(await pg.evaluate("location.hash.indexOf('home')>=0||document.querySelector('.dgcard')!=null"), "leaving returns to Play")
        check(not errs, "no page errors " + (str(errs[:3]) if errs else ""))
        await br.close()
    print("\nFAILED:" if fails else "\nALL PASSED", *fails, sep="\n  ")
    sys.exit(1 if fails else 0)
asyncio.run(main())
