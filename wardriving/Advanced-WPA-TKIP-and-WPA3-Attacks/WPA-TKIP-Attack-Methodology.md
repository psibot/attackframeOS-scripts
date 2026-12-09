# WPA-TKIP Attack Methodology

The overall approach to attacking WPA1/TKIP: understanding where TKIP is structurally weak, how the classic packet-forgery attacks fit together, and why those attacks are largely of historical and educational value on modern networks.

## Overview

TKIP (Temporal Key Integrity Protocol) was the encryption used by the original **WPA (WPA1)**, designed in 2003 as an emergency retrofit to replace broken WEP on existing hardware. It wraps the same **RC4** stream cipher WEP used, but adds a per-packet key mixing function, a sequence counter, and a message integrity code. Because it inherits RC4 and was constrained to run on WEP-era silicon, TKIP is a compromise — and that compromise is exactly what attackers target.

This note is the map. It explains the weak points of TKIP and where the specific attacks — [Beck-Tews](Beck-Tews-Attack.md), [Michael reset](Michael-Reset-Attack.md), Ohigashi-Morii — sit relative to each other, then gives an honest assessment of what any of this achieves today.

## Theory

TKIP layers three defenses on top of RC4 to fix WEP's failures:

| Mechanism | Purpose | WEP problem it fixed |
|---|---|---|
| Per-packet key mixing (TTAK) | A unique RC4 key per packet | WEP reused the key + weak IV |
| TSC (TKIP Sequence Counter) | 48-bit monotonic counter, rejects replays | WEP had no replay protection |
| Michael MIC | 64-bit message integrity code (keyed) | WEP's CRC-32 was not cryptographic |

The critical detail: **Michael is a weak MIC by design.** It had to be computable on low-end 2003 hardware, so it provides only about 20 bits of effective security rather than the 64 its length suggests. Its designers knew this, so TKIP pairs Michael with a **countermeasure**: if an AP or client sees two Michael MIC failures within 60 seconds, it assumes an active forgery attack is underway, tears down all TKIP keys, and refuses new TKIP associations for 60 seconds. This countermeasure is itself an attack surface — see [Michael-Reset-Attack](Michael-Reset-Attack.md).

## How It Works

TKIP's exploitable weaknesses cluster around a few facts:

- **RC4 keystream can be recovered a byte at a time.** As with WEP, if you can learn whether a modified ciphertext decrypts to a valid frame, you can peel off keystream bytes one at a time (a chopchop-style oracle). See [Chop-Chop-Attack](../Chop-Chop-and-Packet-Replay-Attacks/Chop-Chop-Attack.md).
- **The TSC replay counter is per-QoS-channel.** 802.11e QoS defines multiple traffic priority queues, each with its own TSC. Most traffic flows on one channel, leaving the other QoS channels with low or stale counters — a captured packet can be replayed onto a *different* QoS channel without tripping replay detection. This is the gap the Beck-Tews attack drives a wedge into.
- **Michael is invertible.** Given a known plaintext and its MIC, the Michael key (the MIC key for that traffic direction) can be recovered algebraically, because Michael is not a one-way function. Recovering the MIC key lets an attacker compute valid MICs for their own forged frames.
- **Short, predictable frames leak the most.** ARP and DNS packets have almost entirely known content, so recovering their few unknown bytes (the last bytes of the IP addresses, the ICV/MIC) is tractable.

Put together, the classic TKIP attack recovers the keystream and MIC key for one short packet, then forges a small number of new packets in the same direction — it does **not** recover the WPA passphrase or the pairwise key.

## Commands

There is no mature, reliable point-and-shoot tool for TKIP forgery the way `aircrack-ng` cracks WEP; the attacks were demonstrated with research code (`tkiptun-ng` in aircrack-ng is the closest, and is fragile). The methodology in practice is closer to recon-and-verify:

- Confirm the target actually uses **WPA1/TKIP** (not WPA2/CCMP) and has **QoS/WMM enabled**:

```bash
airodump-ng wlan0mon
```

- In airodump output, look at the `ENC` / `CIPHER` / `AUTH` columns. TKIP under `CIPHER` and `WPA` (not `WPA2`) under `ENC` is the prerequisite.

- The (experimental) Beck-Tews implementation in aircrack-ng:

```bash
tkiptun-ng -h <client_MAC> -a <AP_BSSID> -m 80 -n 100 wlan0mon
```

> **Warning:** `tkiptun-ng` is widely reported as unreliable and is included mainly for research/education. Treat any TKIP-forgery run as a lab exercise, not a dependable engagement technique.

## Example / Lab Walkthrough

A realistic lab flow to *observe* the weakness rather than weaponize it:

