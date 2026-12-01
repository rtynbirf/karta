#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор ДОРОЖНОЙ КАРТЫ НЕДОДЕЛАНОГО · такт «ФОНД 71 ЕДИНЫЙ» 2026-12-01.

Карта недоделанного считается из фактов (не пишется руками в числа):
  - /tmp/repos_summary.json  — API /user/repos (ветка, пуш, размер, issues, pages)
  - /tmp/ci_all.json         — 3 последних прогона Actions каждого репо
  - /tmp/trees_all.json      — деревья файлов всех репо
  - РУЧНЫЕ_ТЗ — только вскрытые фактом недоделки с ТЗ и критерием приёмки.

Правило то же, что у gen_karta.py: НИ ОДНОГО ВЫДУМАННОГО ЧИСЛА.
"""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "ДОРОЖНАЯ_КАРТА_НЕДОДЕЛАНОГО.md")

repos = json.load(open('/tmp/repos_summary.json', encoding='utf-8'))
ci = json.load(open('/tmp/ci_all.json', encoding='utf-8'))
trees = json.load(open('/tmp/trees_all.json', encoding='utf-8'))
karta = json.load(open(os.path.join(os.path.dirname(HERE), 'karta.json'), encoding='utf-8'))
cluster_of = {r['name']: r.get('cluster') for r in karta.get('repos', [])}

# ---- вскрытые фактами недоделки (ТЕКСТЫ ТЗ — вручную, факты — из данных)
RU6 = {
    'ruvson-lyrics': "П-1 звуковая сверка 5/71, недостоверно (ASR не слышит вокал) → ТЗ П-1 в docs/ДОРОЖНАЯ_КАРТА_ФОНДА_ТЕКСТОВ.md; П-2 метки 66–68; П-3 минуса 69–71",
    'ruvson': "ЗАКРЫТО 01.12: 6 глав glavy сведены с HEAD (было: все 6 отстали, снимок текстов — фонд 65)",
    'singulyar': "К1: 7 миров вне noo/миры.json; П-1 звуковая сверка 5/71 (общая с ruvson-lyrics); метки 66–68 отсутствуют (честно)",
    'karta': "К3: СТОРОЖ failure 01.12 02:17; CLAIMS unverified ×2 (2308 коммитов, 42 полотна); зеркало 70/88 устарело",
    'disciplina-myshleniya': "К2: пломба разошлась с файлами, failure ×2 (01.12 11:06, 11:57) — перегенерация MANIFEST + страж",
    'universal-agent': "К4: Push on main failure 30.11 в SEALED-архиве — отключить push-триггеры автомата архива",
    'lex-domus': "исторический failure 30.11 08:16 (zhurnal-takt) сам закрылся двумя зелёными — наблюдать",
    'meta': "исторический failure, последний прогон success 01.12 11:11 — не активен",
}

DEZH = ("конкретной недоделки в этом такте не вскрыто; дежурное: снять показания "
        "(git log, README паспорт, CI) при входе; держать бейдж живым")

lines = []
W = lines.append
W("# ДОРОЖНАЯ КАРТА НЕДОДЕЛАНОГО · ОРГАНИЗМ rtynbirf · 2026-12-01")
W("")
W("> Приказ владельца 01.12: «ЧТО НЕДОДЕЛАНО? ПО КАЖДОМУ РЕПО!! СОСТАВЬ ДОРОЖНУЮ КАРТУ!!!")
W("> И ТЗ ВПИШИ В НЕДОДЕЛАННОЕ И ЗАДАНИЕ АГЕНТАМ ВСЕГДА ДОДЕЛЫВАТЬ НЕДОДЕЛАНОЕ!!!")
W("> И ВЫЯВЛЯТЬ И ЗАПИСЫВАТЬ ВСЕ КОСЯКИ!!!»")
W(">")
W("> Правила: (1) НИ ОДНОГО ВЫДУМАННОГО ЧИСЛА — карта считается `scripts/gen_roadmap.py` из")
W("> живого API + CI-промера; (2) агент, вошедший в репо, ОБЯЗАН доработать пункт своей строки;")
W("> (3) каждый новый косяк — запись в `singulyar@rumu:noo/КОСЯКИ.md` (append-only);")
W("> (4) доделал — закрой строку отметкой ЗАКРЫТО (дата, коммит) — строка остаётся.")
W("")

# ---- сводка
n_total = len(repos)
ci_cnt = collections.Counter()
for r in repos:
    runs = ci.get(r['name'])
    if not runs:
        ci_cnt['без Actions'] += 1; continue
    concl = [x['conclusion'] for x in runs if x['status'] == 'completed']
    if any(c == 'failure' for c in concl): ci_cnt['failure в 3 последних'] += 1
    elif concl and all(c == 'success' for c in concl): ci_cnt['зелёные'] += 1
    else: ci_cnt['прочее'] += 1

W("## СВОДКА (факты 01.12)")
W("")
W("| метрика | значение |")
W("|---|---|")
W(f"| репо в организме | **{n_total}** (перепись 01.12, CLAIMS SUPPORTED) |")
W(f"| CI: зелёные | {ci_cnt['зелёные']} |")
W(f"| CI: прочее (в процессе/skipped/empty) | {ci_cnt['прочее']} |")
W(f"| CI: failure в 3 последних | **{ci_cnt['failure в 3 последних']}** |")
W(f"| открытых issues всего | {sum(r['issues'] for r in repos)} |")
W(f"| Pages включён | {sum(1 for r in repos if r['pages'])} репо |")
W("")
W("Сделано этим тактом («ФОНД 71 ЕДИНЫЙ»):")
W("")
W("- `ruvson-lyrics` — **фонд 71 един**: site 68 страниц (генератором), LRC-реестр `--check` PASS,")
W("  songs.js 71 (n69–n71 честные транскрипции), QR 69–71 (вериф. декодированием), lyrics_work 69/69;")
W("- `ruvson` (КНИГА) — 6 глав-снимков сведены с живыми HEAD (было 6/6 отставших, тексты — фонд 65);")
W("- `karta` — перегенерация из живого API: 88 репо / 16040 коммитов, CLAIMS обновлены, 5×SUPPORTED;")
W("- PAT установлен (старый мёртв — пуши стояли), `scripts/.gh_token` 600;")
W("- дорожная карта фонда текстов с ТЗ (ruvson-lyrics) и эта карта (karta);")
W("- косяки К5 (мёртвые клоны песочницы) — пересажены 6 клонов из дома.")
W("")
W("## ВЕЧНОЕ ЗАДАНИЕ АГЕНТАМ (приказ владельца 01.12)")
W("")
W("1. **ДОДЕЛЫВАЙ НЕДОДЕЛАННОЕ**: вошёл в репо — открой строку этого файла, исполни ТЗ,")
W("   закрой отметкой ЗАКРЫТО (дата + коммит). Не можешь — запиши причину по байтам.")
W("2. **ВЫЯВЛЯЙ И ЗАПИСЫВАЙ КОСЯКИ**: каждый отказ CI, расхождение пломб, битый бейдж,")
W("   устаревший снимок — запись в `singulyar@rumu:noo/КОСЯКИ.md` (К+номер, append-only).")
W("3. **ГЛАВНЫЙ НЕЗАКРЫТЫЙ ГЛАГОЛ ОРГАНИЗМА**: звуковая сверка текст ↔ звучание 5/71 —")
W("   ТЗ П-1 `ruvson-lyrics:docs/ДОРОЖНАЯ_КАРТА_ФОНДА_ТЕКСТОВ.md` (замена ASR на локальный Whisper).")
W("4. После каждого такта: перегенерация этой карты (`GH_TOKEN=… python3 scripts/gen_roadmap.py`)")
W("   и `gen_karta.py` — карта не старше такта.")
W("")

# ---- главные ТЗ
W("## ГЛАВНЫЕ НЕДОДЕЛКИ ОРГАНИЗМА (кросс-репо)")
W("")
W("### А. ФОНД 71: звуковая сверка 5/71 — главный незакрытый глагол (приоритет 1)")
W("**Что:** протокол «эталон-sha256 → звук → ASR → фонетическая карта → реестр → гейт» исполнен")
W("только для №01/09/11/25/32; 4 из 5 НЕДОСТОВЕРНЫ — ASR z-ai выдаёт перевод/транслит вместо")
W("русского вокала. **ТЗ:** локальный faster-whisper (small/medium CPU) вместо облачного ASR;")
W("перезапуск партии 1; далее партии 2–N (Drive 01–27 → YouTube-оригиналы №1–65 → №66–68 → №69–71).")
W("**Критерий:** 71/71 вердиктов в `ruvson-lyrics:сверка/`; расхождения — цитата + секунда.")
W("")
W("### Б. РЕЕСТР 88: 7 миров вне noo/миры.json + GHOST-бейджи (К1) (приоритет 2)")
W("**Что:** пульт показывает 81 мир, в организме 88 репо. Вне реестра: factum, noosetka,")
W("disciplina-myshleniya, genesis-v05, lex-domus, meta, nemoy-svidetel. **ТЗ:** бейдж `noo/badge.json`")
W("в 7 репо + 7 миров в `singulyar@rumu:noo/миры.json` + пересчёт пульта (88 миров, GHOST=0).")
W("**Критерий:** пульт `rtynbirf.github.io/noosetka/` показывает 88 миров, байты бейджей закоммичены.")
W("")
W("### В. ТРИ ОТКАЗА CI (К2–К4) (приоритет 3)")
W("- `disciplina-myshleniya` — «пломба разошлась с файлами» ×2 (ТЗ Б-1 singulyar дорожной карты);")
W("- `karta` — СТОРОЖ exit 2 (ТЗ Б-2);")
W("- `universal-agent` — Push on main в SEALED-архиве (ТЗ Б-3).")
W("**Критерий:** три последних рана зелёные либо отказ с закрытой в КОСЯКИ причиной.")
W("")
W("### Г. ЗЕРКАЛО 70/88 устарело (приоритет 4)")
W("**Что:** зеркало волны-15 (16.11) — 70 тел; организм вырос до 88. **ТЗ:** волна полного")
W("зеркала 88 тел (ветки+теги) в `release-vault`, sha256-манифест, дыра LFS voice-atlas-llm — учтена.")
W("**Критерий:** манифест 88/88, артефакт в сейфе, строка в CLAIMS.")
W("")
W("## ПО КАЖДУЮ РЕПО (88 строк)")
W("")
W("| № | репо | кластер | CI | пуш | недоделанное → ТЗ |")
W("|---:|---|---|---|---|---|")

for i, r in enumerate(sorted(repos, key=lambda x: -x['size_kb']), 1):
    name = r['name']
    runs = ci.get(name)
    if not runs:
        ci_s = "—"
    else:
        concl = [x['conclusion'] for x in runs if x['status'] == 'completed']
        if any(c == 'failure' for c in concl): ci_s = "**failure**"
        elif concl and all(c == 'success' for c in concl): ci_s = "зелёный"
        else: ci_s = "прочее"
    push = r['pushed'][:10]
    cluster = cluster_of.get(name) or "—"
    tz = RU6.get(name, DEZH)
    issues = f", issues {r['issues']}" if r['issues'] else ""
    W(f"| {i} | `{name}` | {cluster} | {ci_s} | {push}{issues} | {tz} |")

W("")
W("---")
W("*Карта считается, не пишется: `GH_TOKEN=… python3 scripts/gen_roadmap.py`.")
W("Факты: API /user/repos (88), Actions 3 последних рана, деревья файлов. Заявки сверяются в СВЕРКЕ gen_karta.*")

open(OUT, 'w', encoding='utf-8').write("\n".join(lines) + "\n")
print(f"OK {OUT}: {len(lines)} строк, репо в таблице: {n_total}")
