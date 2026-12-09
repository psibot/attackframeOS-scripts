# Frequency Bands and Channels

- WiFi operates in the unlicensed 2.4 GHz, 5 GHz, and 6 GHz bands, each carved into numbered channels of varying width whose selection directly shapes reconnaissance, capture reliability, and attack success.

## Overview

- A **band** is a range of radio spectrum; a **channel** is a specific slice of that band identified by a number and a center frequency.

- WiFi uses three unlicensed bands: **2.4 GHz** (long range, crowded), **5 GHz** (fast, many channels, some radar-restricted), and **6 GHz** (newest, cleanest, Wi-Fi 6E/7 only).

- Channels can be **20, 40, 80, or 160 MHz** wide; wider channels are faster but consume more spectrum and overlap more easily.

- **Regulatory domains** (country codes) govern which channels, widths, and transmit powers are legal — enforced in Linux by the wireless regulatory database and queried with `iw reg`.

- For a pentester, band and channel choice determines what can be seen and captured: a monitor interface hears only the one channel it is tuned to at any instant.

---

## Theory

### Channel numbering and center frequencies

- **2.4 GHz** — channels 1–14 spaced 5 MHz apart, starting at 2412 MHz (ch 1). Because each 802.11 channel is ~20–22 MHz wide but the numbering steps only 5 MHz, adjacent channels *overlap*.

- **5 GHz** — channels numbered from 36 upward (36, 40, 44, 48, 52…), spaced 20 MHz apart, spanning several sub-bands (UNII-1 through UNII-3). Far more non-overlapping channels than 2.4 GHz.

- **6 GHz** — a large contiguous band (5.925–7.125 GHz) with up to 59 20 MHz channels, introduced for Wi-Fi 6E and used by Wi-Fi 7. Only 6 GHz-capable clients (WPA3-only) can use it.

### The 2.4 GHz overlap problem

- Because 2.4 GHz channels overlap, only **channels 1, 6, and 11** are mutually **non-overlapping** in most regulatory domains. Well-designed networks stick to these three to avoid co-channel interference.

- This means recon of the 2.4 GHz band can be largely covered by dwelling on channels 1, 6, and 11.

### Channel widths and bonding

- A 20 MHz channel is the base unit. **Channel bonding** joins adjacent channels into 40, 80, or 160 MHz channels for higher throughput (see [Wireless-Transmission-Standards](Wireless-Transmission-Standards.md)).

- Wider channels are practical only where enough contiguous spectrum exists — mostly 5 GHz and 6 GHz. In 2.4 GHz a 40 MHz channel consumes nearly the whole band and is discouraged.

- A bonded channel has a **primary 20 MHz** channel (where beacons and management frames live) and secondary segments. A monitor interface must be tuned to the correct width to capture the whole transmission.

---

## How It Works

### DFS and radar avoidance

- A large portion of the 5 GHz band (the UNII-2 and UNII-2-Extended sub-bands, roughly channels 52–144) is shared with **radar** systems (weather, military, aviation).

- Devices using these channels must implement **DFS (Dynamic Frequency Selection)**: the AP listens for radar patterns and, if detected, must vacate the channel within seconds and move elsewhere.

- On startup, a DFS channel requires a **Channel Availability Check (CAC)** — a listening period (typically 60 seconds, up to 10 minutes on weather channels) before the AP may transmit.

> Warning: DFS channels behave differently for an attacker. Injecting or beaconing on a DFS channel can be blocked by the driver until a CAC completes, and a radar event can silently move your target off-channel mid-capture. Non-DFS channels (36–48, 149–165) are more predictable for testing.

### Regulatory domains

- Legal channels, widths, and power limits vary by country. Linux enforces this via the **CRDA / wireless-regdb** database keyed to a two-letter country code (e.g. US, GB, DE, JP).

- The regulatory domain determines, for example, whether channels 12–14 (2.4 GHz) or 149–165 (5 GHz) are permitted, and whether certain channels are indoor-only or DFS.

```bash
# Show the current regulatory domain and permitted channels/power
iw reg get

# Set the regulatory domain (affects allowed channels and TX power)
sudo iw reg set US

# List all channels and frequencies the adapter supports, with flags (DFS, no-IR, disabled)
iw list | grep -A 200 "Frequencies:"
```

> Note: A `no IR` (no Initiating Radiation) flag on a channel means the adapter may listen but not transmit there without first hearing a network — relevant when injection unexpectedly fails.

### Tuning a monitor interface to a channel

- A monitor-mode interface receives only the channel (and width) it is set to. To capture a specific network, lock the interface to that network's channel:

