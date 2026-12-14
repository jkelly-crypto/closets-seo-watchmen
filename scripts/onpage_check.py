#!/usr/bin/env python3
"""Monthly on-page check for the pages in config/onpage_pages.json.

Usage: onpage_check.py RUN_DATE        (YYYY-MM-DD, the folder memory/onpage/<RUN_DATE>/)

Reads, per brand (cw, cbd), from memory/onpage/<RUN_DATE>/:
  pages-<brand>.json   crawled page fields (Ahrefs Site Audit page explorer, or a live fetch
                       saved in the same shape). Keys used: url, title, meta_description,
                       h1, nr_h1, canonical, page_is_noindex, http_code, jsonld_schema_types,
                       incoming_links, content_nr_word, is_in_sitemap
  ranks-<brand>.csv    keyword,position,landing_url   (Semrush Position Tracking)
  issues-<brand>.csv   issue,url                      (Semrush Site Audit issue_details), optional
  ga4-<brand>.csv      path,organic_sessions,consultations, optional
Writes:
  memory/onpage/<RUN_DATE>/findings.json and findings.csv
  reports/onpage/<RUN_DATE>-findings.md        (the findings log)
  reports/onpage/<RUN_DATE>-tracker-drafts.json (draft SEO tracker items, never sent)
A missing input leaves its checks as null with the reason. Nothing is estimated.
Read-only outside this repo.
"""
import csv, json, os, re, sys
from urllib.parse import urlparse

RUN = sys.argv[1]
BASE = f"memory/onpage/{RUN}/"
PAGES = json.load(open("config/onpage_pages.json"))["brands"]
R = json.load(open("config/onpage_rules.json"))


def load_json(p):
    return json.load(open(p)) if os.path.exists(p) else None


def load_csv(p):
    return list(csv.DictReader(open(p))) if os.path.exists(p) else None


def norm_path(u):
    if not u:
        return None
    pu = urlparse(u if "://" in u else "https://x" + u)
    p = pu.path or "/"
    if len(p) > 1:
        p = p.rstrip("/")
    return p


def host(u):
    return urlparse(u).netloc if u and "://" in u else None


def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower())]


def has_keyword(text, kw):
    t = set(words(text))
    t |= {w[:-1] for w in t if w.endswith("s")}
    for w in words(kw):
        if w not in t and (w[:-1] if w.endswith("s") else w + "s") not in t and w.rstrip("s") not in t:
            return False
    return True


def as_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return v
    return [v]


