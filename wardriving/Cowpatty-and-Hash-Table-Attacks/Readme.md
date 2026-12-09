# Cowpatty & Hash-Table Attacks

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers speeding up WPA/WPA2 passphrase cracking with dedicated tools, GPUs, and pre-computed hash tables.

## Overview

Cracking a WPA handshake is a PBKDF2 grind: 4,096 HMAC-SHA1 iterations per candidate, salted with the SSID. This module covers the tools and shortcuts that make that grind faster — cowpatty for handshake cracking, Hashcat for GPU-accelerated attacks (mode 22000/2500), and the big one, pre-computed PMK tables (rainbow tables) keyed to a specific SSID. Because the PMK depends only on passphrase + SSID, you can pre-hash a wordlist against common SSIDs once (genpmk / airolib-ng) and then crack any capture on that SSID almost instantly.

> The SSID is the salt: a PMK table built for "linksys" is worthless against "NETGEAR-5G", which is exactly why default/common SSIDs are so much weaker than unique ones.

## Objectives

- Crack WPA handshakes with cowpatty using a wordlist.
- Use Hashcat for GPU-accelerated WPA/WPA2 cracking.
- Explain how the SSID salt makes PMKs SSID-specific.
- Pre-compute PMK/rainbow tables to trade disk for near-instant cracking.

## Topics Covered

- PBKDF2-based PMK derivation and its cost.
- CPU cracking with cowpatty.
- GPU cracking with Hashcat (modes 2500 / 22000).
- Pre-computed PMK tables with genpmk and airolib-ng.
- When rainbow tables help vs. when they don't.

## Submodules

- [Cowpatty](Cowpatty.md) — dictionary and pre-computed WPA-PSK cracking.
- [Hashcat WPA/WPA2 Cracking](Hashcat-WPA-WPA2-Cracking.md) — GPU-accelerated handshake and PMKID cracking.
- [Rainbow Tables and PMK Precomputation](Rainbow-Tables-and-PMK-Precomputation.md) — SSID-specific PMK tables for instant cracking.
- [Rainbow Table Generation](Rainbow-Table-Generation.md) — precomputing SSID-specific PMK tables for fast cracking.
- [Offline WPA Cracking](Offline-WPA-Cracking.md) — cracking captured handshakes offline against wordlists and tables.
- [Custom Wordlist Generation](Custom-Wordlist-Generation.md) — building targeted wordlists for WPA-PSK attacks.

## Tools

- [cowpatty](Cowpatty.md) / `genpmk` — CPU crack and PMK precomputation.
- [Hashcat](Hashcat-WPA-WPA2-Cracking.md) — GPU cracking of `hccapx` / 22000 hashes.
- `airolib-ng` — build and manage an SSID/PMK database for aircrack-ng.
- [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — can consume airolib-ng PMK databases.

## Practical Labs

- Crack a captured handshake with cowpatty using a wordlist and time it.
- Pre-compute a PMK table for your lab SSID with genpmk, then re-crack and compare speed.
- Convert a capture to hash mode 22000 and crack it on a GPU with Hashcat.

## References

- [Hashcat — WPA/WPA2 (mode 22000)](https://hashcat.net/wiki/doku.php?id=cracking_wpawpa2)
- [cowpatty (Willhackforsushi)](https://github.com/joswr1ght/cowpatty)
- [Aircrack-ng — airolib-ng](https://www.aircrack-ng.org/doku.php?id=airolib-ng)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — capturing the handshake these tools crack.
- [Advanced WPA-TKIP & WPA3 Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/Readme.md) — PMKID hashes Hashcat also cracks.
