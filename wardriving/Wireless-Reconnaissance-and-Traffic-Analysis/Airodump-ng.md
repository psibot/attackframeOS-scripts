# Airodump-ng

Airodump-ng is the packet-capture and discovery tool of the Aircrack-ng suite, used to enumerate 802.11 access points and clients, hop channels, and capture WPA/WPA2 handshakes to a pcap file for offline cracking.

## Overview

Airodump-ng puts a monitor-mode interface to work sniffing raw 802.11 frames. It builds two live tables — one of access points (APs), one of associated and probing clients (stations) — and can write everything it sees to disk (`.cap`/`.pcap`, `.csv`, `.netxml`, `.kismet.csv`). It is the standard first step of any WiFi assessment: you discover targets with it, then narrow onto a single BSSID/channel to capture the 4-way handshake.

> Note: Airodump-ng is passive by default — it only listens. Capturing a WPA handshake usually requires an active [deauth](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) to force a client to re-associate.

## Installation

Airodump-ng ships as part of the `aircrack-ng` package and is preinstalled on Kali Linux.

```bash
sudo apt update && sudo apt install aircrack-ng
```

Verify the install and put the adapter into monitor mode:

```bash
airodump-ng --help | head -n 5
sudo airmon-ng start wlan0
```

## Syntax

```bash
airodump-ng [options] <monitor-interface>
```

## Parameters

| Option | Argument | Description |
|---|---|---|
| `-c`, `--channel` | `<ch>[,ch...]` | Lock capture to one or more channels (stops channel hopping) |
| `--band` | `a` / `b` / `g` | Restrict hopping to a band (`a` = 5 GHz, `bg` = 2.4 GHz) |
| `--bssid` | `<MAC>` | Filter to a single access point by BSSID |
| `-w`, `--write` | `<prefix>` | Write captures to files with this filename prefix |
| `--output-format` | `pcap,csv,...` | Choose output formats (e.g. `pcap`, `csv`, `kismet`, `netxml`) |
| `-d`, `--bssid` (older) | `<MAC>` | Legacy BSSID filter alias |
| `--essid` | `<name>` | Filter capture to a specific network name |
| `-a` | | Only show associated clients (hide unassociated stations) |
| `--manufacturer` | | Resolve and display the OUI vendor of each device |
| `--wps` | | Show WPS version and configuration state of APs |
| `--ignore-negative-one` | | Suppress "fixed channel -1" warnings on some drivers |
| `--berlin` | `<secs>` | Seconds before a silent AP/client is dropped from the display |

## Examples

Discover everything within range (channel-hopping across all channels):

```bash
sudo airodump-ng wlan0mon
```

Focus on the 2.4 GHz band only and resolve vendors:

```bash
sudo airodump-ng --band bg --manufacturer wlan0mon
```

Lock onto one target AP and channel, writing a pcap for handshake capture:

```bash
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w handshake wlan0mon
```

Show WPS state (useful before a WPS/PIN attack):

```bash
sudo airodump-ng --wps wlan0mon
```

## Practical Usage

### Reading the AP table (top)

| Field | Meaning |
|---|---|
| BSSID | AP MAC address |
| PWR | Signal strength (closer to 0 is stronger; `-1` = driver can't report) |
| Beacons | Beacon frames seen from this AP |
| #Data | Captured data frames (activity indicator) |
| CH | Channel |
| ENC / CIPHER / AUTH | Encryption, cipher, and auth (e.g. `WPA2 CCMP PSK`) |
| ESSID | Network name (`<length>` shown when hidden) |

### Reading the station table (bottom)

| Field | Meaning |
|---|---|
| STATION | Client MAC address |
| BSSID | AP the client is associated to (`(not associated)` if roaming) |
| PWR | Client signal strength |
| Probes | ESSIDs the client is actively searching for |

### Capturing a WPA/WPA2 handshake

1. Discover the target and note its BSSID and channel.
2. Lock onto it and write to disk:

```bash
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w handshake wlan0mon
```

3. In a second terminal, deauth a connected client to force re-association:

```bash
sudo aireplay-ng -0 5 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan0mon
```

4. Watch the top-right of the airodump display for `WPA handshake: AA:BB:CC:DD:EE:FF`, then crack the resulting `handshake-01.cap`.

## Tips

> Tip: Add `--write-interval 1` so the CSV/pcap flush every second — handy when scripting a pipeline against the output files.

> Tip: The `.cap` file grows quickly on busy networks. Once you see the `WPA handshake` banner you can stop (`Ctrl+C`); the handshake is already saved.

> Tip: Use `--essid-regex` (newer builds) or grep the generated CSV to filter a crowded RF environment down to your scope.

## Security Considerations

- Capturing frames from networks you are not authorized to test is illegal in most jurisdictions — keep to lab gear or a signed engagement scope.
- Handshake pcaps contain material that enables offline password cracking; treat them as sensitive evidence and store them encrypted.
- Deauthentication used to speed up capture is disruptive and can be logged by a WIDS; document it in your rules of engagement.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `fixed channel wlan0mon: -1` | Driver/`NetworkManager` interference — kill it: `sudo airmon-ng check kill` |
| No APs appear | Interface not in monitor mode, or wrong band — confirm with [iw dev](iw-and-iwconfig.md) |
| Handshake never captured | No clients connected, or client is 802.11w (PMF) protected — try another client or capture the [association](Hidden-SSID-Discovery.md) naturally |
| Empty station table | Channel-hopping too fast to see clients — lock the channel with `-c` |
| `wlan0mon` disappears after start | `NetworkManager` reclaimed it — run `airmon-ng check kill` first |

## References

- Aircrack-ng documentation: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- Aircrack-ng GitHub: https://github.com/aircrack-ng/aircrack-ng

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — where airodump-ng fits in the passive→active workflow
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — cracks the handshake pcap that airodump-ng produces
- [Airgraph-ng](Airgraph-ng.md) — visualizes the client/AP relationships from airodump's CSV output
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces re-association to capture the 4-way handshake
- [iw-and-iwconfig](iw-and-iwconfig.md) — enable monitor mode and set channel before capturing
