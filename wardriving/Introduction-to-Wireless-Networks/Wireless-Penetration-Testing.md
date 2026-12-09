# Wireless Penetration Testing

Part of the [Introduction to Wireless Networks](Readme.md) module.

- Wireless Penetration Testing is the process of assessing the security of wireless networks by identifying vulnerabilities, misconfigurations, and weaknesses in authentication, encryption, and network design.

> **Warning:** Every technique below — capturing handshakes, deauthenticating clients, and standing up rogue access points — is disruptive and may capture credentials. Only run these against networks you own or have **explicit written authorization** to test. Unauthorized wireless testing is illegal in most jurisdictions.

## Map of Contents

### Foundations & concepts
- [Wireless-Security-WiFi-Penetration-Testing](Wireless-Security-WiFi-Penetration-Testing.md) — overall WiFi testing overview
- [Module-WiFi-Penetration-Testing](Module-WiFi-Penetration-Testing.md) — module study outline
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — WEP/WPA/WPA2/WPA3 schemes
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — WiFi authentication models
- [Wi-Fi-Protected-Setup(WPS)](../WPA-WPA2-Cracking/Wi-Fi-Protected-Setup(WPS).md) — WPS and its weaknesses
- [VLAN(Virtual-Local-Area-Network)](../Enterprise-Wireless-Security-and-Reporting/VLAN(Virtual-Local-Area-Network).md) — network segmentation concept

### Hardware
- [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) — monitor-mode adapter selection
- [Wireless-Network-Interface-Cards(WNICs)](../Wireless-Network-Cards-and-Adapters/Wireless-Network-Interface-Cards(WNICs).md) — wireless NIC fundamentals
- [WiFi-Pineapple](../Wireless-MITM-and-Rogue-Access-Points/WiFi-Pineapple.md) — rogue-AP auditing device
- [TP-Link-EAP110-Access-Point](../Wireless-Network-Cards-and-Adapters/TP-Link-EAP110-Access-Point.md) — access-point lab hardware

### Tools
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — main wireless auditing suite
- [Airbase-ng](../Wireless-MITM-and-Rogue-Access-Points/Airbase-ng.md) — rogue access-point creation
- [Wifiphisher](../Wireless-MITM-and-Rogue-Access-Points/Wifiphisher.md) — automated phishing/evil-twin framework
- [Wifipumpkin3](../Wireless-MITM-and-Rogue-Access-Points/Wifipumpkin3.md) — rogue-AP MITM framework

