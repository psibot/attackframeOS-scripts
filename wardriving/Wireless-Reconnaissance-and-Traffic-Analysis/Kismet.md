# Kismet

Kismet is a passive wireless network detector, sniffer, and WIDS that discovers 802.11 (and other RF) networks without transmitting, logging everything it sees to a rich database and presenting it through a modern web UI.

## Overview

Unlike active scanners, Kismet never associates or probes — it only listens, making it ideal for stealthy reconnaissance and long-term wardriving. A single `kismet` process runs the capture server, web server, and logging engine together. It supports multiple **datasources** (WiFi adapters, SDRs, Bluetooth, RTL433), reconstructs hidden SSIDs from client traffic, tracks every station it observes, and stores results in a SQLite `.kismet` database (`kismetdb`) you can query or convert to pcap afterwards.

> Note: Modern Kismet (2020+) replaced the old ncurses client with a browser-based UI served on `http://localhost:2501` by default.

## Installation

```bash
sudo apt update && sudo apt install kismet
```

During install, add your user to the `kismet` group so you can run without full root:

```bash
sudo usermod -aG kismet "$USER"
```

Log out and back in for the group change to take effect. Verify:

```bash
kismet --version
```

## Syntax

```bash
kismet [-c <datasource>] [options]
```

## Parameters

| Option | Argument | Description |
|---|---|---|
| `-c`, `--source` | `<iface>` | Add a capture datasource (e.g. `wlan1`) |
| `-p`, `--log-prefix` | `<dir>` | Directory to write log files into |
| `-t`, `--log-title` | `<name>` | Base name for the log files |
| `-n`, `--no-logging` | | Disable logging entirely (live monitoring only) |
| `--override` | `<profile>` | Apply a config override profile (e.g. `wardrive`) |
| `--no-ncurses` | | Run headless (server + web UI only) |
| `-f`, `--config-file` | `<file>` | Use an alternate `kismet.conf` |

## Examples

Start Kismet on a single adapter (Kismet puts it into monitor mode itself):

```bash
sudo kismet -c wlan1
```

Then open the web UI and set an admin login on first launch:

```text
http://localhost:2501
```

Add a datasource at runtime from the web UI, or start with several:

```bash
sudo kismet -c wlan1 -c wlan2
```

Run a wardriving profile that trims logging to GPS + devices:

```bash
sudo kismet -c wlan1 --override wardrive
```

## Practical Usage

### Datasources

A datasource is any capture interface Kismet controls. You can name a raw interface (`wlan1`) and Kismet handles monitor mode and channel hopping, or pin it: `-c wlan1:channel=6` to lock a channel, or `-c wlan1:hop=false`.

### Logging to kismetdb

By default Kismet writes a timestamped `*.kismet` SQLite database plus optional pcapng. Convert or extract afterwards with the bundled tools:

```bash
kismetdb_to_pcap --in Kismet-20260717.kismet --out capture.pcapng
kismetdb_dump_devices --in Kismet-20260717.kismet --out devices.json
```

### Detecting hidden SSIDs and clients

Kismet passively correlates probe responses, association requests, and beacons, so a cloaked network's real name appears the moment any client interacts with it. The web UI flags such networks and lists every associated and probing client — see [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) for the underlying mechanism.

## Tips

> Tip: Add `gps=gpsd:host=localhost,port=2947` to `kismet.conf` (or use `gpsd`) to geotag every device for a wardriving map.

> Tip: Kismet can drive several adapters at once — dedicate one per band (2.4 GHz and 5 GHz) to avoid missing frames while channel hopping.

> Warning: Kismet takes over the adapter's monitor mode itself. Do not pre-run `airmon-ng start` on the same interface or the two will fight over channel control.

## Security Considerations

- Passive capture is quiet but still records nearby devices' MAC addresses and probed SSIDs — handle the kismetdb as sensitive data.
- The web UI listens on all interfaces if misconfigured; bind it to localhost and set an admin password so it is not exposed on the assessment network.
- Wardriving collection may be subject to local privacy law even though no frames are transmitted.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Datasource fails to open | Adapter busy — run `sudo airmon-ng check kill` to stop NetworkManager |
| Web UI unreachable | Firewall or wrong port; confirm it is on `2501` and check `kismet.conf` `httpd_bind_address` |
| No devices appear | Adapter can't enter monitor mode — verify with [iw list](iw-and-iwconfig.md) |
| Permission denied on start | User not in `kismet` group, or run with `sudo` |
| Huge log files | Use `--override wardrive` or `-n` to reduce or disable logging |

## References

- Kismet documentation: https://www.kismetwireless.net/docs/
- Kismet GitHub: https://github.com/kismetwireless/kismet
- Kismet datasources reference: https://www.kismetwireless.net/docs/readme/datasources/
- Kismet log tools (`kismetdb_*`): https://www.kismetwireless.net/docs/readme/logging/kismetdb/

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — Kismet as the passive-discovery stage
- [Airodump-ng](Airodump-ng.md) — active-capture counterpart from the Aircrack-ng suite
- [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) — how Kismet reveals cloaked network names
- [Wireshark-for-WiFi-Analysis](Wireshark-for-WiFi-Analysis.md) — deep-dissect the pcapng Kismet exports
- [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) — choosing a monitor-mode datasource
