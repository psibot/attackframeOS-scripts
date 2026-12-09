# Michael Reset Attack

How TKIP's Michael MIC countermeasures work, why two MIC failures in 60 seconds trigger a network-wide TKIP shutdown, and how attackers both exploit that window to pace packet forgery and abuse it directly as a denial-of-service.

## Overview

**Michael** is the message integrity code TKIP added to fix WEP's broken CRC-32. Because it had to run on 2003-era hardware, Michael is cryptographically weak (roughly 20 bits of real strength), so its designers bolted on a **countermeasure**: if a station sees **two Michael MIC failures within 60 seconds**, it treats this as evidence of an active forgery attack, tears down the TKIP keys, and blocks TKIP for 60 seconds before renegotiating. This safety mechanism is a double-edged sword — it forces the [Beck-Tews-Attack](Beck-Tews-Attack.md) to run slowly (pacing guesses around the 60-second window), and it can be weaponized directly: an attacker who deliberately injects two bad-MIC frames can knock a TKIP network offline repeatedly. This is often called the **TKIP countermeasure DoS** or, loosely, the "Michael reset."

## Theory

The MIC-failure state machine (802.11i / TKIP) works like this:

| Event | Behavior |
|---|---|
| 1st MIC failure in 60 s | Logged; a MIC-failure report frame may be sent; counter starts |
| 2nd MIC failure within 60 s | **Countermeasure triggers** |
| Countermeasure active | Delete PTK/GTK, deauth, refuse TKIP for 60 s, then rekey |

The countermeasure exists because Michael cannot reliably detect forgeries on its own. A checksum this weak would let an attacker brute-force valid MICs; the rate limit (2 failures / 60 s / then 60 s lockout) caps how fast an attacker can test forged MICs to well below what is needed to break Michael by guessing. In other words, the countermeasure is the real integrity control — Michael plus a strict failure budget.

