# Install

WarCarrier needs **Python 3.11+**, plus Kismet and gpsd to feed it.

## install.sh

```bash
./install.sh            # Kismet, gpsd and WarCarrier
```

The default installs a venv in `/opt/warcarrier`, links
`/usr/local/bin/warcarrier` and adds an app-menu entry. Distro packages are
pulled with whichever package manager is present (`pacman`, `apt`, `dnf` or
`zypper`).

### Options

```bash
./install.sh --user       # into ~/.local/share/warcarrier and ~/.local/bin
./install.sh --no-deps    # skip distro packages (you already have Kismet/gpsd)
./install.sh --uninstall
```

For distro packages, an Arch `PKGBUILD` and a Debian `debian/` tree are in
`packaging/`.

## What feeds it

| Need | For |
|------|-----|
| **Kismet** (2026.x) | the sensor — access points, Bluetooth, sources, status |
| **gpsd** | position and satellites (skip with `--no-gps`) |
| a monitor-capable Wi-Fi radio | something for Kismet to capture with |
| *(optional)* Bluetooth adapter | the Bluetooth panel (`af-wardrive start -b`) |
| *(optional)* Ubertooth / HackRF | the [spectrum](spectrum.md) view |

WarCarrier talks to Kismet over its REST API and to gpsd over its JSON stream;
it never drives the radios itself.

## Development install

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
.venv/bin/pytest
```

The test fixtures are real Kismet 2026.10 shapes (`tests/fixtures/kismet_aps.json`
is a synthetic capture's actual Kismet output; `kismet_bt.json` copies the
Bluetooth shape with made-up names/MACs), so the parser is tested against what
Kismet really sends.
