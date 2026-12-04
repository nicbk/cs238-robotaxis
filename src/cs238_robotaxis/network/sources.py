"""Pinned input data for the network build, downloaded once and verified.

Every input is a file with a recorded SHA-256. A download that does not match
fails loudly instead of silently building on different data: live datasets
(DataSF, the city boundary) change over time, and changing them is a
deliberate re-pin, recorded here with its date.

Files are kept in `data/raw/` (git-ignored). Sources are listed in
research/sources.md.
"""

import urllib.request
from dataclasses import dataclass
from pathlib import Path

from cs238_robotaxis.records.cache_key import REPO_ROOT, file_sha256

RAW_DATA_DIR = REPO_ROOT / "data" / "raw"

USER_AGENT = "cs238-robotaxis-research"
"""Generic client name: sfcta.org and Nominatim refuse Python's default."""


@dataclass(frozen=True)
class PinnedFile:
    """One input file: where it comes from and what its bytes must hash to."""

    name: str
    url: str
    sha256: str
    pinned_on: str
    note: str


OSM_EXTRACT = PinnedFile(
    name="SanFrancisco.osm.gz",
    url="https://download.bbbike.org/osm/bbbike/SanFrancisco/SanFrancisco.osm.gz",
    sha256="adf13b0a70df1c2d0134bf305a52d7589f0e8cd2d9ef3a06646102e60346c7ef",
    pinned_on="2026-12-04",
    note="BBBike extract of 2026-11-01, md5 758f95471996d3a67f8f5d7c9751f8ed.",
)

CITY_BOUNDARY = PinnedFile(
    name="sf_boundary_nominatim.geojson",
    url=(
        "https://nominatim.openstreetmap.org/search?q=San+Francisco,+California,+USA"
        "&format=geojson&polygon_geojson=1&limit=1"
    ),
    sha256="f9acf31825143a2250e1829719b4250181b0e8465283a9ebf7d03f98a80685d8",
    pinned_on="2026-12-04",
    note="OSM relation 111968 (City and County of San Francisco), via Nominatim.",
)

SFMTA_SIGNALS = PinnedFile(
    name="sfmta_signals_ybh5-27n2.json",
    url="https://data.sf.gov/resource/ybh5-27n2.json?$limit=5000",
    sha256="2dec551a93e89b1204e128f7d85bb1a0f02501cb87090d62a09814ce009a39f9",
    pinned_on="2026-11-04",
    note="SFMTA traffic signal inventory, 1,507 rows. PDDL.",
)

SFMTA_SPEED_LIMITS = PinnedFile(
    name="sfmta_speed_limits_3t7b-gebn.json",
    url="https://data.sf.gov/resource/3t7b-gebn.json?$limit=50000",
    sha256="b3fce8ef0d476c07727337c4ed522b17a2a870a92f905a411e90f4ef52571e9f",
    pinned_on="2026-12-04",
    note="SFMTA speed limits per street segment, 16,083 rows. PDDL.",
)

SFMTA_STOP_SIGNS = PinnedFile(
    name="sfmta_stop_signs_4542-gpa3.json",
    url="https://data.sf.gov/resource/4542-gpa3.json?$limit=50000",
    sha256="6b4a2faa3e77d7baba116900b5e37c1397bf4f1fa295716bce44bffae45b7155",
    pinned_on="2026-12-04",
    note="SFMTA stop signs, 11,179 rows. PDDL.",
)

ALL_INPUTS = (
    OSM_EXTRACT,
    CITY_BOUNDARY,
    SFMTA_SIGNALS,
    SFMTA_SPEED_LIMITS,
    SFMTA_STOP_SIGNS,
)


class ChecksumMismatchError(RuntimeError):
    """A downloaded or cached input does not match its pinned SHA-256."""


# Re-pinned 2026-12-04: the container holding the 2026-11-04 copies was
# replaced, and BBBike (republished 2026-11-29), Nominatim and two SFMTA
# datasets now serve different files. Every setup compared on 2026-12-04 is
# rebuilt from these copies (research/learning-methods/dispatch-experiment-a.md).
def fetch(pinned: PinnedFile, directory: Path = RAW_DATA_DIR) -> Path:
    """Return the local path of a pinned input, downloading it if absent.

    Raises:
        ChecksumMismatchError: if the file's SHA-256 differs from the pin.
    """
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / pinned.name
    if not path.exists():
        request = urllib.request.Request(pinned.url, headers={"User-Agent": USER_AGENT})
        partial = path.with_suffix(path.suffix + ".partial")
        with urllib.request.urlopen(request) as response, partial.open("wb") as out:
            while chunk := response.read(1 << 24):
                out.write(chunk)
        partial.rename(path)
    actual = file_sha256(path)
    if actual != pinned.sha256:
        raise ChecksumMismatchError(
            f"{path} has SHA-256 {actual}, but {pinned.name} is pinned to "
            f"{pinned.sha256} (pinned {pinned.pinned_on}). If the source changed "
            "on purpose, re-pin it in network/sources.py and record why."
        )
    return path