Note that a **CRC/ICV failure or a TSC (replay) failure is checked first and does not count** as a Michael failure. Only a frame that passes the ICV and TSC checks but fails the Michael MIC counts toward the 2-in-60 budget. This ordering is what the Beck-Tews attack navigates: its chopchop guesses are engineered so that wrong guesses fail earlier checks (and don't count), while it still must respect the Michael budget for frames that reach the MIC stage.

## How It Works

Two distinct uses of the same mechanism:

- **As a constraint (defensive, from the attacker's view).** During [Beck-Tews-Attack](Beck-Tews-Attack.md), the attacker is probing the AP with modified frames. Any frame that reaches the Michael check and fails burns part of the 2-in-60 budget. To avoid triggering the shutdown and losing the session, the attacker **paces guesses roughly one per minute**, which is the root cause of Beck-Tews taking ~12-15 minutes. The countermeasure defines the tempo of the whole attack.

- **As a weapon (the DoS).** An attacker who can inject frames can deliberately craft **two frames with valid TSC and ICV but invalid Michael MIC** within 60 seconds. This trips the countermeasure on purpose:
  - The AP deletes keys, deauthenticates clients, and refuses TKIP for 60 seconds.
  - Repeating this every ~60 seconds produces a **sustained denial of service** against any TKIP (WPA1, or WPA2 in TKIP mode) network — with only two forged frames per minute.
  - No key recovery is needed; the attacker just needs the ability to forge a frame that passes ICV/TSC but fails MIC. Techniques from Beck-Tews (recovered keystream) make crafting such frames straightforward, but even without full keystream recovery the DoS is cheap.

## Commands

There is no polished dedicated tool; the DoS is a byproduct of the same TKIP forgery tooling. Recognition and reproduction are the practical goals:

- Confirm TKIP is in use (the DoS only applies to TKIP-ciphered networks):

```bash
airodump-ng wlan0mon
```

- The forgery/keystream recovery that enables crafting bad-MIC frames uses `tkiptun-ng`:

```bash
tkiptun-ng -h <client_MAC> -a <AP_BSSID> wlan0mon
```

- Observe the countermeasure in the AP/client logs (example log line pattern):

```text
TKIP: Michael MIC failure detected
TKIP: 2 Michael MIC failures within 60 seconds, initiating countermeasures
```

> Deliberately triggering the countermeasure disrupts every client on the SSID. Only do this in a lab or an explicitly authorized DoS-in-scope engagement.

## Example / Lab Walkthrough

- Bring up a lab AP in **WPA/TKIP** mode with a client associated and passing traffic.
- Using recovered keystream from a [Beck-Tews-Attack](Beck-Tews-Attack.md) run (or a crafted frame that passes ICV/TSC but fails Michael), inject the first bad-MIC frame — observe a single logged MIC failure.
- Within 60 seconds, inject a second bad-MIC frame — observe the AP announce countermeasures, drop TKIP keys, and deauthenticate the client.
- Watch the client fail to reconnect over TKIP for ~60 seconds, then renegotiate.
- Repeat on a ~60-second cadence and confirm the network is effectively unusable — a two-frames-per-minute DoS.
- Contrast the tempo: the same 60-second window is what forced the earlier Beck-Tews decryption to crawl.

## Best Practices

- **Eliminate TKIP.** The countermeasure DoS is inherent to TKIP's design; the only real fix is to stop using TKIP. Move to WPA2-CCMP (AES) or WPA3-SAE, which do not use Michael and have no equivalent countermeasure trap.
- **Disable WPA/WPA2 mixed (TKIP+AES) modes** — leaving TKIP available for legacy clients keeps the DoS surface open even on otherwise-modern APs.
- **Enable Protected Management Frames (PMF/802.11w)** and rate-limit/deauth-flood detection on the WLAN controller so injection-based disruption is at least detected.

## Security Considerations

- **DoS only.** The Michael reset abuse does not decrypt traffic or recover keys by itself; its impact is availability, not confidentiality. Its confidentiality relevance is indirect — it is the pacing constraint on [Beck-Tews-Attack](Beck-Tews-Attack.md).
- **Very low cost, hard to fully stop while TKIP is enabled.** Two forged frames per minute is trivial to sustain; short of removing TKIP, mitigations only reduce likelihood, not possibility.
- **Highly detectable.** The countermeasure emits clear log/telemetry signatures (repeated MIC-failure events), so a WIDS/WIPS will flag it quickly. See [MIC-Failure-Exploitation](../WPA-WPA2-Cracking/MIC-Failure-Exploitation.md).
- **Authorization required.** This is a disruptive attack; ensure DoS testing is explicitly in scope.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Countermeasure not triggering | The two frames are failing the **ICV or TSC** check first (those don't count toward the Michael budget). Forged frames must pass ICV and replay checks but fail *only* Michael — recovered keystream from Beck-Tews helps craft frames that reach the MIC stage. |
| Only one failure registers | The second frame arrived after the 60-second window reset the counter. Tighten timing to well under 60 seconds apart. |
| AP recovers instantly | Some vendors implement shorter or different lockout behavior; the standard is 60 seconds but implementations vary. Re-inject on the observed recovery cadence. |
| No effect at all | The network is not actually using TKIP (WPA2-CCMP/WPA3 have no Michael). Re-check the cipher with `airodump-ng`. |

## References

- IEEE 802.11i / TKIP Michael MIC and countermeasure specification
- Martin Beck and Erik Tews, *Practical Attacks Against WEP and WPA* (2008/2009): <https://dl.aircrack-ng.org/breakingwepandwpa.pdf>
- Niels Ferguson, *Michael: an improved MIC for 802.11 WEP* (2002) — the Michael design and its acknowledged weakness
- aircrack-ng `tkiptun-ng` documentation: <https://www.aircrack-ng.org/doku.php?id=tkiptun-ng>

## Related
- [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) — parent module index
- [Beck-Tews-Attack](Beck-Tews-Attack.md) — the forgery attack this countermeasure both constrains and enables
- [WPA-TKIP-Attack-Methodology](WPA-TKIP-Attack-Methodology.md) — overall TKIP attack approach
- [MIC-Failure-Exploitation](../WPA-WPA2-Cracking/MIC-Failure-Exploitation.md) — detecting and abusing Michael MIC failures
- [WPA-Encryption-TKIP](../Wireless-Encryption-and-Authentication/WPA-Encryption-TKIP.md) — how Michael and the TSC fit into TKIP
- [KRACK-Attack](KRACK-Attack.md) — modern WPA2 attack that does not rely on TKIP weaknesses
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — protocol landscape context
