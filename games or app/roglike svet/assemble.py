#!/usr/bin/env python3
"""Собирает запускаемую папку game/ из папок ролей (игра ищет файлы рядом с HTML, поэтому плоская папка нужна).
python3 assemble.py          → game/ (+ svetlyachok-single.html — вся игра одним файлом)
Источник правды — папки ролей; game/ можно удалять и собирать заново."""
import glob, os, shutil, subprocess, sys
R = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(R, "game")
MAP = [("05-программист-геймплей/svetlyachok-engine.html", ""), ("04-баланс-и-аналитика/balance.json", ""),
       ("07-художник-персонажи/atlas.png", ""), ("07-художник-персонажи/sprites.json", ""),
       ("08-художник-окружение-и-UI/env.png", ""), ("08-художник-окружение-и-UI/env.json", ""), ("08-художник-окружение-и-UI/bg_glade.png", ""), ("08-художник-окружение-и-UI/bg_swamp.png", ""), ("08-художник-окружение-и-UI/bg_ruins.png", ""),
       ("09-звук-и-музыка/audio.js", ""), ("10-QA-и-продюсер/playtest.html", "")]
shutil.rmtree(G, ignore_errors=True); os.makedirs(G, exist_ok=True)
for f in glob.glob(os.path.join(G, '*')):
    if os.path.isfile(f): os.remove(f)
for pat, _ in MAP:
    for f in glob.glob(os.path.join(R, pat)): shutil.copy2(f, G)
subprocess.check_call([sys.executable, os.path.join(R, "06-программист-инструменты-и-UI", "make_bundle.py"), G])
print("готово:", G, "\nЗапуск: cd game && python3 -m http.server  → svetlyachok-engine.html, или откройте svetlyachok-single.html двойным щелчком")
