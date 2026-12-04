"""Tower Defense flow test: paywall, a full won game, a lost game, leaving mid-game, music on/off.
Run with the site served at http://127.0.0.1:8765 (python3 -m http.server 8765 in site/)."""
import asyncio, json
from playwright.async_api import async_playwright
URL="http://127.0.0.1:8765/index.html?debug"
SPOTS=[('archer',3,3),('cannon',4,7),('mage',6,6),('frost',5,4),('blade',2,10),('archer',6,10),('cannon',2,7)]
async def closemodal(pg):
    for _ in range(3):
        if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):
            await pg.click("#modal [data-act=close]");await pg.wait_for_timeout(120)
async def clk(pg,sel):
    for _ in range(6):
        await closemodal(pg)
        try:
            await pg.click(sel,timeout=1500);return
        except Exception:
            await pg.wait_for_timeout(300)
    await pg.click(sel)
async def answer_round(pg,right=True):
    for i in range(4):
        await closemodal(pg)
        k=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
        if not right:k=(k+1)%5
        await clk(pg,f".ch >> nth={k}");await clk(pg,"[data-act=check]");await pg.wait_for_timeout(60);await closemodal(pg);await clk(pg,"[data-act=next]");await pg.wait_for_timeout(80)
async def spend(pg):
    await pg.evaluate("""(spots)=>{const D=__t.td,T=D.T,E=__t.tdEng;for(const[k,c,r]of spots){if(!T.tw.some(w=>w.c===c&&w.r===r)&&T.cash>=E.TD_TW[k].c)E.tdBuild(T,k,c,r);}
      let guard=0;while(guard++<40){const ws=T.tw.filter(w=>w.lv<5).sort((a,b)=>(b.k==='mage')-(a.k==='mage')||a.lv-b.lv);const w=ws.find(w=>T.cash>=E.TD_TW[w.k].ups[w.lv].c);if(!w)break;E.tdUpgrade(T,w);}}""",SPOTS)
async def run_wave(pg):
    await closemodal(pg);await clk(pg,"[data-act=td-wave]");await pg.evaluate("__t.tdSpeed=8")
    for _ in range(400):
        ph=await pg.evaluate("__t.td.T.phase")
        if ph!='wave':return ph
        await pg.evaluate("(()=>{const T=__t.td.T,E=__t.tdEng;for(const w of T.tw)if(E.tdReady(w)&&T.en.length>4)E.tdPower(T,w);})()")
        await pg.wait_for_timeout(150)
    return 'timeout'
async def start(pg,n):
    await pg.evaluate(f"__t.state.settings.tdLen={n}");await clk(pg,".tdcard");await pg.wait_for_selector(".tdsetup");await clk(pg,"[data-act=td-go]");await pg.wait_for_selector(".tdqh")
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await br.new_context(viewport={"width":390,"height":844});pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        print("== A: free users see the paywall")
        await pg.evaluate("__t.free=true");await clk(pg,".tdcard");await pg.wait_for_timeout(400)
        pw=await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''");print("   paywall:",pw[:60].replace('\n',' | '))
        await pg.evaluate("__t.free=false");await pg.evaluate("document.querySelector('#modal [data-act=close]')&&document.querySelector('#modal [data-act=close]').click()");await pg.wait_for_timeout(200)
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        print("== B: a full 5-round game, all answers right")
        await start(pg,5);print("   opener level:",await pg.evaluate("__t.sess.items[0].gl"))
        for r in range(1,6):
            await answer_round(pg,True);await pg.wait_for_selector(".tdboard")
            music=await pg.evaluate("__t.tdMusic");await spend(pg)
            ph=await run_wave(pg);T=await pg.evaluate("JSON.stringify({r:__t.td.T.round,lives:__t.td.T.lives,cash:__t.td.T.cash,tw:__t.td.T.tw.map(w=>w.k[0]+w.lv).join(''),powers:__t.td.T.powers})")
            print(f"   round {r}: music on board={music} -> {ph} {T}")
            if ph in('won','lost'):break
            await closemodal(pg);await clk(pg,"[data-act=td-next]");await pg.wait_for_selector(".tdqh");print("      back to questions, music:",await pg.evaluate("__t.tdMusic"))
        await closemodal(pg);await clk(pg,"[data-act=td-end]");await pg.wait_for_selector(".tdfinal");await pg.wait_for_timeout(300);await closemodal(pg)
        print("   results:",(await pg.inner_text(".tdfinal .stamp")),"|",(await pg.inner_text(".tdfinal .htitle")),"| record:",await pg.evaluate("JSON.stringify(__t.state.td)"),"| music:",await pg.evaluate("__t.tdMusic"))
        print("== C: build nothing and lose")
        await closemodal(pg);await clk(pg,"[data-act=td-again]");await pg.wait_for_selector(".tdqh")
        for r in range(1,6):
            await answer_round(pg,False);await pg.wait_for_selector(".tdboard");ph=await run_wave(pg);print(f"   round {r}: {ph} lives={await pg.evaluate('__t.td.T.lives')}")
            if ph in('won','lost'):break
            await closemodal(pg);await clk(pg,"[data-act=td-next]");await pg.wait_for_selector(".tdqh")
        await closemodal(pg);await clk(pg,"[data-act=td-end]");await pg.wait_for_selector(".tdfinal");print("   results:",await pg.inner_text(".tdfinal .stamp"),"|",await pg.inner_text(".tdfinal .htitle"),"| record:",await pg.evaluate("JSON.stringify(__t.state.td)"))
        print("== D: leave mid-game from the board")
        await closemodal(pg);await clk(pg,"[data-act=td-again]");await pg.wait_for_selector(".tdqh");await answer_round(pg,True);await pg.wait_for_selector(".tdboard")
        await closemodal(pg);await clk(pg,".tdhud [data-act=quit]");await pg.wait_for_timeout(200);await pg.click("[data-act=td-leave]");await pg.wait_for_timeout(300)
        print("   view:",await pg.evaluate("document.body.dataset.view"),"| sess:",await pg.evaluate("!!__t.sess"),"| music:",await pg.evaluate("__t.tdMusic"))
        print("errors:",errs[:5]);await br.close()
asyncio.run(main())
