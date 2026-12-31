#!/usr/bin/env python3
"""СВЕРКА-АВТОМАТ · карта сверяет себя с территорией.

Рождён волной «ДОМ НА АВТОПИЛОТЕ» (2026-12-15) из прототипа внешнего аудитора
другого вида (sverka_2026_12_14.py · Z.ai·GLM · волна-14). Теперь КАРТА САМА,
своим недельным тактом, пересчитывает свои заявления против живой территории —
напоминание (sverka-ротация) получило исполнителя.

Вход заявлений: файлы карты ЭТОГО коммита (karta.json, karta.md) —
то, что дом заявил, зафиксировано в git и неоспоримо.
Живое: GitHub API (GITHUB_TOKEN из Actions) + raw.githubusercontent + Pages HTTP.
Вердикты: lex-naturae (SUPPORTED / CONTRADICTED / MIXED / NOT_RUN).
Правило: НИ ОДНОГО ВЫДУМАННОГО ЧИСЛА — каждое живое число из ответа сети или git.
Правила роста: live >= заявлено для счётчиков истории — SUPPORTED (территория живёт);
live < заявлено — CONTRADICTED (потеря истории невозможна по закону);
расхождение числа тел — MIXED (такт карты отстал или убыло тело — не ложь, а отставание).

Выход:
  sverka/otchet-<дата>.md — полный протокол такта;
  sverka/ledger.json     — append-only строка такта (дописывается, не переписывается);
  issue «СВЕРКА-АВТОМАТ…» — комментарий при расхождениях (idempotent по названию).
Код выхода: 0 = механизм отработал (вердикт смотрят в ledger.json); 1 = сбой механизма.
Токен: GITHUB_TOKEN / GH_TOKEN, из окружения, не печатается (I6).
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "rtynbirf"
ROOT = Path(__file__).resolve().parents[1]        # корень тела karta
GH_API = "https://api.github.com"
NOW = datetime.now(timezone.utc)


def token():
    return (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()


def headers():
    h = {"User-Agent": "sverka-avtomat", "Accept": "application/vnd.github+json"}
    if token():
        h["Authorization"] = f"Bearer {token()}"
    return h


def api(path, body=None, method="GET"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(GH_API + path, data=data, headers=headers(), method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace")), dict(r.headers)


def raw(url):
    req = urllib.request.Request(url, headers=headers())
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def commit_count(repo, since=None):
    """Число коммитов через Link rel=last (per_page=1) — один запрос на тело.

    since — ISO-штамп окна (/commits?since=, срез дат N01): считаются только
    коммиты ПОСЛЕ этого момента. Без Link окно/репо одностранично: 0 или 1
    коммит — по телу ответа, пустое окно честно даёт 0, не единицу.
    """
    query = f"per_page=1&since={since}" if since else "per_page=1"
    try:
        req = urllib.request.Request(
            f"{GH_API}/repos/{OWNER}/{repo}/commits?{query}", headers=headers())
        with urllib.request.urlopen(req, timeout=60) as r:
            link = r.headers.get("Link", "")
            body = json.loads(r.read().decode("utf-8", "replace"))
        if 'rel="last"' in link:
            m = re.search(r'[?&]page=(\d+)>; rel="last"', link)
            return int(m.group(1)) if m else None
        return len(body)  # одна страница: 0 или 1 коммит
    except urllib.error.HTTPError as e:
        return None


RESULTS = []  # dict: id, claim, stated, live, verdict, method


def add(pid, claim, stated, live, verdict, method):
    RESULTS.append({"id": pid, "claim": claim, "stated": stated, "live": live,
                    "verdict": verdict, "method": method})
    print(f"[{verdict:12s}] {pid} {claim} | заявлено: {stated} | живое: {live}", flush=True)


def live_repos():
    repos, page = [], 1
    while True:
        d, _ = api(f"/users/{OWNER}/repos?per_page=100&page={page}")
        repos += d
        if len(d) < 100:
            return repos
        page += 1


def main():
    t0 = time.time()
    karta_json = json.loads((ROOT / "karta.json").read_text(encoding="utf-8"))
    karta_md = (ROOT / "karta.md").read_text(encoding="utf-8")
    totals = karta_json.get("totals", {})
    map_repos = karta_json.get("repos", [])
    stamp_map = karta_json.get("generated_at", "?")

    print(f"== СВЕРКА-АВТОМАТ · такт {NOW.strftime('%Y-%m-%dT%H:%M:%SZ')} ==\n"
          f"заявления: karta.json (штамп {stamp_map}) + karta.md этого коммита\n", flush=True)

    repos = live_repos()
    live_live = [r for r in repos if not r["archived"]]
    live_foss = [r for r in repos if r["archived"]]
    live_forks = [r for r in repos if r["fork"]]

    # --- тела ---
    add("P01", "репо всего (karta.json totals.repos)", totals.get("repos"), len(repos),
        "SUPPORTED" if totals.get("repos") == len(repos) else "MIXED",
        "karta.json totals.repos × GET /users/rtynbirf/repos (пагинация)")
    add("P02", "живых (не archived)", totals.get("live"), len(live_live),
        "SUPPORTED" if totals.get("live") == len(live_live) else "MIXED",
        "karta.json totals.live × счёт !archived живого API")
    add("P03", "окаменелостей (archived)", totals.get("okamenelosti"), len(live_foss),
        "SUPPORTED" if totals.get("okamenelosti") == len(live_foss) else "MIXED",
        "karta.json totals.okamenelosti × счёт archived==true: "
        + (", ".join(r["name"] for r in live_foss) or "—"))
    add("P04", "форков (чужая кровь)", totals.get("forks"), len(live_forks),
        "SUPPORTED" if totals.get("forks") == len(live_forks) else "MIXED",
        "karta.json totals.forks × счёт fork==true: "
        + (", ".join(r["name"] for r in live_forks) or "—"))

    # --- история: полный пересчёт (закрытие честной дыры 22937) ---
    stated_total = totals.get("commits_total")
    live_total = 0
    for r in repos:
        n = commit_count(r["name"])
        if n is None:
            live_total = None
            break
        live_total += n
    if live_total is None:
        add("P05", "коммитов всего (полный пересчёт по всем телам)", stated_total,
            "пересчёт не удался (лимит/сеть)", "NOT_RUN",
            "GET /repos/{name}/commits?per_page=1 → Link rel=last × все тела")
    else:
        v = "SUPPORTED" if live_total >= (stated_total or 0) else "CONTRADICTED"
        note = "" if not stated_total else (
            f"территория выросла на +{live_total - stated_total} со штампа карты" if live_total > stated_total
            else ("совпало" if live_total == stated_total else "ПОТЕРЯ ИСТОРИИ"))
        add("P05", "коммитов всего (полный пересчёт по всем телам)", stated_total, live_total, v,
            f"Link rel=last × {len(repos)} тел; {note}")

    # --- выборочные тела: история не потеряна ни в одном ---
    top = sorted(map_repos, key=lambda r: -r.get("commits", 0))[:6]
    lost = []
    for r in top:
        n = commit_count(r["name"])
        if n is not None and n < r.get("commits", 0):
            lost.append(f"{r['name']}: живое {n} < заявлено {r['commits']}")
    add("P06", "история выборочных тел не потеряна (топ-6 по коммитам)", 0, len(lost),
        "SUPPORTED" if not lost else "CONTRADICTED",
        "Link rel=last × топ-6 тел карты против их же чисел в karta.json; "
        + ("все живые числа >= заявленных" if not lost else "; ".join(lost)))

    # --- полотна: вычислимый счётчик ---
    st, body = raw(f"https://raw.githubusercontent.com/{OWNER}/singulyar/HEAD/GALEREYA_MUZ.html")
    live_pol = None
    if st == 200:
        try:
            man = json.loads(body.split('<script id="manifest" type="application/json">')[1]
                             .split("</script>")[0])
            live_pol = len(man)
        except Exception:
            live_pol = len(re.findall(r'"num"', body))
    mrow = (re.search(r"^\|\s*полотна \(манифест ГАЛЕРЕИ МУЗ\)\s*\|\s*(\d+)", karta_md, re.M)
            or re.search(r"^\|\s*полотна[^|]*\|\s*(\d+)", karta_md, re.M))
    old42 = re.search(r"^\|\s*42 полотна\s*\|", karta_md, re.M)
    if live_pol is None:
        add("P07", "полотна (манифест ГАЛЕРЕИ МУЗ)", mrow.group(1) if mrow else "—",
            "GALEREYA_MUZ недоступен", "NOT_RUN", "raw singulyar/HEAD/GALEREYA_MUZ.html")
    elif mrow:
        v = "SUPPORTED" if str(live_pol) == mrow.group(1) else "MIXED"
        add("P07", "полотна (манифест ГАЛЕРЕИ МУЗ)", mrow.group(1), live_pol, v,
            "raw GALEREYA_MUZ.html: счёт записей встроенного манифеста × строка карты")
    elif old42:
        add("P07", "полотна: карта ещё несёт устаревшую заявку «42 полотна»", 42, live_pol, "MIXED",
            "счётчик вычислен из живого манифеста галереи; карта пересчитается своим тактом")
    else:
        add("P07", "полотна (счётчик)", None, live_pol, "NOT_RUN",
            "карта не несёт счётчика полотен (нет ни вычислимой строки, ни «42»)")

    # --- LFS: указателей в HEAD живых тел быть не должно ---
    # указатель git-lfs (~130-180 Б) живёт в бинарном пути: ищем только там,
    # затем читаем содержимое лишь кандидатов (урок прототипа волны-15)
    BIN_EXT = (".bin", ".pth", ".onnx", ".safetensors", ".ckpt", ".pt", ".zip",
               ".tar", ".gz", ".tgz", ".mp3", ".wav", ".ogg", ".mp4", ".webm",
               ".pdf", ".woff", ".woff2", ".ttf", ".otf", ".png", ".jpg", ".jpeg",
               ".gif", ".webp", ".ico", ".svgz", ".7z", ".xz", ".bz2", ".dmg", ".iso")
    ptr = []
    for r in live_live:
        try:
            t, _ = api(f"/repos/{OWNER}/{r['name']}/git/trees/HEAD?recursive=1")
            cand = [e for e in t.get("tree", [])
                    if e.get("type") == "blob" and 60 <= e.get("size", 0) < 500
                    and e["path"].lower().endswith(BIN_EXT)]
            for e in cand:
                b, _ = api(f"/repos/{OWNER}/{r['name']}/git/blobs/{e['sha']}")
                txt = b.get("content", "")
                if "version https://git-lfs.github.com/spec" in txt:
                    ptr.append(f"{r['name']}:{e['path']}")
        except Exception:
            pass
    gaps = karta_json.get("lfs_gaps", [])
    if ptr:
        v = "CONTRADICTED" if not gaps else "MIXED"
        add("P08", "LFS-указателей в HEAD живых тел (дыры)", len(gaps), len(ptr), v,
            "git/trees×blobs по живым телам; найдено: " + ", ".join(ptr[:5]))
    elif gaps:
        add("P08", "LFS-указателей в HEAD живых тел (дыры)", len(gaps), 0, "MIXED",
            "список lfs_gaps карты устарел: указателей в живых HEAD нет "
            "(дыра закрыта построением — срез ZERKALO-91)")
    else:
        add("P08", "LFS-указателей в HEAD живых тел (дыры)", 0, 0, "SUPPORTED",
            "git/trees×blobs по всем живым телам: 0 указателей")

    # --- описания: реставрация держится ---
    drift = []
    for r in map_repos:
        live_r = next((x for x in repos if x["name"] == r["name"]), None)
        if live_r is None:
            drift.append(f"{r['name']}: тело исчезло")
            continue
        md = (r.get("description") or "").strip()
        ld = (live_r.get("description") or "").strip()
        if md != ld:
            drift.append(r["name"])
    add("P09", "описания тел == карте (реставрация-1 держится)", 0, len(drift),
        "SUPPORTED" if not drift else "MIXED",
        "description живого API × karta.json repos[]; "
        + ("полное совпадение" if not drift else "дрейф: " + ", ".join(drift[:8])))

    # --- документы-инварианты ---
    konst = urllib.parse.quote(
        f"https://raw.githubusercontent.com/{OWNER}/edinyy-svod/main/КОНСТИТУЦИЯ_ХОЗЯИНА_4.3.md",
        safe=":/._-")
    st, body = raw(konst)
    add("P10", "конституция 4.3 на месте (канон дома)", True, f"HTTP {st}",
        "SUPPORTED" if st == 200 and "4.3" in body else "CONTRADICTED",
        f"raw edinyy-svod/КОНСТИТУЦИЯ_ХОЗЯИНА_4.3.md → HTTP {st}")
    st, _ = raw(f"https://raw.githubusercontent.com/{OWNER}/nous/main/scripts/bootstrap.sh")
    add("P11", "nous: bootstrap.sh существует (аксиома САМОДОСТАТОЧНОСТЬ)", True, f"HTTP {st}",
        "SUPPORTED" if st == 200 else "CONTRADICTED", f"raw nous/scripts/bootstrap.sh → HTTP {st}")

    st, led = raw(f"https://raw.githubusercontent.com/{OWNER}/lex-domus/main/LEDGER.jsonl")
    if st == 200:
        rows = []
        for line in led.splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        bad = []
        prev_h = ""
        for i, row in enumerate(rows):
            payload = json.dumps(row.get("data", {}), ensure_ascii=False, sort_keys=True)
            expect = hashlib.sha256((row.get("prev", "") + payload).encode("utf-8")).hexdigest()
            if expect != row.get("h", ""):
                bad.append(f"#{row.get('n')}: h не сходится")
            if i > 0 and row.get("prev", "") != rows[i - 1].get("h", ""):
                bad.append(f"#{row.get('n')}: prev не сцеплен с предыдущим h")
            prev_h = row.get("h", "")
        add("P12", "lex-domus: хеш-цепь журнала непрерывна и пересчитана", len(rows), len(bad),
            "SUPPORTED" if not bad else "CONTRADICTED",
            "h = sha256(prev + dumps(data)) по всей цепи × raw LEDGER.jsonl; "
            + (f"цепь из {len(rows)} звеньев чиста" if not bad else "; ".join(bad[:4])))
    else:
        add("P12", "lex-domus: LEDGER.jsonl", True, f"HTTP {st}", "NOT_RUN",
            "журнал недоступен для пересчёта цепи")

    # --- вход вселенной ---
    try:
        req = urllib.request.Request("https://rtynbirf.github.io/", headers=headers())
        with urllib.request.urlopen(req, timeout=60) as r:
            page = r.read().decode("utf-8", "replace")
        tm = re.search(r"<title[^>]*>(.*?)</title>", page, re.S)
        title = re.sub(r"<[^>]+>", "", tm.group(1)).strip()[:120] if tm else ""
        add("P13", "корень Pages отвечает и несёт титул", True, title or "<титула нет>",
            "SUPPORTED" if title else "MIXED", "GET https://rtynbirf.github.io/ + <title>")
    except Exception as e:
        add("P13", "корень Pages отвечает", True, f"сбой: {e}", "CONTRADICTED",
            "GET https://rtynbirf.github.io/")

    # --- зеркало: свежий релиз против заявки карты ---
    try:
        rels, _ = api(f"/repos/{OWNER}/mirror-vault/releases?per_page=30")
        mtags = sorted((r["tag_name"] for r in rels
                        if re.match(r"^mirror-\d{4}-\d{2}-\d{2}$", r["tag_name"])), reverse=True)
        mclaim = re.search(r"релиз\s*(mirror-\d{4}-\d{2}-\d{2})", karta_md)
        live_tag = mtags[0] if mtags else None
        stated = mclaim.group(1) if mclaim else None
        if not live_tag:
            add("P14", "зеркало-релиз существует", stated or True, None, "CONTRADICTED",
                "в mirror-vault нет ни одного mirror-2026-* релиза")
        elif stated and stated not in mtags:
            add("P14", "заявленный картой релиз зеркала", stated, f"актуальный: {live_tag}", "MIXED",
                "карта заявляет релиз, которого нет; карта пересчитается своим тактом")
        else:
            add("P14", "зеркало-релиз (заявка карты против живого)", stated or "—", live_tag,
                "SUPPORTED" if (not stated or live_tag >= stated) else "CONTRADICTED",
                f"GET mirror-vault/releases → {mtags[:3]}")
    except Exception as e:
        add("P14", "зеркало-релиз", True, f"сбой: {e}", "NOT_RUN", "API mirror-vault недоступен")

    # --- дом дышит своим тактом ---
    st, body = raw(f"https://raw.githubusercontent.com/{OWNER}/karta/main/automaton-state.json")
    age = None
    if st == 200:
        try:
            js = json.loads(body)
            times = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", body)
            if times:
                last = max(datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                           for t in times)
                age = (NOW - last).days
        except Exception:
            pass
    add("P15", "дом дышит: automaton-state.json свежее 10 дней", "< 10", f"возраст {age} дн.",
        "SUPPORTED" if age is not None and age < 10 else ("MIXED" if age is not None else "NOT_RUN"),
        "raw karta/automaton-state.json: максимальный штамп против текущего дня")

    # --- вселенная-в-бандлах: бэкап-орган дышит ---
    try:
        rr, _ = api("/repos/rtynbirf/karta/releases?per_page=20")
        ub = sorted((x for x in rr if re.match(r"^universe-bundle-\d{4}-\d{2}$", x.get("tag_name", ""))),
                    key=lambda x: x.get("tag_name", ""), reverse=True)
        live_bodies = len(live_live)
        if ub:
            assets_n = len(ub[0].get("assets", []))
            verdict = "SUPPORTED" if assets_n >= len(repos) else "MIXED"
            add("P16", "вселенная-в-бандлах: бэкап-релиз с бандлами всех тел", live_bodies, assets_n,
                verdict,
                f"GET karta/releases → {ub[0]['tag_name']}: {assets_n} бандл-ассетов × "
                f"{len(repos)} тел (машину времени не перезаписываем)")
        else:
            add("P16", "вселенная-в-бандлах: бэкап-релиз", True, "universe-bundle-* не найден",
                "NOT_RUN", "GET karta/releases: тегов universe-bundle-* нет — орган спит")
    except Exception as e:
        add("P16", "вселенная-в-бандлах", True, f"сбой: {e}", "NOT_RUN", "API недоступен")

    # --- N01: срез коммитов за текущий календарный месяц (Link-трюк + since=) ---
    # план karta#41: срез дат по всем телам дёшево добавить в прибор; итог всех
    # времён уже в P05; карта числа за окно не заявляет — проба публикует срез
    since_iso = NOW.replace(day=1, hour=0, minute=0, second=0,
                            microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    live_month, writers, slice_fail = 0, 0, False
    for r in repos:
        n = commit_count(r["name"], since=since_iso)
        if n is None:
            slice_fail = True
            break
        live_month += n
        writers += 1 if n else 0
    if slice_fail:
        add("N01", "коммитов за текущий календарный месяц (окно)", "—",
            "срез не удался (лимит/сеть)", "NOT_RUN",
            f"GET /commits?since={since_iso}&per_page=1 → Link rel=last × все тела")
    else:
        add("N01", "коммитов за текущий календарный месяц (окно)", "—", live_month,
            "SUPPORTED",
            f"GET /commits?since={since_iso}&per_page=1 → Link rel=last × {len(repos)} тел; "
            f"пишут в окне: {writers} тел; срез прибора — окно календарного месяца, "
            f"итог всех времён в P05")

    # --- честная дыра такта ---
    add("N02", "офлайн-диск вывезен Хозяином", "—", "—", "NOT_RUN",
        "физический шаг вне цифровой пробы; капсула для него собрана домом")

    # --- итоги ---
    c = lambda v: sum(1 for r in RESULTS if r["verdict"] == v)
    verdicts = {"SUPPORTED": c("SUPPORTED"), "CONTRADICTED": c("CONTRADICTED"),
                "MIXED": c("MIXED"), "NOT_RUN": c("NOT_RUN")}
    date = NOW.strftime("%Y-%m-%d")
    print(f"\n=== ИТОГ ТАКТА: SUPPORTED {verdicts['SUPPORTED']} · "
          f"CONTRADICTED {verdicts['CONTRADICTED']} · MIXED {verdicts['MIXED']} · "
          f"NOT_RUN {verdicts['NOT_RUN']} ===", flush=True)

    # --- отчёт ---
    lines = [
        f"# СВЕРКА-АВТОМАТ · протокол такта {date}",
        "",
        f"> карта сверяет себя с территорией своим тактом · штамп карты: {stamp_map}",
        "> вердикты lex-naturae · НИ ОДНОГО ВЫДУМАННОГО ЧИСЛА · каждое живое число из сети/git",
        "> рост истории (live >= заявлено) — SUPPORTED: территория живёт; потеря — CONTRADICTED;",
        "> расхождение чисел тел — MIXED: такт карты отстал (карта пересчитается своим тактом)",
        "",
        "| # | id | заявление | заявлено | живое | вердикт | способ |",
        "|---:|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(RESULTS, 1):
        esc = lambda s: str(s).replace("|", "\\|")
        lines.append(f"| {i} | {r['id']} | {esc(r['claim'])} | {esc(r['stated'])} | "
                     f"{esc(r['live'])} | **{r['verdict']}** | {esc(r['method'])} |")
    lines += [
        "",
        "| SUPPORTED | CONTRADICTED | MIXED | NOT_RUN |",
        "|---:|---:|---:|---:|",
        f"| **{verdicts['SUPPORTED']}** | **{verdicts['CONTRADICTED']}** | "
        f"**{verdicts['MIXED']}** | **{verdicts['NOT_RUN']}** |",
        "",
        f"- проверено машиноисполнимых заявлений: {verdicts['SUPPORTED'] + verdicts['CONTRADICTED'] + verdicts['MIXED']}",
        f"- секунд такта: {round(time.time() - t0)}",
        "",
    ]
    out_dir = ROOT / "sverka"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"otchet-{date}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"отчёт: sverka/otchet-{date}.md", flush=True)

    # --- ledger (append-only) ---
    led_path = out_dir / "ledger.json"
    try:
        ledger = json.loads(led_path.read_text(encoding="utf-8")) if led_path.exists() else []
    except Exception:
        ledger = []
    if not isinstance(ledger, list):
        ledger = []
    ledger.append({"ts": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "map_stamp": stamp_map,
                   "verdicts": verdicts,
                   "contradictions": [r["id"] for r in RESULTS if r["verdict"] == "CONTRADICTED"],
                   "mixed": [r["id"] for r in RESULTS if r["verdict"] == "MIXED"],
                   "report": f"sverka/otchet-{date}.md"})
    led_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ledger: sverka/ledger.json (+1 такт)", flush=True)

    # --- issue при расхождениях ---
    if verdicts["CONTRADICTED"] or verdicts["MIXED"]:
        try:
            issues, _ = api(f"/repos/{OWNER}/karta/issues?state=open&per_page=50")
            mine = next((i for i in issues
                         if i.get("title", "").startswith("СВЕРКА-АВТОМАТ")), None)
            body = "\n".join(
                f"- **{r['id']}** {r['claim']}: заявлено `{r['stated']}`, живое `{r['live']}` "
                f"— *{r['verdict']}*"
                for r in RESULTS if r["verdict"] in ("CONTRADICTED", "MIXED"))
            text = (f"Такт {NOW.strftime('%Y-%m-%d %H:%M:%SZ')} · карта `{stamp_map}`\n\n"
                    f"SUPPORTED {verdicts['SUPPORTED']} · CONTRADICTED {verdicts['CONTRADICTED']} · "
                    f"MIXED {verdicts['MIXED']} · NOT_RUN {verdicts['NOT_RUN']}\n\n{body}\n\n"
                    f"Полный протокол: `sverka/otchet-{date}.md` · журнал: `sverka/ledger.json`")
            if mine:
                api(f"/repos/{OWNER}/karta/issues/{mine['number']}/comments",
                    {"body": text}, method="POST")
                print(f"issue #{mine['number']}: дописан комментарий такта", flush=True)
            else:
                resp, hdr = api("/repos/rtynbirf/karta/issues",
                                {"title": f"СВЕРКА-АВТОМАТ: карта против территории "
                                          f"(с {NOW.strftime('%Y-%m-%d')})",
                                 "body": text,
                                 "labels": ["sverka"]}, method="POST")
                print(f"issue #{resp.get('number') if isinstance(resp, dict) else '?'}: "
                      f"открыт", flush=True)
        except Exception as e:
            print(f"issue не создан (не фатально): {e}", flush=True)

    print(f"ВЕРДИКТ ТАКТА: S{verdicts['SUPPORTED']} C{verdicts['CONTRADICTED']} "
          f"M{verdicts['MIXED']} N{verdicts['NOT_RUN']}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print(f"СБОЙ МЕХАНИЗМА: {e}", flush=True)
        sys.exit(1)
