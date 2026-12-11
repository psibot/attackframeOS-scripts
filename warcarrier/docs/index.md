# WarCarrier

A live wardriving **helm** for attackframeOS: one terminal screen showing where
you are, what's on the air around you and how it's secured — while Kismet does
the capturing and gpsd gives you a fix.

![WarCarrier dashboard](warcarrier.png){ loading=lazy }

It's a rebuild of WarCarrier by Douglas Berdeaux (WeakNet Labs, 2013), a
Perl/Curses dashboard for Wi-Fi, Bluetooth and GPS. The idea is kept; the
plumbing is new. The original code is kept for reference in `legacy/`.

!!! warning "Permission first"
    Only collect from networks and areas you are permitted to survey.

## Where it fits

| Tool | Does |
|------|------|
| **WarCarrier** (this) | the live **driving** helm — GPS, AP table, security mix, channel use, waypoints, snapshots, Catchme, reports |
| `afwifi` | the **toolkit** beside it — adapters, monitor mode, and install/launch of the audit tools |

WarCarrier never drives your radios and never starts or stops Kismet — it reads
Kismet's REST API and gpsd's stream, and only runs an SDR's own sweep tool while
the [spectrum](spectrum.md) view is open.

## Quick start

```bash
./install.sh            # Kismet, gpsd and WarCarrier (pacman, apt, dnf or zypper)
af-gps setup            # once per GPS receiver
af-wardrive start -b    # Kismet on your monitor-capable Wi-Fi radios, plus Bluetooth
warcarrier              # open the helm
```

`warcarrier doctor` checks Kismet, its login, the capture sources and gpsd, and
says what to fix (it exits non-zero if something is wrong). Kismet doesn't have
to be started by `af-wardrive` — anything that runs Kismet works.

## Where to go next

- [Install](install.md) — `install.sh`, prerequisites, packaging.
- [Usage](usage.md) — running it, keys, options, Kismet login.
- [The helm](panels.md) — every panel and what feeds it.
- [Catchme](catchme.md) — watch for specific networks or devices.
- [Recordings](recordings.md) — waypoints, snapshots, Catchme hits.
- [Spectrum](spectrum.md) — live RF sweep from an SDR.
- [Reports](reports.md) — GeoJSON, KML, WiGLE CSV and an offline map.
- [Architecture](architecture.md) — the modules, and what changed from 2013.
