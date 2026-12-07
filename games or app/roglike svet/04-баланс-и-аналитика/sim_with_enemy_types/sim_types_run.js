const {batch}=require('./batch.js');
const curve=[[0,1.05],[30,1.2],[60,2.3],[90,3.2],[110,1.8],[120,.4]];
const base={mode:'new',spawnEdge:true,onScreenOnly:true,contactMul:2,enemyHp:22,hpGrowthPer10s:.94,enemySpeed:55,xpToLevel:15,xpLevelGrowth:1.54,spawnCurve:curve};
const M={k:'moth',hp:1,speed:1,r:10,from:0,w:1},G={k:'gnat',hp:.4,speed:1.15,r:6,from:20,w:.25},B={k:'beetle',hp:2.5,speed:.7,r:15,from:30,w:.15},L={k:'longleg',hp:1.2,speed:.9,r:10,from:45,w:.25},O={k:'owl',hp:1.8,speed:.85,r:15,from:45,w:.15},H={k:'hawk',hp:.8,speed:1.3,r:10,from:60,w:.15};
const T={glade:[M,G],swamp:[M,G,B,L],ruins:[M,G,B,L,O,H]};
for(const bot of ['skilled','novice']){
  console.log('--',bot);
  let w=0,n=0;for(const fps of[60,144]){const r=batch('',base,bot,fps,30);w+=r.wins;n+=30}
  console.log(`только мотылёк (v0.2 роли 4)  wins ${w}/${n} (${(w/n*100).toFixed(0)}%)`);
  for(const loc of Object.keys(T)){let ww=0,e=[];for(const fps of[60,144]){const r=batch('',Object.assign({},base,{types:T[loc]}),bot,fps,30);ww+=r.wins;e.push(r.medEnd)}
    console.log(`типы ${loc.padEnd(6)} wins ${ww}/60 (${(ww/.6).toFixed(0)}%) medEnd ${e.map(x=>x.toFixed(0)).join('/')}s`)}
}
