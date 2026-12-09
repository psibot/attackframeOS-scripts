# Wireless Security Measures & Bypass

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course examines the non-cryptographic access controls operators rely on — and why each one fails against a determined attacker.

## Overview

Beyond encryption, WiFi operators often layer on "security" controls such as MAC address filtering and SSID hiding, believing they keep unauthorized devices out. This module shows why those measures provide obscurity, not security: MAC addresses are sent in cleartext and trivially spoofed, and a "hidden" SSID is still leaked by probe and association frames. Understanding these bypasses is essential both for realistic offensive testing and for advising clients not to depend on them.

> MAC filtering and hidden SSIDs are speed bumps, not walls — both are defeated with passive observation and a one-line reconfiguration of the attacker's own interface.

## Objectives

- Explain why MAC filtering and SSID cloaking do not provide real security.
- Enumerate an AP's allowed MAC addresses by observing associated clients.
- Spoof a permitted MAC address to bypass an access control list.
- Recover a hidden/cloaked SSID from captured management frames.

## Topics Covered

- Common wireless access controls and their false sense of security.
- MAC address filtering and how ACLs are enforced.
- MAC spoofing to impersonate an allowed client.
- Hidden SSID / network cloaking and how the name still leaks.
- Advising clients on defense-in-depth vs. obscurity.

## Submodules

- [Wireless Security Measures & Bypass](Wireless-Security-Measures-and-Bypass.md) — overview of common controls and their weaknesses.
- [MAC Address Filtering and Spoofing](MAC-Address-Filtering-and-Spoofing.md) — enumerating allowed MACs and spoofing to bypass the filter.
- [Hidden SSID and Network Cloaking](Hidden-SSID-and-Network-Cloaking.md) — why cloaked SSIDs are still discoverable.
- [Access Point Identification](Access-Point-Identification.md) — fingerprinting APs by BSSID, ESSID, channel, and vendor.

## Tools

- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — observe associated clients and reveal hidden SSIDs on association.
- `macchanger` — spoof the adapter's MAC to a permitted address.
- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — force a reassociation to leak a cloaked SSID.

## Practical Labs

- Enumerate the MAC addresses connected to a filtered AP, then spoof one with `macchanger` and join.
- Configure an AP to hide its SSID, then recover the name by capturing a client (re)association.
- Write a short client recommendation explaining why these controls should not be relied upon.

## References

- [Aircrack-ng — airodump-ng](https://www.aircrack-ng.org/doku.php?id=airodump-ng)
- [GNU macchanger](https://github.com/alobbs/macchanger)
- [NIST SP 800-153 — Guidelines for Securing WLANs](https://csrc.nist.gov/pubs/sp/800/153/final)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Wireless Reconnaissance & Traffic Analysis](../Wireless-Reconnaissance-and-Traffic-Analysis/Readme.md) — the recon that feeds these bypasses.
- [Wireless MITM & Rogue Access Points](../Wireless-MITM-and-Rogue-Access-Points/Readme.md) — spoofing extended to whole APs.
