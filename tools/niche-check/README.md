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

## Finding the best-paying niches: LeadSmart x niche checker

`opportunities.py` combines LeadSmart's payout per zip with niche checker scores, to find city and
offer pairs that both pay well and look winnable.

**Each morning** (LeadSmart refreshes at 8am Central): open
https://affiliate-bid-coverage.leadsmartinc.com, select all offers, **Export CSV**, and put the
file in `tools/niche-check/leadsmart/`. Keep its `coverage-YYYY-MM-DD.csv` name; the newest one is
used. Then:

```bash
python3 tools/niche-check/opportunities.py daily
```

That runs three steps, which also run on their own (`shortlist`, `run`, `rank`):

1. **shortlist**: reads the export, fills in missing cities (see below), combines zips into
   cities, and keeps the city x offer pairs that pass `settings.ini`: minimum payout (separate for
   per-call and per-appointment offers), city size, states. They go into `queue.csv`, highest value
   per call first. Already-checked pairs keep their results.
2. **run**: checks the next `checks_per_run` pending pairs with the niche checker. Reports go in
   `reports/` like any other search. A pair checked earlier this month reuses its report instead of
   using a check. At the tool's daily limit it stops, and the next run carries on.
3. **rank**: writes `opportunities.csv`, good niches (score 70+) first, then by estimated monthly
   earnings = searches a month x call rate x value per call.

Files you edit:

- `offers.csv`: each LeadSmart offer's search phrase for the niche checker, whether it pays per
  call or per booked appointment, and `include` (set `no` to skip an offer).
- `settings.ini`: the thresholds and the guesses behind the earnings estimate (call rate,
  booking rate). Every setting has a comment.

Value per call: a per-call offer is worth its payout; a per-appointment offer is worth its payout
x the booking rate (one booked job per three calls by default). Pest control's "$1–$75" range
counts as its midpoint.

**Search phrases matter.** The niche checker measures demand from exactly two phrases: the search
phrase plus the city, and the city plus the phrase. "roofing contractor baytown" shows 0 searches
a month even though Baytown has 80,000 people. If an offer's results all show 0 searches, try a
more common way people say it in `offers.csv` (e.g. "roofer").

**Missing cities.** About 1 in 9 LeadSmart rows has a zip but no city. `leadsmart.py` fills the
city from another row with the same zip, then from the GeoNames US zip code list if it is there:

```bash
python3 tools/niche-check/leadsmart.py --get-zip-database
```

That downloads `zipcodes/US.zip` (about 630 KB, CC BY 4.0, www.geonames.org) once. Zips with no
city anywhere stay in, checked as the zip code itself (`include_zip_only` in `settings.ini`).
