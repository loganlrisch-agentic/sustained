# Smoke test for the grown bank: counts, every sub-type drill, a timed section, Learn lessons, and Hard practice.
# Run with the site served on port 8765:  cd site && python3 -m http.server 8765
import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await (await b.new_context(viewport={"width":1180,"height":820})).new_page()
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8765/index.html?debug"); await pg.wait_for_function("window.__t && Object.keys(__t.Q).length>1000", timeout=20000)
        info = await pg.evaluate("""(()=>{const Q=__t.Q,v=Object.values(Q),c={},s={},d={};
          v.forEach(q=>{c[q.type]=(c[q.type]||0)+1;s[q.sub]=(s[q.sub]||0)+1;d[q.diff]=(d[q.diff]||0)+1});
          const bad=v.filter(q=>!q.ch||q.ch.length!==5||q.ans<0||q.ans>4||!q.why||q.why.length!==5).map(q=>q.id);
          return {n:v.length,types:Object.keys(c).length,subs:Object.keys(s).length,minSub:Math.min(...Object.values(s)),d,bad}})()""")
        print("bank:", info)
        # every sub-type drill opens a session
        subs = await pg.evaluate("[...new Set(Object.values(__t.Q).map(q=>q.sub))]")
        fails=[]
        for s in subs:
            ok = await pg.evaluate(f"""(()=>{{const ids=Object.values(__t.Q).filter(q=>q.sub==='{s}').map(q=>q.id);return __t.chooseLR(5,{{ids}}).length}})()""")
            if ok<5: fails.append((s,ok))
        print("sub drills short of 5:", fails)
        # Hard practice pulls hard + Summit questions
        hp = await pg.evaluate("(()=>{const r=__t.chooseLR(10,{diff:'hard'});return r.map(id=>__t.Q[id].diff)})()")
        print("hard set diffs:", hp)
        # Timed section: open via Drill
        await pg.click("[data-act=tab][data-go=drill]"); await pg.wait_for_timeout(300)
        await pg.click("[data-act=section]"); await pg.wait_for_selector(".qcard", timeout=8000)
        sec = await pg.evaluate("(()=>{const s=__t.sess;const st=s.items.map(it=>__t.Q[it.id].stim);const t={};s.items.forEach(it=>{const q=__t.Q[it.id];t[q.type]=(t[q.type]||0)+1});return {n:s.items.length,distinctStims:new Set(st).size,types:t,diffs:s.items.map(it=>__t.Q[it.id].diff[0]).join('')}})()")
        print("section:", sec)
        await pg.screenshot(path="/home/claude/sustained/review/shots/90-section-wide.png")
        await pg.click("[data-act=quit]"); await pg.wait_for_timeout(300)
        if await pg.evaluate("!!document.querySelector('[data-act=exam-leave]')"): await pg.click("[data-act=exam-leave]")
        await pg.wait_for_timeout(300)
        # Learn: open each lesson and confirm a worked example loads
        await pg.click("[data-act=tab][data-go=learn]"); await pg.wait_for_timeout(300)
        lids = await pg.evaluate("[...document.querySelectorAll('[data-act=lesson]')].map(x=>x.dataset.l)")
        empty=[]
        for l in lids:
            await pg.click(f"[data-act=tab][data-go=learn]"); await pg.wait_for_timeout(150)
            await pg.click(f"[data-act=lesson][data-l='{l}']"); await pg.wait_for_timeout(200)
            if await pg.evaluate("!!document.querySelector('[data-act=ltry],[data-act=lstep]')"):
                q = await pg.evaluate("__t.lrun&&__t.lrun.q")
                if not q: empty.append(l)
        print("lessons:", len(lids), "without a worked example:", empty)
        print("errors:", errs); await b.close()
asyncio.run(main())
