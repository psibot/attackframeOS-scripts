# AttackFrame Wi-Fi Toolkit (afwifi)

A **terminal** and **GUI** front-end for managing a wardriving / Wi-Fi audit
rig: detect your adapters, flip them to monitor mode, and install or launch the
current upstream of each tool — from one place. It is the modern remake of the
old `War_deamon.sh` / `Wardriver2.sh` menus (kept in `legacy/`).

Built the same way as the sibling **SDR calibration** tool: a shared backend
with CLI and GUI front-ends that drive the *same* code and write to the *same*
reporter.

![afwifi GUI](afwifi-gui.png){ loading=lazy }

*The GUI: adapters and monitor mode on the left, the tool registry (install /
launch, colour-coded by status) in the centre, and a shared log that also prints
to the terminal.*

!!! warning "Authorised use only"
    Only use these tools against networks and devices you are authorised to
    test. Deauth / jam traffic in particular is disruptive and illegal to run
    against networks you don't own or have written permission to assess.

## Where it fits

| Tool | Does |
|------|------|
| `warcarrier` | the live **driving** helm — GPS, AP table, security mix, channel use, waypoints, WiGLE/KML (on Kismet + gpsd) |
| **afwifi** (this) | the **toolkit** beside it — adapters, monitor mode, and install/launch of the audit tools |

afwifi does not re-implement attacks; it manages the real upstream tools
(aircrack-ng, hcxdumptool, wifite2, bettercap, reaver, airgeddon, …).

## Quick start

```bash
./afwifi.sh                            # GUI (when a display is present)
./afwifi.sh --cli --status             # every tool, installed or not
./afwifi.sh --cli --adapters           # adapters, drivers, chipsets, modes
sudo ./afwifi.sh --cli --monitor wlan0 # monitor mode
./afwifi.sh --cli -i wifite            # install a tool by key
sudo ./afwifi.sh --cli -l wifite -- --help   # launch, pass-through args after --
```

!!! tip "Which Python"
    afwifi runs on the system **`/usr/bin/python3`** (3.11+ for the stdlib
    `tomllib` used by remote hosts). `afwifi.sh` already points at the right
    one. The GUI needs `python3-tk`.

## Where to go next

- [Install](install.md) — what has to be present.
- [Usage](usage.md) — flags, the GUI, and worked examples.
- [Adapters & monitor mode](adapters.md) — detection and mode switching.
- [The tool registry](tools.md) — the categories and what's in each.
- [Remote endpoints (SSH)](remote.md) — inventory and provision other boxes.
- [Adding a tool](adding-a-tool.md) — extend the registry.
