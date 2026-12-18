"""Render the Daily Climb mountains: home card, a wide view of the low-poly mountain and a close-up on the wall.
python3 scene_sheet.py out_prefix id1,id2,...   (site served on :8765)"""
import asyncio, sys
from playwright.async_api import async_playwright
async def main(prefix, ids):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await b.new_context(viewport={"width":1160,"height":900},device_scale_factor=2);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_selector(".hero")
        await pg.wait_for_function("document.querySelector('[data-act=climb]') && !document.querySelector('[data-act=climb]').disabled",timeout=20000)
        await pg.click("[data-act=climb]");await pg.wait_for_selector("#clcv");await pg.wait_for_timeout(300)
        await pg.evaluate("""(ids)=>{const T=__t;document.body.innerHTML='';document.body.style.cssText='margin:0;background:#16171d;font:600 15px system-ui;color:#eee';
          const wrap=document.createElement('div');wrap.id='sheet';wrap.style.cssText='display:grid;grid-template-columns:360px 360px 360px;gap:12px;padding:14px;width:max-content';document.body.appendChild(wrap);
          const dayFor=id=>{for(let i=0;i<400;i++){const d=new Date(Date.UTC(2027,0,1)+i*864e5).toISOString().slice(0,10);if(T.sceneFor(d).id===id)return d;}};
          ids.forEach((id,n)=>{const d=dayFor(id),S=T.sceneFor(d);const lab=document.createElement('div');lab.style.cssText='grid-column:1/4;padding:6px 2px 0;font-size:17px';lab.textContent=S.name;lab.className='lab r'+n;wrap.appendChild(lab);
            const h=document.createElement('div');h.className='r'+n;h.style.cssText='width:360px;height:220px;border-radius:12px;overflow:hidden';h.innerHTML=T.sceneSVG(S,2);wrap.appendChild(h);
            for(const kind of['wide','close']){const cv=document.createElement('canvas');cv.className='r'+n;cv.style.cssText='width:360px;height:220px;border-radius:12px;display:block';wrap.appendChild(cv);
              T.sess.day=d;const M=T.clMtn(d),now=4000;
              if(kind==='wide'){T.sess.res=[{ok:true},{ok:true}];T.sess.i=2;T.sess.checked=true;T.clDraw(cv,{hipX:0,hipWY:-M.top*.5,zoom:220*.86/M.top,pose:'stand',anchor:9,prog:2,tier:1,hide:1},now,null);}
              else{T.sess.res=[{ok:true},{ok:true},{ok:true}];T.sess.i=3;T.sess.checked=false;T.sess.t0=Date.now()-20000;T.clDraw(cv,T.clStill(now),now,{parts:[],idle:1});}}});}""",ids.split(','))
        n=len(ids.split(','));per=5
        for k in range(0,n,per):
            await pg.evaluate("""([a,b])=>{document.querySelectorAll('#sheet>*').forEach(el=>{const m=/r(\\d+)/.exec(el.className);el.style.display=m&&(+m[1]<a||+m[1]>=b)?'none':'';});}""",[k,k+per])
            el=await pg.query_selector("#sheet");await el.screenshot(path=f"{prefix}{k//per+1}.png")
        print("errors:",errs[:3])
        await b.close()
asyncio.run(main(sys.argv[1],sys.argv[2]))
