"""Turn a survey into files you can keep, share or upload: GeoJSON, KML, WiGLE CSV and a map.

Everything here is a pure transform from the model objects to text (or a dict), so it is easy
to test and has no dependency on a live Kismet. `write_reports()` is the one function that
touches the disk.

  report.geojson   RFC 7946 FeatureCollection, one Point per positioned device
  report.kml       the same for Google Earth / Maps, foldered and coloured by security
  report-wifi.csv  WiGLE 1.6 upload format (Wi-Fi and Bluetooth rows)
  map.html         self-contained offline Leaflet map (OpenStreetMap tiles, no API key)

A device only reaches the map and the geo files if Kismet gave it a position; how many were
dropped for want of one is reported back to the caller.
"""

from __future__ import annotations

import csv
import io
import json
import time
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape

from . import __version__
from .model import AccessPoint, BtDevice, compact_crypt

# Security -> colour, for the map markers and the KML styles. Kept close to the helm's palette.
CRYPT_COLOR = {
    "WPA3": "#00e676",  # green
    "WPA2": "#00b8d4",  # cyan
    "WPA":  "#ffd600",  # yellow
    "WEP":  "#ff9100",  # orange
    "OPEN": "#ff1744",  # red
    "OTHER": "#9e9e9e",  # grey
}
BT_COLOR = "#7c4dff"       # violet
WAYPOINT_COLOR = "#ffffff"


@dataclass
class ReportStats:
    """How much of the survey made it into the geo outputs."""
    aps: int = 0
    aps_located: int = 0
    bt: int = 0
    bt_located: int = 0
    waypoints: int = 0

    @property
    def located(self) -> int:
        return self.aps_located + self.bt_located

    @property
    def unlocated(self) -> int:
        return (self.aps - self.aps_located) + (self.bt - self.bt_located)


def _ap_props(ap: AccessPoint) -> dict:
    return {
        "kind": "wifi",
        "ssid": ap.ssid or "",
        "hidden": not ap.ssid,
        "bssid": ap.mac,
        "channel": ap.channel,
        "band": ap.band,
        "frequency_mhz": ap.freq_mhz,
        "signal_dbm": ap.signal,
        "security": ap.crypt_class,
        "security_detail": compact_crypt(ap.crypt),
        "clients": ap.clients,
        "vendor": ap.manuf,
        "first_seen": _iso(ap.first_seen),
        "last_seen": _iso(ap.last_seen),
    }


def _bt_props(dev: BtDevice) -> dict:
    return {
        "kind": "bluetooth",
        "name": dev.name or "",
        "mac": dev.mac,
        "radio": dev.radio,
        "device_kind": dev.kind,
        "signal_dbm": dev.signal,
        "vendor": dev.manuf,
        "first_seen": _iso(dev.first_seen),
        "last_seen": _iso(dev.last_seen),
    }


def _iso(epoch: float) -> str | None:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(epoch)) if epoch else None


def _located(items: Iterable) -> list:
    return [x for x in items if x.lat is not None and x.lon is not None]


# ----------------------------------------------------------------------------- GeoJSON

