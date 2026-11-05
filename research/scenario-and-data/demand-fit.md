# Fitting demand to data

Where the total demand rate, the time-of-day pattern, and the per-period
origin and destination mixtures come from, and how they are fitted.
Status: **proposals 1–6 accepted by the author (2026-11-04)**, proposal 4
in its twice-revised form, with interpolation between periods added. The
interpolation mechanism and the open questions below are not decided. The interpolation mechanism and the
open questions below are not decided.

## Decided by the author (2026-11-04)

1. **Car trips only, 1.73M per typical weekday** (proposal 1; "car trips
   only with the suggested amount makes sense").
2. **Tuesday–Thursday is the typical weekday** (proposal 2).
3. **The SF model's five periods** (proposal 3), **interpolated between
   periods** so that load does not change abruptly (the author's
   addition).
4. ~~**Rate per period from the ride-hail hourly profile** (proposal 4).~~
   Recorded in error: the author asked what this question meant.
   **Decided later the same day: proposal 4 as revised twice** ("yes we
   can go with this"): the CMP all-vehicle counts set the AM peak (7–9
   a.m.) to 12.1% and the PM peak (4:30–6:30 p.m.) to 13.4% of the day's
   trips; the other 74.5% follows the NHTS Bay Area weekday car-trip shape.
   **Revised 2026-11-05** (author: "Address each of the problem you
   brought up", after the open question below): the other 74.5% follows
   Ohio DOT's weekday hourly car counts on urban principal arterials
   (2021, data item 7), the same kind of measurement as the CMP counts,
   instead of NHTS trip start times. Choice of this source: the agent's,
   awaiting review. Result with 1.30M trips a day (decision 7): 79,193 at
   7-8 a.m., 72,000-89,000 per hour from 8 a.m. to 2 p.m., 98,165 at 2-3,
   111,339 at 3-4 (the busiest hour, 8.5%), 107,534 at 4-5 and 91,260 at
   5-6 p.m.
5. **Spatial densities from ride-hail pickups and drop-offs per TAZ,
   reweighted to the SF model's district totals** (proposal 5).
6. **Destinations depend on the origin's district** (proposal 6).
7. **One request is one party in one car** (author, 2026-11-05). The
   ConnectSF trips are person trips; mapping them 1:1 to cars put too many
   cars on the road. Person trips are divided by people per vehicle trip,
   measured in the 2017 NHTS for Bay Area households on Tuesday-Thursday
   (`evidence/nhts_car_occupancy.py`):
   - private cars: 1.337 person trips per driver trip (5,297 trips; 1.155
     in the densest tracts, only 109 trips);
   - taxi and ride-hail: 1.276 people per ride (mean party size, only 73
     trips; whether NUMONTRP counts the driver is not stated).
   1,495,485 / 1.337 + 235,325 / 1.276 = 1,302,962 vehicle trips a day.
   Agent's choices awaiting review: the measure (the metro area, not SF
   alone, because SF's sample is too small), and treating a ride-hail
   party as one request.

None of this is built yet. The canonical statement is
[../simulation/demand-model.md](../simulation/demand-model.md), items
8–10.

## Agent's proposal for the interpolation (awaiting the author)

- **Rate:** Λ(t) is piecewise linear through the hourly values of the
  profile (each placed at the middle of its hour), scaled to 1.73M per
  day. The request count per step is `Poisson(Λ(t)·Δt)`. There is then no
  jump at all, not even at hour boundaries.
- **Where trips start and end:** each period's model (origin mixture plus
  origin-dependent destination mixture) is anchored at the middle of its
  period. Between two anchors, the demand is the blend
  `(1 − α(t)) · period A + α(t) · period B`, with α rising linearly from 0
  to 1. To sample one trip, pick period B with probability α(t), and
  otherwise period A, then draw both origin and destination from that
  period's model.
- Why this form: a blend of two Gaussian mixtures is itself a Gaussian
  mixture, so nothing new has to be fitted. Drawing origin and destination
  from the same period keeps the district-to-district pattern of each
  period intact. Interpolating the Gaussians' means and covariances
  instead would need the components of adjacent periods to be matched,
  which has no natural answer.

Binding context ([../simulation/demand-model.md](../simulation/demand-model.md)):
demand is fixed; the day is split into periods; each period has a Poisson
number of requests and **separate origin and destination Gaussian
mixtures** (items 1–3, 6, 7). Trips leaving or entering the city are not
modelled ([../simulation/road-network.md](../simulation/road-network.md)).

## Data found (measured 2026-11-04, script in [evidence/](./evidence/README.md))

All sources below are also listed in [../sources.md](../sources.md).

1. **SFCTA ConnectSF Trip Patterns**: daily person trips between 12 SF
   districts (and 3 outside regions), by mode and purpose, from the SF
   model for base year 2015 and forecast year 2050. Public API behind
   [connectsf-trippatterns.sfcta.org](https://connectsf-trippatterns.sfcta.org/).
   Intra-SF trips per day, 2015:

   | Mode | Trips/day |
   |---|---|
   | Drive | 1,495,485 |
   | Uber/Lyft | 235,325 |
   | Transit | 548,279 |
   | Walk/bike | 827,553 |
   | All | 3,106,642 |

   The page does not name the model; the SF model (SF-CHAMP) is the
   agent's assumption. It is daily only, with no time of day.
2. **SFCTA TNCs Today** (Nov–Dec 2016): ride-hail pickups and drop-offs per
   TAZ (981 zones), per day of week and hour
   ([page](https://www.sfcta.org/projects/tncs-today);
   [CSV](https://www.sfcta.org/sites/default/files/2019-06/trip_stats_taz_0.csv)).
   Tuesday–Thursday average 170,301 pickups/day, matching the report's
   "more than 170,000"; Friday 222,507 and Sunday 129,050 match the SFMTA
   figures. Hourly profile, Tue–Thu: 5.6% at 8 a.m., 8.3% at 7 p.m. (the
   peak), 0.4% at 3 a.m. Ride-hail is evening-heavy, so this profile is
   **not** the profile of all car trips.
3. **SFCTA CMP 2025 mid-block counts, all vehicles** (29 locations,
   Tuesday–Thursday): daily totals plus the AM-peak (7–9 a.m.) and PM-peak
   (4:30–6:30 p.m.) totals, per year
   ([daily CSV](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-27_Mid-Block_Mid-week_ADT.csv);
   [peaks CSV](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-28_Mid-Block_Mid-week_Average_AM-PM_Peak_Traffic_Counts.csv)).
   There are no hourly values outside the two peaks. Share of the day's
   traffic:

   | Window | All vehicles, 2025 | All vehicles, 2015–2023 | Ride-hail, 2016 |
   |---|---|---|---|
   | AM peak, 7–9 a.m. | 12.1% | 12.0–12.6% | 9.8% |
   | PM peak, 4:30–6:30 p.m. | 13.4% | 12.8–13.6% | 12.9% |
   | Rest of the day (20 h) | 74.5% | | 77.3% |

   The ride-hail shape is close in the PM peak, but has about a fifth too
   few trips in the AM peak. Where the surplus sits in the remaining 20
   hours is not measured; the evening is the likely place.
4. **2017 National Household Travel Survey (NHTS), Bay Area households**
   ([public CSVs](https://nhts.ornl.gov/assets/2016/download/csv.zip);
   [codebook v1.2](https://nhts.ornl.gov/assets/codebook_v1.2.pdf)).
   Weekday (Tue–Thu) car trips by households in the San Francisco–Oakland
   metro area: 5,370 trips from 795 households, weighted. These are trip
   start times of residents across the whole metro area, not counts on SF
   streets. The subset with both ends in the densest tracts (25,000+ people
   per square mile, like most of SF) has only 126 trips, too few to use.
5. **No hourly all-vehicle counts inside SF were found** in public data
   (checked 2026-11-04):
   - the federal continuous-count files (FHWA TMAS, 2024 station list)
     have no station in San Francisco, and the eight Bay Area stations are
     on freeways or rural roads;
   - the DataSF catalog has no hourly traffic-count dataset;
   - Caltrans PeMS needs an account, and covers freeways only.

7. **Searched again for an hourly profile, 2026-11-05** (author: "let's
   research a measured hourly profile first"). Still no published hourly
   all-vehicle counts on SF streets:
   - CMP 2025 attachment A3-1 (29 mid-block locations, 2015-2025) gives
     AM peak, PM peak and daily per location, the same data as item 3.
     The SFCTA collects these over three days with tube counters
     (`parse_midblock_adt_wiltec` in its public cmp_scripts repository),
     so hourly data exist but are not published.
   - The SF DTA calibration report used 15-minute counts on 454 SF links,
     but only for 3:30-6:30 p.m.
   - The SFMTA count archive (1993-2015) has 3,218 Tuesday-Thursday
     24-hour counts with an "AM peak (7-9 a.m.)" and "PM peak (4-7 p.m.)"
     volume. Volume-weighted, these are 6.6% and 7.1% of the day (medians
     7.6% and 8.4%), which matches peak-hour volumes rather than two- and
     three-hour totals; the legend says periods. Agent's reading: peak
     hours.
   - **Measured, SF, hourly, but speeds:** the SFCTA congestion dashboard's
     API gives average arterial speed by hour (INRIX). April-May 2025:
     17.0-17.8 mph at night, 16.3 at 7 a.m., 15.3 at 8 a.m., 15.6-16.1
     from 9 a.m. to 2 p.m., 15.1, 14.9 and 14.7 at 3, 4 and 5 p.m., 15.8
     at 6 p.m., 16.7 at 7 p.m. (2019: about 0.7 mph lower throughout).
     Daytime speeds stay within 17% of night speeds all day: real traffic
     never comes near gridlock, and the load is spread from 8 a.m. to
     7 p.m. with the slowest hours at 3-6 p.m.
   - **Measured, hourly, not SF:** Ohio DOT's weekday hourly shares on
     urban principal arterials (2021: 4,445 permanent and portable
     counts). 7-9 a.m. holds 12.4% (SF CMP: 12.1%); 4:30-6:30 p.m. about
     15.3% (SF: 13.4%); the busiest hours are 3-6 p.m. at 8.2%, 8.6% and
     8.1%; midday 5.4-6.6% per hour; 0.2-0.4% per hour at night.

   - **What either measured shape implies.** The Ohio shape rescaled to
     the SF CMP windows (AM by 0.976, PM by 0.876, the rest by 1.030)
     gives 108,041 trips at 7-8 a.m., 115,872-117,654 per hour at
     noon-2 p.m., and 146,177 and 141,806 at 3-4 and 4-5 p.m. with 1.73M
     trips a day. The simulated city already runs about a quarter slower
     than measured at the AM peak's 105,000 per hour (full-day-cpu-run
     status, AM check), so the afternoon would over-congest with any
     measured shape.

**The sources disagree on the time-of-day shape** (share of a weekday's car
trips; half-hours of the ride-hail data split evenly):

| Block | Ride-hail, SF 2016 | NHTS, Bay Area residents 2017 | CMP counts, SF streets 2025 |
|---|---|---|---|
| Night, 0–7 a.m. | 9.0% | 4.8% | not measured |
| AM peak, 7–9 a.m. | 9.8% | 18.6% | **12.1%** |
| Midday, 9 a.m.–4:30 p.m. | 32.1% | 44.1% | not measured |
| PM peak, 4:30–6:30 p.m. | 12.9% | 17.6% | **13.4%** |
| Evening, 6:30 p.m.–midnight | 36.2% | 14.8% | not measured |

The CMP counts are the only all-vehicle measurement on SF streets. San
Francisco's peaks are flatter than the metro area's, and sharper than
ride-hail's. Outside the peaks, nothing SF-specific was found; the evening
share differs by a factor of 2.4 between the two shapes.

**The five periods' boundaries** (SFCTA,
[SF DTA calibration report](https://www.sfcta.org/sites/default/files/2019-03/SFDTAFinalCalibrationandValidationReport.pdf)):
midday 9:00 a.m.–3:30 p.m., PM peak 3:30–6:30 p.m., evening 6:30 p.m.–3:00
a.m. Early morning 3:00–6:00 a.m. and AM peak 6:00–9:00 a.m. are the
agent's inference from the remaining hours; they are not stated there.

6. Also available, not yet needed: LEHD LODES 8.4 home-to-work flows by
   census block for 2023 (California OD file 97 MB,
   [Census](https://lehd.ces.census.gov/data/lodes/LODES8/)), and the CMP
   peak-period counts ([index.md](./index.md)).

**Independent destinations are measurably wrong.** On the district matrix
for car trips (drive + Uber/Lyft, 1.73M per day), drawing each destination
independently of its origin:
- puts 9.2% of trips inside their origin district, against 25.8% in fact;
- misplaces 28% of trips at district level (total-variation distance
  0.280);
- triples Sunset → Downtown (28,275 against 9,484 a day) and inflates
  Richmond → Downtown by 65% (15,039 against 9,092).

Downtown travel times from the west side are the kind of route the
evaluation will measure, so this matters to the comparison.

## Agent's proposals (all accepted 2026-11-04, see decisions above)

1. **Scope: intra-SF car trips only** (drive + Uber/Lyft), 1.73M person
   trips per weekday. These are the trips a robotaxi or a private car would
   make. Transit, walking and cycling are left out. This answers the open
   "scope of demand" question in the demand model. Each person trip is one
   vehicle, because every human drives their own car or rides alone.
2. **A typical weekday is Tuesday–Thursday**, as in the CMP counts.
3. **Five periods**, the SF model's: early morning, AM peak, midday, PM
   peak, evening. Boundaries found later the same day (see the evidence
   above).
4. ~~**Rate per period** from the TNC hourly profile, scaled to 1.73M per
   day.~~ Revised the same day, after the CMP counts (data item 3) were
   found: **the ride-hail hourly shape, corrected by the CMP counts.** The
   hours inside 7–9 a.m. are scaled together to hold 12.1% of the day, the
   hours inside 4:30–6:30 p.m. to hold 13.4%, and all other hours together
   to hold the remaining 74.5%. Each window keeps its ride-hail shape
   inside it, and the whole is scaled to 1.73M per day.
   **Revised again (2026-11-04), after the NHTS (data item 4):** keep the
   CMP's 12.1% and 13.4% for the two peaks, but shape the other 74.5% by
   the NHTS Bay Area car trips, not by ride-hail. The NHTS covers all car
   trips, which is the decided scope; ride-hail is one group of riders with
   a strong evening bias. This gives about 17% of the day's trips in the
   evening (6:30 p.m.–midnight) instead of about 35%. The evening share is
   the least certain number, and could be varied in a later sensitivity
   experiment. Accepted as decision 4.
5. **Spatial densities per period:** origins from TNC pickups per TAZ,
   destinations from drop-offs per TAZ, both reweighted so that district
   totals match the SF model's car trips. This keeps the TAZ detail and
   corrects ride-hail's lean towards downtown at the district level.
   Mixtures fitted by EM to points sampled inside the TAZ polygons.
6. **Destinations depend on the origin's district.** The destination
   mixture keeps one set of Gaussian components per period, but its
   weights depend on the district the origin falls in:
   `p(dest | origin) = Σ_k w_k(district(origin)) · N(dest; μ_k, Σ_k)`.
   The weights are fitted so the district-to-district matrix matches the
   SF model's. Each period's matrix comes from the daily one by iterative
   proportional fitting to that period's origin and destination district
   totals, which also restores the AM/PM direction flip. This keeps
   decision 7 (separate origin and destination mixtures) but **changes
   the interpretation "destinations are independent of origins"**, which
   needs the author's decision.

## Built and measured (2026-11-04)

Implemented in `src/cs238_robotaxis/demand/` (feature
[demand-sampler](../../features/demand-sampler/status.md)); fitted in about
2.5 minutes on 4 CPUs.

- **Fit:** all 981 TAZs fall inside a district; 1,730,810 daily car trips.
  Origin-dependent destination weights reproduce each period's district
  matrix exactly; the origin mixtures' district shares are within 1.2-1.7%
  (total variation) of their targets. 64 mixture components (see the open
  question below).
- **One sampled evaluation day** (seed `eval/0`, 45 s to sample):
  1,732,576 trips; 12.10% of them at 7-9 a.m. and 13.51% at 4:30-6:30 p.m.
  (targets 12.06% and 13.38%); district flows within 1.3-2.5% (total
  variation) of each period's target; 25.9% of trips stay in their district,
  against 9.2% if destinations were independent of origins. Median
  straight-line trip 2.9 km; 3.7% of trips under 500 m.

## Open questions (nobody has decided)

- **Number of mixture components.** 64, the largest candidate tried. The
  held-out log-likelihood per point keeps rising: -18.33 (8), -18.24 (16),
  -18.20 (32), -18.16 (64), -18.13 (128), -18.11 (256), by less each
  doubling. The mixtures approximate a zone-by-zone density with sharp zone
  edges, which is why the score never levels off.

- The interpolation mechanism above.
- **Decision 4 as built puts the busiest hours just before the PM peak**
  (found 2026-11-05, raised with the author). NHTS starts 18.6% of car
  trips in 7-9 a.m. and 17.6% in 4:30-6:30 p.m.; rescaling only those
  windows down to the CMP shares (12.1%, 13.4%) scales every other
  half-hour up by 1.169. The day then peaks at 3-4 p.m. (9.92% of trips,
  171,670 per hour) and 2-3 p.m. (8.62%), well above the AM peak hours
  (6.14%, 5.97%) and the PM window itself (6.8-6.9% per hour), which
  contradicts the counts the windows came from. The full-day H run
  (2026-11-05) congested from midday on this profile and was stopped at
  1 p.m. with 78,647 vehicles on the road
  (`data/diagnostics/full_day_H_stopped/progress.log`).
- Whether to request the CMP counters' raw hourly data from the SFCTA. It
  is collected but not published, and would replace decision 4 with a
  true 24-hour all-vehicle profile on SF streets.
- An all-traffic time-of-day profile to replace or check proposal 4.
- The data are 2015 (trip matrix) and 2016 (ride-hail). Whether to scale
  to today's totals, and with what.
- Very short trips: 3.7% of sampled trips are under 500 m in a straight
  line; a minimum trip length is still open in the demand model.
- Licence terms of the SFCTA data are not stated on either page
  (`licensing/`).
