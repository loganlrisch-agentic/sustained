"""Kitewing: entry from the Vael map, a full match against each house, results, records, leaving mid-match."""
import asyncio,random
from playwright.async_api import async_playwright
from td_test import closemodal,clk,URL
SH='/tmp/kw'
async def play(pg,pright=.7,shots=False):
    n=0
    while True:
        if await pg.query_selector('.kwresults'):return n
        b=await pg.query_selector('[data-act=st-kw-pick]')
        if b:
            ks=await pg.evaluate("[...document.querySelectorAll('[data-act=st-kw-pick]')].map(b=>b.dataset.k)")
            if shots and n==0:await pg.wait_for_timeout(400);await pg.screenshot(path=SH+'_board.png')
            if shots and n==6:await pg.screenshot(path=SH+'_board2.png')
            k=random.choice(ks);await clk(pg,f"[data-act=st-kw-pick][data-k={k}]");await pg.wait_for_selector('.kwhead')
            ans=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
            if random.random()>pright:ans=(ans+1)%5
            await clk(pg,f".ch >> nth={ans}");await clk(pg,"[data-act=check]")
            if shots and n==1:await pg.wait_for_timeout(900);await pg.screenshot(path=SH+'_anim.png')
            await pg.wait_for_selector("[data-act=next]",timeout=15000)
            if shots and n<4:await pg.wait_for_timeout(200);await pg.screenshot(path=SH+f'_res{n}.png')
            n+=1;await clk(pg,"[data-act=next]");await pg.wait_for_timeout(100);continue
        await pg.wait_for_timeout(200)
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox",'--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=2);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        ok=lambda c,m:print('  ',' ok ' if c else 'FAIL',m)
        await pg.evaluate("__t.state.story=null;__t.state.settings.sound=false;__st.go('stmap')");await pg.wait_for_timeout(500)
        ok(await pg.query_selector('.kwrow') is None,'no Kitewing before the Long Green scene')
        await pg.evaluate("(()=>{const r=__t.state.story;__st.ST_DATA[0].scenes.forEach((S,j)=>r.done['0-'+j]=1);__st.go('stmap')})()");await pg.wait_for_timeout(500)
        ok(await pg.query_selector('.kwrow') is not None,'Kitewing row on the map');await (await pg.query_selector('.kwrow')).scroll_into_view_if_needed();await pg.screenshot(path=SH+'_maprow.png')
        await pg.evaluate("__t.free=true");await clk(pg,'.kwrow');await pg.wait_for_timeout(400)
        pw=await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''");ok('Kitewing' in pw,'free users see the paywall: '+pw[:60].replace('\n',' '))
        await closemodal(pg);await pg.evaluate("__t.free=false");await clk(pg,'.kwrow');await pg.wait_for_selector('.kwsheet');await pg.screenshot(path=SH+'_sheet.png')
        random.seed(5)
        for h,pr in [('eastmere',.85),('northwatch',.6),('southgale',.4)]:
            if not await pg.query_selector('.kwsheet'):
                await pg.evaluate("__st.go('stmap')");await pg.wait_for_timeout(300);await clk(pg,'.kwrow');await pg.wait_for_selector('.kwsheet')
            await pg.click(f"#modal [data-act=st-kw-go][data-h={h}]");await pg.wait_for_selector('.kwboard')
            n=await play(pg,pr,shots=(h=='eastmere'))
            t=await pg.evaluate("document.querySelector('.kwfinal').innerText");sc=await pg.evaluate("[__t.sess.kw.you,__t.sess.kw.them,__t.sess.kw.result]")
            ok(n>=6,f"{h}: {n} plays, {sc}");await pg.screenshot(path=SH+f'_final_{h}.png',full_page=True)
            log=await pg.evaluate("__t.sess.kw.log.map(e=>e.kind).join(',')")
            await clk(pg,'.kwresults [data-act=st-kw-done]');await pg.wait_for_selector('.stmap')
        rec=await pg.evaluate("JSON.stringify(__t.state.story.kw)");ok(await pg.evaluate("(r=>r.w+r.l+r.d===3)(__t.state.story.kw)"),'record '+rec)
        # leave mid-match
        await clk(pg,'.kwrow');await pg.wait_for_selector('.kwsheet');await pg.click("#modal [data-act=st-kw-go][data-h=northwatch]");await pg.wait_for_selector('.kwboard')
        await clk(pg,".kwboard [data-act=quit]");await pg.wait_for_selector('#modal:not([hidden]) [data-act=st-kw-leave]');await pg.click('#modal [data-act=st-kw-leave]');await pg.wait_for_selector('.stmap')
        ok(await pg.evaluate("__t.sess===null&&(r=>r.w+r.l+r.d===3)(__t.state.story.kw)"),'leaving mid-match records nothing')
        # the trials scene offers a match
        await pg.evaluate("(()=>{const r=__t.state.story;for(let i=0;i<3;i++)__st.ST_DATA[i].scenes.forEach((S,j)=>r.done[i+'-'+j]=1);})()")
        j=await pg.evaluate("__st.ST_DATA[2].scenes.findIndex(S=>S.title==='Trials')");await pg.evaluate(f"__st.stOpenScene(2,{j})");await pg.wait_for_selector('.stscene');await pg.wait_for_timeout(300)
        ok(await pg.evaluate("!!document.querySelector('.stend [data-act=st-kw]')"),'Trials scene ends with a Kitewing match')
        ok(not errs,"no page errors "+str(errs[:3]))
        await br.close()
if __name__=="__main__":asyncio.run(main())
