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
    sha256="d7bee3e87f292f056e753416f40577404228d1b6d0e1673fa2adf80d714b48c5",
    pinned_on="2026-11-04",
    note="BBBike extract of 2026-11-01, md5 758f95471996d3a67f8f5d7c9751f8ed.",
)

CITY_BOUNDARY = PinnedFile(
    name="sf_boundary_nominatim.geojson",
    url=(
        "https://nominatim.openstreetmap.org/search?q=San+Francisco,+California,+USA"
        "&format=geojson&polygon_geojson=1&limit=1"
    ),
    sha256="0c2c2d7baab9e3025bb62a496b8cf5ae5937c9e196489a9eaaa4877c632fbf8c",
    pinned_on="2026-11-04",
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
    sha256="d807ba2c592dd11edfb515b969588892da8561d14d2cddca512bc2f8cffaf37c",
    pinned_on="2026-11-04",
    note="SFMTA speed limits per street segment, 16,083 rows. PDDL.",
)

SFMTA_STOP_SIGNS = PinnedFile(
    name="sfmta_stop_signs_4542-gpa3.json",
    url="https://data.sf.gov/resource/4542-gpa3.json?$limit=50000",
    sha256="edbe7159149cb2cc59d5d045606938947c50f3ef92444e0d05a6c738f85fef32",
    pinned_on="2026-11-04",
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