def check_page(brand, cfg, path, row, kw, kind, ranks, issues, ga4, dom_host):
    f = []  # (check, result, detail)  result: pass, fail, null
    def add(c, ok, d):
        f.append({"check": c, "result": ("null" if ok is None else ("pass" if ok else "fail")), "detail": d})

    if row is None:
        add("crawled", None, "Page not in this crawl. Check the URL or the crawl scope.")
        return f
    code = row.get("http_code")
    add("status", code == 200 if code is not None else None, f"HTTP {code}")
    noidx = row.get("page_is_noindex")
    canon = row.get("canonical")
    canon_ok = None if canon is None else (norm_path(canon) == path and (host(canon) in (None, dom_host)))
    insm = row.get("is_in_sitemap")
    idx_ok = None if noidx is None else (not noidx and canon_ok is not False and insm is not False)
    add("indexing", idx_ok, f"noindex={noidx}, canonical={canon}, in_sitemap={insm}")
    title = row.get("title")
    if isinstance(title, list):
        title = title[0] if title else ""
    if title is None:
        add("title", None, "No title field in the crawl data")
    else:
        probs = []
        if not title.strip():
            probs.append("empty")
        if len(title) > R["title_max_chars"]:
            probs.append(f"{len(title)} characters, over {R['title_max_chars']}")
        if kw and not has_keyword(title, kw):
            probs.append(f"missing target keyword '{kw}'")
        add("title", not probs, f"'{title}'" + (": " + "; ".join(probs) if probs else ""))
    md = row.get("meta_description")
    if isinstance(md, list):
        md = md[0] if md else ""
    if md is None or (isinstance(md, str) and not md.strip()):
        add("meta_description", False if md is not None or "meta_description" in row else None, "Missing")
    else:
        probs = []
        n = len(md)
        if n < R["meta_description_min_chars"] or n > R["meta_description_max_chars"]:
            probs.append(f"{n} characters, outside {R['meta_description_min_chars']} to {R['meta_description_max_chars']}")
        if not any(p in md.lower() for p in R["meta_description_must_mention_any"]):
            probs.append("does not mention the free in-home design consultation")
        add("meta_description", not probs, f"'{md}'" + (": " + "; ".join(probs) if probs else ""))
    h1s = as_list(row.get("h1"))
    nh1 = row.get("nr_h1", len(h1s) if h1s else None)
    if nh1 is None:
        add("h1", None, "No H1 field in the crawl data")
    else:
        probs = []
        if nh1 != R["h1_count"]:
            probs.append(f"{nh1} H1 tags")
        if kw and kind != "brand" and h1s and not any(has_keyword(h, kw) for h in h1s):
            probs.append(f"missing target keyword '{kw}'")
        add("h1", not probs, f"{h1s}" + (": " + "; ".join(probs) if probs else ""))
    st = as_list(row.get("jsonld_schema_types"))
    if row.get("jsonld_schema_types") is None:
        add("structured_data", None, "No structured data field in the crawl data")
    else:
        need = R["location_page_schema_any"] if kind == "location" else R["money_page_schema_any"]
        probs = []
        if kind != "brand" and not any(t in st for t in need):
            probs.append("none of " + "/".join(need))
        for t in (R["always_schema"] if kind != "brand" else []):
            if t not in st:
                probs.append(f"no {t}")
        add("structured_data", not probs, f"{st or 'none'}" + (": " + "; ".join(probs) if probs else ""))
    inc = row.get("incoming_links")
    add("internal_links_in", None if inc is None else inc > 0, f"{inc} incoming internal links")
    wc = row.get("content_nr_word")
    add("word_count", None, f"{wc} words. Page-one median not pulled in this run." if wc is not None else "No word count")
    # Ranking page
    if kind in ("money", "brand") and kw:
        if ranks is None:
            add("ranking_page", None, "No rank file for this brand")
        else:
            for k in [kw] + [x for x in cfg.get("also_track", [])]:
                r = next((x for x in ranks if x["keyword"].strip().lower() == k.lower()), None)
                if r is None:
                    add(f"ranking_page: {k}", None, "Keyword not in the rank file")
                    continue
                lp = r.get("landing_url") or ""
                pos = r.get("position")
                if not lp:
                    add(f"ranking_page: {k}", False, f"Not in the top 100 ({pos})")
                else:
                    same = norm_path(lp) == path and host(lp) == dom_host
                    add(f"ranking_page: {k}", same, f"#{pos} via {lp}")
    # Crawl issues
    if issues is not None:
        hit = sorted({i["issue"] for i in issues if norm_path(i["url"]) == path and host(i["url"]) == dom_host})
        add("semrush_issues", not hit, "; ".join(hit) if hit else "none on this page")
    # Conversions
    if ga4 is not None:
        g = next((x for x in ga4 if norm_path(x["path"]) == path), None)
        if g:
            s, c = int(g["organic_sessions"] or 0), int(g["consultations"] or 0)
            floor = R["conversions_flag"]["min_organic_visits"]
            add("conversions", None if floor is None and s and not c else (not (s >= (floor or 1) and c == 0)), f"{s} organic visits, {c} consultations")
    else:
        add("conversions", None, "GA4 not pulled in this run")
    return f


