# Tcpdump Wireless Capture

Tcpdump is a lightweight command-line packet capturer that, on a monitor-mode interface, records raw 802.11 frames to a pcap file you can feed into Wireshark, Aircrack-ng, or hashcat.

## Overview

When you need to capture wireless traffic on a headless box or in a script, tcpdump is the minimal tool for the job. Pointed at a monitor-mode interface (with the `-I` monitor flag or a pre-created `wlan0mon`), it writes standard pcap that any 802.11 tool can read. It has no discovery UI like airodump-ng, but it is scriptable, universally available, and excellent for targeted, filtered captures.

> Note: tcpdump captures whatever the interface delivers. To see raw management/control frames the interface must already be in **monitor mode** — tcpdump does not create monitor mode by itself (except with `-I` on drivers that support it).

## Installation

Preinstalled on Kali and most Linux distributions; otherwise:

```bash
sudo apt update && sudo apt install tcpdump
```

Verify:

```bash
tcpdump --version
```

## Syntax

```bash
sudo tcpdump -i <interface> [-I] [-w <file.pcap>] [expression]
```

## Parameters

| Option | Argument | Description |
|---|---|---|
| `-i` | `<iface>` | Interface to capture on (e.g. `wlan0mon`) |
| `-I` | | Put the interface into monitor mode for this capture (driver permitting) |
| `-w` | `<file>` | Write raw packets to a pcap file |
| `-r` | `<file>` | Read and display a saved pcap |
| `-c` | `<count>` | Stop after capturing N packets |
| `-s` | `<snaplen>` | Snapshot length; `0` captures full frames |
| `-n` | | Do not resolve addresses (faster, cleaner) |
| `-e` | | Print link-layer (802.11) header on each line |
| `-y` | `IEEE802_11_RADIO` | Set the data-link type to include the radiotap header |
| `-vvv` | | Very verbose decode to stdout |

## Examples

Capture on an existing monitor interface and write a pcap:

```bash
sudo tcpdump -i wlan0mon -w capture.pcap
```

Use `-I` to request monitor mode on a normal interface with a radiotap link type:

```bash
sudo tcpdump -i wlan0 -I -y IEEE802_11_RADIO -w capture.pcap
```

Capture only EAPOL (handshake) frames by EtherType:

```bash
sudo tcpdump -i wlan0mon -w handshake.pcap 'ether proto 0x888e'
```

Capture beacons only (802.11 management subtype 8) and stop after 100:

```bash
sudo tcpdump -i wlan0mon -c 100 -e 'type mgt subtype beacon'
```

## Practical Usage

### 802.11 capture filters

Tcpdump's BPF syntax understands 802.11 frame classes on a monitor interface:

| Filter | Matches |
|---|---|
| `type mgt` | All management frames |
| `type mgt subtype beacon` | Beacon frames |
| `type mgt subtype deauth` | Deauthentication frames |
| `type ctl` | Control frames |
| `type data` | Data frames |
| `ether proto 0x888e` | EAPOL / WPA handshake frames |
| `wlan host AA:BB:CC:DD:EE:FF` | Frames to/from a MAC |

### Feeding captures to crackers

The pcap tcpdump writes is directly consumable downstream:

```bash
# Crack a captured WPA handshake with Aircrack-ng
aircrack-ng -w wordlist.txt handshake.pcap

# Convert to hashcat 22000 format for GPU cracking
hcxpcapngtool -o hash.22000 handshake.pcap
hashcat -m 22000 hash.22000 wordlist.txt
```

## Tips

> Tip: Combine tcpdump with [airodump-ng](Airodump-ng.md) running deauths in another terminal — tcpdump does the quiet capture while airodump/aireplay force the handshake.

> Tip: Use `-G <secs> -w cap-%Y%m%d-%H%M%S.pcap` to rotate captures into timestamped files for long recon sessions.

> Tip: Add `-e` when reading live to confirm you are seeing 802.11 headers (BSSID, addresses) rather than plain Ethernet — proof the interface is truly in monitor mode.

## Security Considerations

- Captured pcaps may contain handshakes and, on open networks, plaintext user data — treat them as sensitive and store encrypted.
- Only capture on networks within your authorized scope.
- `-I` monitor mode drops you off any managed connection; do not run it on the interface providing your working uplink.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `SIOCSIFFLAGS: ... not supported` with `-I` | Driver won't do monitor mode this way — create `wlan0mon` first with `airmon-ng` |
| Only Ethernet-looking frames | Interface is in managed mode — enable monitor mode via [iw dev](iw-and-iwconfig.md) |
| Empty pcap | Wrong channel or no traffic — lock the channel first with `iw dev wlan0 set channel <n>` |
| `permission denied` | tcpdump needs root or `CAP_NET_RAW` — use `sudo` |
| Truncated frames | Snapshot length too small — add `-s 0` for full frames |

## References

- tcpdump manual: https://www.tcpdump.org/manpages/tcpdump.1.html
- pcap-filter (BPF) syntax: https://www.tcpdump.org/manpages/pcap-filter.7.html
- Wireshark — 802.11 (WLAN) capture setup: https://wiki.wireshark.org/CaptureSetup/WLAN
- radiotap header reference: https://www.radiotap.org/

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Wireshark-for-WiFi-Analysis](Wireshark-for-WiFi-Analysis.md) — GUI dissection of the pcaps tcpdump writes
- [Airodump-ng](Airodump-ng.md) — discovery counterpart that also drives handshake capture
- [iw-and-iwconfig](iw-and-iwconfig.md) — enable monitor mode and set channel before capturing
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — cracks the WPA handshakes captured with tcpdump
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — end-to-end handshake capture and cracking workflow
