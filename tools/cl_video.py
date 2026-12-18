"""Film the Daily Climb canvas frame by frame on a virtual clock: python3 cl_video.py out.mp4 [day]
Sequence: hanging on the wall with the grip draining, a fast answer (jump), the icefall, the roof and summit, then a fall."""
import asyncio, sys, base64, os, subprocess, shutil
from playwright.async_api import async_playwright
SEQ=[{"t":"idle","at":2,"sec":2.4,"grip":38},{"t":"move","from":2,"ok":1,"mode":"dyno"},
     {"t":"idle","at":3,"sec":1.2,"grip":10},{"t":"move","from":3,"ok":1,"mode":""},
     {"t":"idle","at":4,"sec":1.6,"grip":112},{"t":"move","from":4,"ok":1,"mode":"pumped"},
     {"t":"idle","at":2,"sec":1.0,"grip":20},{"t":"move","from":2,"ok":0,"mode":""}]
async def main(out, day):
    d="/tmp/clvid";shutil.rmtree(d,ignore_errors=True);os.makedirs(d)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        ctx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=3);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8765/index.html?debug");await pg.wait_for_selector(".hero")
        await pg.wait_for_function("document.querySelector('[data-act=climb]') && !document.querySelector('[data-act=climb]').disabled",timeout=20000)
        await pg.evaluate("__t.state.settings.sound=false");await pg.click("[data-act=climb]");await pg.wait_for_selector("#clcv");await pg.wait_for_timeout(300)
        await pg.evaluate("""(day)=>{if(day)__t.sess.day=day;window.__fakeNow=Date.now();Date.now=()=>window.__fakeNow;window.confetti=()=>{};}""",day)
        n=0
        for sq in SEQ:
            frames=await pg.evaluate("""(sq)=>{const T=__t,cv=document.querySelector('#clcv'),M=T.clMtn(T.sess.day),out=[],dt=1000/30;let now=100000+Math.random()*1000;
              T.sess.res=Array.from({length:sq.t==='idle'?sq.at:sq.from+(sq.ok?1:0)},()=>({id:'x',ok:true}));
              if(sq.t==='idle'){T.sess.i=sq.at;T.sess.checked=false;T.sess.t0=window.__fakeNow-sq.grip*1000;const parts=[];
                for(let f=0;f<sq.sec*30;f++){window.__fakeNow+=dt;now+=dt;T.clDraw(cv,T.clStill(now),now,{parts,idle:1});out.push(cv.toDataURL('image/jpeg',.9));}return out;}
              T.sess.i=sq.from;const G=T.clGrip();T.sess.checked=true;if(!sq.ok)T.sess.res.push({id:'x',ok:false});
              const A={ok:!!sq.ok,from:sq.from,tier:T.clTier(sq.from),S:T.sceneFor(T.sess.day),t0:now,parts:[],ev:{},mode:sq.mode,fast:false,s0:G?T.clIdleW(M,sq.from,G,now):null,popped:new Set()};
              T.clTimeline(A,M);const end=now+A.dur+400;
              for(;now<end;now+=dt){window.__fakeNow+=dt;const s=T.clMoveState(A,Math.min(now,A.t0+A.dur));T.clParts(A,s,now);T.clDraw(cv,s,now,A);out.push(cv.toDataURL('image/jpeg',.9));}return out;}""",sq)
            for f in frames:
                open(f"{d}/f{n:05d}.jpg","wb").write(base64.b64decode(f.split(",")[1]));n+=1
        print("frames",n,"errors:",errs[:3])
        await b.close()
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate","30","-i",f"{d}/f%05d.jpg","-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20",out],check=True)
asyncio.run(main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else ""))