def run():
    out, prev = [], None
    runs = sorted(d for d in os.listdir("memory/onpage") if re.match(r"\d{4}-\d{2}-\d{2}$", d) and d < RUN)
    if runs:
        prev = load_json(f"memory/onpage/{runs[-1]}/findings.json")
    prev_fail = {(p["brand"], p["path"], p["check"]) for p in (prev or {}).get("rows", []) if p["result"] == "fail"}
    for brand, cfg in PAGES.items():
        b = brand.lower()
        dom = cfg["domain"]
        dh = host(dom)
        crawl = load_json(BASE + f"pages-{b}.json") or []
        rows, rows_any, qvar = {}, {}, {}
        for r in crawl:
            u = r.get("url") or ""
            if urlparse(u).query:
                qvar[norm_path(u)] = qvar.get(norm_path(u), 0) + 1
                continue
            k = (host(u), norm_path(u))
            if k in rows_any and rows_any[k].get("http_code") == 200 and r.get("http_code") != 200:
                continue  # /path and /path/ both crawled: keep the one that loads
            rows_any[k] = r
            if host(u) == dh:
                rows[norm_path(u)] = r
        ranks = load_csv(BASE + f"ranks-{b}.csv")
        issues = load_csv(BASE + f"issues-{b}.csv")
        ga4 = load_csv(BASE + f"ga4-{b}.csv")
        todo = [(m["path"], m["target_keyword"], m["role"], m) for m in cfg["money_pages"]]
        todo += [(p, None, "watch_only", {}) for p in cfg.get("watch_only_pages", [])]
        lp = cfg["location_pages"]
        locs = set(lp["known"]) | {p for p in rows if any(p == x.rstrip("/") or p.startswith(x if x.endswith("/") else x + "/") for x in lp["prefixes"])}
        todo += [(p, None, "location", {}) for p in sorted(locs)]
        todo = [(p, kw, kind, m, dh) for p, kw, kind, m in todo]
        todo += [(norm_path(u), None, "location", {}, host(u)) for u in lp.get("legacy_subsite_homepages", [])]
        for path, kw, kind, m, h in todo:
            label = path if h == dh else f"https://{h}{path}"
            res = check_page(brand, m, path, rows_any.get((h, path)), kw, "location" if kind == "location" else ("brand" if kind == "brand" else "money"), ranks, issues, ga4, h)
            if qvar.get(path) and h == dh:
                res.append({"check": "query_duplicates", "result": "fail",
                            "detail": f"{qvar[path]} crawled URLs with a query string (for example Webflow pagination). Check their canonical points here."})
            for c in res:
                key = (brand, label, c["check"])
                c.update({"brand": brand, "path": label, "page_type": kind, "target_keyword": kw,
                          "status": ("still open" if key in prev_fail else "new") if c["result"] == "fail" else None})
                out.append(c)
        for k in cfg.get("unassigned_keywords", []):
            r = next((x for x in (ranks or []) if x["keyword"].lower() == k), None)
            out.append({"brand": brand, "path": None, "page_type": "unassigned", "target_keyword": k, "check": "ranking_page",
                        "result": "null", "status": None,
                        "detail": (f"#{r['position']} via {r['landing_url'] or 'none'}. James to pick the money page." if r else "Keyword not in the rank file.")})
    now_fail = {(o["brand"], o["path"], o["check"]) for o in out if o["result"] == "fail"}
    fixed = sorted(prev_fail - now_fail)
    return out, fixed, (runs[-1] if runs else None)


