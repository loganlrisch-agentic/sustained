# Football: play a short game end to end (right and wrong answers, a blitz, a delay of game) and grab frames of each play type.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json, sys
from playwright.async_api import async_playwright
OUT="/home/claude/sustained/review/fb/"
async def closemodal(pg):
    for _ in range(3):
        if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
            await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(150)
async def phase(pg): return await pg.evaluate("__t.fb?__t.fb.phase:'none'")
async def wait_phase(pg, want, ms=20000):
    for _ in range(ms//100):
        p=await phase(pg)
        if p in want: return p
        await pg.wait_for_timeout(100)
    return await phase(pg)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await (await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2)).new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)));pg.on("console",lambda m:errs.append(m.text) if m.type=="error" else None)
        await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000);await pg.wait_for_timeout(600)
        await pg.evaluate("document.querySelector('.games').scrollIntoView()");await pg.wait_for_timeout(300);await pg.screenshot(path=OUT+"01-home-games.png")
        await pg.click("[data-act=fb-setup]");await pg.wait_for_selector(".fbsetup");await pg.wait_for_timeout(1500);await pg.screenshot(path=OUT+"02-setup.png",full_page=True)
        await pg.click("[data-act=fb-len][data-n='8']");await pg.wait_for_timeout(200)
        await pg.click("[data-act=fb-go]");await pg.wait_for_selector("#fbboard");await pg.wait_for_timeout(900);await pg.screenshot(path=OUT+"03-presnap.png")
        print("start:",await pg.evaluate("JSON.stringify({los:__t.fb.los,dd:__t.fb.cur.dd,q:__t.fb.cur.q,lvl:__t.fb.cur.lvl,clock:document.querySelector('#fbclock').textContent})"))
        plan=[1,1,0,'blitz',1,'delay',0,1,1,1,0,1,1,1,1]
        shots=0;n=0
        for step in plan:
            if await phase(pg)=='over' or n>40: break
            n+=1
            p0=await wait_phase(pg,['pre','over'])
            if p0=='over': break
            if step=='delay':
                await pg.evaluate("__t.fb.clockMax=1.2");await pg.wait_for_timeout(1500);await pg.screenshot(path=OUT+"05-delay.png")
                await wait_phase(pg,['pre']);print("after delay:",await pg.evaluate("JSON.stringify({los:__t.fb.los,dd:__t.fb.cur.dd,lvl:__t.fb.cur.lvl,replay:__t.fb.cur.replay})"));step=1
            if step=='blitz':
                print("blitz flag (forced next):");step=1
            ok=bool(step)
            k=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
            await pg.click(f".ch >> nth={k if ok else (k+1)%5}");await pg.click("[data-act=fb-snap]")
            await pg.wait_for_timeout(1100)
            if shots<4: await pg.screenshot(path=OUT+f"10-play{shots}.png");shots+=1
            await wait_phase(pg,['post','over'],25000);await closemodal(pg)
            info=await pg.evaluate("JSON.stringify({o:__t.fb.last,msg:__t.fb.msg,you:__t.fb.you,them:__t.fb.them,los:__t.fb.los,down:__t.fb.down,togo:__t.fb.togo,plays:__t.fb.plays,pend:__t.fb.pending})")
            print(("R" if ok else "W"),info)
            if n==1: await pg.screenshot(path=OUT+"04-reveal.png",full_page=True)
            if step=='blitz' or n==3: await pg.evaluate("__t.fbBlitz=true")
            await closemodal(pg)
            if await phase(pg)=='post':
                await pg.click("[data-act=fb-next]")
                # let sequences run (skip after a moment)
                for _ in range(12):
                    ph=await phase(pg)
                    if ph in ('pre','over'): break
                    await pg.wait_for_timeout(900)
                    if await pg.evaluate("!!document.querySelector('[data-act=fb-skip]')") and ph=='seq':
                        try: await pg.click("[data-act=fb-skip]",timeout=1500)
                        except Exception: pass
                if n==4: await pg.screenshot(path=OUT+"06-blitz.png")
        await wait_phase(pg,['over'],30000)
        await pg.wait_for_timeout(4000);await closemodal(pg)
        print("view:",await pg.evaluate("document.body.dataset.view"),"| final:",await pg.evaluate("JSON.stringify({you:__t.fb.you,them:__t.fb.them,res:__t.fb.result,xp:__t.fb.xp,stats:__t.fb.stats})"))
        await pg.screenshot(path=OUT+"20-results.png",full_page=True)
        # frames of each play type
        await pg.click("[data-act=fb-again]");await pg.wait_for_selector("#fbboard");await pg.wait_for_timeout(500)
        frames=[("pass",{"ok":True,"kind":"pass","gain":28},[1.0,1.7,2.6]),("td",{"ok":True,"kind":"pass","gain":60,"td":True},[3.2]),("run",{"ok":True,"kind":"run","gain":14},[1.3]),
                ("screen",{"ok":True,"kind":"screen","gain":24},[1.1,2.2]),("int",{"ok":False,"kind":"int","gain":0,"to":1,"ret":12},[1.6,2.4]),("sack",{"ok":False,"kind":"sack","gain":-7},[1.9]),
                ("inc",{"ok":False,"kind":"inc","gain":0},[1.9]),("fumble",{"ok":False,"kind":"fumble","gain":1,"to":1},[2.0]),("fg",{"kind":"fg","good":True},[1.4,2.6]),("punt",{"kind":"punt"},[1.8,3.2]),
                ("opp",{"kind":"opp","s":30,"res":"td"},[1.0,3.6]),("delay",{"kind":"delay"},[1.2])]
        for name,o,ts in frames:
            for t in ts:
                T=await pg.evaluate(f"__t.fbShot({json.dumps(o)},{t})");await pg.wait_for_timeout(160)
                el=await pg.query_selector(".fbcv");await el.screenshot(path=OUT+f"30-{name}-{t}.png")
        print("errors:",errs[:5]);await b.close()
asyncio.run(main())
