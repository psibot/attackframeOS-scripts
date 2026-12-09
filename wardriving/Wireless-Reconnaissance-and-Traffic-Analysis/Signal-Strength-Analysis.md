# Signal Strength Analysis

Signal strength analysis is the practice of reading the PWR/RSSI values reported by wireless tools to judge how close you are to an access point or client and to physically locate a target. It is part of the [Wireless Reconnaissance & Traffic Analysis](Readme.md) module.

## Overview

Every frame a wireless adapter receives carries a measured signal level, reported by tools like [Airodump-ng](Airodump-ng.md) as the `PWR` column and known generally as **RSSI** (Received Signal Strength Indicator). This single number is one of the most practical pieces of field intelligence in a wireless assessment: it tells you which APs and clients are near enough to attack reliably, and — by watching how it changes as you move — it lets you walk toward a hidden or rogue device. This note explains how to interpret those values, use them for direction finding, and where they mislead you.

## Theory

RSSI is a measure of received power, typically expressed in **dBm** (decibels relative to one milliwatt). Because it is a negative logarithmic scale:

- Values **closer to 0** are **stronger** (e.g. `-30 dBm` is a very strong signal).
- Values **more negative** are **weaker** (e.g. `-90 dBm` is barely receivable).

| PWR (dBm) | Signal quality | Practical meaning |
|---|---|---|
| -30 to -50 | Excellent | Very close; injection and capture reliable |
| -50 to -67 | Good | Reliable attacks |
| -67 to -70 | Fair | Usable; handshakes may take longer |
| -70 to -80 | Weak | Move closer or use a better antenna |
| -80 to -90 | Very weak | Unreliable; injection likely fails |

In airodump-ng a `PWR` of `-1` means the driver could not report a level for that entry (common for APs the card only heard a beacon from while on another channel).

## How It Works

The radio's receiver measures the power of each incoming frame and the driver exposes it. Because power falls off predictably with distance (roughly following an inverse-square law, degraded further by walls and interference), a rising RSSI as you move means you are getting closer to the transmitter and a falling RSSI means you are moving away. Sweeping an area while watching RSSI — informally "war walking" — lets you triangulate a device's location. A directional antenna sharpens this by making RSSI depend on where the antenna is *pointed*, not just where you stand.

> **Tip:** RSSI is not distance. Walls, metal, and multipath reflection can make a device two rooms away read stronger than one behind a concrete wall. Trust the *trend* as you move, and confirm with a directional antenna before committing to a location.

## Commands

### Watch live PWR for all devices

```bash
sudo airodump-ng wlan0mon
```

### Lock to one AP and watch its PWR change as you move

```bash
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 wlan0mon
```

### Read the current link signal (managed mode)

```bash
iw dev wlan0 link
```

### Continuously sample signal for direction finding

```bash
watch -n 1 "iw dev wlan0 station dump | grep signal"
```

## Example / Lab Walkthrough

Locate a rogue AP by walking the signal up:

```bash
sudo airmon-ng check kill
sudo airmon-ng start wlan0
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 wlan0mon
```

Observe the `PWR` column while moving through the building:

```text
 Position       BSSID              PWR
 Lobby          11:22:33:44:55:66  -78
 2nd floor      11:22:33:44:55:66  -61
 East corridor  11:22:33:44:55:66  -47
 Room 214       11:22:33:44:55:66  -33
```

The steadily rising PWR (`-78 → -33`) leads you to Room 214, where the AP is physically located. A directional (Yagi/panel) antenna would let you confirm the bearing before walking, narrowing the search faster.

## Best Practices

- Lock the channel before doing signal work; while hopping, PWR only updates when the card is on that AP's channel (see [Channel-Hopping](Channel-Hopping.md)).
- Move slowly and pause — RSSI fluctuates frame to frame; watch the trend, not a single reading.
- Use a directional antenna for bearing and an omnidirectional for general survey (see [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md)).
- Attack the strongest in-range target first; a `-40` client yields a handshake far faster than a `-80` one.
- Keep your body between the antenna and yourself consistent — the human body attenuates 2.4/5 GHz significantly and skews readings.

## Security Considerations

- Signal analysis is passive, but physically approaching a target device may take you outside authorized areas — confirm physical scope.
- RSSI-based location is approximate; do not present it as precise positioning in a report.
- Attackers use the same technique to find your capture station — a strong, persistent signal from you is detectable.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| `PWR -1` for an AP | Driver did not report level (heard on another channel) — lock the channel |
| PWR jumps wildly | Multipath/interference — average several readings, move slowly |
| Signal never improves while approaching | Reflected signal or wrong device — verify BSSID, try a directional antenna |
| Weak signal on all APs | Poor antenna or adapter — upgrade to an external high-gain adapter |
| No PWR column values | Not in monitor mode / no traffic — verify with `iw dev` |

## References

- Aircrack-ng airodump-ng documentation: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- Understanding dBm and RSSI: https://en.wikipedia.org/wiki/DBm
- MetaGeek — Wi-Fi signal strength basics: https://www.metageek.com/training/resources/wifi-signal-strength-basics/
- Linux `iw` documentation (station/link signal): https://wireless.wiki.kernel.org/en/users/documentation/iw

## Related

- [Airodump-ng](Airodump-ng.md) — source of the PWR/RSSI readings
- [Access-Point-and-Client-Enumeration](Access-Point-and-Client-Enumeration.md) — using signal to pick targets
- [Access-Point-Identification](../Wireless-Security-Measures-and-Bypass/Access-Point-Identification.md) — signal as part of AP profiling
- [Channel-Hopping](Channel-Hopping.md) — why signal readings depend on channel lock
- [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md) — antennas and adapter sensitivity
- [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) — high-gain hardware for weak signals
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — signal analysis in the recon workflow
- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — parent module index
