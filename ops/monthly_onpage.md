# Monthly on-page check

SEO Watchmen on-page audit, in the closets-seo-watchmen repo. Written so a fresh session can follow it cold. Run by hand in the first week of each month until James asks for a schedule. Do not create a schedule on your own.

Plan: the Claude Doc "Ongoing on-page SEO audit for Closet World and Closets by Design" (2026-12-14). James chose money and location pages, Semrush as the main crawl, the SEO tracker for fixes, and a build inside SEO Watchmen, and said "Start building it" on 2026-12-14.

## Before you start

1. Read `CLAUDE.md`, `memory/state.md`, `config/onpage_pages.json`, `config/onpage_rules.json` and the newest `reports/onpage/*-findings.md`.
2. Confirm you are on the session's own branch and the tree is clean. Never push to the default branch. Never force push.
3. Read-only outside this repo. No writes to Semrush, Ahrefs, GA4, BigQuery, Webflow, any CMS or the SEO tracker.
4. Budget for this run: Semrush 4,000 units, Ahrefs 500 units. Stop and ask if a pull would go over. Log units in `memory/onpage/<run>/units.csv`.

## Steps

1. Run `swarm-cross-onpage-check-queen` with today's date. It writes `memory/onpage/<run>/` inputs and runs `scripts/onpage_check.py`.
2. Conversions: GA4 is not connected to Watchmen. If James or the main session can pass organic visits and consultations per page (Porter Metrics or BigQuery `ga4_cbd_data_export`), save them as `ga4-<brand>.csv` before step 1 ends. Otherwise the conversion checks stay null.
3. Run `business-cross-tracker-drafts`. It writes `reports/onpage/<run>-tracker-drafts.md`.
4. List any money page whose rank fell or that has organic visits and 0 consultations under "Needs a look" in the findings log. The rank-drop Sleuth still lives with the rankings watch on the closets-aeo-watchmen branch; until it moves here, James decides whether to run it.
5. Commit as `seo: onpage <run>` and push the branch.
6. End with 5 lines for James: pages checked, new failures, fixed since last month, the draft tracker items waiting for his approval, and what had no data.

## Tracker items

Drafts never go on the SEO tracker by themselves. James reads `reports/onpage/<run>-tracker-drafts.md` and says which to add. Only then does a session add those items, in the tracker's own fields: brand, prog seo, cycle, title, type, status, owner, target, notes, link.

## Rules that matter most

- Never fix anything on a site. Fixes go to James, who sends them to the CW or CBD content engine or to web dev.
- Never estimate a number. A tool that cannot give it leaves the cell null, with the reason.
- Keep CW and CBD separate. Do not compare California phone ranks with US desktop ranks.
- Rule values in `config/onpage_rules.json` change only with James.
