# Beacon Flood Attack

This note in the [Wireless Denial-of-Service Attacks](Readme.md) module covers the beacon flood — injecting large numbers of forged beacon frames to spawn hundreds of fake SSIDs, degrading or disrupting nearby clients and drowning legitimate networks in noise.

## Overview

A beacon flood forges the 802.11 **beacon** management frame — the same frame a real access point broadcasts ~10 times per second to advertise its SSID. Because beacons are unauthenticated and unencrypted, anyone with a monitor-mode adapter can transmit thousands of them, each claiming a different SSID/BSSID. The result:

- Client "available networks" lists fill with dozens or hundreds of fake SSIDs.
- Some drivers and supplicants slow down, hang, or crash under the parsing load.
- Legitimate SSIDs become hard to find, aiding a follow-on evil-twin lure.

It is a **noise/availability** attack, not a key-recovery attack. It pairs naturally with deauthentication (to push clients off the real AP) and an evil twin (to catch them).

> **Warning:** A beacon flood is loud, indiscriminate, and affects every device in range — including networks you are not authorised to test. Only run it in an RF-isolated lab or with explicit written authorisation covering the physical area.

## Theory

The beacon frame (management Type 0, subtype `0x08`) carries the SSID, supported rates, channel, and security capability tags. A client builds its network list from received beacons and probe responses. Nothing in 802.11 (pre-802.11w) authenticates the source of a beacon, so a forged beacon is indistinguishable from a real one to the client. Flooding tools cycle the SSID and source BSSID on every frame to manufacture the illusion of a crowded RF space. See [802.11 Frame Types](../Introduction-to-Wireless-Networks/802.11-Frame-Types.md) for the frame taxonomy.

## How It Works

1. Adapter is placed in **monitor mode** with injection capability.
2. The tool generates beacon frames with randomised or list-driven SSIDs and BSSIDs.
3. Frames are injected on one or more channels at high rate.
4. Nearby clients populate their scan lists with the bogus networks; weak drivers degrade.

## Commands

The standard tool is **mdk4** (successor to mdk3); `mdk4 b` is the beacon-flood mode.

```bash
# Enable monitor mode
sudo airmon-ng start wlan0

# Random SSID beacon flood on the current channel
sudo mdk4 wlan0mon b

# Flood using SSIDs from a file, WPA2-tagged, on channel 6
sudo mdk4 wlan0mon b -f ssid-list.txt -w -c 6

# Options:
#   -f <file>   read SSID names from a file
#   -n <ssid>   use a single fixed SSID
#   -w          advertise WPA2 encryption in the fake beacons
#   -g          advertise 802.11g
#   -c <chan>   lock to a channel
#   -s <pps>    packets per second (throttle)
```

You can also spawn many named beacons with **airbase-ng** or a scripted hostapd, but `mdk4 b` is purpose-built for volume.

```bash
# Throttled flood — 100 pps is plenty to fill a scan list without maxing the radio
sudo mdk4 wlan0mon b -s 100 -c 6
```

## Example / Lab Walkthrough

**Objective:** confirm a beacon flood populates a client's scan list.

- **Requirements:** injection-capable adapter (e.g. Alfa AWUS036ACH / TP-Link TL-WN722N v1), Kali, a spare test client, an RF-isolated area.
- **Setup:**
  1. `sudo airmon-ng start wlan0`
  2. Create `ssid-list.txt` with a handful of names.
- **Run:**
  ```bash
  sudo mdk4 wlan0mon b -f ssid-list.txt -w -c 6 -s 100
  ```
- **Expected output:** on the test client, the Wi-Fi picker fills with the SSIDs from your list within a few seconds. In a parallel `sudo airodump-ng -c 6 wlan0mon`, dozens of new BSSIDs appear.
- **Cleanup:** `Ctrl-C` the flood, then `sudo airmon-ng stop wlan0mon` and restore managed mode with `sudo systemctl restart NetworkManager`.

## Best Practices

- Throttle with `-s` — an unthrottled flood can lock up your own adapter before it affects targets.
- Lock to the target channel; multi-channel hopping dilutes the effect.
- Combine with a captured real SSID name to make one fake beacon blend in for an evil-twin lure, rather than pure noise.

## Security Considerations (Blue Team)

- **Detection:** a Wireless IDS ([WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md)) flags an abnormal beacon rate and a flood of new BSSIDs appearing simultaneously, often sharing a NIC vendor OUI or malformed information elements.
- **Mitigation:** beacons themselves cannot be authenticated pre-WPA3, so defence is detection + physical RF monitoring. **802.11w/PMF** and WPA3 protect deauth/disassoc but *not* beacons. See [Wireless DoS Mitigation](Wireless-DoS-Mitigation.md).
- Rate-limiting and rogue-AP containment on enterprise WLAN controllers (Cisco/Aruba/Meraki) can auto-quarantine flood sources.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| No fake SSIDs appear on client | Wrong channel, or adapter cannot inject — verify with `sudo aireplay-ng --test wlan0mon`. |
| `mdk4: command not found` | `sudo apt install mdk4`. |
| Adapter freezes | Rate too high — add `-s 100`; some chipsets throttle poorly. |
| Client shows only a few of many SSIDs | Normal — clients age out and cap scan-list size. |

## References

- [mdk4 — GitHub (aircrack-ng)](https://github.com/aircrack-ng/mdk4)
- [Kali Tools — mdk4](https://www.kali.org/tools/mdk4/)
- [IEEE 802.11 — beacon frame format](https://standards.ieee.org/ieee/802.11/7028/)

## Related

- [Wireless Denial-of-Service Attacks](Readme.md) — module index.
- [Deauthentication Attacks](Deauthentication-Attacks.md) — the companion management-frame DoS.
- [Channel and Association Flooding](Channel-and-Association-Flooding.md) — authentication/association-flood DoS.
- [802.11 Frame Types](../Introduction-to-Wireless-Networks/802.11-Frame-Types.md) — why beacons are forgeable.
- [Wireless DoS Mitigation](Wireless-DoS-Mitigation.md) — defensive controls.
