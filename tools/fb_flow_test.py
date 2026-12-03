# Football game flow: punt, field goal, halftime, pick-six, safety, overtime win and loss. Plays are sped up.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json
from playwright.async_api import async_playwright
async def closemodal(pg):
    for _ in range(3):
        if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
            await pg.click("#modal [data-act=close]"); await pg.wait_for_timeout(100)
async def phase(pg): return await pg.evaluate("__t.fb?__t.fb.phase:'none'")
async def wait(pg,want,ms=30000):
    for _ in range(ms//80):
        p=await phase(pg)
        if p in want: return p
        await pg.wait_for_timeout(80)
    return await phase(pg)
async def play(pg,ok,force=None):
    await wait(pg,['pre']);await closemodal(pg)
    if force is not None: await pg.evaluate(f"__t.fbForce={json.dumps(force)}")
    k=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
    await pg.click(f".ch >> nth={k if ok else (k+1)%5}");await pg.click("[data-act=fb-snap]")
    await wait(pg,['post','over']);await closemodal(pg)
    st=await pg.evaluate("JSON.stringify({k:__t.fb.last.kind,g:__t.fb.last.gain,you:__t.fb.you,them:__t.fb.them,los:__t.fb.los,dd:__t.fb.down+'&'+__t.fb.togo,p:__t.fb.plays,pend:__t.fb.pending})")
    if await phase(pg)=='post': await pg.click("[data-act=fb-next]")
    p=await wait(pg,['pre','over'])
    after=await pg.evaluate("JSON.stringify({you:__t.fb.you,them:__t.fb.them,los:__t.fb.los,dd:__t.fb.down+'&'+__t.fb.togo,ph:__t.fb.phase,ot:__t.fb.ot})")
    print(('R' if ok else 'W'),st,'->',after);return p
async def newgame(pg,n=8):
    await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000);await pg.wait_for_timeout(300)
    await pg.evaluate(f"(()=>{{const s=__t.state.settings;s.fbLen={n};s.fbDiff='medium';}})()")
    await pg.click("[data-act=fb-setup]");await pg.wait_for_timeout(200);await pg.click("[data-act=fb-go]");await pg.wait_for_selector("#fbboard");await pg.evaluate("__t.fbSpeed=8")
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await (await b.new_context(viewport={"width":390,"height":844})).new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)));pg.on("console",lambda m:errs.append(m.text) if m.type=="error" else None)
        print("== A: punt, opp drive, field goal, halftime");await newgame(pg,8)
        await play(pg,False,{"kind":"inc","gain":0});await play(pg,False,{"kind":"inc","gain":0});await play(pg,False,{"kind":"sack","gain":-5})
        await play(pg,True,{"kind":"pass","gain":30});await play(pg,True,{"kind":"pass","gain":25})
        print("   board:",await pg.evaluate("document.querySelector('#fbboard .fbm').innerText.replace(/\\n/g,' | ')"))
        print("== B: overtime win");await newgame(pg,8);await pg.evaluate("__t.fb.len=1")
        await play(pg,True,{"kind":"run","gain":3})
        print("   ot:",await pg.evaluate("__t.fb.ot"),"los",await pg.evaluate("__t.fb.los"));await play(pg,True)
        await wait(pg,['none'],15000);await pg.wait_for_timeout(1500);print("   view:",await pg.evaluate("document.body.dataset.view"),"| stamp:",await pg.evaluate("(document.querySelector('.fbfinal .stamp')||{}).textContent"))
        print("== C: overtime loss");await newgame(pg,8);await pg.evaluate("__t.fb.len=1")
        await play(pg,True,{"kind":"run","gain":3});await play(pg,False)
        await pg.wait_for_timeout(2500);print("   view:",await pg.evaluate("document.body.dataset.view"),"| final:",await pg.evaluate("(document.querySelector('.fbboard.final')||{}).innerText"))
        print("== D: pick six, safety, fumble");await newgame(pg,8)
        await play(pg,False,{"kind":"pick6","gain":0,"to":1,"ret":0});await pg.evaluate("__t.fb.los=3")
        await play(pg,False,{"kind":"safety","gain":-3});await play(pg,False,{"kind":"fumble","gain":1,"to":1})
        print("== E: leave mid-game");await play(pg,True,{"kind":"pass","gain":12});await wait(pg,['pre']);await pg.wait_for_timeout(300)
        print("   quit btn:",await pg.evaluate("(()=>{const e=document.querySelector('#fbboard [data-act=quit]');if(!e)return 'none';const r=e.getBoundingClientRect();const top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return JSON.stringify({dis:e.disabled,r:[r.x,r.y,r.width,r.height],top:top&&top.className,ph:__t.fb.phase,view:document.body.dataset.view})})()"))
        await pg.click("#fbboard [data-act=quit]",timeout=5000);await pg.wait_for_timeout(200);await pg.click("[data-act=fb-leave]");await pg.wait_for_timeout(400)
        print("   view:",await pg.evaluate("document.body.dataset.view"),"| sess:",await pg.evaluate("__t.sess===null"))
        print("errors:",errs[:6]);await b.close()
asyncio.run(main())
