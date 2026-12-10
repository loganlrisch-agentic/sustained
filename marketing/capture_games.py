"""Record real gameplay of Football, the Island and Tower Defense for the game Reels.

Writes /home/claude/reels/raw/<game>.webm plus <game>.json with event times (seconds from
the start of the recording) so the clips can be trimmed. Needs the app on :8765.
"""
import asyncio, json, os, shutil, sys, time
from playwright.async_api import async_playwright

import re
# the island builder from the App Store screenshot script (a lived-in island)
BUILD = re.search(r'BUILD="""(.*?)"""', open("/tmp/isl_shot.py").read(), re.S).group(1)

OUT = "/home/claude/reels/raw"
URL = "http://127.0.0.1:8765/index.html?debug"
VW, VH, DSF = 440, 956, 2


async def ans(pg):
    return await pg.evaluate("(()=>{const it=__t.sess.items[__t.sess.i];return it.perm.indexOf(__t.Q[it.id].ans);})()")


async def answer(pg, right=True, pause=900):
    a = await ans(pg)
    k = a if right else (a + 1) % 5
    await pg.click(f"[data-act=choose][data-k='{k}']")
    await pg.wait_for_timeout(pause)
    await pg.click("#act button")


async def session(br, game, fn):
    d = f"{OUT}/{game}-tmp"
    shutil.rmtree(d, ignore_errors=True)
    ctx = await br.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=DSF, color_scheme="dark",
                               record_video_dir=d, record_video_size={"width": VW * 2, "height": VH * 2})
    await ctx.add_init_script("localStorage.setItem('sustained-auth-skip','1')")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    t0 = time.time()
    ev = {}
    mark = lambda k: ev.__setitem__(k, round(time.time() - t0, 2))
    await pg.goto(URL)
    await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1000", timeout=30000)
    await pg.wait_for_timeout(400)
    await fn(pg, mark)
    await ctx.close()
    vid = [f for f in os.listdir(d) if f.endswith(".webm")][0]
    shutil.move(f"{d}/{vid}", f"{OUT}/{game}.webm")
    shutil.rmtree(d)
    json.dump(ev, open(f"{OUT}/{game}.json", "w"), indent=1)
    print(game, ev, errs[:3])


async def football(pg, mark):
    await pg.evaluate("document.querySelector('[data-act=fb-setup]').click()")
    await pg.wait_for_timeout(600)
    await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-act=fb-diff]')].find(x=>/Medium/.test(x.textContent));if(b)b.click();})()")
    await pg.evaluate("document.querySelector('[data-act=fb-go]').click()")
    await pg.wait_for_selector("[data-act=choose]")
    await pg.wait_for_timeout(1500)
    for i in range(3):
        mark(f"q{i}")
        await answer(pg, i != 1, 1100)
        mark(f"play{i}")
        await pg.wait_for_timeout(7000)
        mark(f"done{i}")
        await pg.evaluate("(()=>{const b=document.querySelector('#act button');if(b)b.click();})()")
        await pg.wait_for_selector("[data-act=choose]", timeout=15000)
        await pg.wait_for_timeout(900)
    mark("end")


POP = """(()=>{const I=__t.is,E=__t.isEng,cap=E.isCap(I);
const N=['Sora','Mira','Theo','Juno','Kai','Nia','Remy','Ivy','Otto','Luz','Finn','Ada','Bo','Cleo'],P=['cheerful','bookish','sporty','artsy','foodie','dreamy','grumpy','social','adventurous','calm'],
ST=['short','long','bun','curly','spiky','pony','buzz','hat','bob','braids'];let i=0;
while(I.vill.length<cap-1&&i<N.length){const n=N[i];if(!I.vill.some(v=>v.n===n))I.vill.push({id:I.nid++,n,per:P[i%10],look:{s:i%6,h:(i*3)%10,hc:0,t:(i*5)%12,b:(i*3)%8,st:ST[i%10]},home:null,job:null,fr:30+i*4,born:Date.now()-864e5,wt:0,wish:null,joy:0});i++;}
for(const v of I.vill)v.wt=0;E.isAssign(I);I.tut=99;E.ui.tut=-1;return [I.vill.length,cap];})()"""

