const {batch}=require('./batch.js');
const curve=[[0,.94],[30,1.07],[60,2.05],[90,2.86],[110,1.6],[120,.37]];
const cfg={mode:'new',spawnEdge:true,onScreenOnly:true,contactMul:2,enemyHp:22,hpGrowthPer10s:0.94,enemySpeed:55,xpToLevel:15,xpLevelGrowth:1.54,spawnCurve:curve};
const f=x=>x?`L${x.lvl.toFixed(1)} hp${(x.hp*100).toFixed(0)}% scr${x.onscr.toFixed(0)} sp${x.sps.toFixed(2)}`:'-';
for(const fps of [60,144])for(const bot of ['skilled','novice']){const r=batch('x',cfg,bot,fps,20);
 console.log(`${fps}fps ${bot}: wins ${r.wins}/20 medEnd ${r.medEnd.toFixed(0)} first ${r.firstLvl.toFixed(1)}s | 30 ${f(r.s30)} | 60 ${f(r.s60)} | 90 ${f(r.s90)} | 120 ${f(r.s120)}`);}
