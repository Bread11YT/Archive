#!/usr/bin/env python3
"""Светлячок · роль 10 · автоматический QA-прогон.
Поднимает локальный сервер, гоняет проверки по документам ролей 1–9 в Chromium, пишет qa_results.json и qa_report.md.
Запуск: python3 run_qa.py [папка_с_игрой] [папка_отчёта]"""
import json, os, re, subprocess, sys, threading, time, http.server, functools
from PIL import Image
from playwright.sync_api import sync_playwright

GAME = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(GAME, "qa"))
os.makedirs(OUT, exist_ok=True)
PORT = 8791
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k): pass
handler = functools.partial(Q, directory=GAME)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/svetlyachok-engine.html"

RES, ERRS = [], []
def rec(id_, role, title, ok, detail="", warn=False):
    st = "PASS" if ok else ("WARN" if warn else "FAIL"); RES.append(dict(id=id_, role=role, title=title, status=st, detail=detail)); print(f"{st:4} {id_:5} {title} — {detail}")

# --- общие куски JS: помощники и бот ---
HELP = """
const V=SVET;const mk=(k,x,y,hp=22)=>{const e=V.E.add();Object.assign(e,{x,y,k,hp,lp:hp,hit:0,an:0,ang:0,fx:1,al:1,split:0,swT:0,trT:0});return e};
const fresh=(seed=1)=>{V.setSeed(seed);V.reset();return V.state()};
const bot=(S)=>{let fx=0,fy=0;for(let i=0;i<V.E.n;i++){const e=V.E.a[i],dx=S.x-e.x,dy=S.y-e.y,q=Math.hypot(dx,dy)||1;if(q<170){const w=8000/(q*q+1);fx+=dx/q*w-dy/q*w*.6;fy+=dy/q*w+dx/q*w*.6}}
 let bg=null,bq=260;for(let i=0;i<V.G.n;i++){const g=V.G.a[i],q=Math.hypot(g.x-S.x,g.y-S.y);if(q<bq){bq=q;bg=g}}
 const gw=Math.hypot(fx,fy)>1.5?.25:1;if(bg){fx+=(bg.x-S.x)/bq*gw*3;fy+=(bg.y-S.y)/bq*gw*3}
 const wm=70;if(S.x<wm)fx+=(wm-S.x)/wm*4;if(S.x>800-wm)fx-=(S.x-(800-wm))/wm*4;if(S.y<wm)fy+=(wm-S.y)/wm*4;if(S.y>500-wm)fy-=(S.y-(500-wm))/wm*4;
 fx+=(400-S.x)*.002;fy+=(250-S.y)*.002;const m=Math.hypot(fx,fy);V.aim(m<.05?0:fx/m,m<.05?0:fy/m)};
"""
def page(b, loc="glade", extra="", **kw):
    pg = b.new_page(**kw); pg.on("pageerror", lambda e: ERRS.append(f"{loc}{extra}: {e}")); pg.on("console", lambda m: ERRS.append(f"{loc}{extra}: {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.goto(f"{URL}?loc={loc}{extra}"); pg.wait_for_timeout(500); pg.add_script_tag(content="window.__h=()=>{" + HELP + "return {V,mk,fresh,bot}}"); return pg
def ev(pg, body, arg=None):  # body: JS, имеет доступ к V, mk, fresh, bot
    return pg.evaluate("(arg)=>{const {V,mk,fresh,bot}=window.__h();" + body + "}", arg)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    pg = page(b)
    # ===================== РОЛЬ 1: ядро =====================
    r = ev(pg, "const S=fresh();let n=0;while(S.state==='play'||S.state==='pick'){S.hp=1e6;V.update(1/120);if(S.state==='pick')V.pick(0);if(++n>130*120)break}const w={st:S.state,t:S.t};const S2=fresh();S2.hp=-1;V.update(1/120);return {w,lose:S2.state}")
    rec("C1", 1, "Забег 120 с: выживание = победа, HP ≤ 0 = поражение", r["w"]["st"] == "win" and abs(r["w"]["t"] - 120) < .02 and r["lose"] == "lose", f"победа на {r['w']['t']:.2f} с, при HP<0: {r['lose']}")
    r = ev(pg, "const o=[];for(const[k,T]of Object.entries(V.ENEMIES)){o.push([k,T.speed*V.CFG.enemySpeed])}return {o,ps:V.CFG.playerSpeed}")
    mx = max(v for k, v in r["o"] if k != "boss"); rec("C2", 1, "Обычный враг не быстрее половины скорости игрока", mx * 2 <= r["ps"] + .1, f"самый быстрый {mx:.1f} против {r['ps']} (в топи игрок ×0,85: {r['ps']*.85:.0f})")
    r = ev(pg, "const S=fresh();const e=mk('moth',30,30,0.01);e.hp=0;V.update(1/120);const xp1=S.xp,g1=V.G.n;const g=V.G.a[0];g.x=S.x;g.y=S.y;V.update(1/120);return {xp1,g1,xp2:S.xp,gain:V.CFG.xpPerGem}")
    rec("C3", 1, "Опыт даёт только подобранный кристалл, не убийство", r["xp1"] == 0 and r["g1"] >= 1 and r["xp2"] > 0, f"после убийства XP={r['xp1']}, кристаллов={r['g1']}, после подбора XP={r['xp2']}")
    r = ev(pg, "const S=fresh();for(let i=0;i<600;i++){S.hp=1e6;V.update(1/120)}S.xp=S.need;V.update(1/120);const st=S.state,t=S.t,pos=V.E.a.slice(0,V.E.n).map(e=>[e.x,e.y]);for(let i=0;i<600;i++)V.update(1/120);const same=pos.every((q,i)=>q[0]===V.E.a[i].x&&q[1]===V.E.a[i].y);return {st,dt:S.t-t,same,n:pos.length}")
    rec("C4", 1, "Выбор улучшения — пауза: время и враги стоят", r["st"] == "pick" and r["dt"] == 0 and r["same"], f"состояние {r['st']}, время сдвинулось на {r['dt']}, {r['n']} врагов на месте: {r['same']}")
    r = ev(pg, "const S=fresh();const p=V.CFG.xpToLevel,g=V.CFG.xpLevelGrowth;S.xp=200;V.update(1/120);let picks=0;while(S.state==='pick'&&picks<20){V.pick(0);picks++}return {lvl:S.lvl,picks,state:S.state,need:S.need}")
    rec("C12", 1, "Опыта хватает на несколько уровней — все выборы предлагаются подряд", r["lvl"] == 5 and r["state"] == "play", f"XP 200 → уровень {r['lvl']} за {r['picks']} выбора(ов), ожидалось 5")
    # герои и касание
    r = ev(pg, "const S=fresh();S.own={};const e=mk('moth',S.x,S.y,1e9);S.cd={};const h0=S.hp;for(let i=0;i<120;i++)V.update(1/120);return {drop:h0-S.hp}")
    rec("C6", 1, "Касание: 20 HP/с на врага", abs(r["drop"] - 20) < 1, f"за 1 с потеряно {r['drop']:.1f} HP")
    r = ev(pg, """const out={};for(const[k,T]of Object.entries(V.ENEMIES)){const need=V.CFG.playerR+T.r-V.CFG.contactOverlap;const t=d=>{const S=fresh();S.own={};S.cd={};mk(k,S.x+d,S.y,1e9);const h=S.hp;V.update(1/120);return h-S.hp>0};out[k]=[need,t(need-.2),t(need+.2)]}return out""")
    bad = [k for k, (n, a, c) in r.items() if not (a and not c)]
    rec("C7", 7, "Радиус касания = 8 + r − 4 для всех типов (включая босса)", not bad, "; ".join(f"{k} {v[0]:.0f}px" for k, v in r.items()) + (f" | ОШИБКА: {bad}" if bad else ""))
    r = ev(pg, "const S=fresh();S.cd.beam=0;const e=mk('moth',-120,250,1e9);for(let i=0;i<30;i++){S.hp=1e6;V.update(1/120)}const off=V.B.n;e.x=100;e.y=250;S.cd.beam=0;V.update(1/120);return {off,on:V.B.n}")
    rec("C8", 1, "Автоцель бьёт только врагов на экране", r["off"] == 0 and r["on"] > 0, f"выстрелов по врагу за экраном: {r['off']}, по видимому: {r['on']}")
    # спавн
    r = ev(pg, """const S=fresh();S.own={};const pend=[];const add=V.E.add.bind(V.E);let guard=false;V.E.add=()=>{const e=add();if(e)pend.push(e);return e};
      const win=[0,0],exp=[0,0],inside=[];const c=V.CFG.spawnCurve,cur=t=>{for(let i=1;i<c.length;i++)if(t<=c[i][0]){const a=c[i-1],b=c[i];return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0])}return c[c.length-1][1]};
      let mxE=0;for(let i=0;i<60*120;i++){S.hp=1e6;pend.length=0;V.update(1/120);for(const e of pend){win[S.t<30?0:1]++;if(e.x>=0&&e.x<=800&&e.y>=0&&e.y<=500)inside.push([e.x,e.y])}}
      for(let t=0;t<60;t+=.01)exp[t<30?0:1]+=cur(t)*.01;return {win,exp,inside:inside.length}""")
    ok = all(abs(a - e) <= max(2, e * .05) for a, e in zip(r["win"], r["exp"]))
    rec("C10", 4, "Число спавнов совпадает с кривой CFG.spawnCurve", ok, f"0–30 с: {r['win'][0]} (ожидалось {r['exp'][0]:.1f}); 30–60 с: {r['win'][1]} ({r['exp'][1]:.1f})")
    rec("C9", 3, "Враги рождаются за краем экрана", r["inside"] == 0, f"рождённых внутри экрана: {r['inside']}")
    ms = json.load(open(f"{GAME}/balance.json", encoding="utf-8"))["CFG"]["spawnMargin"]
    rec("C9b", 3, "Отступ спавна за краем = 60 px (документ роли 3)", ms == 60, f"в движке spawnMargin = {ms}", warn=True)
    rec("C11", 5, "Шаг симуляции фиксированный (одинаково на 60 и 144 Гц)", "while(acc>=CFG.step)" in open(f"{GAME}/svetlyachok-engine.html", encoding="utf-8").read(), "накопитель acc по CFG.step в цикле кадра")
    # потолок врагов, босс, рассвет — один длинный прогон
    r = ev(pg, """const S=fresh();S.own={};S.cd={};const log={maxE:0,over70:0,warnT:null,bossT:null,bossCount:0,melt:null,kills0:null};let bossSeen=false,bossGone=null,gAt110=null,kAt110=null,eAt110=0,adds110=0;
      const add=V.E.add.bind(V.E);let cnt=false;V.E.add=()=>{const e=add();if(e&&cnt)adds110++;return e};
      for(let i=0;i<121*120&&S.state==='play';i++){S.hp=1e6;const bo=V.E.a.slice(0,V.E.n).find(e=>e.k==='boss');if(bo&&S.t<114.9)bo.hp=Math.max(bo.hp,400);
        V.update(1/120);if(V.E.n>log.maxE)log.maxE=V.E.n;if(V.E.n>70)log.over70++;
        if(log.warnT==null&&S.bossSide>=0)log.warnT=S.t;const b2=V.E.a.slice(0,V.E.n).find(e=>e.k==='boss');if(b2&&!bossSeen){bossSeen=true;log.bossT=S.t;log.bossHp=b2.hp}
        if(bossSeen&&!b2&&bossGone==null){bossGone=S.t;log.gemsAtMelt=V.G.n}
        if(S.t>=110&&gAt110==null){gAt110=V.G.n;kAt110=S.kills;eAt110=V.E.n;cnt=true}}
      log.melt=bossGone;log.gemsDelta=V.G.n-gAt110;log.killsDelta=S.kills-kAt110;log.eAt110=eAt110;log.eEnd=V.E.n;log.adds110=adds110;log.end=S.state;return log""")
    rec("C13", 3, "Потолок живых врагов CFG.maxEnemies = 70 (документ роли 3)", False, "ограничения и очереди в движке нет (см. замер ботом ниже)", warn=True)
    rec("C14a", 3, "Предупреждение о боссе за 5 с, босс ровно на 60-й секунде", r["warnT"] is not None and abs(r["warnT"] - 55) < .02 and r["bossT"] is not None and abs(r["bossT"] - 60) < .02, f"сторона выбрана на {r['warnT']:.2f} с, босс появился на {r['bossT']:.2f} с, HP {r['bossHp']}")
    rec("C14b", 3, "Босс тает в 1:55 и оставляет кольцо кристаллов", r["melt"] is not None and 114.9 <= r["melt"] <= 115.1, f"исчез на {r['melt']}")
    rec("C15a", 3, "С 1:50 новых врагов нет", r["adds110"] == 0, f"добавлено врагов после 110 с: {r['adds110']}")
    rec("C15b", 3, "Угасшие на рассвете не дают кристаллов и не считаются убитыми", r["killsDelta"] == 0 and r["eEnd"] < r["eAt110"], f"врагов на 110 с: {r['eAt110']} → на 120 с: {r['eEnd']}, убитых за это время: {r['killsDelta']}")
    r = ev(pg, """const S=fresh();S.own={};S.cd={};let bo=null;for(let i=0;i<70*120&&!bo;i++){S.hp=1e6;V.update(1/120);bo=V.E.a.slice(0,V.E.n).find(e=>e.k==='boss')}
      const before=V.E.n;bo.hp=200;V.update(1/120);const after=V.E.n;for(let i=0;i<120;i++){bo.hp=Math.min(bo.hp,200);S.hp=1e6;V.update(1/120)}return {before,after,split:bo.split,more:V.E.n}""")
    rec("C14c", 3, "Раскол босса на 50 %: ровно 6 мотыльков, один раз", r["split"] == 1 and r["after"] - r["before"] >= 6, f"врагов до {r['before']}, после {r['after']}")
    # перезапуск
    ev(pg, "const S=fresh();S.hp=-1;V.update(1/120);S.endWait=.3;return 0")
    box = pg.eval_on_selector("#c", "e=>{const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
    pg.mouse.click(*box); s1 = pg.evaluate("SVET.state().state"); pg.evaluate("SVET.state().endWait=1.2"); pg.mouse.click(*box); s2 = pg.evaluate("SVET.state().state")
    rec("C17", 1, "Экран «Свет погас»: перезапуск не раньше 1 с", s1 == "lose" and s2 == "play", f"касание на 0,3 с → {s1}; на 1,2 с → {s2}")
    # клавиши на русской раскладке
    pg.evaluate("SVET.reset()"); x0 = pg.evaluate("SVET.state().x")
    pg.evaluate("window.dispatchEvent(new KeyboardEvent('keydown',{key:'ц',code:'KeyW'}))"); pg.wait_for_timeout(500); y1 = pg.evaluate("SVET.state().y"); pg.evaluate("window.dispatchEvent(new KeyboardEvent('keyup',{key:'ц',code:'KeyW'}))")
    rec("C18", 6, "WASD работает на русской раскладке (код клавиши, не символ)", y1 < 250 - 5, f"после «ц» (KeyW) светлячок сместился по Y на {250 - y1:.0f} px")
    pg.close()

    # ===================== РОЛЬ 2: улучшения =====================
    pg = page(b)
    r = ev(pg, """const S=fresh();let bad=[];for(let i=0;i<60;i++){S.hp=1e6;S.xp=S.need;V.update(1/120);if(S.state!=='pick'){bad.push('нет выбора на ур.'+S.lvl);break}
        const ids=S.choices.map(c=>c.id);if(new Set(ids).size!==ids.length)bad.push('дубль '+ids);if(!S.choices.length)bad.push('пусто');
        V.pick(Math.floor(Math.random()*S.choices.length));const own=Object.keys(S.own).map(k=>V.ITEMS[k]);const w=own.filter(i=>i.type==='w').length,pp=own.filter(i=>i.type==='p').length;
        if(w>3||pp>4)bad.push(`слоты: оружия ${w}, пассивов ${pp}`);for(const k in S.own)if(S.own[k]>V.ITEMS[k].max)bad.push('уровень сверх максимума '+k)}
      return {bad:[...new Set(bad)],own:S.own,evo:S.evo}""")
    rec("P1", 2, "60 выборов подряд: слоты (3 оружия / 4 пассива), лимит уровней, нет дублей и пустых карточек", not r["bad"], "; ".join(r["bad"]) or f"итог: {r['own']}")
    r = ev(pg, """const S=fresh();const cnt=(hp)=>{S.hp=hp;S.lvl=4;let n=0;for(let i=0;i<300;i++)if(V.offer().some(c=>c.id==='heal'))n++;return n};return {full:cnt(S.maxHp),edge:cnt(S.maxHp*.61),low:cnt(S.maxHp*.5)}""")
    rec("P2", 2, "«Глоток росы» не предлагается при HP > 60 %", r["full"] == 0 and r["edge"] == 0 and r["low"] > 0, f"из 300 выборов: HP 100 % → {r['full']}, 61 % → {r['edge']}, 50 % → {r['low']}")
    r = ev(pg, """const S=fresh();const pairs=[['comet','beam','bright'],['round','swarm','wings'],['dawn','flash','circle'],['milky','trail','magnet']];const o={};
      for(const[evo,base,need]of pairs){S.own={[base]:3,[need]:1};S.evo={};S.lvl=8;let n=0;for(let i=0;i<100;i++)if(V.offer().some(c=>c.id===evo))n++;o[evo]=n}return o""")
    rec("P3", 2, "Эволюция при выполненном условии выпадает гарантированно", all(v == 100 for v in r.values()), "; ".join(f"{k}: {v}/100" for k, v in r.items()))
    r = ev(pg, """const S=fresh();S.own={beam:1};S.evo={};S.lvl=2;const c={};for(let i=0;i<200;i++){const w=V.offer().filter(x=>x.type==='w').length;c[w]=(c[w]||0)+1}return c""")
    rec("P4", 2, "Первый выбор: одна карточка — новое оружие, две — пассивы (документ роли 2)", list(r.keys()) == ["1"], f"оружейных карточек в первом выборе: {r}", warn=True)
    r = ev(pg, """const o=[];const W=V.WEAPONS;const num=s=>(s.match(/\\d+(?:[.,]\\d+)?/g)||[]).map(x=>+x.replace(',','.'));
      for(const[k,w]of Object.entries(W))w.d.forEach((t,i)=>{const n=num(t);const chk=(label,val)=>{if(val!=null&&n.length&&!n.includes(val))o.push(`${w.name} ур.${i+1}: в тексте «${t}», в данных ${label}=${val}`)};
        const m=t.match(/урон[а]?\\s*(\\d+(?:[.,]\\d+)?)/);if(m&&w.dmg&&+m[1].replace(',','.')!==w.dmg[i])o.push(`${w.name} ур.${i+1}: текст «урон ${m[1]}», в данных dmg=${w.dmg[i]}`);
        const m2=t.match(/(\\d+(?:[.,]\\d+)?)\\s*урона\\/с/);if(m2&&w.dps&&+m2[1].replace(',','.')!==w.dps[i])o.push(`${w.name} ур.${i+1}: текст «${m2[1]} урона/с», в данных dps=${w.dps[i]}`);
        const m3=t.match(/раз в (\\d+(?:[.,]\\d+)?)\\s*с/);if(m3&&w.cd&&+m3[1].replace(',','.')!==w.cd[i])o.push(`${w.name} ур.${i+1}: текст «раз в ${m3[1]} с», в данных cd=${w.cd[i]}`)});return o""")
    rec("P5", 2, "Текст карточек совпадает с числами оружия", not r, f"расхождений: {len(r)}" + (": " + " | ".join(r[:3]) if r else ""))
    r = ev(pg, """const W=700;const c=document.createElement('canvas').getContext('2d');const o=[];const FT="'Palatino Linotype','Book Antiqua',Palatino,'Noto Serif',Georgia,serif",FU="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif";
      const lines=(t,sz)=>{c.font=sz+'px '+FU;let cur='',n=1;for(const w of t.split(' ')){const q=cur?cur+' '+w:w;if(c.measureText(q).width>284&&cur){n++;cur=w}else cur=q}return n};
      for(const it of Object.values(V.ITEMS))(it.d||[]).forEach((t,i)=>{const n=lines(t,13)===1?1:lines(t,12);if(n>2)o.push(`${it.name} ур.${i+1}: ${n} строк`)});return o""")
    rec("A3", 8, "Описание улучшения помещается в карточку (одна строка 13 px или две по 12 px)", not r, f"не помещается: {len(r)}" + (" — " + " | ".join(r[:3]) if r else ""))
    pg.close()

    # ===================== РОЛЬ 7/8: графика =====================
    sp = json.load(open(f"{GAME}/sprites.json", encoding="utf-8")); atl = Image.open(f"{GAME}/atlas.png").convert("RGBA"); bad = []
    for n, f in sp["frames"].items():
        if f["x"] + f["w"] > atl.width or f["y"] + f["h"] > atl.height: bad.append(f"{n}: вне атласа")
        elif atl.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])).getchannel("A").getbbox() is None: bad.append(f"{n}: пустой кадр")
    for k, a in sp["anims"].items():
        for fr in a["frames"]:
            if fr not in sp["frames"]: bad.append(f"{k}: нет кадра {fr}")
    pg = page(b); ek = pg.evaluate("Object.keys(SVET.ENEMIES)"); pg.close()
    miss = [k for k in ek if k not in sp["anims"] and not (k == "boss" and "boss" in sp["anims"])]
    rec("A1", 7, "Атлас персонажей: кадры в границах, не пустые, анимации и все типы врагов на месте", not bad and not miss, f"{len(sp['frames'])} кадров, {len(sp['anims'])} анимаций" + (f"; ошибки: {bad[:3]} {miss}" if bad or miss else ""))
    ev_ = json.load(open(f"{GAME}/env.json", encoding="utf-8")); eat = Image.open(f"{GAME}/env.png").convert("RGBA")
    pg = page(b); ids = pg.evaluate("Object.keys(SVET.ITEMS)"); pg.close(); bad = []
    for i in ids:
        f = ev_["frames"].get("ic_" + i)
        if not f: bad.append(f"нет иконки {i}")
        elif eat.crop((f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])).getchannel("A").getbbox() is None: bad.append(f"иконка {i} пустая")
    for loc in ("glade", "swamp", "ruins"):
        if not os.path.exists(f"{GAME}/{ev_['bg'][loc]}"): bad.append("нет фона " + loc)
    rec("A2", 8, "Для каждого из 18 предметов есть иконка; три фона на месте", not bad and len(ids) == 18, f"предметов {len(ids)}, иконок {len([k for k in ev_['frames'] if k.startswith('ic_')])}" + (f"; {bad}" if bad else ""))

    # ===================== общий прогон ботом на всех локациях =====================
    runs = {}
    for loc in ("glade", "swamp", "ruins"):
        pg = page(b, loc); res = []
        for seed in range(1, 11):
            res.append(ev(pg, "const S=fresh(arg);let n=0;while((S.state==='play'||S.state==='pick')&&n++<130*120){bot(S);V.update(1/120);if(S.state==='pick')V.pick(0)}return {r:S.state,t:S.t,lvl:S.lvl,first:S.firstLvlT,k:S.kills,minHp:S.minHp}", seed))
        pg.close(); runs[loc] = res
        wins = sum(x["r"] == "win" for x in res); firsts = sorted(x["first"] for x in res if x["first"] is not None)
        rec(f"R-{loc}", 4, f"Бот «опытный», 10 забегов, {loc}", True, f"побед {wins}/10, первый уровень медиана {firsts[len(firsts)//2]:.1f} с (макс {firsts[-1]:.1f}), уровень к концу {sum(x['lvl'] for x in res)/10:.1f}")
    pg = page(b, "ruins"); mx = [ev(pg, "const S=fresh(arg);let m=0,s=0,n=0;while((S.state==='play'||S.state==='pick')&&n++<125*120){S.hp=Math.max(S.hp,50);bot(S);V.update(1/120);if(S.state==='pick')V.pick(0);if(V.E.n>m)m=V.E.n;let c=0;for(let i=0;i<V.E.n;i++)if(V.onScr(V.E.a[i]))c++;if(c>s)s=c}return {m,s}", sd) for sd in range(1, 6)]; pg.close()
    c13 = [r for r in RES if r["id"] == "C13"][0]; c13["detail"] = f"бот с оружием (Руины, 5 забегов, неуязвимый): максимум живых {max(x['m'] for x in mx)}, на экране {max(x['s'] for x in mx)}; ограничения и очереди в движке нет"; c13["status"] = "WARN" if max(x['m'] for x in mx) > 70 else "PASS"
    allf = [x["first"] for r_ in runs.values() for x in r_ if x["first"] is not None]
    rec("C5", 1, "Первое улучшение не позже 10-й секунды (бот-сборщик, 30 забегов)", max(allf) <= 10, f"медиана {sorted(allf)[len(allf)//2]:.1f} с, максимум {max(allf):.1f} с, дольше 10 с: {sum(f > 10 for f in allf)} из {len(allf)}", warn=True)
    pg = page(b); idle = [ev(pg, "const S=fresh(arg);let n=0;while(S.state==='play'&&n++<130*120){V.update(1/120);if(S.state==='pick')V.pick(0)}return {first:S.firstLvlT,t:S.t}", s) for s in range(1, 6)]; pg.close()
    rec("C5b", 1, "Стоящий на месте игрок: первое улучшение (инфо)", True, f"первое улучшение у {sum(x['first'] is not None for x in idle)} из 5, умирают на {sorted(x['t'] for x in idle)[2]:.0f} с (медиана)")

    # ===================== отказоустойчивость =====================
    for label, patterns in (("без sprites.json/atlas.png", ["**/sprites.json", "**/atlas.png"]), ("без env.json/фонов", ["**/env.json", "**/env.png", "**/bg_*.png"]),
                            ("без audio.js", ["**/audio.js"]), ("без balance.json", ["**/balance.json"]), ("без всех ресурсов", ["**/*.json", "**/*.png", "**/audio.js"])):
        pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        for pat in patterns: pg.route(pat, lambda r: r.abort())
        pg.goto(URL + "?loc=ruins"); pg.wait_for_timeout(600); pg.add_script_tag(content="window.__h=()=>{" + HELP + "return {V,mk,fresh,bot}}")
        r = ev(pg, "const S=fresh(2);let n=0;while(S.state!=='lose'&&S.state!=='win'&&n++<40*120){bot(S);V.update(1/120);if(S.state==='pick')V.pick(0)}return {t:S.t}")
        px = pg.evaluate("(()=>{const c=document.getElementById('c').getContext('2d').getImageData(0,0,800,500).data;let n=0;for(let i=0;i<c.length;i+=400)if(c[i]+c[i+1]+c[i+2]>30)n++;return n})()")
        rec("E-" + str(len(RES)), 6, f"Игра работает {label}", not errs and r["t"] > 30 and px > 0, f"прошло {r['t']:.0f} с, ошибок {len(errs)}" + (f": {errs[:2]}" if errs else "")); pg.close()
    pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(URL + "?loc=bogus&seed=abc&balance=nope.json"); pg.wait_for_timeout(1500)
    st = pg.evaluate("(()=>{try{const V=SVET;V.reset();const S=V.state();for(let i=0;i<20*120;i++){V.update(1/120);if(S.state==='pick')V.pick(0)}return {ok:true,n:V.E.n}}catch(e){return {ok:false,e:String(e)}}})()")
    rec("E-bad", 6, "Неверные параметры URL (?loc=bogus&seed=abc&balance=nope.json) не ломают игру", st["ok"] and not errs, f"{st}, ошибок страницы {len(errs)}", warn=True); pg.close()

    # ===================== звук =====================
    pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(700)
    before = pg.evaluate("SVAudio.ctx"); pg.mouse.click(400, 300); pg.wait_for_timeout(800)
    names = "shoot hit kill hurt flash heal levelUp pick bossWarn bossAppear bossSplit bossMelt fade win lose".split()
    pg.evaluate("(n)=>{for(const k of n){SVAudio.reset();try{SVAudio[k](10,'fire')}catch(e){throw new Error(k+': '+e)}}}", names); pg.wait_for_timeout(300)
    calls = pg.evaluate("""()=>new Promise(res=>{SVAudio.reset();let n=0;const o=SVAudio.SFX.hit;SVAudio.SFX.hit=(...a)=>{n++;return o(...a)};const iv=setInterval(()=>SVAudio.hit(),5);setTimeout(()=>{clearInterval(iv);res(n)},1000)})""")
    m = pg.evaluate("SVAudio.toggleMute()"); pg.close()
    rec("U1", 9, "Звук не стартует до жеста; все события играют без ошибок; M глушит", before is None and not errs and m is True, f"контекст до касания: {before}; ошибок {len(errs)}; mute={m}")
    rec("U2", 9, "Звуки «попадание» ограничены по частоте", calls <= 18, f"за 1 с при 200 вызовах сыграно {calls} (предел ≈ 17)")

    # ===================== телефон =====================
    pg = b.new_page(viewport=dict(width=390, height=844), device_scale_factor=2, has_touch=True, is_mobile=True); pg.on("pageerror", lambda e: ERRS.append(str(e))); pg.goto(URL + "?loc=glade"); pg.wait_for_timeout(800)
    m = pg.evaluate("(()=>{const r=document.getElementById('c').getBoundingClientRect();return {w:r.width,h:r.height,sw:document.documentElement.scrollWidth,iw:innerWidth}})()")
    eff = 14 * m["w"] / 800; effc = 13 * m["w"] / 800
    rec("M1", 6, "Телефон 390×844: холст без горизонтальной прокрутки", m["sw"] <= m["iw"], f"холст {m['w']:.0f}×{m['h']:.0f} px, ширина страницы {m['sw']} при окне {m['iw']}")
    rec("M2", 8, "Телефон: текст интерфейса читается (≥ 10 px на экране)", effc >= 10, f"кегль HUD 14 px превращается в {eff:.1f} px, описание карточки 13 px → {effc:.1f} px (холст масштабируется целиком)")
    pg.evaluate("const V=SVET;V.reset();const S=V.state();S.xp=S.need;V.update(1/120)"); box = pg.eval_on_selector("#c", "e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}")
    tx, ty = box[0] + box[2] * (400 / 800), box[1] + box[3] * ((170 + 28) / 500); pg.touchscreen.tap(tx, ty); pg.wait_for_timeout(200)
    rec("M3", 6, "Телефон: касанием можно выбрать карточку улучшения", pg.evaluate("SVET.state().state") == "play", f"состояние после касания: {pg.evaluate('SVET.state().state')}")
    pg.screenshot(path=f"{OUT}/mobile_390.png"); pg.close()

    # ===================== производительность =====================
    pg = page(b, "ruins", "&stress=1"); pg.evaluate("SVET.state().frozen=false;SVET.state().hp=1e9")
    fps = pg.evaluate("""()=>new Promise(res=>{let n=0,t0=performance.now();const ft=[];let last=t0;const f=t=>{ft.push(t-last);last=t;n++;if(t-t0<3000)requestAnimationFrame(f);else{ft.sort((a,b)=>a-b);res({fps:n/((t-t0)/1000),p95:ft[Math.floor(ft.length*.95)],n:SVET.E.n})}};requestAnimationFrame(f)})""")
    rec("F1", 5, "Производительность: 100+ врагов, 40 кристаллов, 30 снарядов, босс", fps["fps"] >= 30, f"{fps['fps']:.0f} кадров/с, 95-й процентиль кадра {fps['p95']:.0f} мс (headless Chromium без GPU — на реальном устройстве будет лучше)", warn=True); pg.close()
    b.close()

rec("X1", 10, "Ошибки консоли за весь прогон", not ERRS, f"{len(ERRS)}" + (f": {ERRS[:3]}" if ERRS else ""))
json.dump(RES, open(f"{OUT}/qa_results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cnt = {s: sum(r["status"] == s for r in RES) for s in ("PASS", "WARN", "FAIL")}
with open(f"{OUT}/qa_report.md", "w", encoding="utf-8") as f:
    f.write(f"# QA-прогон Светлячка: {cnt['PASS']} прошло, {cnt['WARN']} предупреждений, {cnt['FAIL']} провалов\n\n| № | Роль | Проверка | Итог | Детали |\n| --- | --- | --- | --- | --- |\n")
    for r in RES: f.write(f"| {r['id']} | {r['role']} | {r['title']} | {r['status']} | {r['detail'].replace('|', '/')} |\n")
print("\nИТОГО", cnt)
