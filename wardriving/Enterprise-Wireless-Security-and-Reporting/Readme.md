# Enterprise Wireless Security & Reporting

This closing module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course ties the techniques together in a real engagement and covers enterprise controls and reporting.

## Overview

A wireless assessment is only valuable if it maps to real risk and lands in a clear report. This module walks an end-to-end, real-life WiFi penetration-testing scenario — recon, attack selection, exploitation, and post-exploitation pivoting — then steps up to enterprise concerns: WPA2/WPA3-Enterprise (EAP/RADIUS), VLAN segmentation to contain a compromised wireless segment, and how to document findings, evidence, and remediation for a client. It is where the individual attacks from earlier modules become a coherent methodology and a deliverable.

> Cracking the WiFi is the beginning, not the end — the report's value is in showing how a foothold on the wireless VLAN reaches the assets that matter, and how segmentation and 802.1X would have stopped it.

## Objectives

- Chain reconnaissance, attack, and post-exploitation into one engagement.
- Explain WPA2/WPA3-Enterprise and how VLANs segment wireless traffic.
- Assess the blast radius of a compromised wireless segment.
- Produce a clear report with evidence, risk ratings, and remediation.

## Topics Covered

- End-to-end wireless engagement methodology.
- WPA-Enterprise (EAP / RADIUS / 802.1X) at a high level.
- VLAN segmentation and wireless network isolation.
- Post-exploitation pivoting from the wireless segment.
- Evidence handling, risk rating, and report writing.

## Submodules

- [Real-Life Wi-Fi Penetration Testing Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — an end-to-end engagement walkthrough.
- [VLAN (Virtual Local Area Network)](VLAN(Virtual-Local-Area-Network).md) — segmentation to contain a wireless compromise.
- [Enterprise WPA Attacks (EAP)](Enterprise-WPA-Attacks-EAP.md) — attacking 802.1X/EAP enterprise wireless authentication.
- [EAP Methods](EAP-Methods.md) — PEAP, EAP-TLS, EAP-TTLS, and MSCHAPv2 compared, and where each is exploitable.
- [FreeRADIUS](FreeRADIUS.md) — the RADIUS server, used to build a lab back end and to run a rogue-RADIUS credential-capture attack.
- [RADIUS Server Assessment](RADIUS-Server-Assessment.md) — testing the RADIUS backend behind enterprise Wi-Fi.
- [Wireless Intrusion Detection Systems](Wireless-Intrusion-Detection-Systems.md) — how WIDS/WIPS detect and respond to wireless attacks.
- [Wireless Hardening Best Practices](Wireless-Hardening-Best-Practices.md) — configuration guidance to secure wireless networks.
- [Penetration Test Reporting and Remediation](Penetration-Test-Reporting-and-Remediation.md) — documenting findings and remediation for wireless engagements.

## Tools

- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) suite — recon and cracking during the scenario.
- [Bettercap](../Wireless-Reconnaissance-and-Traffic-Analysis/Bettercap.md) — post-association MITM and pivoting.
- Wireshark / nmap — internal recon after gaining a foothold.
- A reporting template — structure findings, evidence, and remediation.

## Practical Labs

- Run a full mock engagement: recon a target SSID, capture and crack the PSK, then enumerate the internal network.
- Segment your lab with a wireless VLAN and demonstrate that a cracked guest network cannot reach the internal VLAN.
- Write a one-page finding for the WiFi compromise with risk rating, evidence, and remediation.

## References

- [PTES — Reporting](http://www.pentest-standard.org/index.php/Reporting)
- [NIST SP 800-153 — Securing Wireless LANs](https://csrc.nist.gov/pubs/sp/800/153/final)
- [OffSec PEN-210 / OSWP](https://www.offsec.com/courses/pen-210/)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [WPA/WPA2 Cracking](../WPA-WPA2-Cracking/Readme.md) — the core attack used in the scenario.
- [Wireless Reconnaissance & Traffic Analysis](../Wireless-Reconnaissance-and-Traffic-Analysis/Readme.md) — the recon phase of the engagement.