def to_geojson(aps: Iterable[AccessPoint] = (), bt: Iterable[BtDevice] = (),
               waypoints: Iterable[dict] = ()) -> dict:
    """An RFC 7946 FeatureCollection. Coordinates are [lon, lat] as GeoJSON requires."""
    features: list[dict] = []
    for ap in _located(aps):
        features.append({"type": "Feature",
                         "geometry": {"type": "Point", "coordinates": [ap.lon, ap.lat]},
                         "properties": _ap_props(ap)})
    for dev in _located(bt):
        features.append({"type": "Feature",
                         "geometry": {"type": "Point", "coordinates": [dev.lon, dev.lat]},
                         "properties": _bt_props(dev)})
    for wp in waypoints:
        if wp.get("lat") is None or wp.get("lon") is None:
            continue
        features.append({"type": "Feature",
                         "geometry": {"type": "Point", "coordinates": [wp["lon"], wp["lat"]]},
                         "properties": {"kind": "waypoint", "n": wp.get("n"),
                                        "note": wp.get("note", ""), "time": wp.get("time"),
                                        "fix": wp.get("fix"), "altitude_m": wp.get("alt")}})
    return {"type": "FeatureCollection",
            "properties": {"generator": f"warcarrier {__version__}",
                           "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
            "features": features}


# ----------------------------------------------------------------------------- KML

def _kml_color(hexcolor: str, alpha: str = "ff") -> str:
    """#rrggbb -> KML aabbggrr."""
    h = hexcolor.lstrip("#")
    return f"{alpha}{h[4:6]}{h[2:4]}{h[0:2]}".lower()


def _placemark(name: str, lon: float, lat: float, style: str, rows: list[tuple[str, object]]) -> str:
    desc = "".join(f"<tr><td>{escape(str(k))}</td><td>{escape(str(v))}</td></tr>"
                   for k, v in rows if v not in (None, "", "?"))
    return (f"<Placemark><name>{escape(name)}</name><styleUrl>#{style}</styleUrl>"
            f"<description><![CDATA[<table>{desc}</table>]]></description>"
            f"<Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>")


def to_kml(aps: Iterable[AccessPoint] = (), bt: Iterable[BtDevice] = (),
           waypoints: Iterable[dict] = ()) -> str:
    styles = []
    for cls, color in CRYPT_COLOR.items():
        styles.append(f'<Style id="wifi-{cls}"><IconStyle><color>{_kml_color(color)}</color>'
                      f'<scale>0.9</scale></IconStyle></Style>')
    styles.append(f'<Style id="bt"><IconStyle><color>{_kml_color(BT_COLOR)}</color>'
                  f'<scale>0.9</scale></IconStyle></Style>')
    styles.append(f'<Style id="waypoint"><IconStyle><color>{_kml_color(WAYPOINT_COLOR)}</color>'
                  f'<scale>1.1</scale></IconStyle></Style>')

    def folder(name: str, marks: list[str]) -> str:
        return f"<Folder><name>{escape(name)}</name>{''.join(marks)}</Folder>" if marks else ""

    wifi_marks = [
        _placemark(ap.ssid or "(hidden)", ap.lon, ap.lat, f"wifi-{ap.crypt_class}", [
            ("BSSID", ap.mac), ("Channel", ap.channel), ("Band", ap.band),
            ("Signal", f"{ap.signal} dBm" if ap.signal is not None else None),
            ("Security", compact_crypt(ap.crypt)), ("Clients", ap.clients or None),
            ("Vendor", ap.manuf), ("Last seen", _iso(ap.last_seen))])
        for ap in _located(aps)]
    bt_marks = [
        _placemark(dev.name or dev.mac, dev.lon, dev.lat, "bt", [
            ("MAC", dev.mac), ("Radio", dev.radio), ("Kind", dev.kind),
            ("Signal", f"{dev.signal} dBm" if dev.signal is not None else None),
            ("Vendor", dev.manuf), ("Last seen", _iso(dev.last_seen))])
        for dev in _located(bt)]
    wp_marks = [
        _placemark(f"WP {wp.get('n', '')}: {wp.get('note', '')}".strip(), wp["lon"], wp["lat"],
                   "waypoint", [("Time", wp.get("time")), ("Fix", wp.get("fix")),
                                ("Altitude", f"{wp.get('alt')} m" if wp.get("alt") is not None else None)])
        for wp in waypoints if wp.get("lat") is not None and wp.get("lon") is not None]

    body = "".join([folder("Access points", wifi_marks), folder("Bluetooth", bt_marks),
                    folder("Waypoints", wp_marks)])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            f'<name>WarCarrier survey {time.strftime("%Y-%m-%d %H:%M")}</name>'
            f'{"".join(styles)}{body}</Document></kml>\n')


# ----------------------------------------------------------------------------- WiGLE CSV

def _wigle_auth(ap: AccessPoint) -> str:
    """WiGLE capability string: bracketed tokens, e.g. [WPA2-PSK][CCMP][ESS]."""
    if ap.crypt_class == "OPEN":
        return "[OPEN][ESS]"
    tokens = compact_crypt(ap.crypt).split()
    return "".join(f"[{t}]" for t in tokens) + "[ESS]"


