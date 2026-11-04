# Fixed signal timing plans

How every traffic signal in the simulation is timed. Status: **proposal by
the agent (2026-11-04), awaiting the author.** Nothing here is decided.

Binding context:
- signals gate queue outflow on fixed timing plans, not learned ones
  ([../simulation/model-design.md](../simulation/model-design.md),
  interpretation "Traffic lights gate queue outflow on fixed timing
  plans");
- signal locations come from the SFMTA inventory
  ([../simulation/road-network.md](../simulation/road-network.md)), which
  has no timing. That document's placeholder (two phases, a 60–90 s cycle)
  is replaced by this one.

## Evidence

- **Real SF timing is not public as data.** The SFMTA's signal inventory
  diagrams page says they "are not the official source for traffic signal
  timing; you may submit a public records request for traffic signal
  timing cards"
  ([SFMTA](https://www.sfmta.com/SignalDiagrams), read 2026-11-04).
- **SF practice** (Ricardo Olea, SFMTA City Traffic Engineer, "Signal
  Timing and Pedestrians: San Francisco", NACTO Designing Cities,
  2013-10-28, [slides](https://nacto.org/wp-content/uploads/OleaRicardo_DesigningCitiesPHX.pdf)):
  - about 1,200 signals (slide 3);
  - "Downtown San Francisco: 60 Second Cycle Lengths" (slide 11); complex
    intersections, cross sections and phasing take longer cycles
    (slides 12–14);
  - "80% fixed" time, used downtown, in commercial areas and in the
    coordinated network; 20% push-button or actuated, for light rail,
    state roads, isolated and mid-block signals (slide 39);
  - an example of a 60 s cycle with a 26 s green, used to show what a
    4 s leading pedestrian interval costs (slide 26);
  - pedestrian clearance at 3.5 ft/s, the 2009 MUTCD value (slide 15).
- **Geary, downtown** (Pangilinan and Carnarius, SFMTA, "Traffic Signal
  Timing for Optimal Transit Progression in Downtown San Francisco", 2011,
  [paper](https://nacto.org/wp-content/uploads/1-2_Pangilinan-Carnarius_Traffic-Signal-Timing-for-Optimal-Transit-Progression-in-Downtown-San-Francisco_2011.pdf)):
  "the cycle length fixed at 60-seconds for this part of the city's
  network"; Geary's green interval varies from 22 to 36 seconds; offsets
  are timed as a progression along the one-way street.
- **General guidance** (FHWA, *Traffic Signal Timing Manual*, 2008,
  [chapter 3](https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter3.htm);
  superseded by NCHRP Report 812, 2015, not read here):
  - planning cycle lengths (Table 3-4): 60 s with permissive left turns on
    both streets, 90 s with protected left turns on one street, 120 s on
    both;
  - saturation flow commonly 1,500–2,000 passenger cars per hour per lane,
    1,900 ideal (citing the HCM), and **1,800 vehicles per hour per lane,
    about 2 s of green per vehicle, as a planning approximation**
    (section 3.4.3);
  - total lost time per phase 4 s, the HCM default (section 3.3.3).
- **Yellow time:** the California MUTCD gives 3.0 s at posted speeds up to
  25 mph, rising to 5.8 s at 65 mph (from a 2013 Senate committee analysis
  of [AB 612](https://www.leginfo.ca.gov/pub/13-14/bill/asm/ab_0601-0650/ab_612_cfa_20130620_115005_sen_comm.html);
  search summary, Table 4D-102 itself not read). Since 2014 the speed used
  may be the 85th-percentile speed
  ([Caltrans CTCDC report](https://dot.ca.gov/-/media/dot-media/programs/safety-programs/documents/ctcdc/20180218/20180218-ctcdc-item-18-08-report-min-yellow-light-interval-timing-v3-a11y.pdf);
  search summary).

## Agent's proposals (awaiting the author's confirmation)

1. **Every signal is fixed-time**, including the 20% that are actuated in
   reality. Without detector data, actuation cannot be calibrated, and a
   fixed plan keeps runs comparable.
2. **One cycle length, 60 s, at every signal**: SF's downtown value, and
   the FHWA planning value for permissive left turns. Longer cycles at
   complex intersections are left out, because which intersections have
   protected left turns is not known.
3. **Two phases per signal**, one per crossing street. At junctions with
   three or more than four approaches, approaches are paired into the two
   phases by direction (roughly opposite approaches share a phase).
   Left turns are permitted in their street's phase; there are no
   protected-turn or pedestrian-only phases.
4. **Green split in proportion to the two streets' lane counts**, with each
   phase's green kept within 22–36 s (the range measured on Geary), and
   4 s of lost time per phase covering yellow, all-red and start-up. For
   example, two equal streets get 30 s each, 26 s of it effective green,
   which matches the SFMTA's own 60 s / 26 s example. Lane counts default
   as in [../simulation/road-network.md](../simulation/road-network.md),
   which leaves that default open.
5. **Saturation flow 1,800 vehicles per hour per lane** during effective
   green (FHWA planning value). This is the queue-outflow rate at a
   signal. It also answers the open question in
   [tunnel-layout.md](./tunnel-layout.md): one tunnel lane at 1 s headway
   (3,600 per hour) carries twice a surface lane at saturation, before
   counting the surface lane's red time.
6. **Offsets drawn at random**, uniformly in [0, 60) s per signal, once per
   scenario, from a generator of its own derived from the scenario seed
   (AGENTS.md, "An order you did not choose"). Real downtown signals are
   coordinated into green waves, so random offsets make surface traffic
   somewhat slower than it is; but no offsets are published, and choosing
   a coordination plan would be a design of its own.
7. **Tunnel portals.** A ramp that joins a signalled surface junction is
   released in the phase of the corridor street it runs alongside (Geary
   or 19th Ave). A ramp at an unsignalled junction merges freely.

## Open questions (nobody has decided)

- All of the above.
- Whether to request real timing cards for the corridor's signals through
  a public records request (slow, but would replace proposals 2–4 and 6
  where it matters most).
- Whether to check the simulated speeds against the CMP's measured AM and
  PM segment speeds (an evaluation question: [../index.md](../index.md)).
