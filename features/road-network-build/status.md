# Road network build: status

**Complete (2026-11-04).** Commit and network cache key are in the last log entry.

## Log

- 2026-11-04: planned with the author.
- 2026-11-04: first full build, `data/network/dbedd17b.../`, in 80 s with a
  1 GB peak:
  - **Counts match the earlier measurement:** with freeways kept, 10,048
    junctions and 27,749 segments, exactly as on 2026-11-03. With freeways
    removed (decided), 9,754 junctions and 27,144 segments: 294 junctions
    and 605 segments dropped. Treasure Island drops out, because its only
    link is the Bay Bridge.
  - **Memory:** loading the whole BBBike extract into OSMnx peaked above
    14 GB and was killed. A streaming pre-filter to drivable ways gives the
    identical graph at 1 GB.
  - **Speed limits:** 6,140 segments take a posted SFMTA limit; 20,175
    match an SFMTA segment with no posted limit (25 mph); 829 match none
    (25 mph). 96.9% matched.
  - **Lanes per direction:** 1 on 23,099 segments, 2 on 2,895, 3+ on 1,150.
  - **Signals:** 1,247 of 1,305 operating SFMTA signals attached, to 2,015
    junctions; 58 unmatched (mostly mid-block and freeway-ramp signals),
    listed in `report.json`.
  - **Portals:** all six snapped by street names. Five are signalled. Geary
    at Kearny is not: the SFMTA signal for that five-way Market St
    intersection ("3rd St & Geary") is 36 m away, beyond the 30 m radius.
    A larger radius was tested (35-50 m) and barely changes attachment
    (1,247 to 1,260 signals) while growing groups, so 30 m is kept; this
    portal falls under the recorded rule "priority goes to the first
    signal downstream".
  - **Tunnel:** 7.9 miles per direction inside the city, 35 mph, 10 tunnel
    segments, 20 ramps.
  - **One-way:** 14 one-way OSM ways have segments in both directions; all
    are loops (the two segments follow different halves of the ring), so
    nothing runs against a one-way direction.
  - 42 default-tier tests pass.
- 2026-11-04: the author raised stop signs at unsignalled intersections.
  Proposed in research/scenario-and-data/stop-control.md; if accepted, the
  sign data are attached in this feature.
- 2026-11-04: stop signs accepted by the author and attached: 10,155 of
  11,174 located signs matched to an approach; 1,866 all-way and 2,243
  two-way stop junctions; 69 signs at signalled junctions ignored. The
  Geary at Kearny portal is a two-way stop, its exit ramps stopping. The
  author accepted the depot locations shown on the map.
- 2026-11-04: city-tier tests added and passing (7, in 22 s once cached):
  counts with and without freeways; no segment against a one-way direction,
  checked stretch by stretch against the OSM ways (the check finds all 12
  stretches of a deliberately injected wrong-way segment, so it can fail);
  tunnel flags, speed and length; portal control; signal and stop-sign
  attachment; and the cache returning without rebuilding. 46 default-tier
  tests pass. All acceptance criteria are met.
- 2026-11-04: completed at commit `b18b737`. Network built from that clean
  tree (package tree `da4a2026`): cache key
  `2ff000f15aebbdcae6d75682e47e53736106fe53d0af863c17b7d9b81b420636`,
  6.3 s with the parsed OSM graph cached.

## Change, 2026-11-05: close junctions merged

Divided intersections are now one junction (author's decision, from the
gridlock diagnosis; research/simulation/road-network.md, decision 4 and the
measurements under it). The network is 7,769 junctions and 23,679 segments.
The city tests check the new counts and that no inner segment shorter than
30 m remains.
