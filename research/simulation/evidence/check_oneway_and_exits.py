"""Check one-way handling and count junction arrivals with a single sensible exit (scratch).

A "sensible" exit is any outgoing segment except an immediate U-turn back to
the junction the vehicle came from (agent's working definition).
"""
import sys, collections
import osmnx as ox
G = ox.load_graphml(sys.argv[1])
oneway = [(u, v) for u, v, d in G.edges(data=True) if str(d.get("oneway")) == "True"]
rev = sum(G.has_edge(v, u) and any(str(dd.get("oneway")) != "True" or True for dd in G[v][u].values()
          if dd.get("osmid") == G[u][v][0].get("osmid")) for u, v in oneway)
print(f"one-way segments: {len(oneway)}; of those with a reverse segment on the same OSM way: {rev}")
hist = collections.Counter()
for u, v, k in G.edges(keys=True):          # arriving at junction v from u
    exits = [w for _, w in G.out_edges(v) if w != u]
    hist[min(len(exits), 4)] += 1
total = sum(hist.values())
for n in sorted(hist):
    label = f"{n}" if n < 4 else "4+"
    print(f"arrivals with {label} sensible exits: {hist[n]/total:.3f}")
