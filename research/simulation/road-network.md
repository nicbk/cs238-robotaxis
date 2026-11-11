# Road network and signals

Where the San Francisco road graph, traffic signals, and speed limits come
from. Status: **sources confirmed by the author (2026-11-03):** OSM (via
BBBike) for the road graph, and SFMTA for signals and speed limits. The
processing details below are still the agent's proposals. Scripts and inputs are in
[evidence/](./evidence/README.md).

## Road graph: OpenStreetMap

- **Source.** The BBBike San Francisco extract of OpenStreetMap
  ([download page](https://download.bbbike.org/osm/bbbike/SanFrancisco/)).
  It is a bounding box (lon −122.54 to −122.32, lat 37.54 to 37.93), clipped
  to the city boundary from Nominatim. The extract is regenerated
  regularly, so the project keeps its own pinned copy with its checksum
  (see the evidence README). The Overpass API, which OSMnx normally
  downloads from, kept resetting connections from this session, which is
  why the extract is used.
- **Licence.** OpenStreetMap data is under the Open Database License
  (ODbL). Using it requires attribution ("© OpenStreetMap contributors"),
  and a derived database that is published must be shared under the
  ODbL. Licensing is not yet researched in depth (`licensing/`).
- **Processing.** Load the extract with OSMnx 2.1.1 and keep OSMnx's "drive"
  road types (public drivable streets, no service roads). Clip to the city
  polygon, keep the largest strongly connected component, and simplify so
  that nodes are junctions and dead ends.

| Measurement (2026-11-03) | Value |
|---|---|
| Junctions (graph nodes) | 10,048 |
| Directed road segments (graph edges) | 27,749 |
| Total directed length | 3,157 km |
| Median segment length | 94 m |
| Mean out-degree (roads leaving a junction) | 2.76 |
| Segments with an OSM speed limit (`maxspeed`) | 26% |
| Segments with an OSM lane count | 40% |
| One-way segments | 19% |

Building the graph took about 6.5 minutes and several GB of RAM on 4 CPUs.
It is a one-time step, and the result is cached.

## Traffic signals: SFMTA inventory, not OpenStreetMap

- **SFMTA inventory**
  ([DataSF ybh5-27n2](https://data.sfgov.org/d/ybh5-27n2), updated
  quarterly, Public Domain Dedication and License). It has 1,507 rows. Of
  those, 1,290 are type `SIGNAL`, and 15 more are operating signals
  maintained by Caltrans or a contractor. The rest are beacons, speed signs,
  and pending or future signals.
- **OSM coverage**, measured against the 1,305 operating signals:

| Check | Within 30 m | Within 50 m |
|---|---|---|
| SFMTA signals with an OSM signal junction nearby | 84.2% | 85.1% |
| SFMTA signals with any graph junction nearby | 95.9% | 97.3% |
| OSM signal junctions with an SFMTA signal nearby | 94.5% | 97.1% |

  OSM has 1,633 signal junctions, more than the 1,305 real signals, because
  a divided-road intersection is several graph junctions. OSM is also
  missing about 15% of signals.
- **Proposal:** take signal locations from the SFMTA inventory, and attach
  each signal to the graph junctions within about 30 m. A signal with no
  junction nearby (about 4%) is reported and checked by hand, not silently
  dropped.
- **Signal timing.** Neither source gives cycle lengths or phase splits.
  The SFMTA publishes per-intersection signal timing diagrams
  ([Signal Inventory Diagrams](https://sfmta.com/SignalDiagrams)), but not
  as a dataset. ~~Proposal: one fixed plan for every signal (two phases, a
  60–90 s cycle), stated as an assumption.~~ Replaced (2026-11-04) by
  [../scenario-and-data/signal-timing.md](../scenario-and-data/signal-timing.md).

## Speed limits

- OSM gives a speed limit on only 26% of segments.
- **SFMTA speed limits per street segment**
  ([DataSF 3t7b-gebn](https://data.sfgov.org/d/3t7b-gebn), 16,083 rows,
  Public Domain Dedication and License). It is keyed by the city's street
  identifier (`cnn`), not by OSM ids, so it has to be matched by geometry.
- **Proposal:** use SFMTA speed limits where a segment matches, and 25 mph
  elsewhere. That is California's default limit in business and residence
  districts under Vehicle Code §22352, unless a local authority sets
  another ([public.law](https://california.public.law/codes/vehicle_code_section_22352);
  a secondary source, so the current statute text was not checked). The
  matching rate must be measured, not assumed.

## One-way streets

The author requires one-way directions to be followed (2026-11-03). OSMnx
encodes them in the graph's direction: a one-way street has a segment only
in its legal direction, so a vehicle cannot turn into it the wrong way.
Measured: of 5,333 one-way segments, 30 pairs have a segment in both
directions on the same OSM way, both flagged one-way. Examples are 12th
Avenue, Funston Avenue, and the Entrada Court loop. These are to be
inspected when the network is built, and a test should assert that no
vehicle traverses a one-way segment against its direction.

## Decided by the author (2026-11-04)

1. **One lane in each direction unless OSM gives a lane count** ("yes we
   can default to one lane each way unless labeled"). Not built yet.
2. **Freeways are excluded for now** ("we can exclude for now"). Not built
   yet. *Agent's interpretation (awaiting the author):* drop OSM
   `motorway` and `motorway_link` segments (US-101 north of the Central
   Freeway, I-80 and the Bay Bridge approaches, I-280, the Central
   Freeway). Surface streets that carry a highway number stay, because
   they are city streets with signals: Van Ness Ave and Lombard St
   (US-101) and 19th Ave (SR-1). The graph is then cut back to its largest
   strongly connected part, and how many junctions that drops is measured
   and reported.
3. **Tunnels** are decided in
   [../scenario-and-data/tunnel-layout.md](../scenario-and-data/tunnel-layout.md).

4. **Divided intersections become one junction** (author, 2026-11-05:
   "we do the all way stops fix and the option A fix", option A of the
   gridlock diagnosis in [queue-simulator.md](./queue-simulator.md)).
   Implemented in `network/consolidate.py` with OSMnx 2.1.1
   `consolidate_intersections` (rebuild the graph, keep dead ends), called
   from `network/build.py` before lanes, speed limits, signals and stop
   signs are attached. Segment headings are measured before merging, so the
   short piece added to reach the merged junction does not change turn
   classes or stop-sign matching.
5. **An untagged stretch takes the lane count of its street** (author,
   2026-11-06: "Yes fix these three"; replaces decision 1's "one lane
   unless OSM gives a count" for stretches of a street that is tagged
   elsewhere). The S1 diagnosis found downtown streets switching between 1
   and 3 or more lanes. A segment without lane tags takes the count of the
   nearest tagged segment of the same street: segments that share a
   junction, share a name, and are both one-way or both two-way; nearest
   in such steps, ties to the smaller count. A street with no tag anywhere
   keeps one lane. Implemented in `network/lanes.py` (`assign_lanes`),
   tested in `tests/network/test_lanes.py`. Measured on the rebuilt
   network (2026-11-11): 9,453 segments from their own tags, 2,762 from
   their street, 11,464 with the default. Most remaining one-lane stretches
   downtown are tagged so: Folsom Street's, for example, are two-way parts
   tagged one lane each way.
6. **Every portal is signalled** (author, same words). A portal junction
   with no signal of its own joins the nearest already attached SFMTA
   signal within 50 m (agent's distance, awaiting review); the city-wide
   30 m rule is unchanged. Only Geary at Kearny needed it: its junction is
   36.2 m from the "03RD ST & GEARY" signal, which sits on the
   neighbouring junction of the same five-way Market Street intersection.
   It was a two-way stop with stopped exit ramps before. Implemented in
   `network/build.py`, checked by the city test of portal control.

## Agent's interpretations (awaiting the author)

- **Merge distance 30 m** (`junction_merge_distance_m`; OSMnx tolerance
  15 m, a buffer radius per junction, as in the OSMnx example notebook).
  It covers 97% of the inner segments of divided intersections (median
  13 m, 95th percentile 28 m). Measured on 2026-11-05:
  - 9,754 junctions and 27,144 segments become 7,769 and 23,679, with
    1,280 merged junctions. Most clusters are 16 m across (median), but
    chains of close junctions merge too: 31 are wider than 60 m, the
    widest 106 m (complex intersections such as Market/Octavia).
  - Inner segments of a divided intersection fall from 1,269 to 26, all
    longer than 30 m.
  - Signals attached: 1,242 (1,247 before). Stop-controlled junctions:
    1,863 all-way and 1,937 two-way (1,866 and 2,242 before; fewer
    junctions). Stop signs matching no approach: 524 (452 before).
  - The graph stays strongly connected.

## Open questions (nobody has decided)

- None remaining from this document's original list.

## Built (2026-11-04)

Implemented in `src/cs238_robotaxis/network/` (feature
[road-network-build](../../features/road-network-build/status.md)), with the
measured results in that feature's status. Since 2026-11-05 close junctions
are merged (decision 4), giving 7,769 junctions and 23,679 segments. Before
that: 9,754 junctions and 27,144 segments without freeways (10,048 and 27,749 with them, as on
2026-11-03); 1,247 signals attached; speed limits matched on 96.9% of
segments; one-way directions checked stretch by stretch with no violation.
Choices made while building it that nobody decided are listed in
`src/cs238_robotaxis/network/config.py` and the feature status.
