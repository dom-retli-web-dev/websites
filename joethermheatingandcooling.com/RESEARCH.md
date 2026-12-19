# Research notes for joethermheatingandcooling.com

Not published (it sits outside `public/`). Every local fact, law, statistic or date used on the site goes
here with its source, so it can be rechecked. Recheck everything once a year. Last full check: 2026-12-19.

## From the owner (given 2026-12-19)

- Joe Therm, independent one-man HVAC contractor, Southeast Michigan. Works in Monroe, Flint, Flat Rock, Westland,
  Livonia, Trenton, Wyandotte, Taylor, Ann Arbor and neighboring towns.
- Offers: beats any written quote; mobile home furnace or AC from photos and square footage, beats any written
  estimate "with full warranty backing"; often half the price of big companies, or less; fast service.
- Five more reviews sent 2026-12-19: Rowel, Kyle, Joey, Karlee, Bruce. Joey's text was pasted twice, once without a
  name, so it is on the site once. Each but Bruce's came with "Notable: Punctuality, Communication, Pricing"; Kyle's
  also had "Item description", left off because it only means something on the site where he posted it.
- First five reviews, stored word for word in `site.json`. Two typing fixes only: the missing space in Marcus's
  "Joseph. He helped", and a capital C on Chad. "Sun" is used as the reviewer's name (July 1, 2026 was a Wednesday,
  so it isn't the day). All ten are from Facebook Marketplace (owner, later on 2026-12-19).
- Not given, so not on the site: license number, insurance, EPA certification, years in business, brands, prices,
  warranty length, service call fee, heat pumps or ductless, tune-ups.
- Given later on 2026-12-19: he is based in Trenton, MI, and he does AC recharges.
- Also 2026-12-19: he advertises on Facebook Marketplace, where he is "highly rated" with 4.9 stars and 21 reviews. From
  the owner; not checked against the profile, which needs a Facebook login.

## Keyword research

- No search volumes were bought for this site. Page choices follow the owner's services and towns. They are a
  reasonable guess, not a measured result.
- Services: furnace and AC, each split into new and repair, plus mobile home furnace and mobile home AC (see below).
- Towns: the nine the owner named. The kit's usual plan is 5 or 6, so the audit warns about it.

## Is mobile home work a specialty worth its own pages? (checked 2026-12-19)

Yes to its own pages, no to building the site around it. The owner does all heating and cooling and has real
experience with mobile homes (told to us 2026-12-19).

- **A different job.** Federal rules want burners sealed off from indoor air and appliances listed for manufactured
  homes (24 CFR 3280.707, 3280.709). Coleman, Revolv and Intertherm sell furnaces made only for them.
- **People search for it by name.** Google's search box suggests "mobile home furnace repair near me", "... replacement
  near me", "... replacement cost", "... installation near me", "who works on mobile home furnaces", "can you put a
  regular furnace in a mobile home". Suggestions prove the searches exist, not how many. No counts were found and
  Google Trends refused the request. "mobile home furnace michigan" suggests nothing.
- **Little local competition.** Of 18 heating company sites checked around Monroe, Wayne, Washtenaw and Genesee
  counties, one has a page for it (bushheatingandcooling.com, Monroe). Pollard has a section on its Dearborn page and
  Don's (Genesee) mentions modular homes. The check covered home pages and page addresses, not every page.
- **Small market.** 35,755 of 1,211,362 homes in the four counties, about 3% (Census ACS 2020 to 2024, B25024). Monroe
  County 8%, Genesee 5.6%, Washtenaw 3.7%, Wayne 1.8%. Flat Rock city is 19%. The other 97% need regular work.
- Found later, in the SEO audit: mhspremier.com does furnace repair and replacement only for mobile homes, lists
  addresses in Livonia and Wyandotte, and has pages for Flat Rock and Westland. So the site says "not many companies",
  never "very few" or "nobody".
- No source was found saying companies refuse mobile homes, so the site doesn't claim that.

## Law and rules

| Fact | Where used | Source | Checked |
| --- | --- | --- | --- |
| An unlicensed person may not advertise work that needs a license. Why the build waits for `license_number` | build gate | https://www.law.cornell.edu/regulations/michigan/Mich-Admin-Code-R-339-5102 ; MCL 339.5607 | 2026-12-19 |
| Mechanical contractor license needed to install or service heating and cooling; look-up at LARA, 517-241-9316 | permit guide | MCL 339.5807, 339.5809 (legislature.mi.gov); https://aca-prod.accela.com/LARA/Default.aspx | 2026-12-19 |
| Other than minor parts, no mechanical work before the permit is issued; contractor pulls it; homeowner may for own work | permit guide, Livonia | https://livonia.gov/DocumentCenter/View/3062 ; LARA mechanical permit page | 2026-12-19 |
| Be careful if a contractor asks you to pull the permit | permit guide | LARA consumer guidance | 2026-12-19 |
| Three business days to cancel a home solicitation sale; emergency exception | Livonia | https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-445-112 | 2026-12-19 |
| Mobile home appliances: listed, installed per listing and instructions, combustion separated from indoor air | mobile home pages | 24 CFR 3280.707, 3280.709 on law.cornell.edu | 2026-12-19 |
| HUD standard starts June 15, 1976 | mobile home pages | HUD Office of Manufactured Housing Programs | 2026-12-19 |
| Warranty ads must say the written warranty can be seen before the sale | home, mobile home, quote | 16 CFR 239.2 | 2026-12-19 |
| R-22: no production or import since Jan 1, 2020; existing systems can be kept and serviced; fix leaks | R-22 guide, AC repair | https://www.epa.gov/ods-phaseout/homeowners-and-consumers-frequently-asked-questions | 2026-12-19 |
| "R-22a" is flammable and not allowed in home AC built for R-22 | R-22 guide | https://www.epa.gov/snap/questions-and-answers-about-r-22a-safety | 2026-12-19 |
| EPA removed the installation deadline for older R-410A equipment, May 21, 2026 | AC installation | https://www.achrnews.com/articles/166226-epa-removes-r-410a-installation-deadline | 2026-12-19 |

