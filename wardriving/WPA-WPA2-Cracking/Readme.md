# WPA/WPA2 Cracking

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers attacking WPA/WPA2-PSK by capturing the four-way handshake and cracking it offline, plus abusing WPS.

## Overview

WPA and WPA2-Personal fixed WEP's crypto but pushed the weakness to the passphrase: the four-way handshake never leaks the key, yet it contains a MIC that can be brute-forced offline against candidate passphrases. This module covers the standard workflow — force a handshake (via deauth), capture it, and crack it with a wordlist — and the parallel WPS weakness, where a poorly designed 8-digit PIN can be brute-forced with Reaver or Bully to recover the PSK directly, often faster than dictionary attacks.

> Against WPA2-PSK you are cracking the passphrase, not the protocol — capture quality is binary (you have a valid four-way handshake or you don't), and everything after that is wordlist strength and compute.

## Objectives

- Capture a valid WPA/WPA2 four-way handshake.
- Crack the handshake offline with a wordlist using aircrack-ng.
- Explain the WPS design flaw and its offline PIN weakness (Pixie Dust).
- Recover a PSK via WPS PIN brute force with Reaver or Bully.

## Topics Covered

- The four-way handshake and the MIC.
- Forcing and verifying a handshake capture.
- Dictionary attacks against WPA/WPA2-PSK.
- WPS registrar PIN brute force and Pixie Dust.
- Detecting WPS-enabled APs with Wash.

## Submodules

- [WPA and WPA2 Cracking](WPA-and-WPA2-Cracking.md) — capturing and cracking the four-way handshake.
- [Wi-Fi Protected Setup (WPS)](Wi-Fi-Protected-Setup(WPS).md) — the WPS PIN weakness and Pixie Dust attack.
- [Pixie Dust Attack](Pixie-Dust-Attack.md) — offline WPS PIN recovery exploiting weak chipset nonce generation.
- [Reaver](Reaver.md) — WPS PIN brute-force and Pixie Dust tool.
- [Bully](Bully.md) — alternative WPS brute-force implementation.
- [Wash](Wash.md) — scan for and enumerate WPS-enabled access points.
- [Four-Way Handshake Capture](Four-Way-Handshake-Capture.md) — capturing the EAPOL handshake needed for offline cracking.
- [Dictionary Attacks](Dictionary-Attacks.md) — wordlist-based cracking of the captured WPA/WPA2 handshake.
- [MIC Failure Exploitation](MIC-Failure-Exploitation.md) — abusing Michael MIC failure countermeasures against TKIP.

## Tools

- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — capture the handshake and confirm it.
- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — deauth to force reassociation.
- [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — offline dictionary crack of the handshake.
- [Reaver](Reaver.md) / [Bully](Bully.md) / [Wash](Wash.md) — WPS discovery and PIN attacks.

## Practical Labs

- Deauth a client, capture the WPA2 handshake, and confirm it in the airodump-ng header.
- Crack the captured handshake against a wordlist with aircrack-ng.
- Enumerate WPS-enabled APs with Wash and attempt a Pixie Dust attack with Reaver.

## References

- [Aircrack-ng — Cracking WPA/WPA2](https://www.aircrack-ng.org/doku.php?id=cracking_wpa)
- [Reaver / WPS Pixie Dust](https://github.com/t6x/reaver-wps-fork-t6x)
- [Viehböck — Brute Forcing WPS (2011)](https://sviehb.wordpress.com/wp-content/uploads/2011/12/viehboeck_wps.pdf)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Cowpatty & Hash-Table Attacks](../Cowpatty-and-Hash-Table-Attacks/Readme.md) — accelerating the offline crack.
- [Advanced WPA-TKIP & WPA3 Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/Readme.md) — clientless PMKID capture and WPA3.
