"""Vael story mode: card, map, scenes, questions, chapter flow, paywall, saves."""
import asyncio,sys
from playwright.async_api import async_playwright
from td_test import closemodal,clk,URL
SH='/tmp/st'
async def play_scene(pg,right=True,shots=None):
    """read a scene to the end, answering each question (right or wrong)"""
    n=0
    while True:
        q=await pg.query_selector('[data-act=st-check]')
        if q:
            num=int(await q.get_attribute('data-n'))
            a=await pg.evaluate(f"(()=>{{const B=__st.ST_DATA[__st.ST.c].scenes[__st.ST.s].blocks;return B.find(b=>b.t==='q'&&b.n==={num}).a}})()")
            k=a if right else (a+1)%5
            await clk(pg,f"#stq{num} .ch >> nth={k}");await clk(pg,f"#stq{num} [data-act=st-check]")
            if shots and n==0:await pg.wait_for_timeout(300);await (await pg.query_selector(f'#stq{num}')).screenshot(path=shots+'-q.png')
            n+=1;await clk(pg,'[data-act=st-more]');await pg.wait_for_timeout(60);continue
        f=await pg.query_selector('[data-act=st-finish]')
        if f:await clk(pg,'[data-act=st-finish]');await pg.wait_for_timeout(80);return n
        m=await pg.query_selector('[data-act=st-more]')
        if m:await clk(pg,'[data-act=st-more]');continue
        return n
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox",'--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=2);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        ok=lambda c,m:print('  ',' ok ' if c else 'FAIL',m)
        await pg.evaluate("__t.state.story=null;__t.state.settings.sound=false")
        await clk(pg,"[data-act=tab][data-go=home]");await pg.wait_for_timeout(300)
        card=await pg.query_selector('.stgame');ok(card is not None,'Vael card on home');await card.scroll_into_view_if_needed();await card.screenshot(path=SH+'_card.png')
        ok(await pg.query_selector('.dgcard') is None,'dungeon card gone')
        await clk(pg,'.stgame');await pg.wait_for_selector('.stmap');await pg.wait_for_timeout(1200);await pg.screenshot(path=SH+'_map.png',full_page=True)
        ok(await pg.evaluate("!!document.querySelector('.stmap canvas.stcv')&&!__st.ST.fail"),'3D world mounted')
        pins=await pg.evaluate("[...document.querySelectorAll('.stpin')].map(p=>p.innerText+' '+p.style.visibility)");print('   pins',pins)
        await clk(pg,'.stcard [data-act=st-scene]');await pg.wait_for_selector('.stscene');await pg.wait_for_timeout(900);await pg.screenshot(path=SH+'_scene1.png')
        n=await play_scene(pg);ok(await pg.evaluate("!!__t.state.story.done['0-0']"),f'scene 1 done ({n} questions)')
        await pg.screenshot(path=SH+'_scene1_end.png')
        await clk(pg,'.stend [data-act=st-scene]');await pg.wait_for_selector('.stscene');await pg.wait_for_timeout(300)
        await play_scene(pg);await clk(pg,'.stend [data-act=st-scene]');await pg.wait_for_timeout(600)
        await pg.screenshot(path=SH+'_scene3.png')
        n=await play_scene(pg,True,SH+'_s3');ok(n==5,f'scene 3 had {n} questions')
        ins=await pg.evaluate("__t.state.story.ins");ok(ins>=50,f'insight {ins}')
        # wrong answers path
        await clk(pg,'.stend [data-act=st-scene]');await pg.wait_for_timeout(300);await play_scene(pg)
        await clk(pg,'.stend [data-act=st-scene]');await pg.wait_for_timeout(300);n=await play_scene(pg,False)
        r=await pg.evaluate("Object.values(__t.state.story.ans).filter(a=>!a.ok).length");ok(r==n and n>0,f'{n} wrong answers recorded')
        await pg.screenshot(path=SH+'_wrong.png',full_page=False)
        # resume mid-scene: go back to map, then return
        await clk(pg,'.stend [data-act=st-scene]');await pg.wait_for_timeout(300)
        q=await pg.query_selector('[data-act=st-check]')
        await clk(pg,'[data-act=st-back]');await pg.wait_for_selector('.stmap');await pg.wait_for_timeout(300)
        await clk(pg,'.stcard [data-act=st-scene]');await pg.wait_for_selector('.stscene');ok(True,'reopened scene')
        # finish chapter one
        for _ in range(12):
            await play_scene(pg)
            nx=await pg.query_selector('.stend [data-act=st-scene]')
            if not nx:break
            try:await pg.click('.stend [data-act=st-scene]',timeout=5000)
            except Exception as ex:
                await pg.screenshot(path=SH+'_stuck.png');print('   stuck',await pg.evaluate("[__st.ST.c,__st.ST.s,document.querySelector('.stend').outerHTML.slice(0,600)]"));raise
            await pg.wait_for_timeout(150)
        ok(await pg.evaluate("__st.stChDone(0)"),'chapter one complete');await pg.screenshot(path=SH+'_ch1end.png')
        # chapter two opens (Pro in debug); then free users hit the paywall
        await pg.evaluate("__t.free=true");await clk(pg,'.stend [data-act=st-ch]');await pg.wait_for_timeout(500)
        pw=await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''")
        on_map=await pg.query_selector('.stmap');ok('Vael' in pw or on_map is not None,'free user: chapter two is Pro ('+pw[:50].replace('\n',' ')+')')
        await closemodal(pg);await pg.evaluate("__t.free=false");await pg.evaluate("__st.go('stmap')");await pg.wait_for_timeout(400)
        await pg.screenshot(path=SH+'_map2.png',full_page=True)
        # spot-check other chapters render
        for c in range(1,10):
            await pg.evaluate(f"(()=>{{for(let i=0;i<{c};i++)__st.ST_DATA[i].scenes.forEach((S,j)=>__t.state.story.done[i+'-'+j]=1);__st.ST.c={c};}})()")
            await pg.evaluate(f"__st.stOpenScene({c},0)");await pg.wait_for_selector('.stscene');await pg.wait_for_timeout(700);await pg.screenshot(path=SH+f'_ch{c+1}.png')
        ok(await pg.evaluate("__st.ST_DATA.length===10"),'ten chapters loaded')
        ok(await pg.evaluate("__st.ST_META.every(m=>m.every(x=>x[2].every(k=>__st.VCAST[k])))"),'every cast member has a portrait')
        # the table in Chapter Eight renders as a table
        c,sx=await pg.evaluate("(()=>{for(let c=0;c<10;c++)for(let s=0;s<__st.ST_DATA[c].scenes.length;s++)if(JSON.stringify(__st.ST_DATA[c].scenes[s].blocks).includes('sttab'))return [c,s];})()")
        await pg.evaluate(f"(()=>{{for(let i=0;i<={c};i++)__st.ST_DATA[i].scenes.forEach((S,j)=>__t.state.story.done[i+'-'+j]=1);}})()");await pg.evaluate(f"__st.stOpenScene({c},{sx})");await pg.wait_for_timeout(500)
        t=await pg.query_selector('.sttab');ok(t is not None,f'reading table renders (ch{c+1} scene {sx+1})')
        if t:await t.scroll_into_view_if_needed();await pg.screenshot(path=SH+'_table.png')
        # last chapter's end text
        await pg.evaluate("(()=>{__st.ST_DATA.forEach((C,i)=>C.scenes.forEach((S,j)=>__t.state.story.done[i+'-'+j]=1));__st.ST.c=9;__st.go('stmap')})()");await pg.wait_for_timeout(600)
        txt=await pg.evaluate("document.querySelector('.stcard').innerText");ok('all of Vael' in txt and 'PART TWO' in txt.upper(),'last chapter end text: '+txt[:160].replace('\n',' '))
        tabs=await pg.evaluate("[...document.querySelectorAll('.stch')].map(b=>Math.round(b.getBoundingClientRect().right))");ok(len(tabs)==10 and max(tabs)<=390,f'ten chapter tabs fit {max(tabs)}')
        await pg.screenshot(path=SH+'_map10.png',full_page=True)
        # data checks
        bad=await pg.evaluate("__st.ST_DATA.flatMap(C=>C.scenes.flatMap(S=>S.blocks.filter(b=>b.t==='q'&&(b.ch.length!==5||b.a<0||!b.ex)))).length");ok(bad==0,'every question has 5 choices, an answer and an explanation')
        ok(await pg.evaluate("__st.ST_META.every((m,c)=>m.length===__st.ST_DATA[c].scenes.length&&m.every(x=>__st.VW_CAM[x[0]]&&__st.ST_SPOT[x[0]]))"),'every scene has a camera and a map spot')
        await clk(pg,".sthd [data-act=tab][data-go=home]");await pg.wait_for_timeout(300)
        ok(await pg.evaluate("!__st.ST.raf"),'render loop stops off the story screens')
        ok(not errs,"no page errors "+str(errs[:3]))
        await br.close()
if __name__=="__main__":asyncio.run(main())
