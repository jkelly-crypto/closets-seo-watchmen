# Weekly on-page crawl watch

Run by hand once a week, after the newest Semrush crawls finish (CW crawls on Sundays, CBD on Wednesdays). Do not create a schedule without James.

1. Read `CLAUDE.md`, `memory/state.md`, `config/onpage_pages.json` and `config/onpage_rules.json`.
2. Confirm you are on the session's own branch. Never push to the default branch. Never force push.
3. Name the week by its Sunday (the last complete Sunday to Saturday week).
4. Run `conspiracy-cross-onpage-crawl-watch`. It writes `memory/weekly/<week>-onpage-issues-<brand>.csv` and runs `python3 scripts/onpage_crawl_watch.py <week>`, which writes `<week>-onpage.json` and `.csv`.
5. Put any `needs_james` signal (a blocking issue on a money page) first in your summary.
6. Commit as `onpage: weekly <week>` and push the branch.
7. End with 3 lines for James: new issues on listed pages, anything blocking a money page, anything that had no data.

Budget: Semrush 1,500 units a week. Stop and ask if a run would go over.