## Costs, rebates, rules of thumb

| Fact | Where used | Source | Checked |
| --- | --- | --- | --- |
| Furnace in Michigan about $5,800 to $10,200 installed, 2026; by type $5,800 to $7,200, $6,500 to $8,500, $7,800 to $10,200; Detroit $5,900 to $10,300, Ann Arbor $5,900 to $10,200. Page updated Nov 5, 2026; its table note says Nov 2025 | cost guide, Ann Arbor | https://modernize.com/hvac/furnace/michigan | 2026-12-19 |
| Mobile home: furnace and AC together $3,800 to $9,000 installed, AC alone $2,400 to $5,300, package unit $3,800 to $7,000. It has no furnace-only price | mobile home pages | https://hvacprojectcost.com/hvac-replacement-cost-mobile-home/ (updated Aug 2, 2026) | 2026-12-19 |
| Other estimates start around $3,000 and pass $10,000 | cost guide, furnace replacement, FAQ | hvacprojectcost.com, askdoss.com | 2026-12-19 |
| 80 to 95 percent AFUE burns about 16 percent less gas (1 - 80/95 = 15.8%); $900 a year becomes about $140 saved | cost guide | arithmetic | 2026-12-19 |
| Furnace past 15 years, AC past 10: time to consider replacing | home, furnace replacement | https://www.energystar.gov/saveathome/heating-cooling/replace | 2026-12-19 |
| Federal 25C credit ended for installs after Dec 31, 2025 | cost guide | IRS energy efficient home improvement credit page | 2026-12-19 |
| DTE and Consumers Energy furnace and AC rebates exist; participating contractor usually files. The site gives no exact amounts | cost guide, AC installation | dteenergy.com rebates; https://www.consumersenergy.com/residential/savings-and-clean-energy/rebates/heating-and-cooling ($300 at 97%+ AFUE, $100 at 95%) | 2026-12-19 |

## Towns: Census, American Community Survey 2020 to 2024 (tables B25034, B25035, B25024, B25040, B25003)

| Place | Homes | Median built | Used on the site |
| --- | --- | --- | --- |
| Monroe | 9,000 | 1953 | 33% before 1940; 44 mobile homes in the city, 5,314 in the county (8%); gas 85% city; propane 8% county |
| Flat Rock | 4,169 | 1985 | 804 mobile homes (19%) |
| Trenton | 8,288 | 1960 | 37% 1950s, 21% 1960s; 83% owners |
| Wyandotte | 11,471 | 1951 | 30% before 1940, 18% 1940s, 30% 1950s |
| Taylor | 26,537 | 1963 | 31% 1950s, 21% 1960s, 18% 1970s; 783 mobile homes; gas 91% |
| Westland | 38,299 | 1969 | 1950s to 1970s = 62%; 802 mobile homes; electric heat 15% (5,445); 39% rent |
| Livonia | 39,665 | 1964 | 32% 1950s, 25% 1960s; gas 90%; 87% owners |
| Ann Arbor | 54,399 | 1971 | 15% before 1940; electric heat 26%; 55% rent |
| Flint | 43,028 | 1954 | 564 mobile homes; Genesee County 10,370 |

Downriver towns (same tables; Brownstown and Grosse Ile are townships):

| Place | Homes | Median built | Used on the site |
| --- | --- | --- | --- |
| Lincoln Park | 15,434 | 1954 | 41% 1950s, 19% 1940s |
| Allen Park | 12,374 | 1955 | 53% 1950s, 17% 1940s |
| Ecorse | 4,121 | 1954 | 26% before 1940; 246 mobile homes |
| Southgate | 13,225 | 1963 | 34% 1950s; electric heat 14% |
| Riverview | 5,352 | 1969 | 24% 1950s, 18% 1960s, 24% 1970s, 17% 1980s |
| Woodhaven | 5,400 | 1979 | 35% 1970s |
| Rockwood | 1,339 | 1970 | 24% 1960s, 22% 1970s |
| Brownstown | 12,759 | 1994 | 57% since 1990; 756 mobile homes |
| Gibraltar | 2,373 | 1975 | 360 mobile homes (15%) |
| Grosse Ile | 4,441 | 1971 | 92% owners |

