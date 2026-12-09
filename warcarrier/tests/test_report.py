import csv
import io
import json
import xml.etree.ElementTree as ET

import pytest

from warcarrier.model import AccessPoint, BtDevice, Survey
from warcarrier import report


@pytest.fixture
def survey(kismet_aps, kismet_bt):
    s = Survey()
    s.update(kismet_aps)
    s.update_bt(kismet_bt)
    return s


def _ap(**kw):
    base = dict(key="k", mac="AA:BB:CC:DD:EE:FF", ssid="Net", channel=6, freq_mhz=2437,
                band="2.4", signal=-50, crypt="WPA2 WPA2-PSK AES-CCMP", crypt_class="WPA2",
                manuf="Acme", first_seen=1000.0, last_seen=2000.0, clients=1, lat=-33.9, lon=18.4)
    base.update(kw)
    return AccessPoint(**base)


# ------------------------------------------------------------------ GeoJSON

def test_geojson_is_valid_and_lon_lat(survey):
    gj = report.to_geojson(survey.aps.values(), survey.bt.values())
    assert gj["type"] == "FeatureCollection"
    f = gj["features"][0]
    assert f["geometry"]["type"] == "Point"
    lon, lat = f["geometry"]["coordinates"]
    assert lon == pytest.approx(18.4233) and lat == pytest.approx(-33.918861)
    # every AP in the fixture carries a position
    kinds = [x["properties"]["kind"] for x in gj["features"]]
    assert kinds.count("wifi") == len(survey.aps)


def test_geojson_drops_devices_without_position():
    located, nowhere = _ap(mac="11:11:11:11:11:11"), _ap(mac="22:22:22:22:22:22", lat=None, lon=None)
    gj = report.to_geojson([located, nowhere])
    macs = [f["properties"]["bssid"] for f in gj["features"]]
    assert macs == ["11:11:11:11:11:11"]


def test_geojson_waypoints():
    gj = report.to_geojson(waypoints=[{"n": 1, "note": "gate", "lat": -33.9, "lon": 18.4, "alt": 25}])
    f = gj["features"][0]
    assert f["properties"]["kind"] == "waypoint" and f["properties"]["note"] == "gate"
    assert f["geometry"]["coordinates"] == [18.4, -33.9]


# ------------------------------------------------------------------ KML

def test_kml_parses_and_has_folders(survey):
    kml = report.to_kml(survey.aps.values(), survey.bt.values(),
                        waypoints=[{"n": 1, "note": "x", "lat": -33.9, "lon": 18.4}])
    root = ET.fromstring(kml)
    ns = {"k": "http://www.opengis.net/kml/2.2"}
    folders = [f.findtext("k:name", namespaces=ns) for f in root.iter("{http://www.opengis.net/kml/2.2}Folder")]
    assert folders == ["Access points", "Bluetooth", "Waypoints"]
    coords = root.find(".//k:Point/k:coordinates", ns).text
    assert coords.startswith("18.4233,-33.918861")  # lon,lat,alt


def test_kml_escapes_hostile_ssid():
    ap = _ap(ssid="<script>&evil")
    kml = report.to_kml([ap])
    assert "<script>" not in kml and "&lt;script&gt;" in kml
    ET.fromstring(kml)  # still well-formed


# ------------------------------------------------------------------ WiGLE

def test_wigle_header_and_rows(survey):
    out = report.to_wigle_csv(survey.aps.values(), survey.bt.values())
    lines = out.splitlines()
    assert lines[0].startswith("WigleWifi-1.6,appRelease=")
    rows = list(csv.DictReader(io.StringIO("\n".join(lines[1:]))))
    wifi = [r for r in rows if r["Type"] == "WIFI"]
    assert len(wifi) == len(survey.aps)
    r0 = wifi[0]
    assert r0["AuthMode"].startswith("[") and r0["AuthMode"].endswith("[ESS]")
    assert float(r0["CurrentLatitude"]) == pytest.approx(-33.918861)
    assert all(r["Type"] in ("BT", "BLE") for r in rows if r["Type"] != "WIFI")


def test_wigle_open_authmode():
    out = report.to_wigle_csv([_ap(crypt="Open", crypt_class="OPEN")])
    row = list(csv.DictReader(io.StringIO("\n".join(out.splitlines()[1:]))))[0]
    assert row["AuthMode"] == "[OPEN][ESS]"


# ------------------------------------------------------------------ map

def test_map_is_self_contained(survey):
    html = report.to_map_html(survey.aps.values(), survey.bt.values())
    assert html.startswith("<!DOCTYPE html>")
    assert "leaflet" in html.lower() and "L.map(" in html        # Leaflet inlined, not linked
    assert "http-equiv" not in html and "<link" not in html.lower()
    assert "openstreetmap.org" in html                           # OSM tiles, no API key
    start = html.index("const DATA = ") + len("const DATA = ")
    blob = html[start:html.index(";\n", start)]
    assert json.loads(blob)["features"]                          # embedded data is valid JSON


# ------------------------------------------------------------------ write_reports

def test_write_reports_all(tmp_path, survey):
    written, stats = report.write_reports(tmp_path, survey.aps.values(), survey.bt.values())
    names = sorted(p.name for p in written)
    assert names == ["report-map.html", "report-wifi.csv", "report.geojson", "report.kml"]
    assert all(p.exists() and p.stat().st_size > 0 for p in written)
    assert stats.aps == len(survey.aps) and stats.aps_located == len(survey.aps)
    json.loads((tmp_path / "report.geojson").read_text())


def test_write_reports_selected_formats(tmp_path, survey):
    written, _ = report.write_reports(tmp_path, survey.aps.values(), formats=["geojson"])
    assert [p.name for p in written] == ["report.geojson"]


def test_stats_count_unlocated(tmp_path):
    aps = [_ap(mac="1"), _ap(mac="2", lat=None, lon=None)]
    _, stats = report.write_reports(tmp_path, aps, formats=["geojson"])
    assert stats.aps == 2 and stats.aps_located == 1 and stats.unlocated == 1
