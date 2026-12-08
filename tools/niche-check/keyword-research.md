# Search phrase per offer: how it was chosen (7 Dec 2026)

The niche checker counts only searches for the exact phrase plus the city
("roofing baytown", "baytown roofing"). The wrong phrase makes a good city look dead:
"roofing contractor baytown" shows 0 searches, while far more people type "roofing baytown".
So each offer needs the phrase people actually type next to a city name.

## Sources

1. **Google autocomplete next to city names** (`keyword_research.py autocomplete`,
   raw data in `keyword-autocomplete.json`). We typed each offer's words before and after
   four cities (Houston TX, Charlotte NC, Conroe TX, Fort Collins CO) and scored every
   suggestion: 10 points for the top suggestion, 9 for the next, and so on. Autocomplete
   is ordered by how often people search, so a higher score means more people type that phrase.
2. **Google Ads volumes** from the niche checker's sub-niche lookup (`keyword_research.py ads`,
   raw data in `keyword-research.json`). These are national monthly numbers with close
   variants lumped together, so they rank themes ("emergency", "near me") but not exact
   wordings. The tool allows about 11 lookups a day: 10 offers are done, the other 12 finish
   on a later run. Volumes shown below are from this source.
3. **Google Trends** was tried and refused automated requests (HTTP 429), so it is not used.

## Result

Autocomplete score in brackets. "Changed" rows went into `offers.csv`.

| Offer | Old phrase | Phrase now | Runners-up | Why |
|---|---|---|---|---|
| Roofing | roofing contractor (31) | **roofing (188)** | roofer 129 | Changed. 6x the score of the old phrase. Ads: "roofing company near me" 301,000/mo |
| HVAC | hvac repair (65) | **hvac (121)** | ac repair 135 | Changed. "ac repair" scored a bit higher, but our sample cities are hot-climate and it misses heating; "hvac" works all year |
| Gutters | gutter installation (51) | **gutters (222)** | seamless gutters 35 | Changed. The offer is install-only; people who type "gutters houston" are shopping for gutters |
| Mold | mold removal (77) | **mold remediation (130)** | mold inspection 127 | Changed. "Mold inspection" is a different service, so not used |
| Water damage | water damage restoration (89) | **water damage (148)** | water damage repair 32 | Changed |
| Solar | solar panel installation (8) | **solar panels (148)** | solar companies 41 | Changed |
| Plumbing | plumber | plumber (164) | plumbing 154 | Kept. Ads: "emergency plumber near me" 165,000/mo |
| Electrician | electrician | electrician (139) | electrical contractor 43 | Kept. Ads results were all wage searches, not customers |
| Appliance | appliance repair | appliance repair (190) | refrigerator repair 59 | Kept. Ads: 110,000/mo |
| Pest | pest control | pest control (157) | exterminator 133 | Kept. Ads: 201,000/mo |
| Bath | bathroom remodel | bathroom remodel (137) | bath remodel 125 | Kept. Ads: "bathroom remodel near me" 110,000/mo |
| Kitchen | kitchen remodel | kitchen remodel (144) | kitchen remodeling 48 | Kept. Ads: "kitchen remodel near me" 90,500/mo |
| Pool | pool service | pool service (109) | pool cleaning 51 | Kept. Ads: 27,100/mo |
| Foundation | foundation repair | foundation repair (212) | foundation repair company 15 | Kept |
| Garage door | garage door repair | garage door repair (192) | garage door service 60 | Kept |
| Deck | deck builder | deck builder (156) | deck builders 156 (same thing) | Kept |
| Painting | house painters | house painters (141) | painters 129 | Kept |
| Windows | window replacement | window replacement (157) | windows 121 | Kept. "windows houston" also catches Microsoft Windows searches |
| Siding | siding contractor | siding contractor (71) | siding repair 60 | Kept |
| Fire | fire damage restoration | fire damage restoration (36) | fire restoration 41 | Kept. Near tie; the longer phrase is unambiguous |
| Biohazard | biohazard cleanup | biohazard cleanup (37) | crime scene cleanup 41 | Kept. Near tie; the offer covers more than crime scenes |
| Waterproofing | basement waterproofing | basement waterproofing (55) | waterproofing 57 | Kept. Near tie; plain "waterproofing" also means roofs and decks |

## What changing a phrase does

`opportunities.py shortlist` puts any city already checked under an older phrase back in
the queue, so it is checked again with the new phrase. On 7 Dec that applied to the three
roofing cities checked so far (Alvin, Angleton and Baytown TX).

## Limits

- Autocomplete shows what people type, not how many. It ranks phrases well but gives no counts.
- Four sample cities, three of them in the South. Phrases that differ by region (for
  example "ac repair" vs "furnace repair") may rank differently in the North.
- A phrase can be checked for any city at any time with
  `python3 niche_check.py "roofer" "Baytown, TX"` to compare against the chosen one.
