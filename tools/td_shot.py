"""Phone screenshot of a Tower Defense board mid-wave: python3 td_shot.py out.png level [seconds]"""
import asyncio, sys
from playwright.async_api import async_playwright
from td_test import answer_round
sys.argv+=['']*3
async def main(out,li,sec):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=3);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        await pg.evaluate(f"""()=>{{__t.free=false;__t.state.td={{g:1,w:1,l:0,best:0,bestN:0,lv:{{}},inf:0}};for(let i=1;i<{li};i++)__t.state.td.lv[i]=3;__t.state.settings.sound=false;__t.state.td.load=['archer','cannon','frost','bank','sniper','druid','monk','wind','tamer','tesla'];__t.state.td.loadSet=1;}}""")
        await pg.click(".tdcard");await pg.wait_for_selector(".tdsetup");await pg.click(f".tdlv[data-l='{li}']");await pg.wait_for_selector(".tdsheet");await pg.click("#modal [data-act=td-go]");await pg.wait_for_selector(".tdqh")
        await answer_round(pg,True);await pg.wait_for_selector(".tdboard");await pg.evaluate("__t.td.T.cash=60000")
        await pg.evaluate("""()=>{const T=__t.td.T,E=__t.tdEng,un=T.un,cells=[];for(let c=0;c<9;c++)for(let r=1;r<12;r++)if(E.tdCanBuild(T,c,r)){let d=9;for(const k of T.M.cells){const[a,b]=k.split(',').map(Number);d=Math.min(d,Math.max(Math.abs(a-c),Math.abs(b-r)));}if(d===1)cells.push([c,r]);}
          un.forEach((k,i)=>{const p=cells[(i*5+3)%cells.length];if(p&&E.tdCanBuild(T,p[0],p[1])){const w=E.tdBuild(T,k,p[0],p[1]);if(w)for(let j=0;j<[2,4,8,3,6,7,5,8,3,6][i];j++)E.tdUpgrade(T,w);}});T.cash=1250;}""")
        await pg.evaluate("()=>{__t.td.phase='board';}")
        html=await pg.evaluate("!!document.querySelector('.tdboard')")
        if not html:
            await pg.evaluate("()=>{const b=document.querySelector('[data-act=next]');}")
        await pg.click("[data-act=td-wave]") if await pg.evaluate("!!document.querySelector('[data-act=td-wave]')") else None
        await pg.wait_for_timeout(int(float(sec or 7)*1000))
        for _ in range(3):
            if await pg.evaluate("!!document.querySelector('#modal:not([hidden]) [data-act=close]')"):await pg.click("#modal [data-act=close]")
        await pg.wait_for_timeout(300);await pg.screenshot(path=out);print("errors",errs[:3])
        await b.close()
asyncio.run(main(sys.argv[1],int(sys.argv[2] or 6),sys.argv[3]))
