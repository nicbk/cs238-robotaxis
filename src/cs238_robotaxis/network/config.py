"""Settings for the network build, as one frozen dataclass.

Every value that shapes the network is here, so it enters the cache key
(research/experiment-tracking/index.md, item 1). Each field says whether it is
a decision (with its research document) or a choice awaiting review.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Site:
    """A place snapped to a surface junction of the graph.

    Found either where two streets meet, or, if `streets` is empty, at the
    junction nearest to (`lon`, `lat`). `streets` holds two groups of
    accepted OSM `name` values, matched exactly; a group lists the names one
    street goes by (for example Geary Street and Geary Boulevard).
    """

    name: str
    streets: tuple[tuple[str, ...], ...] = ()
    lon: float | None = None
    lat: float | None = None


GEARY = ("Geary Boulevard", "Geary Street")

# Tunnel portals, west/south to east/north order along the corridor.
# Decided by the author, 2026-11-04 (research/scenario-and-data/tunnel-layout.md,
# decision 3). The street names are the agent's encoding of those places.
PORTALS: tuple[Site, ...] = (
    Site("19th Ave at Holloway", streets=(("19th Avenue",), ("Holloway Avenue",))),
    Site("19th Ave at Noriega", streets=(("19th Avenue",), ("Noriega Street",))),
    Site("Geary at Park Presidio", streets=(GEARY, ("Park Presidio Boulevard",))),
    Site("Geary at Masonic", streets=(GEARY, ("Masonic Avenue",))),
    Site("Geary at Van Ness", streets=(GEARY, ("Van Ness Avenue",))),
    Site("Geary at Kearny (Market)", streets=(GEARY, ("Kearny Street",))),
)

# The loop experiment (author, 2026-12-04): the corridor closed into a loop by
# a return leg from 19th Ave at Holloway east under Ocean Ave, then north
# under Mission St back to Geary at Kearny, with side portals on the return
# leg at a spacing like the corridor's (about 1.5-3 km). In loop order the
# return portals follow Kearny: north end first, ending near Holloway.
# Places are the agent's choice, checked for spacing on the built network.
RETURN_PORTALS: tuple[Site, ...] = (
    Site("Mission at 16th St", streets=(("Mission Street",), ("16th Street",))),
    Site("Mission at 24th St", streets=(("Mission Street",), ("24th Street",))),
    Site("Mission at Ocean", streets=(("Mission Street",), ("Ocean Avenue",))),
    Site("Ocean at Geneva", streets=(("Ocean Avenue",), ("Geneva Avenue",))),
)
LOOP_PORTALS: tuple[Site, ...] = (*PORTALS, *RETURN_PORTALS)

# Six depots: two real Waymo sites and four hypothetical ones (author,
# 2026-11-04, research/scenario-and-data/depots.md, option B). The four
# hypothetical locations are the agent's choice, awaiting review.
DEPOTS: tuple[Site, ...] = (
    # 201 Toland St, from Nominatim on 2026-11-04 ("Waymo Depot, 201, Toland
    # Street").
    Site("Toland St (Bayview, real)", lon=-122.3967033, lat=37.7451928),
    # The exact address on 14th St is not known; 14th St at Folsom is the
    # agent's stand-in.
    Site("14th St (Mission, real)", streets=(("14th Street",), ("Folsom Street",))),
    Site("Richmond (hypothetical)", streets=(("Balboa Street",), ("25th Avenue",))),
    Site("Sunset (hypothetical)", streets=(("Taraval Street",), ("30th Avenue",))),
    Site("Marina (hypothetical)", streets=(("Lombard Street",), ("Fillmore Street",))),
    Site("Excelsior (hypothetical)", streets=(("Mission Street",), ("Geneva Avenue",))),
)


@dataclass(frozen=True)
class NetworkBuildConfig:
    """Everything that shapes the built network."""

    # OSM highway types kept: OSMnx's "drive" types without `motorway` and
    # `motorway_link` (author, 2026-11-04: freeways excluded;
    # research/simulation/road-network.md, decision 2 and its interpretation).
    drive_highway_types: tuple[str, ...] = (
        "trunk",
        "trunk_link",
        "primary",
        "primary_link",
        "secondary",
        "secondary_link",
        "tertiary",
        "tertiary_link",
        "unclassified",
        "residential",
        "living_street",
        "road",
    )
    # Junctions closer than this are merged into one (author, 2026-11-05:
    # divided intersections become one junction; research/simulation/
    # road-network.md, decision 4). 30 m covers 97% of the inner segments of
    # divided intersections (median 13 m). Agent's choice, awaiting review.
    junction_merge_distance_m: float = 30.0
    # One lane per direction unless OSM gives a count (author, 2026-11-04).
    default_lanes_per_direction: int = 1
    # 25 mph where SFMTA gives no limit: California's default in business and
    # residence districts (research/simulation/road-network.md).
    default_speed_limit_mph: float = 25.0
    # SFMTA speedlimit values meaning "no posted limit given": 0 (75% of
    # rows) and 99 (251 rows). Agent's reading, awaiting review.
    sfmta_no_limit_values: tuple[int, ...] = (0, 99)
    # Matching an OSM segment to an SFMTA speed-limit segment: SFMTA line
    # within this distance of the OSM segment's midpoint, and within this
    # angle of parallel. Agent's choice, awaiting review.
    speed_limit_match_distance_m: float = 15.0
    speed_limit_match_angle_deg: float = 30.0
    # SFMTA signal types that are operating signals (research/simulation/
    # road-network.md: 1,290 SIGNAL plus 15 Caltrans or contractor-maintained).
    signal_types: tuple[str, ...] = (
        "SIGNAL",
        "CALTRANS",
        "SIGNAL (CONTRACTOR MAINTAINED)",
        "CALTRANS (BY CONTRACTOR CONSORTIUM GLC)",
    )
    # Junctions within this radius of an SFMTA signal belong to it (proposal
    # in research/simulation/road-network.md).
    signal_attach_radius_m: float = 30.0
    # A portal junction with no signal joins the nearest attached signal within
    # this distance (author, 2026-11-06: "fix these three"; research/simulation/
    # road-network.md, decision 6). 50 m is the agent's choice: it reaches the
    # Kearny portal's signal, 36 m away, and no farther than the largest
    # merged intersections. Awaiting review.
    portal_signal_attach_radius_m: float = 50.0
    # Stop signs (author, 2026-11-04, research/scenario-and-data/
    # stop-control.md): a sign belongs to an incoming segment of a junction
    # within this radius whose final heading is within this angle of the
    # sign's direction. Agent's choices, awaiting review.
    stop_sign_attach_radius_m: float = 30.0
    stop_sign_max_angle_deg: float = 45.0
    # False builds the city without tunnels: the network of setups H and S0
    # (research/evaluation/comparisons.md). Portals are still snapped, for
    # reference, but no tunnel, ramp or tunnel junction is added.
    tunnels: bool = True
    # Close the tunnel into a loop (with `portals=LOOP_PORTALS`): the loop
    # experiment, author 2026-12-04 (network/tunnels.py).
    tunnel_loop: bool = False
    # Tunnels: 35 mph and a 1 s minimum headway (author, 2026-11-04,
    # research/scenario-and-data/tunnel-layout.md, decisions 2 and 4).
    tunnel_speed_limit_mph: float = 35.0
    tunnel_min_headway_s: float = 1.0
    # Ramps between a surface junction and the tunnel. Length and speed are
    # open questions in tunnel-layout.md; these are the agent's placeholders.
    ramp_length_m: float = 150.0
    ramp_speed_limit_mph: float = 25.0
    # Turn classes by change of heading at a junction. A change within
    # +-straight_max_deg is straight; beyond +-u_turn_min_deg, or a return to
    # the junction the vehicle came from, is a U-turn. Agent's choice.
    straight_max_deg: float = 30.0
    u_turn_min_deg: float = 150.0
    portals: tuple[Site, ...] = field(default=PORTALS)
    depots: tuple[Site, ...] = field(default=DEPOTS)


DEFAULT = NetworkBuildConfig()
"""The city with tunnels (setups S1 and L1)."""

NO_TUNNELS = NetworkBuildConfig(tunnels=False)
"""The city without tunnels (setups H, S0 and L0)."""
