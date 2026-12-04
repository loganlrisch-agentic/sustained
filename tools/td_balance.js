// Tower Defense balance runner: node tools/td_balance.js [games]
// Plays full games headless with two scripted strategies (focus = push a few towers to level 5, spread = upgrade evenly)
// across three accuracy profiles, and prints win rates and lives lost per round.
// Headless balance runner: node bot.js  (loads engine.js, plays full games with a scripted "decent player")
const fs=require('fs'),path=require('path');
// Pull the engine straight out of the app so balance runs always match what ships.
const html=fs.readFileSync(path.join(__dirname,'..','site','index.html'),'utf8'),a=html.indexOf('/*TD-ENGINE-START*/'),z=html.indexOf('/*TD-ENGINE-END*/');
const E=(new Function(html.slice(a,z)+';return{TD_C,TD_R,TD_EN,TD_TW,TD_PAY,TD_PATH,TD_SEG,tdPos,tdNew,tdStats,tdCanBuild,tdBuild,tdUpgrade,tdWave,tdStartWave,tdRun,tdPay,tdPower,tdReady,setTune:v=>{TD_TUNE=v},getTune:()=>TD_TUNE};'))();
const{TD_C,TD_R,TD_EN,TD_TW,TD_PAY,TD_SEG,tdPos,tdNew,tdStats,tdCanBuild,tdBuild,tdUpgrade,tdWave,tdStartWave,tdRun,tdPay,tdPower,tdReady}=E;
function dynLevel(r){const w=[0,1,2,3,4].map(L=>.06+Math.exp(-((L-r)**2)/1.6));let x=Math.random()*w.reduce((a,b)=>a+b,0);for(let L=0;L<5;L++){x-=w[L];if(x<=0)return L;}return 4;}
function formStep(r,ok,L,combo){r=ok?r+.3+.12*Math.max(0,L-r)+(combo>=3?.08:0):r-.44-.12*Math.max(0,r-L);return Math.max(0,Math.min(4,r));}
const PROF={strong:[.97,.93,.85,.72,.55],typical:[.93,.86,.72,.55,.38],weak:[.85,.72,.55,.38,.25]};
const samples=[];for(let d=0;d<=TD_SEG.total;d+=.25){const p=tdPos(d);if(p[1]>=0)samples.push(p);}
const cov=(c,r,R)=>samples.filter(p=>(p[0]-c-.5)**2+(p[1]-r-.5)**2<=R*R).length;
function dps(k,s){let v=0;if(k==='archer')v=s.dmg*s.rate*s.pierce*s.multi*(s.heavy?1.2:1)+s.burn*1.4;
 else if(k==='cannon')v=s.dmg*s.rate*(1+s.splash*1.6)*(s.stun?1.3:1)*(s.shrap?1.3:1)*(s.cluster?1.7:1);
 else if(k==='blade')v=s.fire?s.fire*s.rate*3.2:s.dmg*s.rate*s.ring*.22*s.pierce*(s.heavy?1.2:1);
 else if(k==='mage')v=s.dmg*s.rate*(1+s.chain*.5)+(s.aura?1.2:0)+(s.hex?1.2:0);
 else if(k==='frost')v=1.1+s.slow*2+(s.sdmg?1:0)+(s.brittle?1.5:0)+(s.third?1:0);
 return v+(s.ab?4:0);}
