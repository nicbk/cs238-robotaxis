# Road network build

## What it does

A one-time, cached build of the simulation network as arrays: the SF
drive graph from the pinned BBBike OSM extract, with freeways removed;
SFMTA signals attached to junctions within about 30 m; SFMTA speed limits
matched by geometry, 25 mph elsewhere; lane counts from OSM, one per
direction elsewhere; per-movement turn structure; the Geary/19th Ave
twin tunnels with six portal ramps; and the six depots snapped to
junctions. Saved with a cache key, so it is built once.

## Why

Every other component reads this network. It has to match the decided
sources and the measured counts before anything is simulated on it.
