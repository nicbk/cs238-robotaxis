"""Build the San Francisco drivable road graph from a BBBike OSM extract.

Scratch exploration script (not project code). Reports the graph size and
traffic-signal count used by the simulator-building research.
"""
import gzip, sys, time, json
import osmnx as ox
import networkx as nx

osm_gz, out_dir = sys.argv[1], sys.argv[2]

# Drivable highway types, following OSMnx's "drive" network filter
# (public drivable streets, excluding service roads, tracks and paths).
DRIVE = {"motorway","motorway_link","trunk","trunk_link","primary","primary_link",
         "secondary","secondary_link","tertiary","tertiary_link","unclassified",
         "residential","living_street","road"}

t0 = time.time()
boundary = ox.geocode_to_gdf("San Francisco, California, USA")
poly = boundary.geometry.iloc[0]
print("boundary from Nominatim:", boundary[["display_name"]].iloc[0].tolist(), f"{time.time()-t0:.1f}s")

xml_path = out_dir + "/SanFrancisco.osm"
with gzip.open(osm_gz, "rb") as src, open(xml_path, "wb") as dst:
    while chunk := src.read(1 << 24):
        dst.write(chunk)
print(f"decompressed {time.time()-t0:.1f}s")

G = ox.graph_from_xml(xml_path, simplify=False, retain_all=True)
print("raw graph", G.number_of_nodes(), G.number_of_edges(), f"{time.time()-t0:.1f}s")

def is_drive(h):
    hs = h if isinstance(h, list) else [h]
    return any(x in DRIVE for x in hs)
drop = [(u,v,k) for u,v,k,d in G.edges(keys=True, data=True) if not is_drive(d.get("highway"))]
G.remove_edges_from(drop)
G.remove_nodes_from([n for n in list(G.nodes) if G.degree(n) == 0])
G = ox.truncate.truncate_graph_polygon(G, poly, truncate_by_edge=True)
G = ox.truncate.largest_component(G, strongly=True)

signal_nodes_raw = [n for n,d in G.nodes(data=True) if d.get("highway") == "traffic_signals"]
Gs = ox.simplify_graph(G)
print(f"simplified {time.time()-t0:.1f}s")
signals_in_simplified = [n for n,d in Gs.nodes(data=True) if d.get("highway") == "traffic_signals"]

lengths = [d["length"] for _,_,d in Gs.edges(data=True)]
deg = [Gs.out_degree(n) for n in Gs.nodes]
speeds = [d.get("maxspeed") for _,_,d in Gs.edges(data=True)]
lanes = [d.get("lanes") for _,_,d in Gs.edges(data=True)]
oneway = [d.get("oneway") for _,_,d in Gs.edges(data=True)]
stats = {
  "junctions_simplified": Gs.number_of_nodes(),
  "directed_segments_simplified": Gs.number_of_edges(),
  "total_directed_km": round(sum(lengths)/1000, 1),
  "median_segment_m": round(sorted(lengths)[len(lengths)//2], 1),
  "mean_out_degree": round(sum(deg)/len(deg), 2),
  "osm_traffic_signal_nodes_on_drive_graph": len(signal_nodes_raw),
  "signal_nodes_kept_as_junctions_after_simplify": len(signals_in_simplified),
  "share_segments_with_maxspeed": round(sum(s is not None for s in speeds)/len(speeds), 3),
  "share_segments_with_lanes": round(sum(s is not None for s in lanes)/len(lanes), 3),
  "share_oneway": round(sum(bool(o) for o in oneway)/len(oneway), 3),
}
print(json.dumps(stats, indent=1))
ox.save_graphml(Gs, out_dir + "/sf_drive_simplified.graphml")
json.dump(stats, open(out_dir + "/sf_drive_stats.json","w"), indent=1)
print(f"done {time.time()-t0:.1f}s")
