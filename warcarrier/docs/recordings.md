# Recordings

Waypoints, snapshots and Catchme hits go into the running `af-wardrive` session
folder, next to Kismet's own logs — so one drive stays in one place.

Without a running session they go to `~/Documents/AttackFrame/warcarrier/warcarrier-<time>/`; `--out DIR`
picks the folder. **Nothing is written until you record something.**

## What gets written

```
waypoints.jsonl                 one JSON object per waypoint: n, time, note, lat, lon, alt, fix
catchme.log                     one line per hit: time, target, device, position
snapshots/snapshot-<time>.txt   readable
snapshots/snapshot-<time>.json  the same data, for tools
```

## Waypoints — `w`

Press `w`, type a note, and WarCarrier saves it with the current position as one
line in `waypoints.jsonl`. Waypoints in that file are also pulled into the
[reports](reports.md) (the map and the geo files), so a marked spot shows up on
the map.

## Snapshots — `s`

Press `s` to freeze everything on the helm right now — position, the live access
points and Bluetooth devices, and the satellites — into a readable `.txt` and a
matching `.json` under `snapshots/`.

## Catchme hits

Every [Catchme](catchme.md) alert appends a line to `catchme.log` with the time,
which target matched, the device, and where you were.
