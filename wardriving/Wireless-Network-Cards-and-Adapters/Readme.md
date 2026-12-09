# Wireless Network Cards & Adapters

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers the hardware foundation — choosing an adapter that can put its radio into monitor mode and inject frames.

## Overview

No wireless attack works without the right radio. This module explains wireless NIC internals, why chipset choice matters more than brand, and how monitor mode and packet injection differ from ordinary managed-mode operation. It surveys adapters commonly used for penetration testing (Atheros, Ralink/MediaTek, Realtek chipsets), the bands they support, and how to verify a card is fit for purpose before relying on it in an engagement. The lab access point used throughout the course is also introduced here.

> Buy for the chipset, not the label: identical-looking adapters can ship different chipsets across hardware revisions, and only injection-capable chipsets support attacks like deauth and replay.

## Objectives

- Understand how a wireless NIC works and what monitor mode and packet injection require.
- Select an external adapter with a chipset that supports monitor mode, injection, and the needed bands.
- Verify adapter capability on Linux before beginning an assessment.
- Configure the lab access point used for practical exercises.

## Topics Covered

- Wireless NIC internals and operating modes (managed, monitor, master).
- Chipset families and driver support on Linux/Kali.
- 2.4 GHz vs. 5 GHz vs. dual-band adapters and antenna considerations.
- Enabling monitor mode and testing injection.
- Lab AP setup with the TP-Link EAP110.

## Submodules

- [Wireless Network Interface Cards (WNICs)](Wireless-Network-Interface-Cards(WNICs).md) — how wireless NICs work and their operating modes.
- [External WiFi Adapters for Penetration Testing](External-WiFi-Adapters-for-Penetration-Testing.md) — adapter and chipset selection guidance.
- [TP-Link EAP110 Access Point](TP-Link-EAP110-Access-Point.md) — the access point used in the course lab.
- [Monitor Mode Activation](Monitor-Mode-Activation.md) — putting an adapter into monitor mode to capture raw 802.11 frames.
- [Packet Injection Capabilities](Packet-Injection-Capabilities.md) — testing and using injection to craft and replay frames.

## Tools

- [airmon-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — enable and manage monitor mode on the adapter.
- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — run an injection test (`--test`) to confirm the card can inject.
- `iw` / `iwconfig` / `lsusb` — inspect the interface, mode, and chipset.

## Practical Labs

- Identify your adapter's chipset with `lsusb` and confirm Linux driver support.
- Put the interface into monitor mode with `airmon-ng` and verify with `iw dev`.
- Run `aireplay-ng --test` against a nearby AP to confirm packet injection works.

## References

- [Aircrack-ng — Compatible Adapters](https://www.aircrack-ng.org/doku.php?id=compatibility_drivers)
- [Aircrack-ng — Injection Test](https://www.aircrack-ng.org/doku.php?id=injection_test)
- [Linux Wireless Driver Support (wireless.wiki.kernel.org)](https://wireless.wiki.kernel.org/en/users/drivers)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Introduction to Wireless Networks](../Introduction-to-Wireless-Networks/Readme.md) — fundamentals that precede hardware setup.
- [Wireless Reconnaissance & Traffic Analysis](../Wireless-Reconnaissance-and-Traffic-Analysis/Readme.md) — the first thing you do once the adapter works.
