#!/usr/bin/env python3
"""Собирает svetlyachok-single.html: игра + audio.js + баланс + спрайты + окружение в ОДНОМ файле (картинки как data:-URI).
Нужен для публикации артефактом или запуска двойным кликом без сервера. python3 make_bundle.py [папка game]"""
import base64, json, os, sys
R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game")  # папка game/
rd = lambda n: open(f"{R}/{n}", encoding="utf-8").read()
uri = lambda n: "data:image/png;base64," + base64.b64encode(open(f"{R}/{n}", "rb").read()).decode()
s = rd("svetlyachok-engine.html")
def rep(a, b):
    global s; assert s.count(a) == 1, a[:70]; s = s.replace(a, b)
spr = json.loads(rd("sprites.json")); spr["atlas"] = uri("atlas.png")
env = json.loads(rd("env.json")); env["atlas"] = uri("env.png"); env["bg"] = {k: uri(v) for k, v in env["bg"].items()}
bal = json.loads(rd("balance.json"))
data = "<script>window.__SPR=%s;window.__ENV=%s;window.__BAL=%s;</script>\n" % tuple(json.dumps(x, ensure_ascii=False) for x in (spr, env, bal))
rep('<script src="audio.js"></script>\n', data + "<script>\n" + rd("audio.js") + "\n</script>\n")
rep("return fetch(new URLSearchParams(location.search).get('sprites')||'sprites.json').then(r=>r.ok?r.json():null).then(j=>j&&", "return Promise.resolve(window.__SPR).then(j=>j&&")
rep("return fetch('env.json').then(r=>r.ok?r.json():null).then(j=>j&&", "return Promise.resolve(window.__ENV).then(j=>j&&")
rep("Promise.resolve().then(()=>fetch(new URLSearchParams(location.search).get('balance')||'balance.json')).then(r=>r.ok?r.json():null)", "Promise.resolve(window.__BAL)")
rep("(new URLSearchParams(location.search).get('loc'));", "(new URLSearchParams(location.search).get('loc')||(()=>{try{return localStorage.getItem('svet_loc')}catch(e){return null}})());")
# выбор локации кнопками (в артефакте нет строки запроса): пишем в localStorage и перезагружаем
a = s.index("<p>WASD"); b = s.index("</p>", a) + 4
s = s[:a] + '<p>WASD / стрелки / касание — движение · улучшение: клик или 1–3 · M — звук (включится после первого касания)</p>\n<div id="locs"><button data-l="glade">Поляна</button><button data-l="swamp">Болото</button><button data-l="ruins">Руины</button></div>' + s[b:]
rep("</style>", "#locs{display:flex;gap:8px;margin:2px 0 14px}#locs button{font:inherit;font-size:14px;padding:8px 14px;border-radius:8px;border:1px solid #8a8a8a;background:transparent;color:inherit;cursor:pointer}#locs button.on{background:#d99a5b;color:#111;border-color:#d99a5b}</style>")
rep("</body>", """<script>
(()=>{let cur='glade';try{cur=new URLSearchParams(location.search).get('loc')||localStorage.getItem('svet_loc')||'glade'}catch(e){}
document.querySelectorAll('#locs button').forEach(b=>{if(b.dataset.l===cur)b.classList.add('on');
  b.onclick=()=>{try{localStorage.setItem('svet_loc',b.dataset.l)}catch(e){}location.href=location.pathname+'?loc='+b.dataset.l}})})();
</script></body>""")
rep("<title>Светлячок — движок v0.5 (роли 5, 7, 8, 9, 10)</title>", "<title>Светлячок — играбельная сборка v0.5</title>")
assert "fetch(" not in s
open(f"{R}/svetlyachok-single.html", "w", encoding="utf-8").write(s); print("ok", len(s) // 1024, "КБ")
