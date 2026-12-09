# Caffe-Latte Attack

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers recovering a WEP key from an isolated client, with no legitimate access point in range.

## Overview

The Caffe-Latte attack flips WEP cracking on its head: instead of attacking an AP, it targets a roaming client that has a WEP network in its saved profiles. By standing up a fake AP with that SSID, the attacker gets the client to associate and emit gratuitous ARP packets, which are then bit-flipped and replayed back to the client to generate enough encrypted traffic (IVs) to recover the key — all "from the client, at a coffee shop," hence the name. It proves WEP is unsafe even when the target network is nowhere nearby.

> Caffe-Latte attacks the client, not the AP — the victim's own device supplies the encrypted traffic, so you can crack a corporate WEP key from an airport lounge with no corporate AP in sight.

## Objectives

- Explain why a WEP client is exploitable without its home AP present.
- Lure a client into associating with a fake AP matching a saved WEP SSID.
- Elicit and manipulate the client's ARP traffic to generate IVs.
- Recover the WEP key entirely from client-sourced traffic.

## Topics Covered

- Client-side vs. AP-side WEP attacks.
- Probe requests and saved-profile leakage.
- Fake AP association and gratuitous ARP.
- Bit-flipping and replaying ARP back to the client.
- Key recovery from client-generated IVs.

## Submodules

- [Caffe-Latte Attack](Caffe-Latte-Attack.md) — the full client-side WEP-key recovery technique.
- [Fake Access Point Creation](Fake-Access-Point-Creation.md) — standing up a rogue AP to lure isolated clients.
- [Client-Side Wireless Attacks](Client-Side-Wireless-Attacks.md) — targeting the client rather than the AP for key recovery.
- [Attacking Disconnected Clients](Attacking-Disconnected-Clients.md) — coaxing keys from clients with no home AP in range.
- [Gratuitous ARP Generation](Gratuitous-ARP-Generation.md) — eliciting ARP from a client to drive the Caffe-Latte attack.

## Tools

- [airbase-ng](../Wireless-MITM-and-Rogue-Access-Points/Airbase-ng.md) — host the fake WEP AP with the `-L` / Caffe-Latte option.
- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — assist with replay and injection.
- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — capture the client-generated IVs.
- [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — recover the key.

## Practical Labs

- Capture a client's probe requests to identify a saved WEP SSID.
- Launch airbase-ng in Caffe-Latte mode and induce the client to associate and emit ARP.
- Collect the resulting IVs and crack the WEP key with aircrack-ng.

## References

- [Aircrack-ng — airbase-ng](https://www.aircrack-ng.org/doku.php?id=airbase-ng)
- [AirTight — The Caffe Latte Attack (Toorcon)](https://www.aircrack-ng.org/doku.php?id=caffe-latte)
- [Aircrack-ng — Cracking WEP via a Client](https://www.aircrack-ng.org/doku.php?id=how_to_crack_wep_via_a_wireless_client)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WEP Cracking Techniques](../WEP-Cracking-Techniques/Readme.md) — the AP-side counterpart.
- [Wireless MITM & Rogue Access Points](../Wireless-MITM-and-Rogue-Access-Points/Readme.md) — the fake-AP tradecraft this reuses.
