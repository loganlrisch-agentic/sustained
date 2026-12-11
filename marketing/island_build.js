/* A lived-in island for screenshots: plots, homes, shops, decor, villagers settled in. Run in the page as an expression. */
(()=>{const I=__t.is,E=__t.isEng;I.plots=[0,1,2,3];E.isDirty();
const home=I.objs.find(o=>o.k==='house');const cx=home.x,cy=home.y;
function near(k,x,y,lv){for(let r=0;r<16;r++)for(let dy=-r;dy<=r;dy++)for(let dx=-r;dx<=r;dx++){if(Math.max(Math.abs(dx),Math.abs(dy))!==r)continue;if(E.isCanPlace(I,k,x+dx,y+dy)){const o={id:I.nid++,k,x:x+dx,y:y+dy,lv:lv||1,v:0,t0:Date.now()-864e5};I.objs.push(o);E.isDirty();return o;}}return null;}
home.lv=4;
const plan=[['house',cx+4,cy,3],['house',cx-4,cy+1,3],['bungalow',cx+7,cy+4,2],['cabin',cx-7,cy+4,2],['cafe',cx+3,cy+5,1],['bakery',cx-2,cy+6,1],['icecream',cx+6,cy+8,1],['florist',cx-5,cy+8,1],
['fishmkt',cx+9,cy+7,1],['school',cx-9,cy-1,1],['park',cx,cy+10,1],['fountain',cx+1,cy+3,1],['lighthouse',cx+11,cy+1,1],['windmill',cx-11,cy+6,1],['garden',cx-3,cy-4,1],['farm',cx+5,cy-4,1],
['townhall',cx,cy-6,1],['playground',cx+8,cy+11,1],['gazebo',cx-8,cy+10,1],['boat',cx+12,cy+9,1],['hammock',cx+3,cy+12,1]];
for(const [k,x,y,lv] of plan)near(k,x,y,lv);
const dec=['palm','oak','cherry','pine','flowers','bush','bench','lamp','flowers','palm','fruittree','planter','flowers','lamp','bench','oak','palm','flowers','cherry','bush','well','birdbath','flag','palm','flowers'];
dec.forEach((k,i)=>{const a=i*2.4,r=5+(i%5)*2.2;near(k,cx+Math.round(Math.cos(a)*r),cy+3+Math.round(Math.sin(a)*r*0.8),1);});
I.shells=1840;I.earned=6200;I.tut=99;
for(let i=0;i<60;i++)E.isSim(I,3600*1000);
return JSON.stringify({objs:I.objs.length,vill:I.vill.length,rank:E.isRankOf(I)});})()
