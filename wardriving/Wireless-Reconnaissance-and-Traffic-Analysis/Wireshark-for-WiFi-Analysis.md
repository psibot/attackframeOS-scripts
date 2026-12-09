# Wireshark for WiFi Analysis

Part of the [Wireless Reconnaissance & Traffic Analysis](Readme.md) module. Wireshark dissects raw 802.11 captures frame by frame, letting you read radiotap headers, filter management/control/data frames, spot beacons, probes, deauths, and the EAPOL 4-way handshake, and even decrypt WPA/WPA2 traffic when you hold the key.

## Overview

A monitor-mode pcap from [airodump-ng](Airodump-ng.md), [tcpdump](Tcpdump-Wireless-Capture.md), or [Kismet](Kismet.md) is just a stream of 802.11 frames. Wireshark's 802.11 dissector decodes every field — frame type/subtype, addresses, sequence numbers, information elements — and its display-filter language lets you isolate exactly the frames you care about. It is the analyst's microscope: after capture, you use Wireshark to confirm you caught a complete handshake, identify hidden SSIDs, or trace a deauth flood.

> Note: To see raw management/control frames you must open a capture taken in **monitor mode** (with a radiotap header). A normal managed-mode capture only shows decrypted Ethernet-style frames.

## Installation

```bash
sudo apt update && sudo apt install wireshark
```

Allow non-root capture during setup (`sudo dpkg-reconfigure wireshark-common`), then verify:

```bash
wireshark --version
tshark --version
```

## Syntax

```bash
wireshark -r <capture.pcap>          # open a saved capture in the GUI
tshark -r <capture.pcap> -Y "<display-filter>"   # headless analysis
```

## Parameters

Key display filters for 802.11 work:

| Filter | Matches |
|---|---|
| `wlan.fc.type_subtype == 0x08` | Beacon frames |
| `wlan.fc.type_subtype == 0x04` | Probe requests |
| `wlan.fc.type_subtype == 0x05` | Probe responses |
| `wlan.fc.type_subtype == 0x0c` | Deauthentication frames |
| `wlan.fc.type_subtype == 0x00` | Association requests |
| `eapol` | EAPOL frames (the WPA 4-way handshake) |
| `wlan.sa == AA:BB:CC:DD:EE:FF` | Frames from a source MAC |
| `wlan.da == <MAC>` | Frames to a destination MAC |
| `wlan.bssid == <MAC>` | Frames belonging to one BSS |
| `wlan.ssid == "Corp-WiFi"` | Frames advertising/requesting a specific SSID |
| `radiotap.channel.freq == 2437` | Frames on 2.4 GHz channel 6 |

## Examples

Show only the deauthentication frames in a capture (spot a deauth attack):

```bash
tshark -r capture.pcap -Y "wlan.fc.type_subtype == 0x0c"
```

Confirm you captured all four EAPOL messages of a handshake:

```bash
tshark -r handshake-01.cap -Y "eapol" -T fields -e wlan.sa -e wlan.da -e eapol.type
```

List every beacon and its advertised SSID:

```bash
tshark -r capture.pcap -Y "wlan.fc.type_subtype == 0x08" -T fields -e wlan.bssid -e wlan.ssid
```

## Practical Usage

### Reading the frame types

- **Beacons** (`0x08`) advertise a network — BSSID, channel, supported rates, encryption in the RSN information element.
- **Probe requests** (`0x04`) are clients searching; a request naming a specific SSID can expose a [hidden network](Hidden-SSID-Discovery.md) or a device's preferred-network list.
- **Deauth** (`0x0c`) frames appearing in bursts from an AP to a client indicate a [deauth attack](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md).
- **EAPOL** frames are the WPA/WPA2 4-way handshake — messages 1–4 between AP and client.

### Verifying a 4-way handshake

Apply the `eapol` filter. A complete, crackable handshake shows all four messages (M1–M4) between the same AP/client pair. Message 2 carries the client nonce and the MIC needed for offline cracking.

### Decrypting WPA/WPA2 traffic

If you know the passphrase and captured the handshake, Wireshark can decrypt the data frames:

1. Go to **Edit → Preferences → Protocols → IEEE 802.11**.
2. Enable **Enable decryption**.
3. Add a decryption key of type `wpa-pwd` in the form `password:SSID`.

Wireshark then decrypts frames for sessions where it also saw the 4-way handshake, letting you read the upper-layer traffic.

## Tips

> Tip: Add custom columns for `wlan.fc.type_subtype` and `radiotap.dbm_antsignal` to triage frame types and signal strength at a glance.

> Tip: Use **Statistics → WLAN Traffic** for a per-BSSID summary of frame counts — a fast way to find the busiest networks in a capture.

> Tip: `tshark` with `-T fields` is ideal for scripting extraction of BSSIDs, SSIDs, and client MACs out of large captures.

## Security Considerations

- Decryption keys and captured handshakes are sensitive — a pcap plus passphrase exposes all traffic on that network.
- Only analyze captures you were authorized to collect; possessing others' wireless traffic can be unlawful.
- Store working pcaps encrypted and purge them at engagement end per your data-handling policy.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| No management/control frames | Capture was not taken in monitor mode — re-capture with a monitor interface |
| Decryption doesn't work | The 4-way handshake for that session is missing, or wrong `password:SSID` |
| FCS shown as bad | Some drivers append FCS the dissector miscounts — set **Assume packets have FCS** off/on to match |
| Can't capture live | Wireshark lacks capture privileges — run `sudo dpkg-reconfigure wireshark-common` and re-login |
| Frames on wrong channel missing | The capture only covered one channel — capture across channels or lock the right one |

## References

- Wireshark 802.11 wiki: https://wiki.wireshark.org/Wi-Fi
- Display filter reference: https://www.wireshark.org/docs/dfref/w/wlan.html
- Wireshark user guide: https://www.wireshark.org/docs/wsug_html_chunked/

## Related

- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index for this topic
- [Airodump-ng](Airodump-ng.md) — produces the monitor-mode pcaps Wireshark analyzes
- [Tcpdump-Wireless-Capture](Tcpdump-Wireless-Capture.md) — lightweight CLI capture that feeds Wireshark
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — deauth frames identified via `wlan.fc.type_subtype == 0x0c`
- [Hidden-SSID-Discovery](Hidden-SSID-Discovery.md) — probe/association frames reveal cloaked SSIDs
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the EAPOL handshake Wireshark verifies is what you crack
