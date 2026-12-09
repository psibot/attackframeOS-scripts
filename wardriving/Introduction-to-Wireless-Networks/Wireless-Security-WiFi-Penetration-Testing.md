# Wireless Security & WiFi Penetration Testing

Part of the [Introduction to Wireless Networks](Readme.md) module — this note frames the full course: master wireless security testing, Wi-Fi attacks, WPA/WPA2 exploitation, WEP cracking, wireless reconnaissance, deauthentication attacks, MITM attacks, and advanced wireless penetration testing techniques using real-world practical labs.

> **Warning:** Every technique in this course — packet capture, deauthentication, rogue access points, and handshake cracking — is legal only against networks you own or have **explicit written authorization** to test. Wireless attacks readily cross into neighbouring networks and airspace; scope carefully and stay within an isolated RF lab.

---

## Course Information

| Detail | Value |
|---|---|
| Duration | 1 Month / 4 Weeks / 30 Hours |
| Level | Advanced |
| Modules | 14 |
| Format | Hands-on Labs |

---

## Course Overview

The Advanced Wireless Networks Penetration Testing course is designed for ethical hackers, penetration testers, red team operators, wireless security analysts, and cybersecurity professionals who want to specialize in wireless network security assessments. This course covers wireless networking fundamentals, IEEE 802.11 standards, encryption mechanisms, wireless reconnaissance, DoS attacks, WEP exploitation, WPA/WPA2 attacks, Man-in-the-Middle attacks, packet injection, MAC spoofing, and advanced wireless cracking methodologies.

---

## Prerequisites

- Basic networking knowledge
- Familiarity with Linux command line
- Understanding of TCP/IP networking
- Basic cybersecurity concepts
- Compatible wireless adapter for labs

---

## Course Modules

### 01. Introduction to Wireless Networks

- Introduction to Wireless Networks
- Wireless Transmission Standards
- 802.11 Wireless Network Types (a/b/g/n/ac/ax)
- Wireless Architecture
- Wireless Communication Basics
- Frequency Bands and Channels

### 02. Wireless Encryption & Authentication

- Wireless Encryption Standards
- Wireless Authentication Methods
- WEP Encryption Mechanism
- WPA Encryption (TKIP)
- WPA2 Encryption (AES/CCMP)
- WPA3 Concepts
- Authentication Handshakes
- Four-Way Handshake Process

### 03. Wireless Network Cards in Linux

- Wireless Network Cards in Linux
- Wireless Interface Configuration
- Monitor Mode Activation
- Packet Injection Capabilities
- Wireless Adapter Compatibility
- Driver Configuration
- iwconfig and iw Commands

### 04. Wireless Security Measures & Bypass

- MAC Address Filtering
- MAC Address Spoofing (Macchanger)
- ESSID Broadcast Configuration
- Hidden SSID Discovery Techniques
- Wireless Coverage Limitation
- Security Misconfigurations
- Access Point Identification

### 05. Wireless Reconnaissance & Traffic Analysis

- Wireless Network Discovery
- Airodump-ng Packet Capture
- Access Point Enumeration
- Client Device Identification
- Signal Strength Analysis
- Channel Hopping
- Wireless Traffic Analysis
- Packet Capture and Filtering

### 06. Wireless Denial-of-Service Attacks

- RF Jamming Attacks
- CSMA/CA Jamming
- Deauthentication Attacks (Aireplay-ng)
- Network Traffic Disruption
- Channel Flooding
- Association Flooding
- Wireless DoS Mitigation

### 07. Wireless MITM & Rogue Access Points

- Wireless MITM Concepts
- Rogue Access Points (Airbase-ng)
- Evil Twin Attacks
- Traffic Interception
- Session Hijacking
- Captive Portal Attacks
- Client Isolation Bypass
- Credential Harvesting

### 08. WEP Cracking Techniques

- WEP Encryption Weaknesses
- Initialization Vectors (IVs)
- IV Collection Techniques
- ARP Replay Attack
- Packet Injection for IV Generation
- Keystream Reuse Exploitation
- Aircrack-ng WEP Cracking
- Fragmentation Attack

### 09. Chop-Chop & Packet Replay Attacks

- Chop-Chop Attack Methodology
- PTW Attack
- KoreK Attack
- Packet Replay Techniques
- Interactive Packet Replay
- Traffic Manipulation
- Generating Packets Without Key Knowledge

### 10. Caffe Latte Attack

- Fake Access Point Creation
- Client-Side Wireless Attacks
- Caffe Latte Attack Methodology
- Wireless Client Exploitation
- Attacking Disconnected Clients
- Gratuitous ARP Generation

### 11. WPA/WPA2 Cracking

