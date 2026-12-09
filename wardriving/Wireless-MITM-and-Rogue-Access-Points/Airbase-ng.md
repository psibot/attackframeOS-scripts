# Airbase-ng

Part of the [Wireless MITM & Rogue Access Points](Readme.md) module — **airbase-ng** is the aircrack-ng suite's soft-AP tool for standing up rogue and evil-twin access points from primitives.

## Overview

**airbase-ng** is a tool from the [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) suite used to simulate a wireless access point (AP). Rather than acting as a client, it turns your wireless adapter into a base station: it answers probe requests, accepts associations, and bridges connected clients onto a virtual tap interface you control. It is commonly used in wireless security testing labs to study client behavior, rogue access point detection, evil-twin attacks, and protocol weaknesses.

Because it operates at the frame level in monitor mode, airbase-ng is highly flexible — it can impersonate any SSID/BSSID, respond to *every* probed network at once, or run client-side attacks such as the Caffe Latte and Hirte techniques against WEP clients.

> **Warning:** Impersonating an access point captures other people's traffic and lures their devices onto attacker-controlled infrastructure. Run airbase-ng only against your own equipment or within an engagement whose scope explicitly authorizes rogue-AP testing.

### Features

- Creates a software-based wireless access point.
- Broadcasts custom SSIDs (network names) — one, many, or all probed names.
- Allows wireless clients to connect.
- Generates a virtual tap interface (e.g., `at0`) that carries client traffic.
- Supports traffic redirection through the host machine (routing, NAT, sniffing).
- Can be integrated with DHCP and DNS services for a full man-in-the-middle.
- Implements client-side WEP attacks (Caffe Latte, Hirte).

## Installation

airbase-ng ships as part of the `aircrack-ng` package and is preinstalled on Kali Linux.

```bash
# Debian / Kali / Ubuntu
sudo apt update
sudo apt install aircrack-ng

# From source (latest features)
git clone https://github.com/aircrack-ng/aircrack-ng.git
cd aircrack-ng
autoreconf -i && ./configure && make && sudo make install
```

Verify the install and inspect help:

```bash
airbase-ng --help
```

## How It Works

1. A wireless adapter is placed into monitor mode (see [Monitor Mode Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md)).
2. airbase-ng is used to broadcast a wireless network.
3. A virtual interface (commonly `at0`) is created.
4. Client devices connect to the simulated access point.
5. Traffic flows through the virtual interface for analysis or routing.

The `at0` tap behaves like a normal Ethernet interface. You typically assign it an IP, enable IP forwarding, and run a DHCP/DNS service ([dnsmasq](dnsmasq.md)) so associated clients receive addressing and are routed (or captive-portaled) as you choose.

### Interface Details

| Interface | Role |
|---|---|
| `wlan0mon` | Monitor-mode interface used to *transmit* the fake AP's beacons and handle associations. |
| `at0` | Virtual tap interface created by airbase-ng; carries decrypted traffic to/from connected clients. |

## Syntax

```bash
airbase-ng [options] <interface>
```

> **Note:** `<interface>` is a wireless adapter already in monitor mode. Options define the SSID, channel, encryption behavior, and attack mode.

## Parameters

| Flag | Purpose |
|---|---|
| `-e "<SSID>"` | Sets the network name (SSID) — broadcast a specific Wi-Fi network name. |
| `-c <channel>` | Specifies the Wi-Fi channel the AP operates on. |
| `-a <MAC>` | Sets a custom BSSID (MAC address) to impersonate or define AP identity. |
| `-E <file>` | Uses a file containing multiple SSIDs to broadcast several networks simultaneously. |
| `-P` | Respond to **all** probe requests, impersonating every network a client asks for. |
| `--essid-list <file>` | Modern equivalent of `-E`; broadcast a list of ESSIDs. |
| `--open` | Creates an open (unencrypted) network — allow connections without authentication. |
| `-W 1` | Advertise WEP so clients attempt WEP association (used for client-side WEP attacks). |
| `-L` / `-N` | Caffe Latte / Hirte client-side WEP attack modes. |
| `-z <type>` | Sets WPA1 cipher/auth in the beacon (limited WPA testing). `-Z <type>` for WPA2. |
| `-v` | Enables verbose output for debugging and monitoring. |

## Examples

Basic SSID + channel:

```bash
airbase-ng -e "<SSID>" -c <channel> <interface>
```

Custom BSSID (spoof a specific AP identity):

```bash
airbase-ng -e "<SSID>" -c <channel> -a <MAC> <interface>
```

Multiple SSIDs from a file:

```bash
airbase-ng -E <file> <interface>
```

> `<file>` contains a list of SSIDs; the tool broadcasts multiple networks.

Respond to every probe request (catch-all rogue AP):

```bash
airbase-ng -P -c <channel> <interface>
```

Verbose output for monitoring:

```bash
airbase-ng -e "<SSID>" -v <interface>
```

> `-v` enables detailed logging for monitoring associations and frames.