### Attacks
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — breaking legacy WEP encryption
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — WPA/WPA2 handshake cracking
- [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — clientless PMKID capture and WPA3/Dragonblood attacks
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forcing client disconnects
- [Deauthentication-Attacks-Not-Working-on-AX5400-Wi-Fi-6-Router](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks-Not-Working-on-AX5400-Wi-Fi-6-Router.md) — WiFi-6 deauth troubleshooting
- [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) — rogue evil-twin AP
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](../Enterprise-Wireless-Security-and-Reporting/Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — end-to-end engagement walkthrough

## Objectives

- Identify unauthorized or rogue access points

- Detect weak or deprecated encryption protocols

- Capture and analyze wireless traffic

- Test authentication and access control mechanisms

- Evaluate network resilience against wireless attacks

---

## Wardriving

- Wardriving is the practice of discovering wireless networks while moving through an area using a wireless-enabled device.

### Purpose

- Discover hidden SSIDs

- Identify open or insecure networks

- Map wireless coverage and signal strength

### Tools

- Kismet

- NetStumbler

- Airodump-ng

---

## Types of Wireless Networks

### WPAN (Wireless Personal Area Network)

- Range: Approximately 10–30 feet

- Designed for personal device communication

- Examples: Bluetooth, Zigbee

---

### WLAN (Wireless Local Area Network)

- Provides network access within a limited area (home, office, campus)

- Uses Access Points (APs) for connectivity

- Based on IEEE 802.11 standards

---

### WMAN (Wireless Metropolitan Area Network)

- Covers large geographic areas such as cities

- Interconnects multiple WLANs

#### Technologies

- IEEE 802.16 (WiMAX)

- Cellular networks (2G, 3G, 4G, 5G)

---

## IEEE 802.11 Standards

- Defined by the Institute of Electrical and Electronics Engineers (IEEE), the 802.11 family specifies wireless LAN communication standards.

### Structure

- 802 Committee: Defines networking standards

- 802.11 Working Group: Focuses on wireless LAN technologies

### Common Standards

| Standard          | Frequency | Maximum Data Rate |
|------------------|----------|------------------|
| 802.11a          | 5 GHz    | 54 Mbps          |
| 802.11b          | 2.4 GHz  | 11 Mbps          |
| 802.11g          | 2.4 GHz  | 54 Mbps          |
| 802.11n          | 2.4/5 GHz| Up to 600 Mbps   |
| 802.11ac         | 5 GHz    | > 1 Gbps          |
| 802.11ax (WiFi 6)| 2.4/5 GHz| Improved efficiency and throughput |

> Reference: https://en.wikipedia.org/wiki/IEEE_802.11

---

## WiFi Terminology

### SSID (Service Set Identifier)

- Human-readable network name

- Identifies a wireless network (e.g., `Office_WiFi`)

---

### ESSID (Extended Service Set Identifier)

- Logical network name shared across multiple access points

- Used in extended networks

---

### BSSID (Basic Service Set Identifier)

- Unique MAC address of the access point

- 48-bit identifier

---

### Channel (CH)

- Frequency channel used for communication

- Common range: Channels 1–11 (2.4 GHz band)

#### Best Practice

- Use non-overlapping channels: 1, 6, or 11

- Avoid interference with neighboring networks

---

### Encryption (ENC)

- Defines the security mechanism used by the network:

	- WEP (deprecated and insecure)

	- WPA (legacy)

	- WPA2 (recommended minimum)

	- WPA3 (current best practice)

---

### BSS (Basic Service Set)

- A single wireless network cell

- Consists of one AP and connected clients

---

### ESS (Extended Service Set)

- Multiple BSS networks interconnected

- Provides seamless coverage over a larger area

---

### NAV (Network Allocation Vector)

- Virtual carrier sensing mechanism
- Defines a time window to avoid packet collisions

---

### RTS/CTS (Request to Send / Clear to Send)

- Control frames used to manage transmission
- Helps reduce collisions in congested environments

---

## WiFi Penetration Testing Methodology

### 1. Reconnaissance

- Identify available networks

- Collect SSID, BSSID, channel, and encryption details

```bash
airodump-ng wlan0mon
```

---

### 2. Enable Monitor Mode

- Switch the wireless interface to monitor mode for packet capture:

```bash
airmon-ng start wlan0
```

---

### 3. Packet Capture

- Capture authentication handshakes and traffic:

```bash
airodump-ng -c <channel> --bssid <BSSID> -w capture wlan0mon
```

---

### 4. Deauthentication Attack

- Force clients to disconnect and reconnect to capture handshake data:

```bash
aireplay-ng --deauth 10 -a <BSSID> wlan0mon
```

---

### 5. Password Cracking

- Attempt to recover the network key using a wordlist:

```bash
aircrack-ng -w wordlist.txt capture.cap
```

---

## Common Wireless Attacks

### Deauthentication Attack

- Disrupts client connections from the access point

- Used to trigger handshake capture


---

### Evil Twin Attack

- Creates a rogue access point mimicking a legitimate network

- Used to capture user credentials


---

### WPA/WPA2 Handshake Capture

- Captures authentication exchange

- Enables offline password cracking


---

### WEP Cracking

- Exploits weak initialization vectors (IVs)

- Easily breakable with sufficient traffic


---

### Rogue Access Point

- Unauthorized access point connected to the network

- Often used for internal attacks


---

## Security Best Practices

- Use WPA3 or at minimum WPA2 with AES encryption

- Disable WPS (Wi-Fi Protected Setup)

- Enforce strong password policies

- Regularly monitor wireless traffic

- Segment networks (guest vs internal)

- Use VPNs on untrusted networks


---

## Summary

- Wireless networks introduce unique attack surfaces

- Understanding IEEE 802.11, channels, and encryption is essential

- Tools such as Aircrack-ng enable effective testing

- Security depends on proper configuration, monitoring, and user awareness

---

## Security Considerations

Wireless attacks operate at Layer 2 over the air, so the same techniques that make them effective also leave detectable RF and frame-level artifacts. Understanding the defensive angle both sharpens an engagement's findings and shapes the remediation advice in the final report.

### Detection (Blue Team)

- **Deauthentication / disassociation floods** — a sudden burst of deauth or disassoc frames (especially from a spoofed AP BSSID) is the classic signature of handshake-capture and DoS attacks. A Wireless Intrusion Detection System (WIDS) flags these.
- **Rogue / Evil Twin APs** — watch for duplicate ESSIDs advertised on different channels or from an unexpected BSSID/OUI, and for sudden signal-strength anomalies. A rogue AP mimicking a corporate SSID is a strong indicator of an Evil Twin.
- **Excessive probe/beacon activity** — beacon floods and abnormal probe-request volume indicate framework tooling (e.g. mdk4) is active.
- **Monitor-mode adapters** cannot be seen passively, but their downstream attacks (injection, deauth) are visible on the medium.

### Mitigation

| Control | Effect |
| --- | --- |
| WPA3-SAE (or WPA2-AES minimum) | Removes offline-dictionary exposure of the 4-way handshake (SAE is resistant to offline cracking). |
| 802.11w (Protected Management Frames) | Cryptographically protects management frames, defeating most deauth/disassoc attacks. |
| Disable WPS | Eliminates the Pixie-Dust / PIN brute-force path entirely. |
| WIDS/WIPS + rogue-AP scanning | Detects and can auto-contain Evil Twin and rogue APs. |
| Strong passphrase + network segmentation | Raises cracking cost and limits blast radius if a key is recovered. |

> **Tip:** When reporting, always pair each offensive finding with the specific control above that neutralizes it — 802.11w for deauth attacks, WPA3 for handshake cracking, WPS-off for Pixie-Dust — so remediation is actionable.

---

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| `airmon-ng start wlan0` succeeds but no `wlan0mon` appears | Interfering processes hold the interface — run `airmon-ng check kill` first, then restart monitor mode. |
| Adapter not listed by `iw dev` / `airmon-ng` | Chipset lacks a Linux driver or the USB adapter is not passed through to the VM; verify with `lsusb` and load the correct driver. |
| Handshake never captured despite deauth | Wrong channel or no clients associated — lock `airodump-ng` to the exact `-c <channel>` and `--bssid`, and wait for a client to reconnect. |
| Deauth frames sent but client stays connected | Target uses 802.11w (Protected Management Frames); deauth is mitigated — pivot to other vectors. |
| `aircrack-ng` reports "No valid WPA handshakes found" | Capture is incomplete; confirm the EAPOL 4-way handshake in Wireshark before cracking. |
| Packet injection test fails (`aireplay-ng --test`) | Adapter/driver does not support injection — use a known-good chipset (Atheros AR9271, Realtek RTL8812AU). |

---

## References

- [IEEE 802.11 Standard](https://standards.ieee.org/ieee/802.11/7028/) — the wireless LAN specification, including management/control/data frames and 802.11w.
- [Aircrack-ng Documentation](https://www.aircrack-ng.org/documentation.html) — reference for the tooling used throughout this workflow.
- [OWASP Testing Guide — Wireless](https://owasp.org/www-project-web-security-testing-guide/) — methodology alignment for reporting.
- [OffSec PEN-210 / OSWP](https://www.offsec.com/courses/pen-210/) — the industry-standard wireless pentest curriculum.

---

## Related
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — encryption schemes targeted in WiFi attacks
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — authentication models behind WiFi security
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — primary WPA/WPA2 attack workflow
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — legacy WEP attacks
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — main wireless auditing suite
- [Introduction to Wireless Networks](Readme.md) — parent module
- Navigate: [Wireless Security & WiFi Penetration Testing](../Readme.md) · Network Sniffing · Password Cracking · IDS IPS Firewalls and Honey Pots

---