Mobile homes by county: Wayne 14,094, Genesee 10,370, Washtenaw 5,977, Monroe 5,314 (35,755 together). Gas heat: Wayne
County 83.6%, Monroe County 80.5%.

## Building offices (phone numbers and hours checked 2026-12-19)

| Town | Facts used | Source |
| --- | --- | --- |
| Monroe | 120 E. First St, 734-384-9186; townships run their own permits | monroemi.gov |
| Flat Rock | 25500 Gibraltar Rd, 734-782-0445; mechanical inspector Mon and Wed 10 to 2 | flatrockmi.org |
| Trenton | 2800 Third St, 734-675-8251; final inspection on all mechanical work | trentonmi.org |
| Wyandotte | 3200 Biddle Ave, 734-324-4551; separate electrical and mechanical permits; $50 residential base fee (fee sheet dated Oct 2025, read from the city's search results, not the PDF); city-owned electric utility | wyandottemi.gov |
| Taylor | 23555 Goddard Rd, 734-287-6550; rentals inspected every 3 years | cityoftaylor.com |
| Westland | 36300 Warren Rd, 734-467-3210, mechanical inspections 734-467-3213; furnace certification form | https://www.cityofwestland.com/202/Permit-Required |
| Livonia | 33000 Civic Center Dr, 734-466-2580; furnace and boiler certification form: CO reading in flue and air stream, heat exchanger condition, chimney liner, cleaned and checked, licensed contractor signs. When the city asks for it is not stated | livonia.gov, https://www.livonia.gov/DocumentCenter/View/397/Furnace-Boiler-Certification-PDF |
| Ann Arbor | 301 E. Huron St, 734-794-6263, STREAM; rentals about every 30 months, 734-794-6264; township separate | a2gov.org |
| Flint | 1101 S. Saginaw St, 810-766-7284, Mon to Thu 9 to 3; form dated 3/12/2024: base $75, furnace $60, central AC $57, minimum $140, penalty up to $825 | cityofflint.com |
| Allen Park | 15915 Southfield Rd, 313-928-1400; home sale inspection covers inside and out | cityofallenpark.org |
| Brownstown | 734-675-0166, Mon to Thu 7 to 5, no permits after 4:30 | brownstown-mi.org |
| Ecorse | 313-386-3636, closed noon to 1; from April 27, 2026 rental renewals need a furnace inspection report dated that year | https://ecorsemi.gov/services/building.php |
| Gibraltar | City main 734-676-3900, in person Mon to Thu 8 to 4 (the building page lists 248-938-4535) | cityofgibraltarmi.gov |
| Grosse Ile | 734-676-4422 ext. 226; separate mechanical and electrical applications | grosseile.com |
| Lincoln Park | 313-386-1800 ext. 1299; mechanical inspections Mon and Wed 8 to 1; sale inspection is exterior | citylp.com |
| Riverview | 734-281-4242; inspections Tue and Thu mornings | cityofriverview.com |
| Rockwood | 734-379-9496; mechanical inspections Mon and Wed 4:30 to 7 pm | rockwoodmi.org |
| Southgate | 734-258-3010; mechanical inspector Mon and Wed; sale inspection is exterior | southgatemi.gov |
| Woodhaven | 734-675-4930, weekdays 9 to 5; occupancy inspection on all residential sales | woodhavenmi.org |

## Map

`public/assets/images/hvac-service-area-map.svg`, drawn by `drawings.py` from the Census Bureau's 2023 cartographic
boundary files (counties 1:5,000,000 and Michigan places 1:500,000, both clipped to the shoreline). Highways are
sketched by eye. The caption on the service areas page says so.

## Photos

All placeholders, all free for commercial use. Faces and brand badges were cropped out.

| File | Page | Source page | Photographer |
| --- | --- | --- | --- |
| row-of-mobile-homes.jpg | home | https://unsplash.com/photos/SdBgm3n_aRc | Roger Starnes Sr, Unsplash |
| furnace-and-water-heater-in-basement.jpg | home | https://www.pexels.com/photo/unfinished-basement-with-hvac-and-water-heater-41329784/ | William Lemmon Broadway Insurance Services, Pexels |
| furnace-flue-pipe-and-ductwork.jpg | furnace replacement | https://www.pexels.com/photo/modern-unfinished-basement-with-utility-setup-41329783/ | William Lemmon Broadway Insurance Services, Pexels |
| thermostat-set-to-63-degrees.jpg | furnace repair | https://unsplash.com/photos/mAwE-fqgDXc | Dan LeFebvre, Unsplash |
| outdoor-ac-condenser-flashlight-check.jpg | AC installation | https://www.pexels.com/photo/technician-inspecting-outdoor-hvac-unit-32497161/ | Kathleen Austin Kuhn, Pexels |
| refrigerant-gauges-on-ac-unit.jpg | AC repair | https://www.pexels.com/photo/person-holding-a-pressure-gauge-6471912/ | José Andrés Pacheco Cortes, Pexels |
