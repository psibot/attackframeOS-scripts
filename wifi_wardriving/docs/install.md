# Install

afwifi itself is pure Python standard library — there is nothing to build. You
only need the system Python, and `tkinter` for the GUI.

## Prerequisites

| Need | For | Install (Debian/Kali/Parrot) |
|------|-----|------------------------------|
| `/usr/bin/python3` (3.11+) | afwifi itself; `tomllib` for remote hosts | ships with the OS |
| `python3-tk` | the GUI | `sudo apt install python3-tk` |
| `iw` | adapter detection & monitor mode | `sudo apt install iw` |
| `airmon-ng` *(optional)* | the `--airmon` monitor path | part of `aircrack-ng` |

There are **no pip dependencies** for afwifi. See `requirements.txt`.

## Get it

afwifi lives in the `wifi_wardriving/` directory of
[`attackframeOS-scripts`](https://github.com/psibot/attackframeOS-scripts):

```bash
git clone https://github.com/psibot/attackframeOS-scripts.git
cd attackframeOS-scripts/wifi_wardriving
./afwifi.sh --cli --status
```

## The managed tools

The Wi-Fi tools afwifi *manages* are installed on demand from the
[registry](tools.md) — afwifi prefers your distro package (`apt` / `pacman`)
and falls back to the current upstream git repo, building into
`/opt/afwifi/<tool>`.

On Kali / Parrot most already ship:

```
iw aircrack-ng kismet gpsd bettercap wifite hcxdumptool hcxtools \
reaver bully pixiewps mdk4 hashcat wifiphisher
```

Run `./afwifi.sh --cli --status` to see what's already present and what's
missing.