- WPA/WPA2 Encryption Analysis
- Four-Way Handshake Capture
- Dictionary Attacks
- Hash Cracking with Aircrack-ng
- Hashcat for WPA Cracking
- Rainbow Table Attacks
- MIC Failure Exploitation
- PMKID Attack Technique

### 12. Cowpatty & Hash Table Attacks

- Cowpatty Attack Methodology
- Pre-Computed Hash Tables
- Rainbow Table Generation
- Offline WPA Cracking
- Optimized Cracking Performance
- Custom Wordlist Generation

### 13. Advanced WPA/TKIP Attacks

- WPA TKIP Attack Methodology
- Beck-Tews Attack
- Michael Reset Attack
- TKIP Weaknesses Exploitation
- Advanced Wireless Exploitation
- KRACK Attack Concepts
- WPA3 Dragonblood Vulnerabilities

### 14. Enterprise Wireless Security & Reporting

- Enterprise WPA Attacks (EAP)
- RADIUS Server Assessment
- Wireless Intrusion Detection Systems
- Wireless Hardening Best Practices
- Penetration Test Reporting
- Remediation Recommendations
- Wireless Security Policy Development

---

## Learning Outcomes

- Assess wireless network security posture comprehensively
- Configure wireless adapters for penetration testing (monitor mode, injection)
- Discover hidden SSIDs and enumerate wireless infrastructure
- Perform wireless DoS and deauthentication attacks
- Crack WEP encryption using multiple attack techniques
- Capture and crack WPA/WPA2 handshakes
- Deploy evil twin and rogue access point attacks
- Conduct wireless Man-in-the-Middle attacks
- Perform advanced WPA/TKIP exploitation
- Provide wireless hardening and remediation recommendations

---

## Hands-On Labs

- Dedicated wireless penetration testing lab
- Multiple access points with various encryption (WEP, WPA, WPA2)
- Enterprise wireless with RADIUS server
- Compatible wireless adapters (monitor mode + injection)
- Isolated RF environment for safe testing
- Packet capture and analysis stations
- Rogue AP simulation environment

---

## Certification Preparation

- OSWP (Offensive Security Wireless Professional)
- CEH Wireless module
- CompTIA Security+ wireless domain
- CWSP (Certified Wireless Security Professional)

---

## Meet Your Instructor

**Armour Infosec Security Team** — *Wireless Security Researcher & Instructor*

Our wireless security instructors specialize in RF security, wireless protocol analysis, and enterprise wireless assessments. They have conducted wireless penetration tests across industries using the same tools and techniques taught in this course.

**Certifications:** OSWP, CEH, CWSP, CompTIA Security+

---

## What Students Say

> "The hands-on wireless lab is amazing. Actually capturing handshakes and cracking WPA2 brings theory to life in an unforgettable way."
>
> — **Saurabh T.**, Network Engineer

> "Comprehensive coverage from WEP to advanced WPA attacks. The evil twin and MITM modules are incredibly practical for real assessments."
>
> — **Pallavi D.**, Security Analyst

> "Essential skills for any penetration tester. The Chop-Chop, Caffe Latte, and advanced TKIP attack labs are extremely hands-on."
>
> — **Karthik R.**, Pentester

---

## Frequently Asked Questions

**Q. Do I need my own wireless adapter?**

We provide compatible adapters during in-person training. For online students, we recommend specific adapter models that support monitor mode and packet injection.

**Q. Is this legal to practice?**

All practice is done in our isolated RF lab environment. We teach responsible testing ethics and legal considerations for authorized wireless assessments.

**Q. Does this cover WPA3?**

Yes. We cover WPA3 concepts and known vulnerabilities including Dragonblood attacks, though WPA3 exploitation is more limited by design.

**Q. What tools will I learn?**

Aircrack-ng suite (airodump-ng, aireplay-ng, airbase-ng), Cowpatty, Macchanger, Wireshark, Tcpdump, Hashcat, and enterprise wireless testing tools.

**Q. How is the wireless lab set up?**

Our lab uses dedicated access points in an RF-shielded environment. Multiple APs are configured with WEP, WPA, and WPA2 for progressive attack practice.

**Q. Can I take this independently?**

Yes. This module can be taken independently or as part of the complete Certified Information Security Expert program.

---

_Source: <https://www.armourinfosec.com/training/wireless-security/>_

## Related
- [Introduction to Wireless Networks](Readme.md) — parent module index
- [Wireless-Penetration-Testing](Wireless-Penetration-Testing.md) — parent wireless testing module
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — encryption standards securing WiFi
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — WiFi authentication mechanisms
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — attacking WPA/WPA2 networks
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — attacking legacy WEP networks
