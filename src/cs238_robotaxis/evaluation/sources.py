"""Pinned reference data for evaluation (rules: network/sources.py)."""

from cs238_robotaxis.network.sources import PinnedFile

_CMP2025 = "https://www.sfcta.org/sites/default/files/2025-12/SFCTA_CMP2025_"

CMP_SEGMENTS = PinnedFile(
    name="cmp_segments_master.json",
    url=(
        "https://api.sfcta.org/api/cmp_segments_master"
        "?select=geometry,cmp_segid,cmp_name,cmp_from,cmp_to,direction,length"
    ),
    sha256="a855c408a429fe86fb3c4a1b293fb75a1173f45d2b7c01c8d69c766cb4bca9a3",
    pinned_on="2026-11-05",
    note="SFCTA CMP segments (245), as drawn on cmp.sfcta.org; polylines run "
    "from the segment's 'to' end to its 'from' end.",
)
CMP_SPEEDS_2015 = PinnedFile(
    name="cmp_auto_speeds_2015.json",
    url=(
        "https://api.sfcta.org/api/cmp_autotransit"
        "?select=cmp_segid,year,period,auto_speed&year=eq.2015"
    ),
    sha256="1bf2d78a13e077b3dfed613bf83bcfa562fe2c3225adb4f8d2632b749fc2a87d",
    pinned_on="2026-11-05",
    note="SFCTA CMP measured auto speeds (mph), 2015, AM and PM peaks.",
)
CMP_SPEEDS_2025_AM = PinnedFile(
    name="cmp2025_AttA1-1_CMP_Segments_Average_Speeds_AM_Peak.csv",
    url=f"{_CMP2025}AttA1-1_CMP_Segments_Average_Speeds_AM_Peak.csv",
    sha256="eb543205bbbf17ec19056f190be3a5c3fbb87f9646c192cd475abf2d710df5d0",
    pinned_on="2026-11-05",
    note="CMP 2025 report, attachment A1-1: AM peak speeds per segment, 1991-2025.",
)
CMP_SPEEDS_2025_PM = PinnedFile(
    name="cmp2025_AttA1-2_CMP_Segments_Average_Speeds_PM_Peak.csv",
    url=f"{_CMP2025}AttA1-2_CMP_Segments_Average_Speeds_PM_Peak.csv",
    sha256="2a58fdfa2d1387e84e6a4af5e3a22d0da6c1bbbcb1754c3a393443a7174eace3",
    pinned_on="2026-11-05",
    note="CMP 2025 report, attachment A1-2: PM peak speeds per segment, 1991-2025.",
)

ALL_INPUTS = (CMP_SEGMENTS, CMP_SPEEDS_2015, CMP_SPEEDS_2025_AM, CMP_SPEEDS_2025_PM)
