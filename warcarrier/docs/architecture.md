# Architecture

WarCarrier keeps I/O at the edges and the model pure, so the parsers and
transforms are tested against real Kismet shapes without a radio in the loop.

## Modules

```
src/warcarrier/
  cli.py      argument parsing, `doctor`
  app.py      the Textual screen
  kismet.py   Kismet REST client (access points, Bluetooth, sources, status)
  gpsd.py     gpsd JSON stream
  model.py    access points, Bluetooth devices, survey counts, GPS state: no I/O
  catchme.py  Catchme target matching
  session.py  where recordings go, and writing them
  spectrum.py SDR spectrum: parse hackrf_sweep / ubertooth-specan, peak-hold model
  report.py   GeoJSON, KML, WiGLE CSV and the offline map: pure transforms
  config.py   where the Kismet login comes from
  assets/     Leaflet, inlined into the map so it needs no network or CDN
```

`model.py`, `report.py`, `catchme.py` and `spectrum.py` do no I/O — they take
parsed input and return data, which is why the test suite can drive them with
fixtures.

## Sensors, not drivers

WarCarrier is a **reader**. Kismet captures and WarCarrier polls its REST API;
gpsd owns the receiver and WarCarrier reads its stream; an SDR's spectrum comes
from the vendor's own sweep tool, run only while the view is open. WarCarrier
never starts or stops Kismet and never touches your radios.

## What changed from the 2013 version

- Kismet replaces airodump-ng, Net::Bluetooth and `spectool_raw` as the sensor —
  no temp files, `ps | grep` or `killall`.
- Python and Textual replace Perl and Curses::UI; the screen adapts to the
  terminal size.
- Coordinates keep their sign (the old code forced every longitude west and
  latitude north).
- 5 and 6 GHz, WPA3 and per-AP client counts; Bluetooth Low Energy as well as
  Classic.
- Catchme matches plain text instead of a raw regular expression, and covers
  Bluetooth.
- SSIDs are treated as hostile: control characters and markup are neutralised.
- The old Google Maps report (it had an API key in the source) is replaced by
  `warcarrier report`: an offline Leaflet/OpenStreetMap map plus GeoJSON, KML
  and WiGLE CSV, no API key.

## Roadmap

All four phases are **done**: the helm (GPS, APs, security, channels,
activity); the Bluetooth panel, Catchme, waypoints and snapshots; reports
(GeoJSON, KML, WiGLE, offline map); and the spectrum view plus Arch and Debian
packages (see `packaging/`).
