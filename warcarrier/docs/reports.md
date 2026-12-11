# Reports

`warcarrier report` reads the whole session back from Kismet and writes it next
to your other recordings (or to `--out DIR`):

```bash
warcarrier report                      # all four, into the running session folder
warcarrier report --out ~/drive1       # a specific folder
warcarrier report --format wigle       # just the WiGLE CSV
```

## What it writes

| File | What |
|------|------|
| `report.geojson` | every located device as GeoJSON points (lon, lat), for GIS and GitHub |
| `report.kml` | the same for Google Earth, foldered and coloured by security |
| `report-wifi.csv` | WiGLE 1.6 upload format (Wi-Fi and Bluetooth rows) |
| `report-map.html` | a standalone map you can just open — Leaflet is built in, OpenStreetMap tiles load when you're online, no API key and no server |

Pick a subset with `--format geojson,kml,wigle,map`.

## Positions and waypoints

Only devices Kismet gave a position to reach the map and the geo files; the
command reports how many had none. [Waypoints](recordings.md) from
`waypoints.jsonl` in the same folder are included, so marked spots appear
alongside the captured devices.

## The offline map

`report-map.html` has Leaflet inlined from `assets/`, so it opens straight from
disk — no CDN, no API key, no server. Online, it pulls OpenStreetMap tiles;
offline, the markers and structure still render. This replaces the 2013
version's Google Maps report, which carried an API key in its source.
