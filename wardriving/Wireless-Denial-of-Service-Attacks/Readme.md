# Wireless Denial-of-Service Attacks

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers disrupting WiFi availability — primarily deauthentication — and why modern protections increasingly blunt it.

## Overview

802.11 management frames were historically unauthenticated, letting anyone forge a deauthentication frame that kicks a client off its AP. This module covers the classic deauth attack and its dual use: pure denial of service, and — more importantly for pentesting — forcing a client to reconnect so its four-way handshake can be captured. It also confronts the modern reality that Protected Management Frames (802.11w), mandatory in WPA3 and common on Wi-Fi 6 hardware, make blanket deauth unreliable, using an AX5400 router as a concrete case study.

> Deauth is the pentester's handshake-forcing lever far more often than a genuine DoS goal; when 802.11w is enforced, forged deauth frames are rejected and you need a different capture strategy (e.g., PMKID).

## Objectives

- Explain how forged deauthentication frames disconnect clients.
- Use deauth both to deny service and to force a handshake capture.
- Target a single client vs. broadcasting to all clients on an AP.
- Recognize why 802.11w / WPA3 / Wi-Fi 6 hardware defeats naive deauth.

## Topics Covered

- Unauthenticated management frames and the deauth/disassoc primitives.
- Deauth for DoS vs. deauth to trigger reassociation.
- Targeted vs. broadcast deauthentication.
- Protected Management Frames (802.11w) and their effect.
- Case study: deauth failing against an AX5400 Wi-Fi 6 router.

## Submodules

- [Deauthentication Attacks](Deauthentication-Attacks.md) — forging deauth frames with aireplay-ng for DoS and handshake capture.
- [Deauthentication Attacks Not Working on AX5400 Wi-Fi 6 Router](Deauthentication-Attacks-Not-Working-on-AX5400-Wi-Fi-6-Router.md) — why 802.11w / Wi-Fi 6 blocks the attack.
- [RF Jamming Attacks](RF-Jamming-Attacks.md) — physical-layer radio jamming to deny wireless service.
- [CSMA/CA Jamming](CSMA-CA-Jamming.md) — abusing the CSMA/CA medium-access protocol to starve the channel.
- [Channel and Association Flooding](Channel-and-Association-Flooding.md) — flooding APs with association/auth frames to exhaust resources.
- [Beacon Flood Attack](Beacon-Flood-Attack.md) — injecting forged beacons to spawn hundreds of fake SSIDs and degrade clients.
- [Wireless DoS Mitigation](Wireless-DoS-Mitigation.md) — 802.11w and detection controls that blunt wireless DoS.

## Tools

- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — the `--deauth` primitive.
- [airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — identify targets and confirm a captured handshake.
- [Bettercap](../Wireless-Reconnaissance-and-Traffic-Analysis/Bettercap.md) — alternative deauth via its WiFi module.
- `mdk4` — flooding and extended deauth/beacon attacks.

## Practical Labs

- Deauthenticate a single client from your lab AP and capture the resulting WPA handshake in airodump-ng.
- Compare a broadcast deauth vs. a targeted deauth and observe client behavior.
- Enable 802.11w (PMF) on the AP and confirm that forged deauth frames no longer disconnect the client.

## References

- [Aircrack-ng — Deauthentication](https://www.aircrack-ng.org/doku.php?id=deauthentication)
- [IEEE 802.11w — Protected Management Frames](https://standards.ieee.org/ieee/802.11w/3717/)
- [Aireplay-ng Documentation](https://www.aircrack-ng.org/doku.php?id=aireplay-ng)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — the handshake deauth helps you capture.
- [Advanced WPA-TKIP & WPA3 Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/Readme.md) — clientless PMKID capture when deauth fails.
