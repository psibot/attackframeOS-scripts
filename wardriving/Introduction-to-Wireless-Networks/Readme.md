# Introduction to Wireless Networks

This is the opening module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course, setting the scope, terminology, and methodology for the whole track.

## Overview

Wireless networks broadcast data over shared radio spectrum, so an attacker within range never needs a physical connection to observe, join, or disrupt traffic. This module establishes the 802.11 vocabulary (AP, station, BSSID, ESSID, channel, band), frames the WiFi penetration-testing workflow, and explains why wireless is a distinct attack surface from wired networking. Everything in later modules — reconnaissance, DoS, rogue APs, and WEP/WPA/WPA2/WPA3 cracking — builds on the fundamentals introduced here.

> The radio medium is shared and unauthenticated at the physical layer, so confidentiality and integrity depend entirely on the encryption layer chosen by the network operator.

## Objectives

- Understand how 802.11 wireless LANs work and how they differ from wired networks.
- Learn the core terminology: access point, station/client, BSSID, ESSID, channel, and frequency band.
- Map the end-to-end wireless penetration-testing methodology (recon → attack → post-exploitation → reporting).
- Recognize the legal and scoping considerations unique to RF-based testing.

## Topics Covered

- The 802.11 protocol family and the 2.4 GHz / 5 GHz / 6 GHz bands.
- Infrastructure vs. ad-hoc modes and the roles of AP and client.
- Management, control, and data frame types.
- The wireless kill chain used throughout this course.
- Lab and adapter prerequisites for practical exercises.

## Submodules

- [Wireless Penetration Testing](Wireless-Penetration-Testing.md) — the methodology and mindset for assessing WiFi networks.
- [Module: WiFi Penetration Testing](Module-WiFi-Penetration-Testing.md) — module outline and learning path for the course.
- [Wireless Security & WiFi Penetration Testing](Wireless-Security-WiFi-Penetration-Testing.md) — foundational concepts and course-wide context.
- [Wireless Transmission Standards](Wireless-Transmission-Standards.md) — RF/PHY fundamentals: modulation, OFDM/OFDMA, MIMO, and spatial streams.
- [802.11 Network Types](802.11-Network-Types.md) — the 802.11 a/b/g/n/ac/ax family, topologies, and management/control/data frame types.
- [802.11 Frame Types](802.11-Frame-Types.md) — management/control/data frames and why unprotected management frames enable most Layer-2 attacks.
- [Frequency Bands and Channels](Frequency-Bands-and-Channels.md) — 2.4/5/6 GHz bands, channel widths, non-overlapping channels, and DFS.

## Tools

- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — the reference suite introduced early and used across the course.
- `iw` / `iwconfig` — inspect and configure wireless interfaces from Linux.
- Kali Linux — the recommended testing distribution with wireless tooling preinstalled.

## Practical Labs

- Identify your adapter's chipset and confirm it supports monitor mode and packet injection.
- Enumerate nearby access points and record their band, channel, and encryption type.
- Diagram the 802.11 association handshake from a captured beacon and probe exchange.

## References

- [IEEE 802.11 Standard](https://standards.ieee.org/ieee/802.11/7028/)
- [Aircrack-ng Documentation](https://www.aircrack-ng.org/documentation.html)
- [OffSec PEN-210 / OSWP](https://www.offsec.com/courses/pen-210/)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Wireless Encryption & Authentication](../Wireless-Encryption-and-Authentication/Readme.md) — the encryption and auth concepts that follow.
- [Wireless Network Cards & Adapters](../Wireless-Network-Cards-and-Adapters/Readme.md) — the hardware you need before attacking.
