import xml.etree.ElementTree as ET
from pathlib import Path

from cs238_robotaxis.network.osm_graph import filter_osm_xml

TINY_OSM = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6">
  <node id="1" lat="37.0" lon="-122.0"/>
  <node id="2" lat="37.001" lon="-122.0"/>
  <node id="3" lat="37.002" lon="-122.0"/>
  <node id="4" lat="37.003" lon="-122.0"/>
  <way id="10"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way>
  <way id="11"><nd ref="2"/><nd ref="3"/><tag k="highway" v="footway"/></way>
  <way id="12"><nd ref="3"/><nd ref="4"/><tag k="highway" v="motorway"/></way>
  <relation id="20"><member type="way" ref="10" role=""/></relation>
</osm>
"""


def test_filter_keeps_only_kept_ways_and_their_nodes(tmp_path: Path) -> None:
    source = tmp_path / "in.osm"
    target = tmp_path / "out.osm"
    source.write_text(TINY_OSM)
    filter_osm_xml(source, target, {"residential", "primary"})
    root = ET.parse(target).getroot()
    assert [w.attrib["id"] for w in root.iter("way")] == ["10"]
    assert sorted(n.attrib["id"] for n in root.iter("node")) == ["1", "2"]
    assert not list(root.iter("relation"))