def to_wigle_csv(aps: Iterable[AccessPoint] = (), bt: Iterable[BtDevice] = ()) -> str:
    """WiGLE WigleWifi-1.6 pre-header + CSV. Only positioned devices are written."""
    buf = io.StringIO()
    buf.write(f"WigleWifi-1.6,appRelease={__version__},model=warcarrier,"
              f"release={__version__},device=warcarrier,display=,board=,brand=warcarrier,star=Sol,"
              "body=3,subBody=0\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["MAC", "SSID", "AuthMode", "FirstSeen", "Channel", "Frequency", "RSSI",
                "CurrentLatitude", "CurrentLongitude", "AltitudeMeters", "AccuracyMeters",
                "RCOIs", "MfgrId", "Type"])
    for ap in _located(aps):
        w.writerow([ap.mac, ap.ssid, _wigle_auth(ap),
                    time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ap.last_seen)) if ap.last_seen else "",
                    ap.channel if ap.channel is not None else "", ap.freq_mhz or "",
                    ap.signal if ap.signal is not None else "", f"{ap.lat:.8f}", f"{ap.lon:.8f}",
                    "", "", "", "", "WIFI"])
    for dev in _located(bt):
        w.writerow([dev.mac, dev.name, dev.kind or "",
                    time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(dev.last_seen)) if dev.last_seen else "",
                    "", "", dev.signal if dev.signal is not None else "",
                    f"{dev.lat:.8f}", f"{dev.lon:.8f}", "", "", "", "",
                    "BLE" if dev.radio == "LE" else "BT"])
    return buf.getvalue()


# ----------------------------------------------------------------------------- Offline map

def _asset(name: str) -> str:
    return resources.files("warcarrier.assets").joinpath(name).read_text(encoding="utf-8")


def to_map_html(aps: Iterable[AccessPoint] = (), bt: Iterable[BtDevice] = (),
                waypoints: Iterable[dict] = (), title: str = "WarCarrier survey") -> str:
    """A single HTML file: Leaflet inlined (works with no network), OpenStreetMap tiles, no API key."""
    geojson = to_geojson(aps, bt, waypoints)
    legend = "".join(
        f'<span class="k"><i style="background:{c}"></i>{name}</span>'
        for name, c in [("WPA3", CRYPT_COLOR["WPA3"]), ("WPA2", CRYPT_COLOR["WPA2"]),
                        ("WPA", CRYPT_COLOR["WPA"]), ("WEP", CRYPT_COLOR["WEP"]),
                        ("Open", CRYPT_COLOR["OPEN"]), ("Bluetooth", BT_COLOR),
                        ("Waypoint", WAYPOINT_COLOR)])
    data_json = json.dumps(geojson, ensure_ascii=False)
    crypt_json = json.dumps(CRYPT_COLOR)
    return _MAP_TEMPLATE.format(
        title=escape(title), leaflet_css=_asset("leaflet.css"), leaflet_js=_asset("leaflet.js"),
        legend=legend, data=data_json, crypt_color=crypt_json, bt_color=json.dumps(BT_COLOR),
        wp_color=json.dumps(WAYPOINT_COLOR), generator=f"warcarrier {__version__}",
        count=len(geojson["features"]))


