# WEP Cracking Techniques

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers breaking WEP by collecting initialization vectors and recovering the key with the aircrack-ng suite.

## Overview

WEP's use of RC4 with a tiny 24-bit initialization vector means IVs repeat quickly, and statistical attacks (FMS, then the far faster PTW) recover the key once enough unique IVs are captured. This module covers the full WEP-cracking workflow: capture with airodump-ng, accelerate IV generation with replay/injection via aireplay-ng, and recover the key with aircrack-ng. WEP is obsolete but remains a clean teaching vehicle for IV weaknesses, injection, and the capture-inject-crack loop reused in later modules.

> The bottleneck is unique IVs, not raw packets — the PTW attack can recover a 128-bit WEP key from roughly 40,000–85,000 IVs, which is why injection to force traffic is the whole game.

## Objectives

- Explain why RC4 + a 24-bit IV makes WEP breakable.
- Capture WEP traffic and count unique IVs with airodump-ng.
- Accelerate IV collection using aireplay-ng injection.
- Recover the WEP key with aircrack-ng (FMS/KoreK and PTW).

## Topics Covered

- RC4 keystream reuse and IV collisions.
- FMS/KoreK vs. PTW statistical attacks.
- Capturing IVs with airodump-ng.
- Injection to speed up IV collection.
- Key recovery with aircrack-ng.

## Submodules

- [WEP Cracking](WEP-Cracking.md) — the end-to-end WEP-cracking methodology.
- [Aircrack-ng](Aircrack-ng.md) — the suite and the key-recovery engine.
- [Aireplay-ng](Aireplay-ng.md) — injection and replay to generate IVs.
- [Initialization Vectors (IVs) and IV Collection](Initialization-Vectors-and-IV-Collection.md) — gathering IVs at scale to feed WEP key recovery.
- [Keystream Reuse Exploitation](Keystream-Reuse-Exploitation.md) — exploiting repeated-IV keystreams to decrypt WEP traffic.

## Tools

- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — capture WEP traffic and IV count (`#Data`).
- [aireplay-ng](Aireplay-ng.md) — fake auth and ARP replay to force IVs.
- [aircrack-ng](Aircrack-ng.md) — recover the key from captured IVs.

## Practical Labs

- Configure your lab AP for WEP, then capture traffic and watch the `#Data` (IV) count in airodump-ng.
- Use aireplay-ng ARP-request replay to accelerate IV collection, then crack with aircrack-ng.
- Compare time-to-crack with and without injection to appreciate the IV bottleneck.

## References

- [Aircrack-ng — Simple WEP Crack](https://www.aircrack-ng.org/doku.php?id=simple_wep_crack)
- [Aircrack-ng — aircrack-ng](https://www.aircrack-ng.org/doku.php?id=aircrack-ng)
- [Tews & Beck — PTW Attack (Breaking 104-bit WEP)](https://eprint.iacr.org/2007/120.pdf)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Chop-Chop & Packet Replay Attacks](../Chop-Chop-and-Packet-Replay-Attacks/Readme.md) — packet forgery when you lack replayable traffic.
- [Caffe-Latte Attack](../Caffe-Latte-Attack/Readme.md) — cracking WEP with no AP in range.
