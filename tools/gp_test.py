"""Grand Prix flow test: card, setup, qualifying, a full race, results, daily lock, practice, retire."""
import asyncio,random
from playwright.async_api import async_playwright
from td_test import closemodal,clk,URL
async def corner(pg,ch,right,shots=None):
    await clk(pg,f"[data-act=gp-pick][data-c={ch}]");await pg.wait_for_selector(".gpcv")
    if shots:await pg.wait_for_timeout(500);await pg.screenshot(path=shots+"-q.png")
    k=await pg.evaluate("(()=>{const s=__t.sess,it=s.items[s.i],q=__t.Q[it.id];return it.perm.indexOf(q.ans)})()")
    if not right:k=(k+1)%5
    await clk(pg,f".ch >> nth={k}");await clk(pg,"[data-act=check]")
    if shots:
        for t in (900,1100,1300):await pg.wait_for_timeout(t);await pg.screenshot(path=shots+f"-a{t}.png")
    await pg.wait_for_selector("[data-act=next]",timeout=15000)
    if shots:await pg.wait_for_timeout(300);await pg.screenshot(path=shots+"-v.png",full_page=False)
    await closemodal(pg);await clk(pg,"[data-act=next]");await pg.wait_for_timeout(120)
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await br.new_context(viewport={"width":390,"height":844},device_scale_factor=3);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(URL);await pg.wait_for_function("window.__t&&Object.keys(__t.Q).length>1300",timeout=20000)
        ok=lambda c,m:print('  ',' ok ' if c else 'FAIL',m)
        await pg.evaluate("__t.free=true");await clk(pg,".gpcard");await pg.wait_for_timeout(400)
        pw=await pg.evaluate("(document.querySelector('#modal:not([hidden])')||{}).innerText||''");ok('Grand Prix' in pw,"paywall: "+pw[:60].replace('\n',' | '))
        await closemodal(pg);await pg.evaluate("__t.free=false;__t.state.gp=null;__t.state.settings.sound=false")
        await pg.screenshot(path="/tmp/gp_home.png",full_page=True)
        await clk(pg,".gpcard");await pg.wait_for_selector(".gpsetup");await pg.wait_for_timeout(500);await pg.screenshot(path="/tmp/gp_setup.png",full_page=True)
        await clk(pg,"[data-act=gp-go]");await pg.wait_for_selector(".gpboard");await pg.wait_for_timeout(400);await pg.screenshot(path="/tmp/gp_board_q.png")
        await corner(pg,'push',True,"/tmp/gp_c1");await pg.evaluate("__t.gp.fast=1")
        await corner(pg,'send',True)
        g=await pg.evaluate("__t.sess.gp.R.grid");ok(g and len(g)==10,f"grid set: player starts P{g.index(0)+1 if g else '?'}")
        await pg.wait_for_selector(".gpboard");await pg.wait_for_timeout(300);await pg.screenshot(path="/tmp/gp_board_r.png")
        await pg.evaluate("__t.gp.fast=0")
        await corner(pg,'send',False,"/tmp/gp_c3");await pg.evaluate("__t.gp.fast=1")
        random.seed(3);n=0
        while await pg.evaluate("__t.sess&&__t.sess.gp&&__t.sess.gp.R.phase!=='done'"):
            R=await pg.evaluate("({w:__t.sess.gp.R.wear,b:__t.sess.gp.R.bat,ci:__t.sess.gp.R.ci})")
            if R['w']>.6:await clk(pg,"[data-act=gp-pit]");await pg.wait_for_timeout(100)
            if R['b']>0 and n%3==0:await clk(pg,"[data-act=gp-boost]")
            await corner(pg,random.choice(['push','push','send','safe']),random.random()<.75);n+=1
            if n==5:await pg.screenshot(path="/tmp/gp_board_mid.png")
        await pg.wait_for_selector(".gpresults",timeout=8000);await pg.wait_for_timeout(600);await pg.screenshot(path="/tmp/gp_results.png",full_page=True)
        rec=await pg.evaluate("JSON.stringify(__t.state.gp)");print('   record',rec[:160])
        ok(await pg.evaluate("__t.state.gp.done===true&&__t.state.gp.pos>0"),"daily race recorded")
        await clk(pg,".gpresults [data-act=gp-games]");await pg.wait_for_selector(".gpsetup")
        t=await pg.evaluate("document.querySelector('.gpsetup').innerText");ok("Today's race is done" in t,"setup shows today's race is done");ok("Practice" in t,"practice offered")
        await clk(pg,"[data-act=gp-go]");await pg.wait_for_selector(".gpboard");pr=await pg.evaluate("__t.sess.gp.practice&&__t.sess.gp.seed");ok(pr and ':p' in pr,f"practice seed {pr}")
        await clk(pg,".gphud [data-act=quit]");await pg.wait_for_selector("#modal:not([hidden])");await pg.click("#modal [data-act=gp-retire]");await pg.wait_for_selector(".gpsetup")
        ok(await pg.evaluate("__t.state.gp.pos>0"),"practice retire doesn't touch the daily result")
        await clk(pg,"[data-act=tab][data-go=home]");await pg.wait_for_timeout(400)
        c=await pg.evaluate("document.querySelector('.gpcard').innerText");print('   card:',c.replace('\n',' | ')[:200])
        ok(not errs,"no page errors "+str(errs[:3]))
        await br.close()
if __name__=="__main__":asyncio.run(main())
