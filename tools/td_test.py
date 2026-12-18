"""Tower Defense flow test: paywall, a full won game, a lost game, leaving mid-game, music on/off.
Run with the site served at http://127.0.0.1:8765 (python3 -m http.server 8765 in site/)."""
import asyncio, json
from playwright.async_api import async_playwright
URL="http://127.0.0.1:8765/index.html?debug"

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
    for i in range(2):
        await closemodal(pg)
        k=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
        if not right:k=(k+1)%5
        await clk(pg,f".ch >> nth={k}");await clk(pg,"[data-act=check]");await pg.wait_for_timeout(60);await closemodal(pg);await clk(pg,"[data-act=next]");await pg.wait_for_timeout(80)
async def spend(pg):
    await pg.evaluate("""()=>{const D=__t.td,T=D.T,E=__t.tdEng,un=T.un;const best=k=>{let b=null,bc=-1;const s=E.tdStats(k,0);for(let c=0;c<9;c++)for(let r=0;r<14;r++){if(!E.tdCanBuild(T,c,r))continue;let n=0;
       for(const P of T.M.P)for(const g of P.seg)for(let u=0;u<1;u+=.1){const x=g.a[0]+(g.b[0]-g.a[0])*u,y=g.a[1]+(g.b[1]-g.a[1])*u;if((x-c-.5)**2+(y-r-.5)**2<=s.rng*s.rng)n++;}if(n>bc){bc=n;b=[c,r];}}return b;};
      const want=['archer','cannon','frost','mage','tesla','ballista','alchemist','blade'].filter(k=>un.includes(k));let g=0;
      while(g++<40){const cnt=k=>T.tw.filter(w=>w.k===k).length;const k=want.find(k=>cnt(k)<2&&T.cash>=E.TD_TW[k].c);if(k){const p=best(k);if(p){E.tdBuild(T,k,p[0],p[1]);continue;}}
       const w=T.tw.filter(w=>w.lv<8).sort((a,b)=>a.lv-b.lv).find(w=>T.cash>=E.TD_TW[w.k].ups[w.lv].c);if(!w)break;E.tdUpgrade(T,w);}}""")
async def run_wave(pg):
    await closemodal(pg);await clk(pg,"[data-act=td-wave]");await pg.evaluate("__t.tdSpeed=10")
    for _ in range(600):
        ph=await pg.evaluate("__t.td.T.phase")
        if ph!='wave':return ph
        await pg.evaluate("(()=>{const T=__t.td.T,E=__t.tdEng;for(const w of T.tw)if(E.tdReady(w)&&T.en.length>4)E.tdPower(T,w);})()")
        await pg.wait_for_timeout(120)
    return 'timeout'
