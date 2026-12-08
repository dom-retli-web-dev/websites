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

**Each morning**, after LeadSmart's 8am Central refresh:

```bash
python3 tools/niche-check/opportunities.py daily
```

That runs four steps. The last three also run on their own (`shortlist`, `run`, `rank`):

0. **download**: fetches the full coverage table from
   https://affiliate-bid-coverage.leadsmartinc.com, the same data as the page's **Export CSV**
   button, into `leadsmart/coverage-YYYY-MM-DD.csv` (dated by LeadSmart's last refresh). It takes
   about 6 minutes for ~260,000 rows. If today's file is already there it is not fetched again; if
   LeadSmart is mid-refresh it waits for the next run and uses the newest saved file. To download
   on its own: `python3 tools/niche-check/leadsmart.py --download` (`--force` fetches again).
   The file has the button's columns plus `offer_key` and `pays_on` (call or appointment, from
   LeadSmart's own offer groups). `daily --no-download` skips this step; `daily --export FILE` uses
   a file you exported by hand.
1. **shortlist**: reads the export, fills in missing cities (see below), combines zips into
   cities, and keeps the city x offer pairs that pass `settings.ini`: minimum payout (separate for
   per-call and per-appointment offers), city size, states. They go into `queue.csv`, highest value
   per call first. Already-checked pairs keep their results, unless their offer's search phrase
   changed in `offers.csv`: then they go back in the queue to be checked with the new phrase.
2. **run**: checks the next `checks_per_run` pending pairs with the niche checker. Reports go in
   `reports/` like any other search. A pair checked earlier this month reuses its report instead of
   using a check. At the tool's daily limit it stops, and the next run carries on.
3. **rank**: writes `opportunities.csv`, most estimated monthly earnings first
   (= the town's searches a month x call rate x value per call). Next to it:
   - `ease`: how winnable the town looks, the average of the niche checker's competition and map
     pack scores (both based on the town's own results), with `map_pack_weakest_reviews`, the
     review count of the weakest business in Google's map pack (fewer = easier to overtake).
   - `best_of_both` = yes when no other town is both easier and earns more. These are the towns
     to look at first; the terminal lists them after the top 10.
   - `good_niche` (niche checker score 70+) is kept for reference only. That score is partly built
     from the niche checker's inflated search count and a fixed value per job, so it isn't used.

Files you edit:

- `offers.csv`: each LeadSmart offer's search phrase for the niche checker, whether it pays per
  call or per booked appointment, and `include` (set `no` to skip an offer).
- `settings.ini`: the thresholds and the guesses behind the earnings estimate (call rate,
  booking rate). Every setting has a comment.

Value per call: a per-call offer is worth its payout; a per-appointment offer is worth its payout
x the booking rate (one booked job per three calls by default). Pest control's "$1–$75" range
counts as its midpoint.

**Searches a month, and why there are three columns.** The niche checker's count can't be taken
as it is (checked 7 Dec 2026):

- `tool_searches_mo`: the niche checker's own total. It adds up its phrasings ("roofing conroe" +
  "conroe roofing" + "roofing in conroe"), but Google often lumps those into one group and gives
  each the group's total, so the same searches get counted 2 or 3 times.
- `searches_mo`: phrasings that show the same number counted once.
- `town_searches_mo`: `searches_mo` x `name_share`, which the earnings estimate uses. The counts are
  for the phrase typed anywhere in the US, so "huntsville roofing" gives Huntsville, TX the
  searches of Huntsville, Alabama (and Arkansas, which got the very same number). `name_share` is
  this town's part of everyone living in a place with that name; `shares_name_with` lists the
  others. It is by population once the Census Bureau's figures are downloaded (once, about 18 MB
  read, 0.4 MB kept), otherwise by number of zip codes, which is rougher:

  ```bash
  python3 tools/niche-check/leadsmart.py --get-population
  ```

`company_name_check` is a note, not a change to any number. It appears when the town-first
phrasing has most of the searches ("magnolia roofing" 390 vs "roofing magnolia" 10) and Google
autocomplete's suggestions read like company names ("... llc", "... reviews", "... and
construction"). Then many of those searches are people looking for a company of that name, so look
at Google's results for the phrase before building. Autocomplete answers are kept in
`.cache/autocomplete.json` for 30 days.

Still not counted: searches without the town's name ("roofer near me" typed in Katy), so real
demand is likely higher. The niche checker's own score still uses its unadjusted count.

**Search phrases matter.** The niche checker measures demand from exactly two phrases: the search
phrase plus the city, and the city plus the phrase. "roofing contractor baytown" shows 0 searches
a month even though Baytown has 80,000 people. The phrases in `offers.csv` were picked from Google
autocomplete and Google Ads data; `keyword-research.md` has the evidence, and
`keyword_research.py` gathers it again (`autocomplete`, or `ads` for the niche checker's
volumes, about 11 lookups a day).

**Missing cities.** About 1 in 9 LeadSmart rows has a zip but no city. `leadsmart.py` fills the
city from another row with the same zip, then from the GeoNames US zip code list if it is there:

```bash
python3 tools/niche-check/leadsmart.py --get-zip-database
```

That downloads `zipcodes/US.zip` (about 630 KB, CC BY 4.0, www.geonames.org) once. Zips with no
city anywhere stay in, checked as the zip code itself (`include_zip_only` in `settings.ini`).