- Stand up an AP configured for **WPA1-only with TKIP** and WMM/QoS enabled (many modern APs will not even offer this mode).
- Put your card in monitor mode and confirm the cipher is TKIP with `airodump-ng`.
- Capture traffic and identify a short, mostly-known frame (an ARP request/response between the client and gateway).
- Follow the [Beck-Tews-Attack](Beck-Tews-Attack.md) steps to decrypt that ARP packet with a chopchop-style oracle across QoS channels, recover the MIC key, and inject a handful of forged frames (e.g. a spoofed ARP or a small forged packet toward the client).
- Observe the [Michael-Reset-Attack](Michael-Reset-Attack.md) behavior: deliberately trigger two MIC failures and watch the AP invoke the 60-second TKIP shutdown (a denial-of-service side effect).

The takeaway from the lab is conceptual: you can forge a *few small packets in one direction*, and you can *DoS* a TKIP network — you cannot decrypt the whole session or recover the key.

## Best Practices

- **Do not deploy WPA/TKIP.** Use WPA2-AES (CCMP) at minimum, and prefer WPA3-SAE. Disable any "WPA/WPA2 mixed" or "TKIP+AES" mode that keeps TKIP alive for legacy clients.
- The Wi-Fi Alliance **deprecated TKIP** and 802.11 later prohibited TKIP as a standalone cipher; treating a TKIP-only network as end-of-life is correct.
- If legacy devices force TKIP, isolate them on a separate VLAN/SSID with no access to sensitive resources.
- Enable **short rekeying intervals** (group and pairwise key rotation) — the classic attacks need time to run against a stable key, and frequent rekeying shrinks their window.

## Security Considerations

- **Scope reality:** none of the TKIP attacks recover the passphrase. If the goal is the PSK, the productive paths are handshake/PMKID capture and offline cracking — see [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) and [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) — not TKIP forgery.
- **These are active attacks.** Injection, MIC failures, and QoS-channel replay are noisy and detectable by WIDS/WIPS, and the MIC-failure countermeasure creates an obvious log signature.
- **Authorization:** injecting forged frames and triggering the TKIP countermeasure disrupts service. Only perform this against networks you are explicitly authorized to test.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Target only offers WPA2/CCMP | The entire methodology is inapplicable — TKIP-specific attacks need TKIP. Re-check the cipher in the `airodump-ng` `CIPHER` column. |
| QoS/WMM disabled on the AP | Without multiple QoS channels the Beck-Tews replay window largely closes; the attack becomes far harder or impractical. |
| AP keeps shutting down TKIP | You are tripping the Michael countermeasure. This is expected during forgery attempts and is the mechanism behind the DoS; pace MIC failures >60 s apart to keep a session alive (see [Michael-Reset-Attack](Michael-Reset-Attack.md)). |
| `tkiptun-ng` produces nothing | Common — the tool is experimental and driver/firmware sensitive. Verify injection works first with `aireplay-ng --test wlan0mon`. |
| No short known-plaintext frames appear | Idle client generates few ARP/DNS packets. Wait for or induce traffic (e.g. force the client to ARP) so a mostly-known frame is available to attack. |

## References

- Erik Tews and Martin Beck, *Practical Attacks Against WEP and WPA* (2008/2009): <https://dl.aircrack-ng.org/breakingwepandwpa.pdf>
- Toshihiro Ohigashi and Masakatu Morii, *A Practical Message Falsification Attack on WPA* (2009)
- aircrack-ng `tkiptun-ng` documentation: <https://www.aircrack-ng.org/doku.php?id=tkiptun-ng>
- Wi-Fi Alliance TKIP deprecation guidance and IEEE 802.11 cipher requirements

## Related
- [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) — parent module index
- [Beck-Tews-Attack](Beck-Tews-Attack.md) — the 2008 TKIP packet-decryption and forgery attack this note maps
- [Michael-Reset-Attack](Michael-Reset-Attack.md) — Michael MIC countermeasure abuse and the forgery window it opens
- [WPA-Encryption-TKIP](../Wireless-Encryption-and-Authentication/WPA-Encryption-TKIP.md) — how TKIP/RC4/Michael are constructed
- [KRACK-Attack](KRACK-Attack.md) — the modern key-reinstallation attack that supersedes TKIP forgery
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — practical modern WPA cracking paths
- [Chop-Chop-Attack](../Chop-Chop-and-Packet-Replay-Attacks/Chop-Chop-Attack.md) — the byte-at-a-time keystream-recovery primitive TKIP inherits from WEP
- [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) — how pairwise/MIC keys are derived
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WEP/WPA/WPA2/WPA3 sit in the encryption landscape
