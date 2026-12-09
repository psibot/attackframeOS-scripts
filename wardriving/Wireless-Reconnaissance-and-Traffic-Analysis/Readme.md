# Wireless Reconnaissance & Traffic Analysis

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers discovering networks and clients over the air and capturing the frames that later attacks depend on.

## Overview

Reconnaissance is the backbone of every wireless engagement: before cracking, deauthing, or spinning up a rogue AP, you must map the RF environment — which APs exist, on what channels and bands, using what encryption, and which clients are associated. This module builds a repeatable methodology and drills the core capture tools, from `airodump-ng` and Kismet for discovery to Wireshark and tcpdump for frame-level analysis, plus visualization with airgraph-ng and interface control with `iw`/`iwconfig`. Good recon output (BSSID, channel, cipher, client list) is the input to every subsequent module.

> Channel is everything: an adapter parked on the wrong channel sees nothing, so lock `airodump-ng` to the target's channel (`-c`) before attempting any capture or injection.

## Objectives

- Follow a repeatable wireless reconnaissance methodology.
- Discover APs and associated clients, recording BSSID, channel, band, and cipher.
- Capture 802.11 frames and handshakes to file for offline analysis.
- Analyze captured traffic frame-by-frame and reveal hidden SSIDs.

## Topics Covered

- Passive vs. active discovery and channel hopping.
- Live AP/client enumeration with airodump-ng.
- Alternative discovery and mapping with Kismet, Bettercap, and airgraph-ng.
- Interface inspection and control with iw / iwconfig.
- Frame-level analysis with Wireshark and tcpdump; hidden-SSID discovery.

## Submodules

- [Wireless Reconnaissance Methodology](Wireless-Reconnaissance-Methodology.md) — the repeatable recon workflow.
- [Airodump-ng](Airodump-ng.md) — live AP/client discovery and capture.
- [Airgraph-ng](Airgraph-ng.md) — visualize client-to-AP relationships from a capture.
- [iw and iwconfig](iw-and-iwconfig.md) — inspect and configure the wireless interface.
- [Kismet](Kismet.md) — passive detector, sniffer, and WIDS.
- [Bettercap](Bettercap.md) — modular recon and MITM framework.
- [Wireshark for WiFi Analysis](Wireshark-for-WiFi-Analysis.md) — deep frame dissection of captures.
- [Tcpdump Wireless Capture](Tcpdump-Wireless-Capture.md) — lightweight CLI packet capture.
- [Hidden SSID Discovery](Hidden-SSID-Discovery.md) — recovering cloaked network names.
- [Access Point and Client Enumeration](Access-Point-and-Client-Enumeration.md) — mapping APs and associated stations from captures.
- [Signal Strength Analysis](Signal-Strength-Analysis.md) — using RSSI to locate and approach target networks.
- [Channel Hopping](Channel-Hopping.md) — sweeping channels to discover all nearby networks.

## Tools

- [airodump-ng](Airodump-ng.md) — primary discovery and capture tool.
- [Kismet](Kismet.md) — passive, channel-hopping detection and logging.
- [Bettercap](Bettercap.md) — recon plus active MITM modules.
- [Wireshark](Wireshark-for-WiFi-Analysis.md) / [tcpdump](Tcpdump-Wireless-Capture.md) — offline and CLI traffic analysis.
- [airgraph-ng](Airgraph-ng.md) — relationship graphs from CSV captures.

## Practical Labs

- Run `airodump-ng` to enumerate all nearby APs, then lock onto one channel and capture to a file.
- Generate a client-to-AP relationship graph from an airodump CSV with airgraph-ng.
- Open a capture in Wireshark, filter on `wlan.fc.type_subtype`, and identify beacon, probe, and EAPOL frames.

## References

- [Aircrack-ng — airodump-ng](https://www.aircrack-ng.org/doku.php?id=airodump-ng)
- [Kismet Documentation](https://www.kismetwireless.net/docs/)
- [Wireshark — 802.11 Capture Setup](https://wiki.wireshark.org/CaptureSetup/WLAN)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Wireless Denial-of-Service Attacks](../Wireless-Denial-of-Service-Attacks/Readme.md) — deauth uses the client list recon produces.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — consumes the captured handshakes.
