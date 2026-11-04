"""Pinned input data for the demand fit (see network/sources.py for the rules)."""

from cs238_robotaxis.network.sources import PinnedFile

_SFCTA = "https://www.sfcta.org/sites/default/files"

TRIP_PATTERNS = PinnedFile(
    name="connectsf_trippattern.json",
    url="https://api.sfcta.org/api/connectsf_trippattern",
    sha256="90172536c2019e4ebc1fbea12017da602729b09ef000e6b7a215ee500392c5f3",
    pinned_on="2026-11-04",
    note="SFCTA ConnectSF Trip Patterns (SF model, 2015 and 2050).",
)
DISTRICTS = PinnedFile(
    name="connectsf_dist15.json",
    url="https://api.sfcta.org/api/csf_dist15",
    sha256="ab0ef7a2c48a80a371819dfb0bf873a6d595cf2dd74aba27ebb3911f670dd6bc",
    pinned_on="2026-11-04",
    note="SFCTA ConnectSF district polygons (12 SF districts, 3 outside).",
)
TNC_TAZ = PinnedFile(
    name="trip_stats_taz_0.csv",
    url=f"{_SFCTA}/2019-06/trip_stats_taz_0.csv",
    sha256="95121cdb18ab2f026e3506df7d427cc3fc33d908d92d433a8a436da3e654e344",
    pinned_on="2026-11-04",
    note="SFCTA TNCs Today: pickups and drop-offs per TAZ, day and hour (2016).",
)
TAZ_SHAPES = PinnedFile(
    name="TAZ981.zip",
    url=f"{_SFCTA}/2019-06/TAZ981.zip",
    sha256="cc139891e09e39498051149ff867eeeef9d85bd12b27f3065f5a8ee12904847f",
    pinned_on="2026-11-04",
    note="SFCTA 981 travel analysis zones, shapefile (CA State Plane III, feet).",
)
CMP_DAILY = PinnedFile(
    name="cmp2025_midblock_daily.csv",
    url=f"{_SFCTA}/2025-12/SFCTA_CMP2025_Fig4-27_Mid-Block_Mid-week_ADT.csv",
    sha256="818236e63b6a6544ae01e626f54287e95898fd1888182a503c7521972b418ffa",
    pinned_on="2026-11-04",
    note="SFCTA CMP 2025, mid-block mid-week daily totals.",
)
CMP_PEAKS = PinnedFile(
    name="cmp2025_midblock_peaks.csv",
    url=(
        f"{_SFCTA}/2025-12/"
        "SFCTA_CMP2025_Fig4-28_Mid-Block_Mid-week_Average_AM-PM_Peak_Traffic_Counts.csv"
    ),
    sha256="c9613e36f123fbb00c74c659d06ea400fa025f62c847c5ba01758338062402e9",
    pinned_on="2026-11-04",
    note="SFCTA CMP 2025, mid-block mid-week AM and PM peak totals.",
)
NHTS_2017 = PinnedFile(
    name="nhts2017_csv.zip",
    url="https://nhts.ornl.gov/assets/2016/download/csv.zip",
    sha256="4f1917d9470fbf351c325ee9fe7d4cdbf71715775d0e0c974ca57861b4d8704d",
    pinned_on="2026-11-04",
    note="2017 National Household Travel Survey public CSVs.",
)

ALL_INPUTS = (
    TRIP_PATTERNS,
    DISTRICTS,
    TNC_TAZ,
    TAZ_SHAPES,
    CMP_DAILY,
    CMP_PEAKS,
    NHTS_2017,
)
