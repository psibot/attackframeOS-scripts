# Deauthentication Attacks Not Working on AX5400 Wi-Fi 6 Router

A field case study — part of [Wireless Denial-of-Service Attacks](Readme.md) — explaining why a classic [deauthentication attack](Deauthentication-Attacks.md) silently fails against a modern AX5400 Wi-Fi 6 router and what to do instead.

## Overview

In modern wireless environments — especially with **AX5400 Wi-Fi 6 (802.11ax) routers** — traditional **deauthentication attacks often fail**. Clients stay connected no matter how many forged deauth frames you send. This is almost never a broken toolchain; it is the intended result of security mechanisms that newer standards and devices enable by default. This note breaks down each cause, shows how to confirm which one you are hitting, and lists the alternative techniques that still work.

> **Note:** Deauth failing on an AX5400 usually indicates **strong security implementation**, not a problem with your tools. Treat it as a finding, not a dead end.

## Background

The 802.11 deauthentication attack works because, for two decades, **management frames were unauthenticated**. Any station could forge a deauth or disassociation frame carrying an AP's BSSID and a client's MAC, and both endpoints would honor it — dropping the client off the network. Tools such as [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) weaponize this in one line.

The countermeasure is **Protected Management Frames (PMF)**, standardized as **IEEE 802.11w** and made **mandatory in WPA3**. PMF cryptographically protects the management frames that matter (deauth, disassoc, and certain action frames), so spoofed copies are rejected. Wi-Fi 6 hardware ships with WPA3 and PMF enabled or in mixed mode out of the box, which is why the attack that "always worked" on older WPA2 gear now does nothing.

## How It Works

The failure has several stacked causes. Work through them in order.

### 1. Protected Management Frames (PMF / 802.11w)

The primary reason. PMF secures management frames (deauth/disassoc) so an attacker cannot forge them.

- Deauthentication frames from an outsider are **ignored**.
- Clients **remain connected**.
- This is the single most common cause on Wi-Fi 6 gear.

### 2. WPA3 and Mixed-Mode Security

- WPA3 uses **stronger authentication** (SAE) and **mandates PMF**.
- WPA2/WPA3 **mixed mode** still negotiates PMF with capable clients.
- Result: deauth is blocked at the **protocol level**, not the tooling level.

### 3. Client-Side Protections

Modern devices harden themselves independently of the AP:

- Validation of Access Point authenticity.
- Ignoring invalid or unexpected deauth frames.
- MAC address randomization, which can defeat targeting.

### 4. Adapter and Driver Limitations

Even against a genuinely vulnerable network, your radio can be the bottleneck:

- Some adapters fail to inject packets properly.
- Limited or no support for Wi-Fi 6 (5 GHz / 6 GHz) channels.
- Unstable monitor mode that silently drops injected frames.

### 5. Channel and Band Issues

Wi-Fi 6 routers commonly operate on:

- The **5 GHz** band (many testers scan only 2.4 GHz).
- **Wide channels** (80 MHz / 160 MHz).
- **DFS channels**, which some adapters refuse to transmit on.

### 6. Targeting Errors

Ordinary mistakes that mimic a "hardened" target:

- Incorrect BSSID.
- No active clients connected — nothing to deauthenticate.
- Monitoring the wrong band (2.4 GHz vs. 5 GHz).

## Commands

Confirm your adapter can inject before blaming the target:

```bash
# 1. Verify injection and monitor mode actually work
aireplay-ng -9 wlan0mon
```

Lock onto the correct BSSID and channel (Wi-Fi 6 is usually 5 GHz):

```bash
# 2. Pin airodump-ng to the exact target to enumerate clients
airodump-ng --bssid <BSSID> --channel <CH> wlan0mon
```

Run the deauth and watch client behavior:

```bash
# 3. Send 10 deauth bursts at the AP; observe whether any client drops
aireplay-ng -0 10 -a <BSSID> wlan0mon
```

> **Tip:** In the airodump-ng output, look at the `MB` column for `.` or `e` (PMF/QoS) and check whether the client's PWR/frames change after the deauth. If clients never disconnect, **PMF (802.11w) is almost certainly enabled**.

## Example / Lab Walkthrough

**Objective:** Determine why deauth fails against an AX5400 and pick a working alternative.

**Requirements:** An [injection-capable adapter](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) in monitor mode, aircrack-ng suite, and **written authorization** for the target network.

