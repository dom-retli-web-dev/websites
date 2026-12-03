# niche-check

Runs searches on the Rank Expand Niche Validator (https://tool.rankexpand.com/members) from the
command line and saves each report, so you don't have to type niches and cities into the page.
Python 3 standard library only, nothing to install. This folder has no `wrangler.jsonc`, so the
deploy workflow ignores it.

## Log in once

```bash
python3 tools/niche-check/niche_check.py --login
```

It asks for the Academy access code (typing is hidden) and saves the session to
`.session-cookies.txt` in this folder, which git ignores. Later runs reuse that session and only
ask again if it expires. You can also put the code in the `NICHE_CHECK_CODE` environment variable.

## One search

```bash
python3 tools/niche-check/niche_check.py "bathroom remodel" "Livonia, Michigan"
```

The location is matched with the tool's own lookup, the same list as the page's dropdown, and the
first match is used. The script prints which place it picked.

## Many searches

Edit `searches.csv` in this folder (one `niche,location` row per search; put `#` in front of a row
to skip it) and run:

```bash
python3 tools/niche-check/niche_check.py --batch
```

`--batch` with no file name uses `searches.csv`. To run a different list, name it:
`--batch path/to/other.csv`.

It waits 3 seconds between searches (`--delay` to change). If the tool says the daily limit is
reached, it stops and lists the searches it did not run.

Extras:

- `--subniches` also pulls the members-only "niche down from here" list.
- `--screenshot` also saves the Google results screenshot the page shows.
- `--out DIR` saves somewhere other than `tools/niche-check/reports/`.

## What gets saved

For each search, in `reports/`:

- `<niche>__<city-state>.md`: the report as readable text, with the same sections as the page
  (score, factor grades, verdict, money, signals, keywords, map pack, sub-niches).
- `<niche>__<city-state>.json`: everything the tool returned, untouched.
- `summary.csv`: one row per search with the headline numbers, for sorting niches in a
  spreadsheet. It grows with every run, so it keeps a history.

Running the same niche and city again overwrites its `.md` and `.json`. The tool itself reuses a
score for the rest of the month (the report then says it was cached).
