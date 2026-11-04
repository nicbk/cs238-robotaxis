# Road network build: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- Built from the pinned extract (checksum verified) in one command; a
  second call returns the cached result without rebuilding.
- Before removing freeways, counts match the 2026-11-03 measurement:
  10,048 junctions and 27,749 directed segments. After removal, the
  number of junctions and segments dropped is reported.
- No segment can be traversed against a one-way direction (test).
- Tunnel and ramp segments are flagged robotaxi-only; tunnel segments have
  35 mph and a 1 s headway capacity; no signals inside tunnels.
- Every SFMTA signal is attached, or listed as unmatched for a hand check;
  the share matched by speed limit is measured and reported.
- A map of the network with signals, tunnels, portals and depots is
  produced for the author to look at.
