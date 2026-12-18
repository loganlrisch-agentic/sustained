"""Capture Daily Climb canvas frames for review: python3 cl_frames.py out.png "from,ok,u;from,ok,u;..." [day]
Each spec draws clMoveState at progress u for a move from camp `from`; u=-1 draws the idle scene at that camp (grip seconds in ok)."""
import asyncio, sys
from playwright.async_api import async_playwright
from PIL import Image
async def main(out, specs, day):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=3);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_selector(".hero")
        await pg.wait_for_function("document.querySelector('[data-act=climb]') && !document.querySelector('[data-act=climb]').disabled",timeout=20000)
        await pg.click("[data-act=climb]");await pg.wait_for_selector("#clcv");await pg.wait_for_timeout(300)
        if day: await pg.evaluate(f"__t.sess.day='{day}'")
        shots=[]
        for i,sp in enumerate(specs.split(';')):
            parts=sp.split(',');f=int(parts[0]);ok=parts[1];u=float(parts[2]);mode=parts[3] if len(parts)>3 else ''
            await pg.evaluate("""([f,ok,u,mode])=>{const T=__t;const now=performance.now();const cv=document.querySelector('#clcv');const M=T.clMtn(T.sess.day);
              T.sess.res=Array.from({length:f},(_,i)=>({id:'x',ok:true}));T.sess.i=f;
              if(u<0){T.sess.checked=false;T.sess.t0=Date.now()-1000*parseFloat(ok);T.clDraw(cv,T.clStill(now),now,{parts:[],idle:1});return;}
              T.sess.checked=true;const A={ok:ok==='1',from:f,tier:T.clTier(f),S:T.sceneFor(T.sess.day),t0:0,parts:[],ev:{},mode,fast:false,s0:null,popped:new Set()};T.clTimeline(A,M);
              A.t0=now-u*A.dur;const s=T.clMoveState(A,now);
              if(s.seg==='drop'||s.seg==='tumble'){const pro=[];}
              T.clDraw(cv,s,now,A);}""",[f,ok,u,mode])
            el=await pg.query_selector("#clcv");pth=f"/tmp/clf{i}.png";await el.screenshot(path=pth);shots.append(pth)
        ims=[Image.open(s) for s in shots];w=max(i.width for i in ims);cols=2;rows=(len(ims)+1)//2
        sheet=Image.new("RGB",(w*cols+10,(ims[0].height+10)*rows),(30,30,30))
        for i,im in enumerate(ims):sheet.paste(im,((i%cols)*(w+10),(i//cols)*(im.height+10)))
        sheet.save(out);print("errors:",errs[:3])
        await b.close()
asyncio.run(main(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else ""))