def write(out, fixed, prevrun):
    os.makedirs("reports/onpage", exist_ok=True)
    json.dump({"run": RUN, "previous_run": prevrun, "rows": out, "fixed_since_previous": [list(x) for x in fixed]},
              open(BASE + "findings.json", "w"), indent=1)
    with open(BASE + "findings.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["brand", "path", "page_type", "target_keyword", "check", "result", "status", "detail"])
        for o in out:
            w.writerow([o["brand"], o["path"], o["page_type"], o["target_keyword"], o["check"], o["result"], o["status"], o["detail"]])
    # Findings log
    L = [f"# On-page findings {RUN}", "",
         f"Pages from `config/onpage_pages.json`. Rules from `config/onpage_rules.json`. Previous run: {prevrun or 'none'}.", ""]
    for brand in PAGES:
        rows = [o for o in out if o["brand"] == brand]
        fails = [o for o in rows if o["result"] == "fail"]
        nulls = [o for o in rows if o["result"] == "null"]
        pages = sorted({o["path"] for o in rows if o["path"]})
        L += [f"## {brand}", "",
              f"{len(pages)} pages checked. {len(fails)} failed checks on {len({o['path'] for o in fails})} pages. {len(nulls)} checks had no data.", ""]
        for kind, title in (("money", "Money pages"), ("brand", "Homepage"), ("watch_only", "Pages that rank in place of a money page"), ("location", "Location pages"), ("unassigned", "Keywords without a money page")):
            sub = [o for o in rows if o["page_type"] == kind and (o["result"] == "fail" or kind == "unassigned")]
            if not sub:
                continue
            L += [f"### {title}", "", "| Page | Check | Status | Detail |", "| --- | --- | --- | --- |"]
            for o in sub:
                d = o["detail"].replace("|", "/")
                L.append(f"| {o['path'] or o['target_keyword']} | {o['check']} | {o['status'] or ''} | {d} |")
            L.append("")
        gaps = sorted({o["detail"] for o in nulls if o["check"] in ("conversions", "crawled", "word_count") or "rank file" in o["detail"]})
        if gaps:
            L += ["### No data", ""] + [f"- {g}" for g in gaps[:12]] + [""]
    if fixed:
        L += ["## Fixed since the previous run", ""] + [f"- {b} {p}: {c}" for b, p, c in fixed] + [""]
    open(f"reports/onpage/{RUN}-findings.md", "w").write("\n".join(L))
    # Tracker drafts: one item per brand and fix group
    groups = {"ranking_page": "fix which page ranks", "title": "fix titles", "meta_description": "fix meta descriptions",
              "h1": "fix H1s", "structured_data": "add structured data", "indexing": "fix indexing", "status": "fix page status",
              "internal_links_in": "add internal links", "semrush_issues": "fix crawl issues", "query_duplicates": "check query string duplicates"}
    drafts = []
    for brand in PAGES:
        for scope, kinds in (("money pages", ("money", "brand", "watch_only")), ("location pages", ("location",))):
            for chk, label in groups.items():
                sub = [o for o in out if o["brand"] == brand and o["page_type"] in kinds and o["result"] == "fail" and o["check"].split(":")[0] == chk]
                if not sub:
                    continue
                pages = sorted({o["path"] for o in sub})
                notes = "\n".join(f"{i+1}. {p}" for i, p in enumerate(pages[:15]))
                if len(pages) > 15:
                    notes += f"\n{len(pages) - 15} more in the findings log"
                drafts.append({"brand": brand, "prog": "seo", "type": "Fix", "status": "Not started", "owner": "James",
                               "title": f"{brand} {scope}: {label}", "notes": notes, "target": None, "cycle": None,
                               "link": f"reports/onpage/{RUN}-findings.md", "pages": len(pages)})
    json.dump({"_status": "DRAFT. Not on the tracker. James approves before any item is added.", "run": RUN, "items": drafts},
              open(f"reports/onpage/{RUN}-tracker-drafts.json", "w"), indent=1)
    return drafts


if __name__ == "__main__":
    o, fx, pr = run()
    d = write(o, fx, pr)
    for b in PAGES:
        fl = [x for x in o if x["brand"] == b and x["result"] == "fail"]
        print(f"{b}: {len({x['path'] for x in o if x['brand']==b and x['path']})} pages, {len(fl)} failed checks")
    print(f"{len(d)} draft tracker items")
