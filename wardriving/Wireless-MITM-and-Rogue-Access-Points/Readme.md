# Wireless MITM & Rogue Access Points

This module of the [Wireless Security & WiFi Penetration Testing](../Readme.md) course covers impersonating legitimate networks to intercept traffic and harvest credentials.

## Overview

Clients trust SSIDs, not APs. That trust lets an attacker stand up a rogue access point advertising a target's network name — an "evil twin" — and lure clients onto attacker-controlled infrastructure. This module covers building rogue APs from primitives (airbase-ng, hostapd, dnsmasq) and via turnkey frameworks (Wifiphisher, Wifipumpkin3) and hardware (WiFi Pineapple), then chaining them with captive portals and DNS control to run a full man-in-the-middle, capture credentials, or serve phishing pages. Deauthing clients off the real AP is a common precursor to push them onto the twin.

> An evil twin doesn't need the real network's password — it exploits the client's willingness to auto-join a remembered SSID, then captures whatever the user types into a convincing captive portal.

## Objectives

- Explain the evil-twin / rogue-AP attack and why SSID trust enables it.
- Build a rogue AP from scratch with airbase-ng or hostapd + dnsmasq.
- Deploy a captive portal to harvest WPA passphrases or credentials.
- Automate the full attack with Wifiphisher, Wifipumpkin3, or a WiFi Pineapple.

## Topics Covered

- SSID trust and client auto-join behavior.
- Rogue AP creation with airbase-ng and hostapd.
- DHCP/DNS control with dnsmasq and traffic redirection.
- Captive portals and credential harvesting.
- Framework-driven and hardware-based evil twins.

## Submodules

- [Fake Access Point (Evil-Twin Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — the evil-twin concept and end-to-end setup.
- [Airbase-ng](Airbase-ng.md) — create a rogue AP from the aircrack-ng suite.
- [Hostapd](Hostapd.md) — a full-featured software access point.
- [dnsmasq](dnsmasq.md) — DHCP and DNS services for the rogue AP.
- [Wifiphisher](Wifiphisher.md) — automated evil-twin and phishing framework.
- [Wifipumpkin3](Wifipumpkin3.md) — rogue-AP framework with modules and plugins.
- [WiFi Pineapple](WiFi-Pineapple.md) — hardware rogue-AP and auditing platform.
- [Captive Portal Attacks](Captive-Portal-Attacks.md) — cloning captive portals to harvest credentials via a rogue AP.
- [Credential Harvesting](Credential-Harvesting.md) — collecting captured credentials from evil-twin and phishing flows.

## Tools

- [airbase-ng](Airbase-ng.md) / [hostapd](Hostapd.md) — stand up the fake AP.
- [dnsmasq](dnsmasq.md) — hand out addresses and control DNS.
- [Wifiphisher](Wifiphisher.md) / [Wifipumpkin3](Wifipumpkin3.md) — automate the attack and portals.
- [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) — deauth clients off the legitimate AP.

## Practical Labs

- Build an open evil twin of your lab SSID with hostapd + dnsmasq and observe a client auto-joining.
- Run Wifiphisher to present a firmware-upgrade captive portal and capture a submitted passphrase.
- Chain a deauth of the real AP with a rogue AP to force a client migration.

## References

- [Wifiphisher](https://github.com/wifiphisher/wifiphisher)
- [WiFiPumpkin3](https://github.com/mh4x0f/wifipumpkin3)
- [hostapd Documentation](https://w1.fi/hostapd/)

## Related

- [Wireless Security & WiFi Penetration Testing](../Readme.md) — course index.
- [Wireless Denial-of-Service Attacks](../Wireless-Denial-of-Service-Attacks/Readme.md) — the deauth that pushes clients onto the twin.
- [Wireless Security Measures & Bypass](../Wireless-Security-Measures-and-Bypass/Readme.md) — MAC/SSID spoofing at the client level.
