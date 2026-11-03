"""Inspect one-way segments that also have a reverse segment on the same OSM way (scratch)."""
import sys, collections
import osmnx as ox
G = ox.load_graphml(sys.argv[1])
cases = []
for u, v, d in G.edges(data=True):
    if str(d.get("oneway")) != "True" or not G.has_edge(v, u):
        continue
    for dd in G[v][u].values():
        if dd.get("osmid") == d.get("osmid"):
            cases.append((d.get("osmid"), d.get("highway"), d.get("name"), str(dd.get("oneway")), round(d["length"]), round(dd["length"])))
print(len(cases), "segment pairs")
print(collections.Counter(c[3] for c in cases))
for c in cases[:8]: print(c)