```bash
# Put the interface in monitor mode (airmon-ng handles conflicts)
sudo airmon-ng start wlan0

# Lock the monitor interface to channel 36 at 80 MHz width
sudo iw dev wlan0mon set channel 36 80MHz

# Or, equivalently, tune to a specific center frequency
sudo iw dev wlan0mon set freq 5180 80MHz
```

- **Channel hopping** (cycling through channels) is used during discovery to find networks across the band; airodump-ng does this automatically. Once a target is chosen, **lock** the channel so no frames are missed.

```bash
# Discovery: let airodump-ng hop across all supported channels
sudo airodump-ng wlan0mon

# Focus: lock to the target's band and channel for a clean handshake capture
sudo airodump-ng --band a --channel 36 wlan0mon
```

---

## Key Details

### Band and channel reference

| Band    | Frequency range     | Channels (typical)                | Widths        | Notes                                   |
|---------|---------------------|-----------------------------------|---------------|-----------------------------------------|
| 2.4 GHz | 2.412–2.484 GHz     | 1–13 (14 Japan only)              | 20, 40 MHz    | Non-overlapping: 1, 6, 11; crowded, long range |
| 5 GHz   | 5.150–5.895 GHz     | 36, 40, 44, 48 (UNII-1)           | 20/40/80/160  | Non-DFS, indoor; predictable for testing|
| 5 GHz   |                     | 52–144 (UNII-2 / 2-Ext)           | 20/40/80/160  | **DFS** required; radar avoidance        |
| 5 GHz   |                     | 149–165 (UNII-3)                  | 20/40/80/160  | Non-DFS; higher power outdoor            |
| 6 GHz   | 5.925–7.125 GHz     | 1–233 (up to 59x 20 MHz)          | 20/40/80/160/320 | Wi-Fi 6E/7 only; WPA3-only; clean spectrum |

### Example 2.4 GHz channel center frequencies

| Channel | Center frequency | Overlaps with |
|---------|------------------|---------------|
| 1       | 2412 MHz         | 2, 3, 4, 5    |
| 6       | 2437 MHz         | 3, 4, 5, 7, 8, 9 |
| 11      | 2462 MHz         | 8, 9, 10, 12, 13 |

### Common 5 GHz non-DFS channels

| Channel | Center frequency | Sub-band | DFS |
|---------|------------------|----------|-----|
| 36      | 5180 MHz         | UNII-1   | No  |
| 40      | 5200 MHz         | UNII-1   | No  |
| 44      | 5220 MHz         | UNII-1   | No  |
| 48      | 5240 MHz         | UNII-1   | No  |
| 149     | 5745 MHz         | UNII-3   | No  |
| 153     | 5765 MHz         | UNII-3   | No  |
| 157     | 5785 MHz         | UNII-3   | No  |
| 161     | 5805 MHz         | UNII-3   | No  |

---

## Practical Relevance

- **You hear only one channel at a time.** A monitor interface is tuned to a single channel; if the target is on channel 36 and you are hopping across 2.4 GHz, you will never see it. Confirm the target's band and channel (from beacons) before committing to a capture.

- **Channel hopping vs locking is a core recon decision.** Hop to *discover* the environment; lock to *capture* a specific handshake or PMKID reliably. A hopping interface will miss most of a target's frames.

- **Band coverage requires the right adapter.** Many cheap adapters are 2.4 GHz only. Auditing 5 GHz or 6 GHz targets requires an adapter and driver that support those bands and the target's channel width — see [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md).

- **DFS surprises captures.** A target on a DFS channel can move mid-session after a radar event, and your adapter may refuse to inject there. When possible, expect targets to gravitate to non-DFS channels (36–48, 149–165) and plan accordingly.

- **Regulatory domain limits reach.** An adapter set to a restrictive country code may refuse to tune to or transmit on channels the target is legally using elsewhere; setting the correct `iw reg` domain can unlock the needed channels (within legal limits).

- **2.4 GHz efficiency.** Because only channels 1/6/11 matter in 2.4 GHz, recon of that band is fast — dwell on those three rather than hopping all 13.

---

## Best Practices

- Identify the target's exact band, channel, and width from its beacon before capturing; do not guess.

- Use channel hopping for discovery and channel locking (`iw dev ... set channel`) for the actual handshake/PMKID capture.

- Set the correct regulatory domain with `iw reg set <CC>` so all legally available channels and power levels are usable.

- Prefer non-DFS channels for injection-heavy testing to avoid CAC delays and mid-capture channel changes.

- Verify with `iw list` that your adapter actually supports the target's band and width — a silent width mismatch drops frames.

