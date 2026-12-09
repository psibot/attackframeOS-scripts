# Channel Hopping

Channel hopping is the way a monitor-mode adapter cycles through wireless channels to survey every network in range, and understanding it is key to knowing when to let it hop and when to lock onto one channel. Part of the [Wireless Reconnaissance & Traffic Analysis](Readme.md) module.

## Overview

A wireless radio can only listen on **one channel at a time**. To discover every network across the 2.4 GHz, 5 GHz, and 6 GHz bands, [Airodump-ng](Airodump-ng.md) rapidly retunes the adapter from channel to channel — this is channel hopping. Hopping is ideal for the discovery phase, when you want a complete picture of the airspace. But it is a liability during capture: while the card is visiting other channels it hears nothing on your target's channel, so you can miss the brief WPA handshake or the association frames that reveal clients. Knowing when to hop and when to lock (`-c`) is a defining wireless-recon skill.

## Theory

WiFi channels are numbered slices of the 2.4, 5, and 6 GHz bands (see [Frequency-Bands-and-Channels](../Introduction-to-Wireless-Networks/Frequency-Bands-and-Channels.md)). Because a single radio tunes to one channel at a time, a scanner must sample each channel in turn, dwelling briefly (a few hundred milliseconds) before moving on.

| Band | Typical scanned channels | Notes |
|---|---|---|
| 2.4 GHz | 1–14 (region-dependent) | Only 1, 6, 11 are non-overlapping |
| 5 GHz | 36–165 (region/DFS-dependent) | Many channels; DFS ones may be skipped |
| 6 GHz | 1–233 (Wi-Fi 6E) | Requires a 6E-capable adapter and modern driver |

The trade-off: the more channels the card hops across, the longer between visits to any one channel, and the more likely a short-lived frame on your target channel is missed.

## How It Works

1. In monitor mode, `airodump-ng` starts a channel-hopping loop by default.
2. It sets the adapter to a channel, captures for a short dwell time, then advances to the next.
3. By default it hops within the current band; `--band` widens or narrows which bands are scanned.
4. When you supply `-c <channel>` (or `--channel`), hopping stops and the card stays fixed on that channel — every frame there is captured.
5. Injection tools (`aireplay-ng`) require a locked channel; a hopping card cannot reliably transmit to a target.

## Commands

### Default hopping survey (discovery)

```bash
sudo airodump-ng wlan0mon
```

### Restrict hopping to a band

```bash
sudo airodump-ng --band a wlan0mon      # 5 GHz only
sudo airodump-ng --band bg wlan0mon     # 2.4 GHz only
sudo airodump-ng --band abg wlan0mon    # scan 2.4 and 5 GHz
```

### Lock to a single channel (capture)

```bash
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 -w capture wlan0mon
```

### Restrict hopping to a specific channel set

```bash
sudo airodump-ng --channel 1,6,11 wlan0mon
```

### Lock the channel with native tools

```bash
sudo iw dev wlan0 set channel 6
```

## Example / Lab Walkthrough

Discover, then lock, to reliably capture a handshake:

```bash
# Phase 1 — Discovery: let it hop and find the target
sudo airmon-ng check kill
sudo airmon-ng start wlan0
sudo airodump-ng wlan0mon
```

```text
 BSSID              PWR  CH  ENC   ESSID
 11:22:33:44:55:66  -44   6  WPA2  CorpWiFi
 AA:BB:CC:DD:EE:FF  -70  36  WPA2  Guest
```

```bash
# Phase 2 — Capture: lock to channel 6 so no handshake is missed
sudo airodump-ng -c 6 --bssid 11:22:33:44:55:66 -w capture wlan0mon
```

While locked on channel 6, deauthenticate a client to force a reconnect; because the card is not hopping, it captures the full 4-way handshake:

```text
 CH  6 ][ Elapsed: 30 s ][ WPA handshake: 11:22:33:44:55:66
```

Had the card still been hopping, the handshake could have completed while the radio was off visiting channel 36 — and been missed entirely.

## Best Practices

- Hop during discovery, lock during capture — this is the golden rule.
- Always pass `-c` (and usually `--bssid`) before running a deauth or attempting handshake/injection.
- Narrow the band (`--band`) to speed up discovery when you already know the target uses 2.4 or 5 GHz.
- On 2.4 GHz, restricting hops to `1,6,11` covers all non-overlapping channels faster.
- Confirm the locked channel with `iw dev wlan0` — a lingering hop loop shows as `fixed channel -1` warnings.

> **Tip:** The golden rule — *hop to find, lock to capture*. Let `airodump-ng` sweep during discovery, then pin `-c <channel>` the moment you commit to a target so no handshake slips past while the radio is off visiting another channel.

## Security Considerations

> **Warning:** Only scan and capture on networks you are explicitly authorized to test. Passive channel hopping is low-risk, but the deauth and injection steps it enables are active attacks that require written scope.

- Channel hopping is passive discovery and legal within scope, but the capture/deauth phase it precedes is active — stay authorized.
- A locked channel makes your capture station easier to fingerprint; a WIDS may notice sustained monitor activity on one channel.
- Missing a handshake because of hopping can push testers toward more aggressive deauth flooding — plan the lock instead to minimize disruption.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Handshake never captured | Card was hopping — lock with `-c <channel>` |
| `fixed channel -1` warning | NetworkManager fighting the lock — `sudo airmon-ng check kill` |
| Target AP not seen | Wrong band scanned — add `--band abg` or the correct band |
| 5 GHz APs missing | DFS channels skipped or adapter lacks 5 GHz — verify adapter support |
| 6 GHz networks invisible | Needs a Wi-Fi 6E adapter and current driver |
| Injection fails intermittently | Channel not locked — set it before `aireplay-ng` |

## References

- Aircrack-ng airodump-ng documentation: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- Linux wireless `iw` documentation: https://wireless.wiki.kernel.org/en/users/documentation/iw
- IEEE 802.11-2020 standard (channels and band operation): https://standards.ieee.org/ieee/802.11/7028/
- Kismet channel-hopping configuration reference: https://www.kismetwireless.net/docs/readme/datasources/

## Related

- [Airodump-ng](Airodump-ng.md) — the scanner that performs channel hopping
- [Frequency-Bands-and-Channels](../Introduction-to-Wireless-Networks/Frequency-Bands-and-Channels.md) — the channels being hopped across
- [Access-Point-and-Client-Enumeration](Access-Point-and-Client-Enumeration.md) — why locking matters for client capture
- [Signal-Strength-Analysis](Signal-Strength-Analysis.md) — PWR readings depend on the current channel
- [Access-Point-Identification](../Wireless-Security-Measures-and-Bypass/Access-Point-Identification.md) — locking to profile a specific AP
- [Monitor-Mode-Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md) — prerequisite for hopping and locking
- [Wireless-Reconnaissance-Methodology](Wireless-Reconnaissance-Methodology.md) — discovery vs capture phases
- [Wireless Reconnaissance & Traffic Analysis](Readme.md) — module index
