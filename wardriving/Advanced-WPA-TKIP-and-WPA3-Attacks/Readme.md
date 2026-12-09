# Advanced WPA-TKIP & WPA3 Attacks

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers modern WPA weaknesses — the clientless PMKID attack, TKIP flaws, and WPA3/Dragonblood.

## Overview

The classic handshake capture needs a connected client and a deauth; the PMKID attack removes both. Many APs volunteer a PMKID in the first EAPOL message on association, letting an attacker collect a crackable hash directly from the AP — no client, no deauth. This module covers PMKID capture with hcxdumptool and conversion with hcxpcapngtool for Hashcat mode 22000, alongside the residual TKIP weaknesses (Beck-Tews) and the WPA3 story: SAE's promise and its Dragonblood side-channel and downgrade flaws.

> PMKID is the clientless shortcut: one association attempt against a vulnerable AP yields a Hashcat-ready hash, sidestepping the "wait for a client and deauth them" dance entirely.

## Objectives

- Perform a clientless PMKID capture against a vulnerable AP.
- Convert captures to Hashcat mode 22000 with hcxpcapngtool.
- Explain residual TKIP weaknesses and the Beck-Tews attack.
- Summarize WPA3 SAE and the Dragonblood downgrade/side-channel attacks.

## Topics Covered

- The PMKID and why some APs leak it.
- Clientless capture with hcxdumptool.
- Format conversion with hcxpcapngtool for Hashcat.
- TKIP weaknesses (Beck-Tews / MIC exploitation).
- WPA3 SAE, transition mode, and Dragonblood.

## Submodules

- [WPA3 and PMKID Attacks](WPA3-and-PMKID-Attacks.md) — clientless PMKID capture and WPA3/Dragonblood weaknesses.
- [hcxdumptool](hcxdumptool.md) — capture PMKIDs and handshakes directly from APs.
- [hcxpcapngtool](hcxpcapngtool.md) — convert captures into Hashcat 22000 hash format.
- [WPA TKIP Attack Methodology](WPA-TKIP-Attack-Methodology.md) — the overall approach to attacking TKIP-protected networks.
- [Beck-Tews Attack](Beck-Tews-Attack.md) — decrypting short TKIP packets and injecting forged frames.
- [Michael Reset Attack](Michael-Reset-Attack.md) — resetting the Michael MIC state to extend TKIP attacks.
- [KRACK Attack](KRACK-Attack.md) — key-reinstallation attacks against the WPA2 four-way handshake.
- [WPA3 Dragonblood Vulnerabilities](Dragonblood-WPA3-Attacks.md) — side-channel and downgrade flaws in WPA3 SAE.

## Tools

- [hcxdumptool](hcxdumptool.md) — clientless PMKID / handshake capture.
- [hcxpcapngtool](hcxpcapngtool.md) — convert pcapng to mode 22000.
- [Hashcat](../Cowpatty-and-Hash-Table-Attacks/Hashcat-WPA-WPA2-Cracking.md) — crack the resulting PMKID/handshake hashes.
- [Wireshark](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireshark-for-WiFi-Analysis.md) — inspect the EAPOL/PMKID field.

## Practical Labs

- Run hcxdumptool against your lab AP and capture a PMKID with no client connected.
- Convert the capture with hcxpcapngtool and crack the PMKID in Hashcat mode 22000.
- Read up on Dragonblood and note which WPA3-transition configurations remain downgradable.

## References

- [hcxdumptool / hcxtools](https://github.com/ZerBea/hcxdumptool)
- [Hashcat — PMKID Attack (mode 22000)](https://hashcat.net/forum/thread-7717.html)
- [Vanhoef & Ronen — Dragonblood (WPA3)](https://wpa3.mathyvanhoef.com/)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — the client-based handshake counterpart.
- [Cowpatty & Hash-Table Attacks](../Cowpatty-and-Hash-Table-Attacks/Readme.md) — cracking the captured hashes.
