# Usage

```bash
warcarrier              # open the helm (the default `run` command)
warcarrier doctor       # check Kismet, its login, the sources and gpsd
warcarrier report       # write GeoJSON / KML / WiGLE / map from the session
```

With Kismet already capturing and gpsd running, plain `warcarrier` opens the
[helm](panels.md). `doctor` checks everything and says what to fix, exiting
non-zero on a problem. `report` is covered in [Reports](reports.md).

## Keys

| Key | |
|-----|--|
| `w` | **waypoint**: asks for a note, saves it with the current position |
| `s` | **snapshot**: saves everything on the helm right now (position, live APs & Bluetooth, satellites) |
| `c` | **Catchme**: set what to watch for (see [Catchme](catchme.md)) |
| `f` | **spectrum**: open the RF spectrum view (needs `--spectrum`) |
| `g` | clear the activity graph |
| `q` | quit |
| arrows, PgUp / PgDn | scroll the tables |

## Options

```
warcarrier [run|doctor|report]
    [--url URL] [--user NAME]
    [--gpsd HOST[:PORT]] [--no-gps]
    [--window SECS] [--interval SECS]
    [--out DIR] [--catch TARGETS] [--no-sound]
    [--format LIST]
    [--spectrum TOOL] [--spectrum-range LOW:HIGH]
    [--spectrum-bin KHZ] [--spectrum-device ID]
```

| Flag | Default | Meaning |
|------|---------|---------|
| `--url` | from af-wardrive, else `http://localhost:2501` | Kismet web address |
| `--user` | from config | Kismet login name (password via env, see below) |
| `--gpsd` | `127.0.0.1:2947` | gpsd address |
| `--no-gps` | off | don't read gpsd |
| `--window` | `120` | seconds a device stays "live" after Kismet last heard it |
| `--interval` | `1.0` | Kismet poll interval, seconds |
| `--out` | session folder | where waypoints, snapshots and Catchme hits go |
| `--catch` | — | comma-separated targets to watch for at start |
| `--no-sound` | off | Catchme alerts without the sound |
| `--format` | `geojson,kml,wigle,map` | which report files `report` writes |
| `--spectrum` | — | `ubertooth` or `hackrf` — enable the spectrum view |
| `--spectrum-range` | the tool's own | spectrum range in MHz, `LOW:HIGH` |
| `--spectrum-bin` | the tool's own | HackRF bin width in kHz |
| `--spectrum-device` | first found | which SDR (Ubertooth `-U` number, HackRF serial) |

## Kismet login

WarCarrier finds Kismet's address and login in this order:

1. `--url`, `--user`
2. `WARCARRIER_KISMET_URL`, `WARCARRIER_KISMET_USER`,
   `WARCARRIER_KISMET_PASSWORD`, `WARCARRIER_KISMET_APIKEY`
3. `~/.config/attackframe/kismet-web.txt` (written by `af-wardrive start`)
4. `~/.kismet/kismet_httpd.conf` (Kismet's own login file)
5. `http://localhost:2501`

!!! note "Secrets stay off the command line"
    Passwords and API keys are only read from the environment or files, never
    from a flag — so they can't leak into `ps` for other users to see.
