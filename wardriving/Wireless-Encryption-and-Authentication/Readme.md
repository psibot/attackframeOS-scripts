# Wireless Encryption & Authentication

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers how WiFi protects data in transit and proves the identity of stations joining a network.

## Overview

Because 802.11 frames travel over open air, every WiFi security guarantee comes from the encryption and authentication layer sitting on top of the radio. This module walks the evolution of that layer — WEP's broken RC4/IV scheme, WPA's TKIP stopgap, WPA2's AES-CCMP, and WPA3's SAE — and pairs each with its authentication model, from static PSK to the four-way handshake and enterprise EAP/RADIUS. Understanding exactly what each protocol encrypts and how keys are derived is the prerequisite for every cracking technique later in the course.

> The four-way handshake never transmits the passphrase; it exchanges nonces and a MIC derived from the PMK, which is why offline dictionary cracking (not interception) is the attack path against WPA/WPA2-PSK.

## Objectives

- Distinguish WEP, WPA, WPA2, and WPA3 and know why each earlier scheme was deprecated.
- Explain the WPA/WPA2 four-way handshake and how the PMK, PTK, and MIC are derived.
- Compare Personal (PSK) and Enterprise (802.1X / EAP-RADIUS) authentication models.
- Identify which handshake fields an attacker must capture to attempt offline cracking.

## Topics Covered

- RC4 + IV weaknesses in WEP.
- TKIP (WPA) vs. AES-CCMP (WPA2) vs. SAE/GCMP (WPA3).
- PMK / PTK / GTK key hierarchy and the four-way handshake.
- Open, PSK, and Enterprise authentication.
- Protected Management Frames (802.11w) and their impact on attacks.

## Submodules

- [WiFi Encryption Protocols](WiFi-Encryption-Protocols.md) — WEP / WPA / WPA2 / WPA3 encryption mechanisms compared.
- [Wireless Authentication](Wireless-Authentication.md) — authentication models, the four-way handshake, and network configuration.
- [WEP Encryption Mechanism](WEP-Encryption-Mechanism.md) — the RC4 keystream and IV structure behind WEP, and why it fails.
- [WPA Encryption (TKIP)](WPA-Encryption-TKIP.md) — TKIP per-packet keying and the Michael MIC as the WEP stopgap.
- [WPA2 Encryption (AES/CCMP)](WPA2-Encryption-AES-CCMP.md) — AES-CCMP, the modern WPA2 confidentiality and integrity mode.
- [WPA3 Concepts](WPA3-Concepts.md) — SAE, forward secrecy, and protected management frames in WPA3.
- [Four-Way Handshake Process](Four-Way-Handshake-Process.md) — how the PTK is derived and keys are installed between client and AP.

## Tools

- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — validates captured handshakes and cracks PSKs.
- [Wireshark](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireshark-for-WiFi-Analysis.md) — dissects EAPOL frames to inspect the handshake.
- `wpa_supplicant` — reference client for observing association and key exchange.

## Practical Labs

- Capture an EAPOL four-way handshake and identify the ANonce, SNonce, and MIC in Wireshark.
- Compare a WEP-encrypted and a WPA2-encrypted capture side by side to see IV vs. CCMP framing.
- Build a small EAP/RADIUS lab and observe an 802.1X authentication exchange.

## References

- [Wi-Fi Alliance — WPA3](https://www.wi-fi.org/discover-wi-fi/security)
- [RFC 3748 — Extensible Authentication Protocol (EAP)](https://www.rfc-editor.org/rfc/rfc3748)
- [Aircrack-ng — WPA/WPA2 Cracking](https://www.aircrack-ng.org/doku.php?id=cracking_wpa)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — attacking the handshakes introduced here.
- [Advanced WPA-TKIP & WPA3 Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/Readme.md) — modern weaknesses in these protocols.
