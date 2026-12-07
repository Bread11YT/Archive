const {run}=require('./sim_types.js');
function batch(label,cfg,bot,fps,n=20){
  const R=[];for(let i=0;i<n;i++)R.push(run(cfg,bot,1000+i*7919,fps));
  const wins=R.filter(r=>r.result==='win').length;
  const avg=a=>a.reduce((x,y)=>x+y,0)/a.length;
  const ends=R.map(r=>r.end);
  const snap=cp=>{const s=R.map(r=>r.snap[cp]).filter(Boolean);return s.length?{n:s.length,lvl:avg(s.map(x=>x.lvl)),hp:avg(s.map(x=>x.hp)),onscr:avg(s.map(x=>x.onscr)),all:avg(s.map(x=>x.all)),sps:avg(s.map(x=>x.spawnPerSec))}:null};
  return {label,bot,fps,wins,n,medEnd:ends.sort((a,b)=>a-b)[Math.floor(n/2)],firstLvl:avg(R.filter(r=>r.firstLvl!=null).map(r=>r.firstLvl)),finalLvl:avg(R.map(r=>r.finalLvl)),kills:avg(R.map(r=>r.kills)),s30:snap(30),s60:snap(60),s90:snap(90),s120:snap(120)};
}
module.exports={batch};
if(require.main===module){
  const f=x=>x?`L${x.lvl.toFixed(1)} hp${(x.hp*100).toFixed(0)}% scr${x.onscr.toFixed(0)}/${x.all.toFixed(0)} sp${x.sps.toFixed(1)}/s`:'-';
  for(const fps of [60,144])for(const bot of ['idle','novice','skilled']){
    const r=batch('proto',{},bot,fps);
    console.log(`proto ${fps}fps ${bot}: wins ${r.wins}/20 medEnd ${r.medEnd.toFixed(0)}s first ${r.firstLvl.toFixed(1)}s finalLvl ${r.finalLvl.toFixed(1)} kills ${r.kills.toFixed(0)}\n   30: ${f(r.s30)} | 60: ${f(r.s60)} | 90: ${f(r.s90)} | 120: ${f(r.s120)}`);
  }
}
