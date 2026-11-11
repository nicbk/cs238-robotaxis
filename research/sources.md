# Sources register

Every external source the research relies on, in one place, for the
author's status update and final report. Each entry says what the source
is, what the project uses it for, how it was read, and which document cites
it, so a claim can be traced back to the document and then to the source.

**Keeping it current.** Any document that cites a new source adds it here
in the same change. The *First recorded* date is the date the link first
appeared in this repository (from `git log`); use it as the access date.

**How it was read**
- *Original*: the document or data was opened and read, or measured with a
  script in an `evidence/` folder.
- *Search summary*: only a search engine's summary was seen. The citing
  document says so next to the claim. Check the original before quoting it
  in graded writing.
- *Not opened*: cited by another source; the original could not be fetched.

## Course

| Source | Used for | Read | Cited in | First recorded |
|---|---|---|---|---|
| AA228/CS238 final project page, Stanford, [aa228.stanford.edu/final-project](https://aa228.stanford.edu/final-project/) | Requirements, rubric, deadlines | Original | [course-requirements.md](./course-requirements.md), [compute-infrastructure/](./compute-infrastructure/index.md) | 2026-11-03 |

## San Francisco data: road network, signals, speed limits

| Source | Used for | Read | Licence | Cited in | First recorded |
|---|---|---|---|---|---|
| OpenStreetMap, BBBike San Francisco extract, [download page](https://download.bbbike.org/osm/bbbike/SanFrancisco/) and [file](https://download.bbbike.org/osm/bbbike/SanFrancisco/SanFrancisco.osm.gz) | Road graph | Original (measured; checksum in [simulation/evidence/](./simulation/evidence/README.md)) | ODbL; attribution "© OpenStreetMap contributors" | [simulation/road-network.md](./simulation/road-network.md) | 2026-11-03 |
| SFMTA traffic signal inventory, DataSF [ybh5-27n2](https://data.sfgov.org/d/ybh5-27n2) ([API](https://data.sfgov.org/resource/ybh5-27n2.json?$limit=5000)). DataSF moved to data.sf.gov in 2026; the old links redirect, and the code uses the new domain | Signal locations | Original (measured) | PDDL | [simulation/road-network.md](./simulation/road-network.md) | 2026-11-03 |
| SFMTA speed limits per street segment, DataSF [3t7b-gebn](https://data.sfgov.org/d/3t7b-gebn) | Speed limits | Original | PDDL | [simulation/road-network.md](./simulation/road-network.md) | 2026-11-03 |
| SFMTA Stop Signs, DataSF [4542-gpa3](https://data.sf.gov/d/4542-gpa3) | Stop-controlled intersections (11,179 signs at 4,110 intersections); attached in the network build | Original (measured; pinned in `network/sources.py`) | PDDL | [scenario-and-data/stop-control.md](./scenario-and-data/stop-control.md) | 2026-11-04 |
| NCHRP rural highway reliability guide (HCM 7 methods), [chapter 13](https://nap.nationalacademies.org/read/27895/chapter/13) | All-way stop base headways 3.9–7.0 s | Search summary | — | [stop-control.md](./scenario-and-data/stop-control.md) | 2026-11-04 |
| SWOV record of a 2002 TRB study on all-way stop capacity, [page](https://swov.nl/en/publicatie/total-capacities-all-way-stop-controlled-intersections-validation-and-comparison-highway) | All-way stop total capacity 1,450–2,000 veh/h | Search summary | — | [stop-control.md](./scenario-and-data/stop-control.md) | 2026-11-04 |
| HCS two-way stop report (Ohio DOT appendix), [PDF](https://ftp.dot.state.oh.us/PUB/Districts/D08/Programmatics/2026-January/WAR-42%20(PID%20124588)/Safety%20Study%20Appendices/Appendix%20E%20-%20HCS%20Capacity%20Software%20Output.pdf) | HCM base critical and follow-up headways | Search summary | — | [stop-control.md](./scenario-and-data/stop-control.md) | 2026-11-04 |
| SFMTA Signal Inventory Diagrams, [sfmta.com/SignalDiagrams](https://sfmta.com/SignalDiagrams) | Signal timing is not published; timing cards only by public records request | Original (page) | Not stated | [simulation/road-network.md](./simulation/road-network.md), [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-03 |
| California Vehicle Code §22352 via [public.law](https://california.public.law/codes/vehicle_code_section_22352) | 25 mph default speed limit | Secondary; statute text not checked | — | [simulation/road-network.md](./simulation/road-network.md) | 2026-11-03 |

## San Francisco data: demand and traffic

| Source | Used for | Read | Licence | Cited in | First recorded |
|---|---|---|---|---|---|
| SFCTA, ConnectSF Trip Patterns, 2015 base year and 2050 forecast, [site](https://connectsf-trippatterns.sfcta.org/), [API](https://api.sfcta.org/api/connectsf_trippattern) | Daily trips between 12 SF districts by mode: 1.73M car trips/day; origin–destination matrix | Original (measured, [evidence](./scenario-and-data/evidence/README.md)) | Not stated | [scenario-and-data/demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-04 |
| SFCTA, *TNCs Today* (data Nov–Dec 2016), [page](https://www.sfcta.org/projects/tncs-today), [TAZ CSV](https://www.sfcta.org/sites/default/files/2019-06/trip_stats_taz_0.csv) | Ride-hail pickups and drop-offs per zone and hour (spatial densities); 5,700 vehicles at peak (fleet size) | Original (measured) | Not stated | [demand-fit.md](./scenario-and-data/demand-fit.md), [fleet-size.md](./scenario-and-data/fleet-size.md), [simulation/vehicle-load-estimate.md](./simulation/vehicle-load-estimate.md) | 2026-11-03 |
| SFCTA, *Congestion Management Program 2025* final report, Dec. 2025, [PDF](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP_Report_2025_FINAL_2025-12-16.pdf), [interactive map](https://cmp.sfcta.org) | Intersection counts (corridor choice); network speeds | Original | Not stated | [scenario-and-data/index.md](./scenario-and-data/index.md), [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| SFCTA CMP segment geometry and measured speeds API, [segments](https://api.sfcta.org/api/cmp_segments_master?select=geometry,cmp_segid,cmp_name,cmp_from,cmp_to,direction,length), [speeds](https://api.sfcta.org/api/cmp_autotransit?select=cmp_segid,year,period,auto_speed&year=eq.2015) (the data behind cmp.sfcta.org) | Speed check of simulated peaks against 2015 measurements | Original (pinned in `evaluation/sources.py`) | Not stated | feature full-day-cpu-run | 2026-11-05 |
| SFCTA, CMP 2025 data files: [mid-block daily](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-27_Mid-Block_Mid-week_ADT.csv), [mid-block peaks](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_Fig4-28_Mid-Block_Mid-week_Average_AM-PM_Peak_Traffic_Counts.csv), others under [2025-12/](https://www.sfcta.org/sites/default/files/2025-12/) | Peak shares of all-vehicle traffic (12.1% AM, 13.4% PM) | Original (measured) | Not stated | [demand-fit.md](./scenario-and-data/demand-fit.md), [evidence/](./scenario-and-data/evidence/README.md) | 2026-11-04 |
| SFCTA, *SF DTA Final Calibration and Validation Report*, [PDF](https://www.sfcta.org/sites/default/files/2019-03/SFDTAFinalCalibrationandValidationReport.pdf) | SF model's period boundaries | Original | Not stated | [demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-04 |
| SFCTA, CMP 2025 attachment A3-1, [average weekday traffic at mid-block count locations, 2015-2025 (CSV)](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_AttA3-1_Average_Weekday_Traffic_Volumes_at_Mid-block_Count_Locations.csv) | Checked for hourly volumes: AM peak, PM peak and daily per location only | Original, 2026-11-05 | Not stated | [scenario-and-data/demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-05 |
| SFCTA San Francisco Congestion Dashboard, [site](https://congestion.sfcta.org/), [hourly API view](https://api.sfcta.org/api/inrix_rt_hourly_exp_agg?fac_typ=eq.Arterial) | Hourly average arterial speeds (INRIX), January 2019 to September 2026; volumes are daily imputed only | Original, 2026-11-05 | Not stated | [scenario-and-data/demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-05 |
| SFMTA, *Traffic Count Data 1993-2015*, 2016, [PDF](https://www.sfmta.com/sites/default/files/reports/2016/SFMTA%20Traffic%20Count%20Data%201993-2015%20with%20cover%20sheet.pdf) | 24-hour counts with AM and PM peak volumes at SF locations | Original (text extracted), 2026-11-05 | Not stated | [scenario-and-data/demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-05 |
| Ohio DOT, *Hourly Percent by Vehicle Type, Urban Principal Arterial, weekday*, 2019-2021, [PDF (via Franklin County Engineer)](https://franklincountyengineer.org/wp-content/uploads/2016/04/Pages-from-HourlyPercentbyVehicleTypebyFCWeekday-ODOT-2019-2021.pdf) | Measured hourly shape of weekday traffic on urban arterials (not SF) | Original, 2026-11-05 | Not stated | [scenario-and-data/demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-05 |
| U.S. DOT FHWA, *2017 National Household Travel Survey*, [public CSVs](https://nhts.ornl.gov/assets/2016/download/csv.zip), [codebook v1.2](https://nhts.ornl.gov/assets/codebook_v1.2.pdf) | Weekday car-trip start times, Bay Area households (time-of-day shape) | Original (measured) | U.S. government data | [demand-fit.md](./scenario-and-data/demand-fit.md), [evidence/](./scenario-and-data/evidence/README.md) | 2026-11-04 |
| SFMTA, mode-share survey with SF model totals, [download](https://sfmta.com/media/31192/download) | Earlier estimate of ~2M vehicle trips/day | Search summary (sfmta.com could not be fetched then) | — | [simulation/vehicle-load-estimate.md](./simulation/vehicle-load-estimate.md) | 2026-11-03 |
| Caltrans, *Peak hour definitions: K and D factors*, [PDF](https://dot.ca.gov/-/media/dot-media/programs/traffic-operations/documents/census/peak-hour/f0017710-peak-hour-definitions-k-and-d-factors.pdf); [Wikipedia, K factor](https://en.wikipedia.org/wiki/K_factor_(traffic_engineering)) | Peak-hour share in the vehicle-load estimate | Search summary | — | [simulation/vehicle-load-estimate.md](./simulation/vehicle-load-estimate.md) | 2026-11-03 |
| SF Examiner on TomTom 2023 rush-hour data, [article](https://www.sfexaminer.com/news/transit/san-francisco-rush-hour-traffic-was-among-us-worst-in-2023/article_534dcc2e-afec-11ee-a172-3779fa574951.html) | Trip duration in the vehicle-load estimate | Search summary | — | [simulation/vehicle-load-estimate.md](./simulation/vehicle-load-estimate.md) | 2026-11-03 |
| SFCTA, SF travel analysis zones (981 TAZs) [shapefile](https://www.sfcta.org/sites/default/files/2019-06/TAZ981.zip) and ConnectSF district polygons [API](https://api.sfcta.org/api/csf_dist15) | Geometry for the ride-hail zones and the 12 districts in the demand fit | Original (pinned in `demand/sources.py`) | Not stated | [evidence/](./scenario-and-data/evidence/README.md), [evaluation/metrics.md](./evaluation/metrics.md) | 2026-11-04 |
| U.S. Census Bureau, LEHD LODES 8.4, [directory](https://lehd.ces.census.gov/data/lodes/LODES8/) | Home-to-work flows; found, not used yet | Original (file listing only) | U.S. government data | [demand-fit.md](./scenario-and-data/demand-fit.md) | 2026-11-04 |

## Traffic signals

| Source | Used for | Read | Cited in | First recorded |
|---|---|---|---|---|
| Olea, R. (SFMTA City Traffic Engineer), "Signal Timing and Pedestrians: San Francisco", NACTO Designing Cities, 2013-10-28, [slides](https://nacto.org/wp-content/uploads/OleaRicardo_DesigningCitiesPHX.pdf) | ~1,200 signals, 80% fixed-time, 60 s downtown cycles, 60 s / 26 s example | Original (text extracted) | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |
| Pangilinan, C. and Carnarius, K. (SFMTA), "Traffic Signal Timing for Optimal Transit Progression in Downtown San Francisco", 2011, [paper](https://nacto.org/wp-content/uploads/1-2_Pangilinan-Carnarius_Traffic-Signal-Timing-for-Optimal-Transit-Progression-in-Downtown-San-Francisco_2011.pdf) | 60 s cycle and 22–36 s greens on Geary | Original (text extracted) | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |
| FHWA, *Traffic Signal Timing Manual* (FHWA-HOP-08-024), 2008, [chapter 3](https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter3.htm) | Planning cycle lengths, 1,800 veh/h/lane saturation flow, 4 s lost time | Original (via a fetch tool's summary) | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |
| SFMTA, transit signal priority workshop material (Feb. 2023), [download](https://sfmta.com/media/34264/download) | TSP at ~450 intersections; 8% travel-time cut on Lombard/Richardson; side-street wait 46 s → 87 s in a pilot | Search summary | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |
| Mobycon, presentation for the Toronto Transit Commission, 2026, [PDF](https://www.toronto.ca/legdocs/mmis/2026/ttc/bgrd/backgroundfile-264729.pdf) | Maximum green extensions: Montreal 5 s, Rotterdam 20 s, Toronto 30 s | Search summary | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |
| California Senate committee analysis of [AB 612](https://www.leginfo.ca.gov/pub/13-14/bill/asm/ab_0601-0650/ab_612_cfa_20130620_115005_sen_comm.html) (2013); [Caltrans CTCDC report on minimum yellow](https://dot.ca.gov/-/media/dot-media/programs/safety-programs/documents/ctcdc/20180218/20180218-ctcdc-item-18-08-report-min-yellow-light-interval-timing-v3-a11y.pdf) | CA MUTCD yellow times (3.0 s at 25 mph) | Search summary | [signal-timing.md](./scenario-and-data/signal-timing.md) | 2026-11-04 |

## Tunnels, fleet and depots

| Source | Used for | Read | Cited in | First recorded |
|---|---|---|---|---|
| SFCTA, *Geary/19th Ave Subway and Regional Connections Study, Strategic Case*, final report 2026-06-23, [PDF](https://www.sfcta.org/sites/default/files/2026-06/SFCTA_Geary-19th_Subway_and_Regional_Connections_Study_Final_Report_2026-06-23.pdf) | Tunnel corridor, length, number of stations | Original | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| SFCTA, Resolution 26-64 adopting the study, [PDF](https://www.sfcta.org/sites/default/files/2026-07/R26-64%20Geary-19th%20Ave%20Subway%20and%20Regional%20Connections%20Study.pdf) | Adoption of the corridor | Search summary | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| TechCrunch, "Early data shows Elon Musk's Las Vegas Loop not yet up to speed", 2021-11-12, [article](https://techcrunch.com/2021/11/12/early-data-from-elon-musks-las-vegas-loop-shows-a-slower-yet-popular-service/) | 1–2 s observed headway, 6 s safety assumption, throughput | Original (via a fetch tool's summary of the article) | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| Wikipedia, *Vegas Loop*, [article](https://en.wikipedia.org/wiki/Vegas_Loop) | 35 mph operating speed, one lane | Search summary | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| NewsChannel 5 Nashville, Music City Loop route map, [article](https://www.newschannel5.com/news/music-city-loop-map-reveals-proposed-tunnel-route-from-nashville-airport-to-state-capitol-amid-transit-plan-concerns) | Twin one-way tunnels, robotaxi-only | Search summary | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| WSMV, Tennessee governor approves Music City Loop lease, 2026-02-25, [article](https://www.wsmv.com/2026/02/25/tn-governor-approves-lease-permit-underground-tesla-tunnel-project-connecting-downtown-nashville-bna/) | Same | Search summary | [tunnel-layout.md](./scenario-and-data/tunnel-layout.md) | 2026-11-04 |
| SF Examiner, "Waymo finally admits there are way more robotaxis in SF now", [article](https://www.sfexaminer.com/news/transit/waymo-finally-admits-there-are-way-more-robotaxis-in-sf-now/article_9c1d1d93-276a-4644-858a-3c29bc25b407.html) | Waymo Bay Area fleet (>800) | Search summary | [fleet-size.md](./scenario-and-data/fleet-size.md) | 2026-11-04 |
| Understanding AI, "Waymo's investments in San Francisco may be paying off", [article](https://www.understandingai.org/p/waymos-investments-in-san-francisco) | Toland St depot, chargers | Original (via a fetch tool's summary) | [depots.md](./scenario-and-data/depots.md) | 2026-11-04 |
| SF Standard, Waymo maintenance lot, 2023-10-06, [article](https://sfstandard.com/2023/10/06/san-francisco-waymo-robotaxi-maintenance-parking-lot/) | 14th St facility | Search summary | [depots.md](./scenario-and-data/depots.md) | 2026-11-04 |

The author's proposal PDF in [../high-level-research/](../high-level-research/DESIGN.md)
has its own references (Boring Company, Nashville Business Journal, SFCTA
Central Subway, and others); they are the author's and are not repeated
here.

## Simulation and methods literature

| Source | Used for | Read | Cited in | First recorded |
|---|---|---|---|---|
| Seo, T., "UXsim: An open source macroscopic and mesoscopic traffic simulator in Python — a technical overview", 2023, [arXiv:2309.17114](https://arxiv.org/pdf/2309.17114); [code](https://github.com/toruseo/UXsim) | Simulator engine choice and benchmark; reference for the simulator's agreement test (`tests/simulation/test_uxsim_reference.py`) | See citing doc | [simulation/simulator-engine.md](./simulation/simulator-engine.md), [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-03 |
| He, B. Y. et al., "A validated multi-agent simulation test bed to evaluate congestion pricing policies on population segments by time-of-day in New York City", 2020, [arXiv:2008.04762](https://arxiv.org/pdf/2008.04762) | Simulator options | See citing doc | [simulation/index.md](./simulation/index.md) | 2026-11-03 |
| Fu, J. et al., "A Restless Bandit Model for Dynamic Ride Matching with Reneging Travelers", 2021, [arXiv:2111.12431](https://arxiv.org/pdf/2111.12431) | Fixed-patience human baseline | See citing doc | [simulation/model-design.md](./simulation/model-design.md) | 2026-11-03 |
| Li, Y. et al., "Repositioning, Ride-matching, and Abandonment in On-demand Ride-hailing Platforms: A Mean Field Game Approach", 2025, [arXiv:2504.02346](https://arxiv.org/pdf/2504.02346) | Same | See citing doc | [simulation/model-design.md](./simulation/model-design.md) | 2026-11-03 |
| Prédhumeau, M. et al., "Agent-Based Modelling of Older Adult Needs for Autonomous Mobility-on-Demand: A Case Study in Winnipeg, Canada", 2024, [arXiv:2410.11416](https://arxiv.org/pdf/2410.11416) | Population sampling share | See citing doc | [compute-infrastructure/](./compute-infrastructure/index.md) | 2026-11-03 |
| Foerster, J. et al., "Stabilising Experience Replay for Deep Multi-Agent Reinforcement Learning", ICML 2017, [arXiv:1702.08887](https://arxiv.org/abs/1702.08887) | Training schedule | See citing doc | [learning-methods/training-schedule.md](./learning-methods/training-schedule.md) | 2026-11-03 |
| Mnih, V. et al., "Human-level control through deep reinforcement learning", Nature 2015, [article](https://www.nature.com/articles/nature14236) | Training schedule | See citing doc | [learning-methods/training-schedule.md](./learning-methods/training-schedule.md) | 2026-11-03 |
| Queue-model approach to urban traffic control, [academia.edu](https://www.academia.edu/15190590/Simulation_of_Urban_Traffic_Control_A_Queue_Model_Approach) | Per-movement queues | See citing doc | [simulation/model-design.md](./simulation/model-design.md) | 2026-11-03 |
| MATSim: [signals API](https://matsim.org/apidocs/signals/12.0/org/matsim/contrib/signals/package-summary.html), [DRT API](https://matsim.org/apidocs/drt/12.0/), [FAQ on sample scaling](https://github-wiki-see.page/m/matsim-org/matsim-code-examples/wiki/faq-48955430), [MUM 2025 abstract](https://matsim.org/conferences/mum2025/abstracts/MUM25_paper_30.pdf) | Signal model, demand-responsive transport, sampling | See citing docs | [simulation/](./simulation/index.md), [compute-infrastructure/](./compute-infrastructure/index.md) | 2026-11-03 |
| MATSim QSim stuck time: [QSimConfigGroup source](https://matsim.org/doxygen/_q_sim_config_group_8java_source.html) (default 10 s), [Sioux Falls output config](https://svn.vsp.tu-berlin.de/repos/public-svn/matsim/scenarios/countries/us/sioux-falls/output/output_config.xml) (documents 30 s), [MUM 2025 presentation](https://matsim.org/conferences/mum2025/presentations/mersini.pdf) | Gridlock remedy option (stuck-time rule) | Search snippets, 2026-11-05; version of each not confirmed | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-05 |
| SUMO documentation, [Intersections: junction blocking and keep-clear](https://sumo.dlr.de/docs/Simulation/Intersections.html), [Why vehicles are teleporting](https://sumo.dlr.de/docs/Simulation/Why_Vehicles_are_teleporting.html) | Gridlock handling in another simulator: keep-clear rule, ignoring a junction blocker after waiting, teleport time (default 300 s) | Search snippets, 2026-11-11 | EPL-2.0 (documentation) | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-11 |
| Saprykin, A., Chokani, N., Abhari, R. S., "Gridlock resolution in a GPU-accelerated traffic queue model", *Procedia Computer Science* 170 (2020) 681-687, [doi:10.1016/j.procs.2020.03.171](https://doi.org/10.1016/j.procs.2020.03.171) | Gridlock is typical of spatial queue models; three resolution strategies with similar final outcomes | Abstract only (Semantic Scholar API, 2026-11-11); full text returned 403 | CC BY-NC-ND | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-11 |
| Çolak, S., Schneider, C. M., Wang, P., González, M. C., "On the role of spatial dynamics and topology on network flows", 2015, [arXiv:1501.01275](https://arxiv.org/abs/1501.01275) | Definition: gridlock is every element of a cycle full; studied on the San Francisco road network | Original (text extracted), 2026-11-11 | arXiv | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-11 |
| Horni, A., Axhausen, K. W., "Gridlock Modeling with MATSim", STRC 2014, [PDF](https://www.strc.ch/2014/Horni_Axhausen.pdf) | MATSim's intersection modelling is its weakest point for gridlock | Search snippet, 2026-11-11 | Not stated | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-11 |
| OSMnx intersection consolidation: [example notebook v2.0.2](https://nbviewer.org/github/gboeing/osmnx-examples/blob/v2.0.2/notebooks/04-simplify-graph-consolidate-nodes.ipynb) (`consolidate_intersections(G_proj, rebuild_graph=True, tolerance=15, dead_ends=False)`), [Boeing, "What's new with OSMnx", 2020](https://geoffboeing.com/2020/06/whats-new-with-osmnx/) | Option for divided-intersection boxes | Search snippets, 2026-11-05; the 2.1.1 API not yet checked | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-05 |
| NCHRP 08-135 guidebook, [HCM all-way stop-controlled intersection methodology](https://nchrp-08-135.github.io/Guidebook/HCMawsc.html) | Departure headways are per lane on each approach | Read 2026-11-05 (fetched page summary) | [simulation/queue-simulator.md](./simulation/queue-simulator.md) | 2026-11-05 |
| TU Berlin VSP: [computing speed](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/kn-old/book/html/node66.html), [mixed traffic working paper](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2015/15-15/2016-02-25_mixedTrafficHoles_submitted_tgf.pdf), [Bischoff & Maciejewski](https://svn.vsp.tu-berlin.de/repos/public-svn/publications/vspwp/2016/16-04/ANT_submitted_Bischoff_Maciejewski.pdf) | Simulation speed, model options | See citing docs | [simulation/](./simulation/index.md) | 2026-11-03 |
| SUMO, Blokpoel 2014 presentation, [PDF](https://eclipse.dev/sumo/documents/2014/Presentation_Interface%20between%20proprietary%20controllers%20and%20SUMO_RobbinBlokpoel.pdf); METS-R [performance notes](https://umnilab.github.io/METS-R_doc/performance.html) | Per-vehicle simulation speed | Search summary | [simulation/vehicle-load-estimate.md](./simulation/vehicle-load-estimate.md) | 2026-11-03 |
| DeepMind mctx, [code](https://github.com/google-deepmind/mctx) | Tree search library option | See citing doc | [simulation/simulator-engine.md](./simulation/simulator-engine.md) | 2026-11-03 |

## Evaluation and statistics

| Source | Used for | Read | Cited in | First recorded |
|---|---|---|---|---|
| Henderson, P. et al., "Deep Reinforcement Learning that Matters", AAAI 2018, [arXiv:1709.06560](https://arxiv.org/pdf/1709.06560) | Seed variance in deep RL | Search summary | [evaluation/days-seeds-and-statistics.md](./evaluation/days-seeds-and-statistics.md) | 2026-11-04 |
| Colas, C. et al., "How Many Random Seeds? Statistical Power Analysis in Deep Reinforcement Learning Experiments", 2018, [arXiv:1806.08295](https://arxiv.org/abs/1806.08295) | Number of seeds | Search summary | same | 2026-11-04 |
| Agarwal, R. et al., "Deep Reinforcement Learning at the Edge of the Statistical Precipice", NeurIPS 2021, [arXiv:2108.13264](https://arxiv.org/abs/2108.13264); `rliable` library | Stratified bootstrap intervals with 3–10 runs | Abstract and library docs | same | 2026-11-04 |
| Georgia Tech ISyE 6644, "Comparing Systems" module, [PDF](https://www2.isye.gatech.edu/~sman/courses/6644/Module10-ComparingSystems-201128.pdf); [Wikipedia, Variance reduction](https://en.wikipedia.org/wiki/Variance_reduction) | Common random numbers, paired intervals | Search summary | same | 2026-11-04 |
| SFCTA, CMP 2025 per-segment speeds, [AM](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_AttA1-1_CMP_Segments_Average_Speeds_AM_Peak.csv), [PM](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_AttA1-2_CMP_Segments_Average_Speeds_PM_Peak.csv) | Reference check of simulated speeds (per segment, every CMP year 1991–2025) | Original (headers checked; values not yet analysed) | [evaluation/metrics.md](./evaluation/metrics.md) | 2026-11-04 |

## Compute and tooling

| Source | Used for | Cited in | First recorded |
|---|---|---|---|
| [McCormick, Colab GPUs and pricing](https://mccormickml.com/2024/04/23/colab-gpus-features-and-pricing/); [NC State Colab Pro page](https://software.ncsu.edu/google-colab-pro-colab-pro); [FarmShare docs](https://docs.farmshare.stanford.edu) | Compute budget and rates | [compute-infrastructure/](./compute-infrastructure/index.md) | 2026-11-03 |
| [Colab Enterprise runtimes](https://docs.cloud.google.com/colab/docs/runtimes); [colabtools issue 2568](https://github.com/googlecolab/colabtools/issues/2568); [Revolgy](https://www.revolgy.com/insights/blog/introducing-google-workspace-colab-pro-and-pro-subscriptions); [pasqualepillitteri.it](https://pasqualepillitteri.it/de/news/17597/colab-google-ai-plaene) | Runtime limits, hard stop, background execution | [coding-conventions/](./coding-conventions/index.md), [experiment-tracking/](./experiment-tracking/index.md) | 2026-11-03 |
| [tyro](https://pypi.org/project/tyro/); [jaxtyping](https://pypi.org/project/jaxtyping/) | Config CLI, tensor shape annotations | [experiment-tracking/](./experiment-tracking/index.md), [coding-conventions/](./coding-conventions/index.md) | 2026-11-03 |
| [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/); [MADR](https://adr.github.io/madr/); [Nygard, Cognitect](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions); [Diátaxis](https://diataxis.fr/) | Project conventions | [project-management-conventions/](./project-management-conventions/index.md), [documentation-conventions/](./documentation-conventions/index.md) | 2026-11-03 |

## Checked and not used (negative results)

Recorded so they are not searched again.

| Source | Finding | Checked |
|---|---|---|
| FHWA TMAS continuous-count data, 2024 station list, [page](https://www.fhwa.dot.gov/policyinformation/tables/tmasdata/) | No station in San Francisco; the 8 Bay Area stations are freeways or rural roads | 2026-11-04 |
| DataSF catalog search ("traffic count", "traffic volume") | No hourly vehicle-count dataset for SF | 2026-11-04 |
| Caltrans PeMS | Needs an account; freeways only | 2026-11-04 |
| MTC Bay Area Travel Study 2023, [dashboard](https://bats2019-2023.mtcanalytics.org/) | Trip-level microdata download not found | 2026-11-04 |
| MTC Travel Model One, [repository](https://github.com/BayAreaMetro/travel-model-one) | Zone-level trip tables not found as a download | 2026-11-04 |
