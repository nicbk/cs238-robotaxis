"""Compare OSM traffic-signal coverage with the SFMTA signal inventory (scratch)."""
import json, sys, math
import numpy as np
import osmnx as ox
from scipy.spatial import cKDTree

graph_path, signals_path = sys.argv[1], sys.argv[2]
G = ox.load_graphml(graph_path)
lat0 = 37.76
def xy(lon, lat):  # local equirectangular metres
    return np.array([(lon + 122.44) * 111320 * math.cos(math.radians(lat0)), (lat - lat0) * 110540])

junction_ids = list(G.nodes)
J = np.array([xy(G.nodes[n]["x"], G.nodes[n]["y"]) for n in junction_ids])
osm_sig = np.array([xy(G.nodes[n]["x"], G.nodes[n]["y"]) for n in junction_ids
                    if G.nodes[n].get("highway") == "traffic_signals"])
rows = json.load(open(signals_path))
keep = {"SIGNAL", "CALTRANS", "SIGNAL (CONTRACTOR MAINTAINED)", "CALTRANS (BY CONTRACTOR CONSORTIUM GLC)"}
sf = np.array([xy(*r["shape"]["coordinates"]) for r in rows if r.get("type") in keep and r.get("shape")])
print("SFMTA operating signals:", len(sf), " OSM signal junctions:", len(osm_sig))
t_osm, t_j = cKDTree(osm_sig), cKDTree(J)
for r in (30, 50):
    d, _ = t_osm.query(sf); dj, _ = t_j.query(sf)
    back, _ = cKDTree(sf).query(osm_sig)
    print(f"r={r} m: SFMTA signals with an OSM signal junction within r: {np.mean(d<=r):.3f}; "
          f"with any graph junction within r: {np.mean(dj<=r):.3f}; "
          f"OSM signal junctions with an SFMTA signal within r: {np.mean(back<=r):.3f}")