function bestSpot(T,k){const R=TD_TW[k].rng;let b=null,bv=-1;for(let r=0;r<TD_R;r++)for(let c=0;c<TD_C;c++){if(!tdCanBuild(T,c,r))continue;const v=cov(c,r,R);if(v>bv){bv=v;b=[c,r];}}return b?{c:b[0],r:b[1],v:bv}:null;}
const ROT=['archer','archer','cannon','frost','mage','blade','cannon','archer','mage','frost'];
function spend(T,W,style){const st=W.s;
 const heavy=()=>T.tw.some(w=>w.s.heavy),seer=()=>T.tw.some(w=>w.sees);
 const build=k=>{const s=bestSpot(T,k);if(s&&T.cash>=TD_TW[k].c){tdBuild(T,k,s.c,s.r);return true;}return false;};
 if(W.cnt.knight&&!heavy())build(T.cash>=TD_TW.cannon.c?'cannon':'mage');
 if(W.cnt.ghost&&!seer()){const a=T.tw.find(w=>w.k==='archer'&&w.lv===1);if(a&&T.cash>=TD_TW.archer.ups[1].c)tdUpgrade(T,a);else build('mage');}
 const target=style==='focus'?Math.min(7,2+Math.floor(st*.5)):Math.min(9,2+Math.floor(st*.6));
 for(let guard=0;guard<60;guard++){
  if(T.tw.length<target){const k=ROT[T.tw.length%ROT.length];if(T.cash>=TD_TW[k].c){build(k);continue;}if(T.tw.length<2)break;}
  const ups=T.tw.filter(w=>w.lv<5).map(w=>({w,u:TD_TW[w.k].ups[w.lv]}));if(!ups.length)break;
  if(style==='focus'){ups.sort((a,b)=>b.w.lv-a.w.lv||(b.w.k==='archer')-(a.w.k==='archer'));const core=ups[0];
   if(T.cash>=core.u.c){tdUpgrade(T,core.w);continue;}
   const cheap=ups.find(x=>x.w.lv<2&&T.cash>=x.u.c&&T.cash-x.u.c>=core.u.c*.4);if(cheap){tdUpgrade(T,cheap.w);continue;}break;}
  const fin=ups.find(x=>x.w.lv===4&&T.cash>=x.u.c);if(fin){tdUpgrade(T,fin.w);continue;}
  ups.sort((a,b)=>a.w.lv-b.w.lv||a.u.c-b.u.c);const pick=ups.find(x=>T.cash>=x.u.c);if(!pick)break;tdUpgrade(T,pick.w);}}
function play(N,prof,seed,style){style=style||'focus';const T=tdNew(N,seed);let form=.7,combo=0,first=true;const acc=PROF[prof];const log=[];
 for(let r=1;r<=N;r++){T.round=r;
  for(let q=0;q<4;q++){const L=first?0:dynLevel(form);first=false;const ok=Math.random()<acc[L];combo=ok?combo+1:0;form=formStep(form,ok,L,combo);if(ok){const m=tdPay(T,L);T.cash+=m;T.earned+=m;}}
  T.wave=tdWave(T,r);spend(T,T.wave,style);const lv0=T.lives;tdStartWave(T);let guard=0;while(T.phase==='wave'&&guard++<20000){tdRun(T,1/20,1/30);for(const w of T.tw)if(tdReady(w)&&(T.en.length>=6||T.en.some(e=>TD_EN[e.k].boss)))tdPower(T,w);}
  log.push({r,leak:lv0-T.lives,cash:T.cash,tw:T.tw.length,ups:T.ups});if(T.phase==='lost')return{win:false,reached:r,lives:0,log,T};T.wave=null;}
 return{win:true,reached:N,lives:T.lives,log,T};}
module.exports={play,E};
if(require.main===module){const games=+(process.argv[2]||30);
 for(const style of['focus','spread'])for(const N of[5,8,12])for(const p of['strong','typical','weak']){let w=0,lives=0,reached=0;const leakBy=Array(N).fill(0);
  for(let i=0;i<games;i++){const g=play(N,p,1000+i,style);w+=g.win;lives+=g.lives;reached+=g.reached;g.log.forEach((x,j)=>leakBy[j]+=x.leak);}
  console.log(`${style.padEnd(6)} N=${String(N).padStart(2)} ${p.padEnd(7)} win ${String(Math.round(100*w/games)).padStart(3)}%  avg lives left ${(lives/games).toFixed(1).padStart(4)}  avg round reached ${(reached/games).toFixed(1)}  leaks/round ${leakBy.map(x=>(x/games).toFixed(1)).join(' ')}`);}}
