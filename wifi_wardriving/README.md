# afwifi — Wi-Fi audit toolkit manager

A **terminal** and **GUI** front-end for managing a wardriving / Wi-Fi audit
rig: detect your adapters, flip them to monitor mode, and install or launch the
current upstream of each tool — from one place. It is the modern remake of the
old `War_deamon.sh` / `Wardriver2.sh` menus (kept in [`legacy/`](legacy/)).

Built the same way as the sibling [`attackframe-sdr-testing`](../attackframe-sdr-testing)
calibration tool: a shared backend with CLI and GUI front-ends that drive the
*same* code and write to the *same* reporter.

![afwifi GUI](afwifi-gui.png)

> **Only use these tools against networks and devices you are authorised to
> test.** Deauth / jam traffic in particular is disruptive and illegal to run
> against networks you don't own or have written permission to assess.

## Where it fits

| Tool | Does |
|------|------|
| [`warcarrier`](../warcarrier) | the live **driving** helm — GPS, AP table, security mix, channel use, waypoints, WiGLE/KML (on Kismet + gpsd) |
| **afwifi** (this) | the **toolkit** beside it — adapters, monitor mode, and install/launch of the audit tools |

afwifi does not re-implement attacks; it manages the real upstream tools
(aircrack-ng, hcxdumptool, wifite2, bettercap, reaver, airgeddon, …).

## Run

GUI (default when a display is present):

```bash
./afwifi.sh
```

Terminal:

```bash
./afwifi.sh --cli --status                 # every tool, installed or not
./afwifi.sh --cli --adapters               # adapters, drivers, chipsets, modes
sudo ./afwifi.sh --cli --monitor wlan0     # monitor mode (iw path)
sudo ./afwifi.sh --cli --monitor wlan0 --airmon --txpower 3000
sudo ./afwifi.sh --cli --managed wlan0mon  # back to managed + restart networking
./afwifi.sh --cli -i wifite                # install a tool by key
sudo ./afwifi.sh --cli -l wifite -- --help # launch a tool (pass-through args after --)
```

Or explicitly: `/usr/bin/python3 -m afwifi [--gui|--cli] ...`

### Requirements

- `/usr/bin/python3` (3.11+ for the stdlib `tomllib` used by remote hosts)
- `python3-tk` for the GUI (`sudo apt install python3-tk`)
- `iw` for adapter detection; `airmon-ng` optional (`--airmon`)

No pip dependencies — see [`requirements.txt`](requirements.txt).

## The tool registry

Everything afwifi knows about lives in [`afwifi/tools.py`](afwifi/tools.py), one
record per tool: how to detect it, how to install it (prefer the distro
package, fall back to the current upstream git repo), and how to launch it.
**To add or update a tool, edit that one file.** Source installs land in
`/opt/afwifi/<key>`.

Categories: recon, handshake/PMKID capture, WPS, offline cracking, rogue AP /
evil twin, all-in-one frameworks, disruption (deauth/jam — flagged), and
adapter drivers.

Dead upstreams from the old scripts have been pointed at their current homes
(e.g. WiFi-Pumpkin → `wifipumpkin3`, refluxion → `FluxionNetwork/fluxion`,
3vilTwinAttacker → `eaphammer`, `rtl8814au` → `morrownr/8814au`). The few that
are genuinely abandoned (`wifijammer`, `wifikill`) are kept for parity but
marked `STALE` with a modern alternative noted (usually `mdk4`).

## Adapters

[`afwifi/adapters.py`](afwifi/adapters.py) detects each Wi-Fi interface, works
out its driver / chipset / supported modes, and flips it between managed and
monitor mode (via `iw`, or `airmon-ng` with `--airmon`). `KNOWN_CHIPSETS`
carries the adapter notes from the old scripts (Alfa AWUS1900 / 8814au, the
morrownr out-of-tree drivers, …) — add yours as you qualify new cards.

## Remote endpoints

Like sdrcal's fleet mode, afwifi can inventory or provision another box over
SSH (status / install only; interactive launch is local):

```bash
./afwifi.sh --cli --list-hosts
./afwifi.sh --cli --host attackframe --status
./afwifi.sh --cli --host deamon@10.56.2.40 -i hcxdumptool
```

Endpoints are defined in [`afwifi/hosts.toml`](afwifi/hosts.toml); use key-based
SSH. The package is rsynced to `~/.cache/afwifi` on demand.

## Cheat sheet

Hand attacks and command references are in [`Cheat_sheet.txt`](Cheat_sheet.txt).

## Layout

```
afwifi.sh            launcher -> /usr/bin/python3 -m afwifi
afwifi/
  __main__.py        GUI/CLI dispatch
  cli.py             terminal front-end
  gui.py             tkinter front-end (adapters + tool table + log)
  adapters.py        interface detection + monitor/managed mode
  tools.py           the tool registry  <-- edit this to add/update tools
  runner.py          check / install / launch orchestration
  reporter.py        output fan-out (terminal + GUI + saved log)
  remote.py          run status/install on a remote endpoint over SSH
  hosts.toml         remote endpoints
legacy/              the original War_deamon.sh / Wardriver2.sh, for reference
```
