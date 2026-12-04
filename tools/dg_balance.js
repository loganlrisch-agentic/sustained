// Wizard's Dungeon balance check: simulated runs at several accuracy levels.
// usage: node tools/dg_balance.js [file with the engine, default site/index.html]
const fs=require('fs'),app=fs.readFileSync(__dirname+'/../site/index.html','utf8'),src=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):app;
const eng=src.slice(src.indexOf('/*DG-ENGINE-START*/'),src.indexOf('/*DG-ENGINE-END*/')),rng=app.match(/function tdRng\(seed\)\{[^\n]*\}/)[0];
const mk=new Function('state','save',rng+'\n'+eng+'\nreturn {DG_SP,DG_EN,DG_ORDER,DG_START,DG_BOSS,dgNew,dgEnemy,dgPickEnemy,dgOffers,dgHit,dgEnemyTurn,dgFail,dgLoot,dgChest,dgDeepDrain,dgEst,dgRooms};');
const PROF={weak:[.85,.72,.58,.42,.28],typical:[.95,.88,.76,.62,.48],strong:[.99,.96,.9,.82,.72],perfect:[1,1,1,1,1]};
function run(acc,full,seed){const state={settings:{},dg:{g:0,deep:0,book:null}},E=mk(state,()=>{});state.dg.book=full?E.DG_ORDER.slice():E.DG_START.slice();
 const D=E.dgNew(seed);let qs=0,R=D.R;const pOk=k=>{const s=E.DG_SP[k];return Math.pow(acc[s.L],s.q);};
 const fight=()=>{for(let guard=0;guard<60;guard++){const offers=E.dgOffers(D);let best=null,bv=-1e9;
   for(const k of offers){const p=pOk(k),est=E.dgEst(k,D.E),kill=est>=D.E.hp,fail=1.5*D.E.atk;const v=p*(Math.min(est,D.E.hp)/D.E.hp+(kill?.6:0))-(1-p)*(fail/Math.max(1,D.hp))*1.2;if(v>bv){bv=v;best=k;}}
   const s=E.DG_SP[best];let ok=true;for(let i=0;i<s.q;i++){qs++;if(R()>acc[s.L]){ok=false;break;}}
   if(!ok){E.dgFail(D);if(D.hp<=0)return 'dead';if(!E.DG_EN[D.E.k].boss){D.fled++;return 'fled';}continue;}
   const ev=E.dgHit(D,best);if(ev.kill){E.dgLoot(D);return 'won';}const e2=E.dgEnemyTurn(D);if(e2.kill){E.dgLoot(D);return 'won';}if(D.hp<=0)return 'dead';}return 'stuck';};
 for(let f=0;f<40;f++){D.fl=f;D.rooms=E.dgRooms(R,f);for(let ri=0;ri<5;ri++){D.ri=ri;D.deep=f*5+ri+1;E.dgDeepDrain(D);if(D.hp<=0)return{f,ri,qs,deep:D.deep};const k=D.rooms[ri];
   if(k==='fight'||k==='boss'){D.E=E.dgEnemy(D,k==='boss'?E.DG_BOSS[f%3]:E.dgPickEnemy(D));const r=fight();if(r==='dead'||r==='stuck')return{f,ri,qs,deep:D.deep,why:r};}
   else if(k==='chest'){const c=E.dgChest(D);if(c.mimic){D.E=E.dgEnemy(D,'mimic');const r=fight();if(r==='dead')return{f,ri,qs,deep:D.deep};}}else D.hp=Math.min(D.max,D.hp+Math.round(D.max*.4));}}
 return{f:40,ri:0,qs,deep:200};}
const N=+process.env.N||600;
for(const full of[false,true])for(const[name,acc]of Object.entries(PROF)){const fl=[],q=[];for(let i=0;i<N;i++){const r=run(acc,full,1000+i*7919);fl.push(r.f+1);q.push(r.qs);}
 fl.sort((a,b)=>a-b);q.sort((a,b)=>a-b);const pct=p=>fl[Math.min(fl.length-1,Math.floor(p*fl.length))],hist={};fl.forEach(x=>hist[x]=(hist[x]||0)+1);
 console.log(`${full?'full book ':'start book'} ${name.padEnd(8)} floor reached: median ${pct(.5)}, 10% ${pct(.1)}, 90% ${pct(.9)}, max ${fl[fl.length-1]} | questions median ${q[Math.floor(q.length/2)]} | ${Object.entries(hist).map(([k,v])=>k+':'+Math.round(v*100/N)+'%').join(' ')}`);}
