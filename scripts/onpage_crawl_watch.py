#!/usr/bin/env python3
"""Weekly crawl watch: new Semrush Site Audit issues on pages in config/onpage_pages.json.

Usage: onpage_crawl_watch.py WEEK   (the Sunday, YYYY-MM-DD)
Reads memory/weekly/<WEEK>-onpage-issues-cw.csv and -cbd.csv (issue,url from
Semrush issue_details on the newest finished crawl) and the same files for the week before.
Writes memory/weekly/<WEEK>-onpage.json in the Sentinel signal format, one signal per
brand, plus <WEEK>-onpage.csv with every issue on a listed page and whether it is new.
No threshold is set here. A blocking issue on a money page (4xx, 5xx, noindex, canonical
elsewhere) is routed needs_james; everything else is digest_only.
"""
import csv, json, os, sys
from datetime import date, timedelta
from urllib.parse import urlparse

week = sys.argv[1]
prev = (date.fromisoformat(week) - timedelta(days=7)).isoformat()
W = "memory/weekly/"
P = json.load(open("config/onpage_pages.json"))["brands"]
BLOCKING = ("4xx", "5xx", "noindex", "canonical", "broken page", "not found")


def path(u):
    p = urlparse(u).path or "/"
    return p.rstrip("/") if len(p) > 1 else p


def listed(cfg, u):
    legacy = {urlparse(x).netloc for x in cfg["location_pages"].get("legacy_subsite_homepages", [])}
    if urlparse(u).netloc in legacy and path(u) == "/":
        return "location"
    if urlparse(u).netloc != urlparse(cfg["domain"]).netloc:
        return None
    p = path(u)
    if p in {m["path"] for m in cfg["money_pages"]} | set(cfg.get("watch_only_pages", [])):
        return "money"
    lp = cfg["location_pages"]
    if p in lp["known"] or any(p == x.rstrip("/") or p.startswith(x if x.endswith("/") else x + "/") for x in lp["prefixes"]):
        return "location"
    return None


def load(w, b):
    f = W + f"{w}-onpage-issues-{b}.csv"
    return list(csv.DictReader(open(f))) if os.path.exists(f) else None


signals, rows = [], []
for brand, cfg in P.items():
    b = brand.lower()
    now, before = load(week, b), load(prev, b)
    if now is None:
        signals.append({"signal": f"{brand} new crawl issues on listed pages", "value": None, "previous": None, "change": None,
                        "source": "Semrush Site Audit", "threshold_crossed": None, "note": "No issue file this week"})
        continue
    seen = {(i["issue"], i["url"]) for i in (before or [])}
    mine = [(i, listed(cfg, i["url"])) for i in now]
    mine = [(i, k) for i, k in mine if k]
    new = [(i, k) for i, k in mine if (i["issue"], i["url"]) not in seen] if before is not None else []
    block = [(i, k) for i, k in new if k == "money" and any(x in i["issue"].lower() for x in BLOCKING)]
    for i, k in mine:
        rows.append([brand, i["url"], k, i["issue"], (i["issue"], i["url"]) not in seen if before is not None else None])
    signals.append({"signal": f"{brand} new crawl issues on listed pages", "value": len(new) if before is not None else None,
                    "previous": None, "change": None, "source": f"Semrush Site Audit project {cfg['crawl_source']['semrush_site_audit_project']}",
                    "threshold_crossed": None, "route": "needs_james" if block else "digest_only",
                    "note": (f"{len(mine)} issues on listed pages in total. " + (f"Blocking on money pages: {', '.join(sorted({path(i['url']) for i, _ in block}))}." if block else "") +
                             ("" if before is not None else " First week: no earlier file, so nothing is called new."))})
json.dump(signals, open(W + f"{week}-onpage.json", "w"), indent=1)
with open(W + f"{week}-onpage.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["brand", "url", "page_type", "issue", "new_this_week"]); w.writerows(rows)
for s in signals:
    print(s["signal"], "=", s["value"], "|", s["note"])
