// Headless port of Svetlyachok prototype + bots. Faithful mode = 'proto'.
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const W=800,H=500;
const BASE={playerHp:100,playerSpeed:150,fireRate:0.6,damage:10,bulletSpeed:380,pickupRadius:50,
 enemyHp:20,enemySpeed:55,enemyDamage:10,spawnEvery:0.9,spawnRamp:0.985,xpPerGem:5,xpToLevel:20,xpLevelGrowth:1.35,winTime:120,
 contactMul:2, types:null, playerR:8, overlap:4, pad:2, hpGrowthPer10s:1, mode:'proto', spawnCurve:null, onScreenOnly:false, spawnEdge:false, enemySpeedGrowth:0};
const UPG=[
 {id:'dmg',f:s=>s.dmg*=1.3},{id:'spd',f:s=>s.spd*=1.15},{id:'fr',f:s=>s.fr*=0.8},
 {id:'mag',f:s=>s.pr*=1.4},{id:'heal',f:s=>s.hp=Math.min(s.maxHp,s.hp+30)}];
function curveAt(c,t){ if(t<=c[0][0])return c[0][1]; for(let i=1;i<c.length;i++){ if(t<=c[i][0]){const[a,b]=[c[i-1],c[i]];return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0]);}} return c[c.length-1][1];}
function run(cfgOver,bot,seed,fps){
  const C=Object.assign({},BASE,cfgOver); const rnd=mulberry32(seed);
  const S={t:0,hp:C.playerHp,maxHp:C.playerHp,x:W/2,y:H/2,fr:C.fireRate,dmg:C.damage,spd:C.playerSpeed,pr:C.pickupRadius,
   xp:0,need:C.xpToLevel,lvl:1,en:[],bl:[],gm:[],cd:0,sp:0,spi:C.spawnEvery,acc:0};
  const d=1/fps; const M={snap:{},firstLvl:null,kills:0,spawns:[],lvlTimes:[],minHp:100,dmgTaken:0};
  const ctl={dx:0,dy:0,tnext:0,ndx:0,ndy:0};
  function spawn(){
    let x,y;
    if(C.spawnEdge){ const m=30,p=rnd()*2*(W+H); // perimeter outside screen rect
      if(p<W){x=p;y=-m}else if(p<W+H){x=W+m;y=p-W}else if(p<2*W+H){x=p-W-H;y=H+m}else{x=-m;y=p-2*W-H}
    } else { const a=rnd()*6.283,r=Math.max(W,H)*.6; x=S.x+Math.cos(a)*r;y=S.y+Math.sin(a)*r;}
    let T={hp:1,speed:1,r:10};
    if(C.types){const el=C.types.filter(q=>q.from<=S.t),tot=el.reduce((a,q)=>a+q.w,0);let r=rnd()*tot;T=el[0];for(const q of el){r-=q.w;if(r<=0){T=q;break}}}
    S.en.push({x,y,hp:(C.enemyHp+S.t/10*C.hpGrowthPer10s)*T.hp,sp:T.speed,r:T.r}); M.spawns.push(S.t);
  }
  function onScr(e){return e.x>=0&&e.x<=W&&e.y>=0&&e.y<=H}
  function pickLevelUp(){
    S.lvl++;S.xp-=S.need;S.need=Math.round(S.need*C.xpLevelGrowth);
    const ch=[...UPG].sort(()=>rnd()-.5).slice(0,3);
    let c;
    if(bot==='skilled'){const pri=['fr','dmg','mag','spd','heal'];c=ch.sort((a,b)=>pri.indexOf(a.id)-pri.indexOf(b.id))[0];
      if(S.hp<S.maxHp*.4){const h=ch.find(x=>x.id==='heal');if(h)c=h;}}
    else c=ch[Math.floor(rnd()*3)];
    c.f(S); M.lvlTimes.push(S.t); if(M.firstLvl===null)M.firstLvl=S.t;
  }
  function steer(){
    if(bot==='idle'){ctl.dx=ctl.dy=0;return;}
    if(bot==='novice'){ // reacts every 0.35s, noisy, no gem seeking
      if(S.t>=ctl.tnext){ctl.tnext=S.t+0.35;
        let nx=0,ny=0,best=1e9;
        for(const e of S.en){const q=Math.hypot(e.x-S.x,e.y-S.y);if(q<130){nx+=(S.x-e.x)/q;ny+=(S.y-e.y)/q}}
        // drift toward centre if nothing near
        if(!nx&&!ny){nx=(W/2-S.x)*.01;ny=(H/2-S.y)*.01}
        const a=Math.atan2(ny,nx)+(rnd()-.5)*1.4; const m=Math.hypot(nx,ny);
        if(m<1e-6){ctl.ndx=0;ctl.ndy=0}else{ctl.ndx=Math.cos(a);ctl.ndy=Math.sin(a)}}
      ctl.dx=ctl.ndx;ctl.dy=ctl.ndy;return;}
    // skilled
    let fx=0,fy=0;
    for(const e of S.en){const dx=S.x-e.x,dy=S.y-e.y,q=Math.hypot(dx,dy);
      if(q<180){const w=1/(q*q+1)*8000; fx+=dx/q*w; fy+=dy/q*w; // tangential component (kite in circles)
        fx+=-dy/q*w*.6; fy+=dx/q*w*.6;}}
    let bg=null,bq=260;for(const g of S.gm){const q=Math.hypot(g.x-S.x,g.y-S.y);if(q<bq){bq=q;bg=g}}
    const rep=Math.hypot(fx,fy); const gw=rep>1.5?0.25:1.0;
    if(bg){fx+=(bg.x-S.x)/bq*gw*3; fy+=(bg.y-S.y)/bq*gw*3;}
    // walls
    const wm=70; if(S.x<wm)fx+=(wm-S.x)/wm*4; if(S.x>W-wm)fx-=(S.x-(W-wm))/wm*4;
    if(S.y<wm)fy+=(wm-S.y)/wm*4; if(S.y>H-wm)fy-=(S.y-(H-wm))/wm*4;
    // keep a pull toward center when cornered
    fx+=(W/2-S.x)*0.002; fy+=(H/2-S.y)*0.002;
    const m=Math.hypot(fx,fy); if(m<0.05){ctl.dx=ctl.dy=0}else{ctl.dx=fx/m;ctl.dy=fy/m}
  }
  const steps=Math.round(C.winTime*fps)+1; let lastHp=S.hp;
  const checkpoints=[30,60,90,120];
  for(let i=0;i<steps;i++){
    S.t+=d; steer();
    S.x=Math.max(10,Math.min(W-10,S.x+ctl.dx*S.spd*d)); S.y=Math.max(10,Math.min(H-10,S.y+ctl.dy*S.spd*d));
    // spawn
    if(C.spawnCurve){ S.acc+=curveAt(C.spawnCurve,S.t)*d; while(S.acc>=1){S.acc-=1;spawn();} }
    else { S.sp+=d; if(S.sp>S.spi){S.sp=0;S.spi*=C.spawnRamp;spawn();} }
    // fire
    S.cd-=d;
    if(S.cd<=0&&S.en.length){let b=null,bd=1e9;
      for(const e of S.en){ if(C.onScreenOnly&&!onScr(e))continue; const q=Math.hypot(e.x-S.x,e.y-S.y);if(q<bd){bd=q;b=e}}
      if(b){const a=Math.atan2(b.y-S.y,b.x-S.x);S.bl.push({x:S.x,y:S.y,vx:Math.cos(a)*C.bulletSpeed,vy:Math.sin(a)*C.bulletSpeed,life:1.2});S.cd=S.fr;}}
    for(const b of S.bl){b.x+=b.vx*d;b.y+=b.vy*d;b.life-=d;
      for(const e of S.en)if(e.hp>0&&Math.hypot(e.x-b.x,e.y-b.y)<(C.types?e.r+C.pad:12)){e.hp-=S.dmg;b.life=0;if(e.hp<=0){S.gm.push({x:e.x,y:e.y});M.kills++;}break;}}
    S.bl=S.bl.filter(b=>b.life>0);
    const sp0=C.enemySpeed*(1+C.enemySpeedGrowth*S.t/120);
    for(const e of S.en){const a=Math.atan2(S.y-e.y,S.x-e.x);const sp=sp0*(e.sp||1);e.x+=Math.cos(a)*sp*d;e.y+=Math.sin(a)*sp*d;
      if(e.hp>0&&Math.hypot(e.x-S.x,e.y-S.y)<(C.types?C.playerR+e.r-C.overlap:14))S.hp-=C.enemyDamage*d*C.contactMul;}
    S.en=S.en.filter(e=>e.hp>0);
    S.gm=S.gm.filter(m=>{const q=Math.hypot(m.x-S.x,m.y-S.y);
      if(q<S.pr){m.x+=(S.x-m.x)/q*260*d;m.y+=(S.y-m.y)/q*260*d;}
      if(q<10){S.xp+=C.xpPerGem;return false}return true;});
    while(S.xp>=S.need)pickLevelUp();
    if(S.hp<M.minHp)M.minHp=S.hp;
    for(const cp of checkpoints){ if(!M.snap[cp]&&S.t>=cp-1e-9){
      const rec=M.spawns.filter(t=>t>cp-10).length/10;
      M.snap[cp]={lvl:S.lvl,hp:Math.max(0,S.hp)/S.maxHp,onscr:S.en.filter(onScr).length,all:S.en.length,spawnPerSec:rec};}}
    if(S.hp<=0){M.result='lose';M.end=S.t;break;}
  }
  if(!M.result){M.result='win';M.end=S.t;}
  M.finalLvl=S.lvl; return M;
}
module.exports={run,BASE};