## Practical Usage

A minimal open evil twin with routed clients:

```bash
# 1. Start the soft AP (creates at0)
sudo airbase-ng -e "Free WiFi" -c 6 wlan0mon

# 2. In a second shell, bring up and address the tap
sudo ip link set at0 up
sudo ip addr add 10.0.0.1/24 dev at0

# 3. Enable forwarding + NAT out your uplink (eth0)
sudo sysctl -w net.ipv4.ip_forward=1
sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE

# 4. Serve DHCP/DNS to clients (dnsmasq listening on at0)
sudo dnsmasq -i at0 --dhcp-range=10.0.0.10,10.0.0.100,12h
```

Deauthing clients off the real AP with [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) is a common precursor that pushes them onto your twin — see [Deauthentication Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md). From here you can chain a [captive portal](Captive-Portal-Attacks.md) to perform [credential harvesting](Credential-Harvesting.md).

### Common Use Cases

- Wireless security testing in controlled environments.
- Studying client auto-connect behavior toward remembered SSIDs.
- Testing rogue access point detection mechanisms.
- Simulating captive portals in lab setups.
- Analyzing wireless traffic patterns after a man-in-the-middle.

## Tips

> **Tip:** For a stronger, more compatible soft-AP with WPA2 and modern drivers, prefer [hostapd](Hostapd.md) — airbase-ng shines for aircrack-ng-native client-side WEP attacks and quick catch-all rogue APs, but has limited support for modern security standards.

- Match the channel (`-c`) of the real AP when running an evil twin so clients roam smoothly.
- The `at0` interface does **not** exist until airbase-ng is running; script your setup to wait for it.
- Behavior varies with adapter/driver support — Atheros (`ath9k_htc`) and RTL chipsets are the usual reliable choices.
- Not suitable for production access point deployment; it is a testing/attack primitive only.

## Security Considerations

Rogue APs are a credential-theft and interception primitive. Keep engagements scoped and clean up (`iptables -F`, remove the tap) afterward.

**Detection (blue team)**

- A [Wireless IDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) flags duplicate SSIDs on unexpected BSSIDs/channels and beacon anomalies.
- airbase-ng's default vendor OUIs and identical-SSID/different-BSSID pairs are strong rogue-AP indicators.
- Sudden bursts of deauth frames followed by clients re-associating to a new BSSID signal an evil-twin migration.

**Mitigation**

- Deploy 802.11w (Protected Management Frames) to blunt the deauth precursor.
- Use WPA2/WPA3-Enterprise with server-certificate validation so clients reject rogue APs presenting no valid cert.
- Educate users against auto-joining open networks; remove stale saved SSIDs from devices.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `at0` interface never appears | airbase-ng exited or the adapter isn't in monitor mode. Confirm with `iwconfig`; re-run `airmon-ng start wlan0`. |
| Clients see the SSID but cannot obtain an IP | No DHCP on `at0`. Bring the tap up, assign an IP, and start `dnsmasq`/`dhcpd` bound to `at0`. |
| `Interface wlan0mon: ioctl(...) failed` | Interface name mismatch or another process (NetworkManager) is holding it. `sudo airmon-ng check kill`, then retry. |
| Clients associate then immediately drop | Channel/power conflict with the real AP, or PMF-enabled clients rejecting the twin. Match `-c` to the target and try a clear channel. |
| No internet after association | IP forwarding or NAT not configured. Set `net.ipv4.ip_forward=1` and add the `MASQUERADE` rule on your uplink. |
| WPA2 clients won't connect | airbase-ng's WPA support is limited; use [hostapd](Hostapd.md) for reliable WPA/WPA2 soft-APs. |

## Requirements

- Wireless adapter supporting monitor mode and packet injection.
- Linux-based system (commonly Kali Linux).
- Root or administrative privileges.

## References

- [aircrack-ng — airbase-ng documentation](https://www.aircrack-ng.org/doku.php?id=airbase-ng)
- [aircrack-ng GitHub repository](https://github.com/aircrack-ng/aircrack-ng)
- [aircrack-ng suite overview](https://www.aircrack-ng.org/)
- [dnsmasq — DHCP/DNS for the rogue AP](https://thekelleys.org.uk/dnsmasq/doc.html)

## Related

- [Fake Access Point (Evil-Twin Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — the end-to-end evil-twin attack airbase-ng builds.
- [Hostapd](Hostapd.md) — full-featured soft AP with proper WPA2/WPA3 support.
- [dnsmasq](dnsmasq.md) — DHCP and DNS services for the rogue AP.
- [Aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — deauth clients off the real AP to force migration.
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — scan for the target SSID/BSSID/channel to impersonate.
- [Captive Portal Attacks](Captive-Portal-Attacks.md) / [Credential Harvesting](Credential-Harvesting.md) — what you chain onto a rogue AP.
- [Monitor Mode Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md) — prerequisite for airbase-ng.
- [Wireless MITM & Rogue Access Points](Readme.md) — module index.
