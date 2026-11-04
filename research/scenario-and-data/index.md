# Scenario and data

The concrete world the simulator runs: where the tunnels go, where the
depots are, how many robotaxis there are, how the demand mixtures are fitted
to real data, and the fixed signal timing plans. Status: **research started
(2026-11-04). Nothing is decided yet.** The order was accepted by the author
(2026-11-03; see [../next-steps.md](../next-steps.md)).

## Documents

- [tunnel-layout.md](./tunnel-layout.md): tunnel routes, how a tunnel is
  modelled, and its entry and exit points. *Corridor, speed, headway and
  portals decided (2026-11-04); representation still proposed.*
- [depots.md](./depots.md): number, locations and capacity of depots.
  *Proposal, awaiting the author.*
- [fleet-size.md](./fleet-size.md): how many robotaxis, and what share of
  trips they can serve. *Proposal, awaiting the author.*
- Fitting the demand mixtures and the total demand rate: not started.
- Fixed signal timing plans: not started.

## Data sources found so far

These may also serve [evaluation](../index.md) (calibration and reference
travel speeds).

- **SFCTA Congestion Management Program 2025**
  ([final report, Dec. 2025](https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP_Report_2025_FINAL_2025-12-16.pdf)).
  It has measured auto speeds per CMP segment for the AM peak (7–9 a.m.)
  and PM peak (4:30–6:30 p.m.), from INRIX data, with an interactive map at
  [cmp.sfcta.org](https://cmp.sfcta.org). Network averages in 2025: arterial
  16.1 mph (AM) and 14.7 mph (PM); freeway 32.7 mph (AM) and 23.9 mph (PM)
  (Table 4-1). It also has weekday turning-movement counts at 14
  intersections (Table A3-1) and mid-block counts at 29 locations
  (Attachment A3-1, CSV).
