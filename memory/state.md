# SEO Watchmen state

Updated 2026-12-14. On-page audit built on branch `claude/onpage-audit`. First test run done by hand on 2026-12-14. No schedule exists. Do not create one without James.

## Waiting on James

- Confirm the target keywords in `config/onpage_pages.json`.
- Pick the CW money page for "closet company" and "custom closet builder".
- Decide whether the CBD homepage keeps "custom closets" or the new custom closets page takes it.
- Set the internal link floor and the conversion visit floor in `config/onpage_rules.json` (both null).
- Approve or drop the draft tracker items in the newest `reports/onpage/*-tracker-drafts.json`.
- Whether to move the weekly rankings watch here from the closets-aeo-watchmen branch.

## Known gaps

- GA4 is not connected, so conversion checks are null until a GA4 file is passed in.
- CBD franchise subsite homepages are not in the Ahrefs crawl. Semrush crawls them.
- Semrush issue_details returns at most 1,000 distinct pages per issue (CBD duplicate titles reported 1,056).