- When auditing 6 GHz / Wi-Fi 6E targets, confirm both the adapter and the kernel/driver support the band before assuming a target is absent.

---

## Security Considerations

Band and channel behaviour cuts both ways: it shapes what an attacker can capture, and it gives defenders signals to watch for.

- **Attacker footprint is on-channel.** Injection, deauthentication, and rogue-AP beaconing all happen on a specific channel. An attacker locked to a target's channel for a long capture — or a fake AP transmitting on channels 1/6/11 — leaves a persistent RF signature that a WIDS can localize.
- **DFS as a defensive lever.** Because DFS channels can be legally reclaimed on a radar event and often refuse injection, steering sensitive infrastructure onto DFS channels raises the cost of Layer-2 attacks — though this must never be treated as a real security control.
- **Regulatory power limits are not authentication.** Country-code power caps limit range but do nothing for confidentiality; do not assume a network is out of an attacker's reach because it is low-power.

> **Warning:** Tuning, injecting, or beaconing on channels or at transmit powers not permitted by your regulatory domain may be illegal and can interfere with radar, aviation, and licensed services. Only transmit on channels authorized for your country and engagement scope.

### Detection (blue team)

- Deploy a [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) with sensors that hop across all bands (2.4/5/6 GHz), not just 2.4 GHz — an attacker on channel 36 is invisible to a 2.4 GHz-only sensor, the same blind spot an attacker faces in reverse.
- Alert on beacons advertising your ESSID from an unexpected channel or BSSID; a rogue or evil-twin AP often sits on a different channel than the legitimate one.
- Watch for sustained monitor-mode dwell and injection bursts on the channel your production APs use.

### Mitigation

- Enable **802.11w (Protected Management Frames)** so deauth/disassoc floods on your channel are rejected — see [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) and [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md).
- Use automated channel management (band steering, DFS) so clients are not pinned to a predictable channel an attacker can camp on.
- Prefer 5 GHz / 6 GHz with WPA3 where possible: fewer overlapping channels, cleaner spectrum, and PMF-by-default on 6 GHz reduce the Layer-2 attack surface.

---

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| Target AP never appears in `airodump-ng` | Interface is hopping the wrong band or is 2.4 GHz-only. Confirm the target's band and lock it: `airodump-ng --band a --channel 36 wlan0mon`. Verify support with `iw list`. |
| `iw dev wlan0mon set channel 36` is rejected | Regulatory domain forbids that channel. Set the correct country code: `sudo iw reg set <CC>`, then re-check permitted channels with `iw reg get` / `iw list`. |
| Injection silently fails on a 5 GHz channel | Channel is DFS or flagged `no IR` (no Initiating Radiation). Move to a non-DFS channel (36–48, 149–165) or wait for the CAC to complete. |
| Handshake capture is incomplete / frames missing | Width mismatch — interface at 20 MHz while the AP runs 80/160 MHz, or the interface is still hopping. Match the width (`set channel 36 80MHz`) and lock the channel. |
| Target disappears mid-capture on a 5 GHz channel | A radar event forced a DFS channel change. Re-scan to find the new channel; expect targets to settle on non-DFS channels. |
| 6 GHz network is not seen at all | Adapter, driver, or kernel lacks 6 GHz support, or the regulatory domain disables it. Confirm 6E capability in `iw list` and update `wireless-regdb`/kernel. |

---

## References

- IEEE 802.11-2020 standard: https://standards.ieee.org/standard/802_11-2020.html
- Linux wireless regulatory database (wireless-regdb): https://wireless.wiki.kernel.org/en/developers/regulatory
- `iw` documentation: https://wireless.wiki.kernel.org/en/users/documentation/iw
- List of WLAN channels: https://en.wikipedia.org/wiki/List_of_WLAN_channels

## Related
- [Introduction to Wireless Networks](Readme.md) — module index for wireless fundamentals
- [Wireless-Transmission-Standards](Wireless-Transmission-Standards.md) — channel width and bonding at the PHY layer
- [802.11-Network-Types](802.11-Network-Types.md) — the amendments and bands each standard uses
- [Wireless-Penetration-Testing](Wireless-Penetration-Testing.md) — how band/channel choice fits the testing workflow
- [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md) — adapters that support each band and width
- [iw-and-iwconfig](../Wireless-Reconnaissance-and-Traffic-Analysis/iw-and-iwconfig.md) — setting regulatory domain, channel, and width
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — channel hopping and locking during capture
- [Wireless-Reconnaissance-Methodology](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireless-Reconnaissance-Methodology.md) — choosing bands and channels during recon
