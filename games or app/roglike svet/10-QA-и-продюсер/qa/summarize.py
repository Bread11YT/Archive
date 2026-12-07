#!/usr/bin/env python3
"""Светлячок · роль 10 · пятничная сводка плейтестов.
python3 summarize.py <папка с playtest-*.json> > svodka.md
Читает анкеты из playtest.html, считает доли и средние, выводит готовый текст сводки."""
import json, glob, os, sys, collections as C
d = sys.argv[1] if len(sys.argv) > 1 else "."
F = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(d, "playtest-*.json")))]
if not F: sys.exit("нет файлов playtest-*.json в " + d)
A = [f["answers"] for f in F]; n = len(F)
avg = lambda k: (lambda v: f"{sum(v)/len(v):.1f}" if v else "—")([a[k] for a in A if a.get(k)])
cnt = lambda k: C.Counter(a[k] for a in A if a.get(k))
first = [f["runs"][0] for f in F if f.get("runs")]; allr = [r for f in F for r in f.get("runs", [])]
wins1 = sum(r["result"] == "win" for r in first)
print(f"# Светлячок — сводка плейтестов\n\nТестеров: **{n}** (опыт в жанре: {dict(cnt('exp'))}). Забегов в логах: {len(allr)}.\n")
print("## Цифры\n\n| Вопрос | Среднее / распределение | Цель |\n| --- | --- | --- |")
print(f"| Управление понятно (1–5) | {avg('ctrl')} | ≥ 4 |\n| Видно, откуда давят (1–5) | {avg('dir')} | ≥ 4 |\n| Выбор улучшений меняет игру (1–5) | {avg('pick')} | ≥ 4 |\n| Хочется ещё раз (1–5) | {avg('again')} | ≥ 4 |")
print(f"| Когда стало тревожно | {dict(cnt('thr'))} | 0:30–1:00 |\n| Различал врагов | {dict(cnt('types'))} | «да, все» у большинства |\n| Настроение чувствуется | {dict(cnt('mood'))} | «да» |\n| Звук | {dict(cnt('sound'))} | без «мешали» |\n")
if first:
    t = sorted(r["t"] for r in first)
    print(f"## Прохождение\n\nПобед с первой попытки: **{wins1} из {len(first)}** ({100*wins1//len(first)} %, цель ядра 15–25 %). Медиана времени первой попытки: {t[len(t)//2]:.0f} с.")
    fl = [r["firstLvl"] for r in allr if r.get("firstLvl") is not None]
    if fl: print(f"Первое улучшение: медиана {sorted(fl)[len(fl)//2]:.1f} с (правило ядра — не позже 10 с).")
    print(f"Побед во всех забегах: {sum(r['result']=='win' for r in allr)} из {len(allr)}.\n")
print("## Причины поражения\n"); [print(f"- {k}: {v}") for k, v in cnt("death").most_common()]
for k, t in (("like", "Понравилось"), ("dislike", "Раздражало / непонятно"), ("bug", "Баги")):
    items = [(a.get("id") or "?", a[k]) for a in A if a.get(k)]
    print(f"\n## {t}\n"); [print(f"- {w}: {x}") for w, x in items] or print("—")
print("\n## Решения на следующую неделю\n\n_Заполняет продюсер: что правим, кто отвечает, к какой дате._")
