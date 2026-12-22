# SIAT measurement-unit audit — 2026-12-22

Evidence: https://github.com/Sobirbe/ochiq-tuman/actions/runs/51069895261
Pinned archive 17550016034. Official metadata extracted in successful offline run.

| Series | Official English unit | Interpretation |
|---|---|---|
| 223 | person | births |
| 238 | person | arrivals |
| 239 | person | departures |
| 246 | thousand persons | population denominator |
| 256 | Unit | operating enterprises |
| 259 | Unit | new enterprises |
| 500 | soums | nominal monthly wage |
| 567 | thousand people | employed |
| 1191 | persons | age 65+ |
| 1362 | units | outpatient clinics |
| 1432 | thous. unit | hospital beds |
| 1875 | in % | unemployment |
| 2631 | at the end of the year, in% of the total number of apartments (houses) | water supply |
| 2706 | thousand soums | retail per capita |
| 2837 | persons | age 7–13 |
| 2838 | persons | age 3–5 |
| 2846 | people | doctors |
| 3414 | in thsd. Soums | market services per capita |

All 17 dictionary formulas are dimensionally consistent with these units. In particular, beds per 10,000 = 10000 * series1432 / series246, and age65 percentage = 0.1 * series1191 / series246. No conversion correction required.

This is a dimensional and reproducibility audit, not certification of official statistical methodology or historical boundary comparability. Historical zero placeholders remain quarantined where population is nonpositive. Three new candidate observations require review before publication. No baseline changes.
