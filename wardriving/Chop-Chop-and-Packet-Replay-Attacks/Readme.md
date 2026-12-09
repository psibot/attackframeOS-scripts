# Chop-Chop & Packet Replay Attacks

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers the WEP packet-forgery and replay attacks used to generate traffic when a network is quiet.

## Overview

WEP cracking depends on collecting IVs, but a network with no active clients produces little traffic to capture. This module covers the techniques that manufacture that traffic: the KoreK Chop-Chop attack and the Fragmentation attack both recover the PRGA keystream without knowing the key, letting you forge a valid packet, while ARP-request replay re-injects a captured ARP to make the AP flood the air with fresh IVs. Together they turn a silent WEP network into a crackable one.

> Chop-Chop and Fragmentation don't recover the key directly — they recover enough keystream (PRGA) to forge an encrypted packet, which you then replay to pump out IVs for aircrack-ng.

## Objectives

- Explain how Chop-Chop decrypts a WEP packet byte-by-byte without the key.
- Use the Fragmentation attack to obtain PRGA keystream from a single packet.
- Forge a valid packet with the recovered keystream using packetforge-ng.
- Flood a quiet AP with ARP-request replay to generate IVs.

## Topics Covered

- The KoreK Chop-Chop keystream-recovery attack.
- The Fragmentation attack for fast PRGA recovery.
- Forging packets with packetforge-ng.
- ARP-request replay to accelerate IV collection.
- Choosing the right technique for a clientless network.

## Submodules

- [Chop-Chop Attack](Chop-Chop-Attack.md) — byte-by-byte WEP decryption and keystream recovery.
- [Fragmentation Attack](Fragmentation-Attack.md) — recovering PRGA from a single captured frame.
- [ARP Request Replay Attack](ARP-Request-Replay-Attack.md) — re-injecting ARP to force fresh IVs.
- [PTW Attack](PTW-Attack.md) — the Pyshkin-Tews-Weinmann statistical WEP key-recovery attack.
- [KoreK Attack](KoreK-Attack.md) — the KoreK family of statistical WEP correlations.
- [Generating Packets Without Key Knowledge](Generating-Packets-Without-Key-Knowledge.md) — forging valid WEP packets from recovered keystream.

## Tools

- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — `--chopchop`, `--fragment`, and `--arpreplay` modes.
- `packetforge-ng` — build a forged packet from recovered PRGA.
- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — capture the resulting IV flood.
- [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — recover the key from the collected IVs.

## Practical Labs

- Run a Chop-Chop attack against a clientless WEP AP, forge an ARP with packetforge-ng, and replay it.
- Repeat with the Fragmentation attack and compare how fast each recovers usable keystream.
- Capture a real ARP request, replay it with aireplay-ng, and crack the resulting IVs.

## References

- [Aircrack-ng — Chopchop Attack](https://www.aircrack-ng.org/doku.php?id=korek_chopchop)
- [Aircrack-ng — Fragmentation Attack](https://www.aircrack-ng.org/doku.php?id=fragmentation)
- [Aircrack-ng — ARP Request Replay](https://www.aircrack-ng.org/doku.php?id=arp-request_reinjection)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WEP Cracking Techniques](../WEP-Cracking-Techniques/Readme.md) — the base WEP-cracking workflow.
- [Caffe-Latte Attack](../Caffe-Latte-Attack/Readme.md) — client-side WEP cracking with no AP present.