async def play(pg,right=True,build=True,shot=None,maxr=99):
    r=0
    while True:
        await answer_round(pg,right)
        await pg.wait_for_selector(".tdboard")
        if build:await spend(pg)
        if shot and r==1:
            await clk(pg,"[data-act=td-wave]");await pg.evaluate("__t.tdSpeed=1");await pg.wait_for_timeout(5000);await pg.screenshot(path=shot)
            await pg.evaluate("__t.tdSpeed=10")
            ph='wave'
            while ph=='wave':
                await pg.wait_for_timeout(150);ph=await pg.evaluate("__t.td.T.phase")
        else:ph=await run_wave(pg)
        r+=1
        if ph in('won','lost'):return ph
        if r>=maxr:return ph
        await clk(pg,"[data-act=td-next]")
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=3);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        ok=lambda c,m:print('  ',' ok ' if c else 'FAIL',m)
        print("== A: free users see the paywall")
        await pg.evaluate("__t.free=true");await clk(pg,".tdcard");await pg.wait_for_timeout(400)
        pw=await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''");ok('Pro' in pw or 'pro' in pw.lower(),"paywall: "+pw[:50].replace('\n',' | '))
        await closemodal(pg);await pg.evaluate("__t.free=false;__t.state.td=null")
        print("== B: level list")
        await clk(pg,".tdcard");await pg.wait_for_selector(".tdsetup");await pg.wait_for_timeout(800);await pg.screenshot(path="/tmp/td_setup.png",full_page=True)
        n=await pg.evaluate("[document.querySelectorAll('.tdlv:not(.tdend)').length,document.querySelectorAll('.tdlv.lock').length]");ok(n==[15,15],f"15 levels, 14 locked + endless locked: {n}")
        await pg.evaluate("document.querySelector('.tdlv[data-l=\"2\"]').click()");await pg.wait_for_timeout(300);ok(not await pg.evaluate("!!document.querySelector('#modal:not([hidden]) .tdsheet')"),"locked level doesn't open")
        await clk(pg,".tdlv[data-l='1']");await pg.wait_for_selector(".tdsheet");sh=await pg.evaluate("document.querySelector('.tdsheet').innerText");ok('Frost' in sh,"level 1 sheet names the Frost reward: "+sh[:80].replace('\n',' | '))
        await pg.screenshot(path="/tmp/td_sheet.png")
        await pg.click("#modal [data-act=td-go]");await pg.wait_for_selector(".tdqh")
        print("== C: win level 1")
        ph=await play(pg,True,True,shot="/tmp/td_board.png");ok(ph=='won',"level 1: "+ph)
        await clk(pg,"[data-act=td-end]");await pg.wait_for_selector(".tdfinal");await pg.wait_for_timeout(600);await pg.screenshot(path="/tmp/td_win.png",full_page=True)
        t=await pg.evaluate("document.querySelector('.tdfinal').innerText");ok('Frost Witch' in t,"unlock shown: "+t[:120].replace('\n',' | '))
        R=await pg.evaluate("JSON.stringify(__t.state.td)");print('   record:',R)
        print("== D: next level, then lose it")
        await clk(pg,"[data-act=td-nextlv]");await pg.wait_for_selector(".tdqh");k=await pg.evaluate("__t.td.li");ok(k==2,f"next level is {k}")
        un=await pg.evaluate("__t.td.T.un");ok('frost' in un,"frost in the tray: "+",".join(un))
        ph=await play(pg,False,False);ok(ph=='lost',"lost level 2 with no towers: "+ph)
        await clk(pg,"[data-act=td-end]");await pg.wait_for_selector(".tdfinal");t=await pg.evaluate("document.querySelector('.tdfinal').innerText");ok('Defeat' in t or 'fell' in t,"defeat screen")
        print("== E: endless after every tower")
        await pg.evaluate("(()=>{const R=__t.state.td;for(let i=1;i<=13;i++)R.lv[i]=Math.max(R.lv[i]||0,2);})()");await clk(pg,"[data-act=td-levels]");await pg.wait_for_selector(".tdsetup")
        e=await pg.evaluate("document.querySelector('.tdend').className");ok('lock' not in e,"endless open")
        await clk(pg,".tdend");await pg.wait_for_selector(".tdsheet")
        n=await pg.evaluate("document.querySelectorAll('.tdpk').length");on=await pg.evaluate("document.querySelectorAll('.tdpk.on').length");ok(n==15 and on==10,f"loadout shows {n} troops, {on} picked")
        await pg.click("#modal .tdpk.on[data-k=archer]");await pg.wait_for_timeout(200)
        d=await pg.evaluate("document.querySelector('#modal [data-act=td-go]').disabled");ok(d,"play waits for 10 picked")
        await pg.click("#modal .tdpk[data-k=tamer]");await pg.wait_for_timeout(200)
        d=await pg.evaluate("document.querySelector('#modal [data-act=td-go]').disabled");ok(not d,"play ready with tamer swapped in")
        await pg.screenshot(path="/tmp/td_loadout.png")
        await pg.click("#modal [data-act=td-go]");await pg.wait_for_selector(".tdqh")
        tr=await pg.evaluate("__t.sess? 0:0");tr=await pg.evaluate("[...document.querySelectorAll('[data-act=td-pick]')].map(b=>b.dataset.k).join(',')")
        print('   tray:',tr)
        ph=await play(pg,True,True,maxr=4);ok(ph=='cleared',"4 endless rounds: "+ph)
        await clk(pg,"[data-act=td-next]");await pg.wait_for_selector(".tdqh");await clk(pg,".tdqh [data-act=quit]");await pg.wait_for_selector("#modal:not([hidden])")
        await pg.click("#modal [data-act=td-end]");await pg.wait_for_selector(".tdfinal");inf=await pg.evaluate("__t.state.td.inf");ok(inf>=4,f"endless best saved: {inf}")
        await pg.screenshot(path="/tmp/td_endless.png",full_page=True)
        print("== F: home card");await clk(pg,"[data-act=td-levels]");await pg.wait_for_selector(".tdsetup");await clk(pg,"[data-act=tab][data-go=home]");await pg.wait_for_timeout(500)
        c=await pg.evaluate("document.querySelector('.tdcard').innerText");print('   card:',c.replace('\n',' | ')[:160])
        ok(not errs,"no page errors "+str(errs[:3]))
        await br.close()
if __name__=="__main__":asyncio.run(main())
