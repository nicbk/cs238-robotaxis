"""Time UXsim on the San Francisco drive graph (scratch benchmark).

Usage: bench_uxsim.py GRAPHML DELTAN CPP(0/1) SIM_SECONDS VEH_PER_HOUR SEED
Demand: uniform random origin/destination junction pairs (a stand-in, not the
project's demand model). Speeds: OSM maxspeed where present, else 25 mph.
"""
import sys, time, random, re, resource
import osmnx as ox
import uxsim

graph, deltan, cpp, sim_s, vph, seed = sys.argv[1], int(sys.argv[2]), bool(int(sys.argv[3])), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
t0 = time.time()
G = ox.load_graphml(graph)
W = uxsim.World(name="", deltan=deltan, tmax=sim_s + 3600, print_mode=0, save_mode=0, show_mode=0,
                random_seed=seed, cpp=cpp, duo_update_time=float(sys.argv[7]) if len(sys.argv) > 7 else 600)
for n, d in G.nodes(data=True):
    W.addNode(str(n), d["x"], d["y"])
MPH = 0.44704
def speed(d):
    m = re.search(r"\d+", str(d.get("maxspeed", "")))
    return int(m.group()) * MPH if m else 25 * MPH
def lanes(d):
    m = re.search(r"\d+", str(d.get("lanes", "")))
    return max(1, int(m.group())) if m else 1
for i, (u, v, k, d) in enumerate(G.edges(keys=True, data=True)):
    W.addLink(f"l{i}", str(u), str(v), length=max(d["length"], 5.0), free_flow_speed=speed(d),
              number_of_lanes=lanes(d))
rng = random.Random(seed)
nodes = [str(n) for n in G.nodes]
n_veh = int(vph * sim_s / 3600)
for _ in range(n_veh // deltan):
    o, dst = rng.sample(nodes, 2)
    W.addVehicle(o, dst, rng.uniform(0, sim_s))
t_build = time.time() - t0
t1 = time.time()
W.exec_simulation(until_t=sim_s)
t_sim = time.time() - t1
print(f"deltan={deltan} cpp={cpp} sim_s={sim_s:.0f} vehicles={n_veh} build={t_build:.1f}s "
      f"sim={t_sim:.1f}s realtime_factor={sim_s/t_sim:.1f}x "
      f"maxrss={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.2f}GB")