**Steps:**

1. Run `aireplay-ng -9 wlan0mon`. If injection fails here, fix the adapter first — the target is irrelevant.
2. Enumerate the AP with `airodump-ng` on the correct band; confirm the BSSID, channel, and at least one associated client.
3. Fire `aireplay-ng -0 10 -a <BSSID> wlan0mon` and watch the client.
4. Interpret the result against the table below.

**Expected output:** Injection test succeeds, the target is correctly pinned, yet no client disconnects — the signature of an 802.11w/WPA3 network.

**Cleanup:** Return the interface to managed mode (`airmon-ng stop wlan0mon`) and document the finding.

## Best Practices

- **Test injection first** (`-9`) every time; rule out your own radio before diagnosing the target.
- **Confirm band and channel** — most Wi-Fi 6 failures are just the tester sitting on 2.4 GHz while the AP is on 5 GHz.
- **Pivot to clientless capture** the moment you see PMF: [PMKID](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) needs no deauth and no connected client.
- **Record deauth failure as a positive control** — a network that ignores forged management frames demonstrates a correctly configured defense (see [Wireless DoS Mitigation](Wireless-DoS-Mitigation.md)).

## Security Considerations

> **Warning:** Deauthentication and its alternatives disrupt or capture traffic on live networks. Only run them against infrastructure you are **explicitly authorized** to test.

**Working alternatives when deauth is blocked (authorized testing only):**

- **Passive WPA2 handshake capture** — wait for a natural (re)association instead of forcing one.
- **PMKID attack** — clientless capture straight from the AP via [hcxdumptool/PMKID](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md); unaffected by PMF.
- **Evil Twin** — stand up a rogue AP with [Evil Twin](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) to lure clients off the protected network.
- **Configuration/misconfiguration testing** — audit for WPA2-only fallback SSIDs, guest networks, or PMF-optional modes.

**Lab reproduction / defense validation:**

- Disable PMF (if the AP allows it) or force **WPA2-only** mode to reproduce the classic attack for training.
- Switch the AP to the **2.4 GHz** band to remove channel-support variables.

**Blue-team angle — Detection & Mitigation:**

- **Detection:** deauth attempts are **noisy and easily detected**. A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) flags floods of deauth/disassoc frames even though PMF neutralizes their effect.
- **Mitigation:** enforce **802.11w PMF as required** (not optional) and deploy **WPA3**. This is exactly what the AX5400 is doing when your attack fails.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Deauth sent, no client ever disconnects | **PMF / 802.11w enabled** (WPA3 or mixed mode). Deauth cannot work — pivot to PMKID or Evil Twin. |
| `aireplay-ng -9` reports poor/zero injection | Adapter or driver issue. Use an injection-capable adapter; re-enable monitor mode. |
| No clients shown in airodump-ng | No associated stations, wrong band, or MAC randomization. Confirm target and switch to clientless PMKID. |
| Attack works on 2.4 GHz but not 5 GHz | Adapter lacks 5 GHz / Wi-Fi 6 / DFS injection support. Use a compatible dual-band adapter. |
| BSSID visible but deauth ignored | Wrong channel width or DFS channel; verify `--channel` and that your radio can transmit on it. |
| Client reconnects instantly, capture still empty | Handshake missed. Capture passively or use PMKID; do not rely on forced reassociation. |

## References

- [Aircrack-ng — Deauthentication](https://www.aircrack-ng.org/doku.php?id=deauthentication)
- [Aircrack-ng — aireplay-ng](https://www.aircrack-ng.org/doku.php?id=aireplay-ng)
- [IEEE 802.11w — Protected Management Frames](https://standards.ieee.org/ieee/802.11w/3717/)
- [Wi-Fi Alliance — WPA3 Specification](https://www.wi-fi.org/discover-wi-fi/security)
- [hcxdumptool — clientless PMKID capture](https://github.com/ZerBea/hcxdumptool)

## Related

- [Deauthentication-Attacks](Deauthentication-Attacks.md) — the attack being defeated here.
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — WPA3 and PMF protections.
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — management-frame protection context.
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — handshake capture blocked by PMF.
- [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — clientless capture that still works when deauth fails.
- [Wireless-DoS-Mitigation](Wireless-DoS-Mitigation.md) — the defensive controls this note runs into.
- [Wireless Denial-of-Service Attacks](Readme.md) — module index.