_MAP_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{leaflet_css}</style>
<style>
  html,body{{margin:0;height:100%;background:#0b0f14;color:#e6edf3;font:14px/1.4 system-ui,sans-serif}}
  #map{{position:absolute;inset:0}}
  .panel{{position:absolute;z-index:1000;top:10px;left:10px;background:rgba(11,15,20,.88);
    border:1px solid #223;border-radius:8px;padding:10px 12px;max-width:260px}}
  .panel h1{{font-size:14px;margin:0 0 6px}}
  .panel .sub{{opacity:.7;font-size:12px;margin-bottom:8px}}
  .k{{display:flex;align-items:center;gap:6px;font-size:12px;margin:2px 0}}
  .k i{{width:12px;height:12px;border-radius:50%;display:inline-block;border:1px solid #0008}}
  .leaflet-popup-content{{font:13px/1.4 system-ui,sans-serif}}
  .leaflet-popup-content table{{border-collapse:collapse}}
  .leaflet-popup-content td{{padding:1px 6px 1px 0;vertical-align:top}}
  .leaflet-popup-content td:first-child{{opacity:.6;white-space:nowrap}}
  .empty{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
    z-index:1100;text-align:center;opacity:.8;pointer-events:none}}
</style></head>
<body>
<div id="map"></div>
<div class="panel">
  <h1>{title}</h1>
  <div class="sub">{count} located device(s) &middot; {generator}</div>
  {legend}
</div>
<script>{leaflet_js}</script>
<script>
const DATA = {data};
const CRYPT = {crypt_color}, BT = {bt_color}, WP = {wp_color};
const map = L.map('map', {{preferCanvas:true}}).setView([0,0], 2);
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'
}}).addTo(map);
function colorOf(p){{
  if(p.kind==='wifi') return CRYPT[p.security] || CRYPT.OTHER;
  if(p.kind==='bluetooth') return BT;
  return WP;
}}
function titleOf(p){{
  if(p.kind==='wifi') return p.ssid || '(hidden)';
  if(p.kind==='bluetooth') return p.name || p.mac;
  return 'WP '+(p.n??'')+(p.note? ': '+p.note : '');
}}
function esc(s){{return String(s).replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c]));}}
function popup(p){{
  const skip = new Set(['kind','hidden']);
  let rows='';
  for(const k in p){{ if(skip.has(k) || p[k]===null || p[k]==='' ) continue;
    rows += '<tr><td>'+esc(k)+'</td><td>'+esc(p[k])+'</td></tr>'; }}
  return '<b>'+esc(titleOf(p))+'</b><table>'+rows+'</table>';
}}
const layer = L.geoJSON(DATA, {{
  pointToLayer: (f, latlng) => L.circleMarker(latlng, {{
    radius: f.properties.kind==='waypoint' ? 6 : 5,
    color:'#0008', weight:1, fillColor: colorOf(f.properties), fillOpacity:.9
  }}),
  onEachFeature: (f, l) => l.bindPopup(popup(f.properties))
}}).addTo(map);
if (DATA.features.length){{
  map.fitBounds(layer.getBounds().pad(0.15));
}} else {{
  document.body.insertAdjacentHTML('beforeend',
    '<div class="empty">No positioned devices in this survey.<br>'+
    'Markers need a GPS fix while Kismet is capturing.</div>');
}}
</script>
</body></html>
"""


# ----------------------------------------------------------------------------- disk

def write_reports(folder: Path, aps: Iterable[AccessPoint] = (), bt: Iterable[BtDevice] = (),
                  waypoints: Iterable[dict] = (), *, prefix: str = "report",
                  formats: Iterable[str] = ("geojson", "kml", "wigle", "map")) -> tuple[list[Path], ReportStats]:
    """Write the chosen report files into `folder` (created if needed). Returns paths and counts."""
    aps, bt = list(aps), list(bt)
    waypoints = [w for w in waypoints if w.get("lat") is not None and w.get("lon") is not None]
    stats = ReportStats(aps=len(aps), aps_located=len(_located(aps)),
                        bt=len(bt), bt_located=len(_located(bt)), waypoints=len(waypoints))
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    formats = set(formats)
    written: list[Path] = []

    def emit(name: str, text: str) -> None:
        path = folder / name
        path.write_text(text, encoding="utf-8")
        written.append(path)

    if "geojson" in formats:
        emit(f"{prefix}.geojson", json.dumps(to_geojson(aps, bt, waypoints), ensure_ascii=False, indent=1))
    if "kml" in formats:
        emit(f"{prefix}.kml", to_kml(aps, bt, waypoints))
    if "wigle" in formats:
        emit(f"{prefix}-wifi.csv", to_wigle_csv(aps, bt))
    if "map" in formats:
        emit(f"{prefix}-map.html", to_map_html(aps, bt, waypoints))
    return written, stats