GRANT = """(()=>{const I=__t.is,E=__t.isEng;const v=I.vill.find(v=>v.wish&&(v.wish.type==='near'||v.wish.type==='any'));if(!v)return null;
const k=v.wish.k,h=I.objs.find(o=>o.id===v.home)||I.objs.find(o=>o.k==='house');
for(let r=1;r<18;r++)for(let dy=-r;dy<=r;dy++)for(let dx=-r;dx<=r;dx++){if(Math.max(Math.abs(dx),Math.abs(dy))!==r)continue;if(E.isCanPlace(I,k,h.x+dx,h.y+dy)){I.objs.push({id:I.nid++,k,x:h.x+dx,y:h.y+dy,lv:1,v:0,t0:Date.now()});E.isDirty();return [v.id,v.n,k];}}return null;})()"""


async def island(pg, mark):
    await pg.evaluate("__t.isHour=15")
    await pg.click("[data-go=island]")
    await pg.wait_for_timeout(800)
    await pg.evaluate(BUILD)
    print("island pop", await pg.evaluate(POP))
    await pg.evaluate("document.querySelector('[data-go=home]').click()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("document.querySelector('[data-go=island]').click()")
    await pg.wait_for_timeout(1200)
    close = "(()=>{const m=document.querySelector('#modal:not([hidden]) [data-act=close]');if(m)m.click();const c=[...document.querySelectorAll('[data-act=is-close]')].find(x=>x.offsetParent);if(c)c.click();const t=document.querySelector('[data-act=is-tutskip]');if(t&&t.offsetParent)t.click();})()"
    for _ in range(3):
        await pg.evaluate(close)
        await pg.wait_for_timeout(250)
    await pg.evaluate("(()=>{const b=[...document.querySelectorAll('[data-act=is-zoom]')].find(x=>x.dataset.d==='1');if(b)b.click();})()")
    mark("town")
    await pg.wait_for_timeout(7000)
    mark("wishes")
    await pg.evaluate("document.querySelector('[data-act=is-wishes]').click()")
    await pg.wait_for_timeout(3200)
    await pg.evaluate(close)
    await pg.wait_for_timeout(400)
    g = await pg.evaluate(GRANT)
    print("granted", g)
    mark("grant")
    await pg.wait_for_timeout(4200)
    mark("villager")
    await pg.evaluate("document.querySelector('[data-act=is-people]').click()")
    await pg.wait_for_timeout(1300)
    if g:
        await pg.evaluate(f"(()=>{{const b=document.querySelector('[data-act=is-vpick][data-id=\"{g[0]}\"]');if(b)b.click();}})()")
    await pg.wait_for_timeout(3800)
    mark("end")


async def tower(pg, mark):
    await pg.evaluate("document.querySelector('[data-act=td-setup]').click()")
    await pg.wait_for_timeout(800)
    await pg.evaluate("document.querySelector('[data-act=td-go]').click()")
    await pg.wait_for_selector("[data-act=choose]")
    await pg.wait_for_timeout(1200)
    mark("q0")
    for i in range(2):
        await answer(pg, True, 1000)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("(()=>{const b=document.querySelector('#act button');if(b)b.click();})()")
        await pg.wait_for_timeout(900)
    mark("board")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("""(()=>{const E=__t.tdEng,T=__t.td.T;T.cash+=4000;
      [['archer',3,3,2],['frost',5,4,1],['cannon',4,7,1],['mage',6,6,2],['archer',2,10,1],['blade',6,10,1]].forEach(([k,c,r,lv])=>{const w=E.tdBuild(T,k,c,r);if(w)for(let i=0;i<lv;i++)E.tdUpgrade(T,w);});})()""")
    await pg.wait_for_timeout(1500)
    mark("wave")
    await pg.evaluate("(()=>{const b=document.querySelector('[data-act=td-wave]');if(b)b.click();})()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("(()=>{const b=document.querySelector('[data-act=td-speed]');if(b)b.click();})()")
    await pg.wait_for_timeout(12000)
    mark("end")


async def main():
    os.makedirs(OUT, exist_ok=True)
    want = sys.argv[1:] or ["football", "island", "tower"]
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for g, fn in [("football", football), ("island", island), ("tower", tower)]:
            if g in want:
                await session(br, g, fn)
        await br.close()

asyncio.run(main())
