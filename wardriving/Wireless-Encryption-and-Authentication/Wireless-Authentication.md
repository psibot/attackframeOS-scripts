# Wireless Authentication and Network Configuration

Part of the [Wireless Encryption & Authentication](Readme.md) module. Wireless authentication mechanisms define how devices connect and gain access to a wireless network. Understanding these methods is essential for both secure configuration and penetration testing.

## Overview

Authentication in 802.11 is the step where a station proves it is allowed to *join* a network, and it is distinct from encryption, which protects data once the station is associated. Because the radio medium is open to anyone within range, weak authentication schemes — Open, Shared Key, and MAC filtering — provide little more than a speed bump to an attacker with a monitor-mode adapter. Modern deployments rely on WPA2/WPA3-Personal (a pre-shared key validated through the four-way handshake) or WPA-Enterprise (per-user credentials validated by a RADIUS server over 802.1X/EAP). This note surveys the authentication models, the default-configuration risks that undermine them, and the hardening measures used to raise the bar.

> **Note:** Authentication and association are separate 802.11 states. A client can *associate* with an Open network yet still be unable to exchange traffic if the encryption keys (e.g., WEP) do not match. WPA/WPA2/WPA3 fold real cryptographic proof into the join process, which is why they replaced the legacy methods below.

## Authentication Methods

The four historic and current models trade off convenience against real access control:

| Method | Mechanism | Backend | Security |
| --- | --- | --- | --- |
| Open Authentication | No credential at association | None | None — access control absent |
| Shared Key (WEP) | WEP challenge/response | None | Broken — leaks keystream |
| MAC Authentication | MAC allow-list | Local AP table | Minimal — MACs are spoofable |
| EAP (Enterprise) | 802.1X + EAP method | RADIUS server | Strong — per-user, centralized |

### 1. Open Authentication

- Allows any device to authenticate with the Access Point (AP)

- No authentication credentials required at the association stage

- Commonly used in:

  - Open networks

  - Legacy WEP-based networks

#### Characteristics

- Device can associate freely with the AP

- Communication is only possible if encryption keys (e.g., WEP) match

- Provides no real access control

---

### 2. Shared Key Authentication

- Based on a challenge-response mechanism using WEP

#### Process

1. AP sends an unencrypted challenge text to the client

2. Client encrypts the challenge using the shared WEP key

3. Client sends the encrypted response back to the AP

4. AP verifies correctness and grants access

#### Weaknesses

- Both plaintext and encrypted challenge are transmitted

- Enables attackers to derive keystream

- Considered less secure than open authentication

- Does not rely on external authentication servers (e.g., RADIUS)

> **Warning:** Shared Key is *weaker* than Open Authentication. Capturing one challenge/response pair yields a plaintext-ciphertext pair, so the attacker recovers a valid RC4 keystream and can inject or forge traffic without ever knowing the WEP key. See [Keystream-Reuse-Exploitation](../WEP-Cracking-Techniques/Keystream-Reuse-Exploitation.md).

---

### 3. MAC Address Authentication

- Uses the device’s MAC address for access control

#### Characteristics

- AP maintains a whitelist of allowed MAC addresses

- Only listed devices can connect

#### Weaknesses

- MAC addresses can be easily spoofed

- Provides minimal security

> **Tip:** An allowed MAC is broadcast in the clear in every frame header. An attacker simply runs `airodump-ng` to read an associated client's MAC, then clones it with `macchanger`. See [MAC-Address-Filtering-and-Spoofing](../Wireless-Security-Measures-and-Bypass/MAC-Address-Filtering-and-Spoofing.md).

---

### 4. EAP Authentication (Enterprise Security)

- Based on the Extensible Authentication Protocol (EAP)

- Common in WPA/WPA2/WPA3 Enterprise environments

#### Characteristics

- Uses a backend authentication server (e.g., RADIUS)

- Supports multiple methods:

  - EAP-TLS

  - PEAP

  - EAP-TTLS

- Provides strong, centralized authentication

---

## Commands

Quick reference for observing and testing authentication behavior. Use only against networks you are authorized to assess.

```bash
# Put the adapter into monitor mode
sudo airmon-ng start wlan0

# Survey nearby APs — note ENC / AUTH columns (OPN, WEP, WPA2, MGT for enterprise)
sudo airodump-ng wlan0mon

# Read an allowed client MAC, then clone it to bypass MAC filtering
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF wlan0mon
sudo ip link set wlan0 down
sudo macchanger -m 11:22:33:44:55:66 wlan0
sudo ip link set wlan0 up
```

```bash
# Capture a WPA/WPA2-PSK four-way handshake to attempt offline cracking
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w capture wlan0mon
# In a second terminal, force a reauth to speed up handshake capture
sudo aireplay-ng --deauth 5 -a AA:BB:CC:DD:EE:FF wlan0mon
```

> **Warning:** Deauthentication frames forcibly disconnect legitimate users and are disruptive and often illegal without written authorization. Only run them within an approved engagement scope.

## Default Router Configurations

- Default credentials are often left unchanged, creating security risks.

### Common Reference Sources

- http://www.routerpasswords.com/

- https://router-network.com/

- https://192-168-1-1ip.mobi/default-router-passwords-list/

---

## Wireless Network Hardening Techniques

### 1. Hiding Wireless Network (SSID Cloaking)

- Disables SSID broadcast

- Network name is not visible in standard scans

#### Note

- SSID can still be discovered through packet capture

---

### 2. Wireless SSID Broadcast
- Controls whether the network name is publicly advertised
- Disabling broadcast provides minimal security

---

### 3. Wireless MAC Filtering
- Restricts access based on MAC address
- Easily bypassed via MAC spoofing

---

### 4. Network Segmentation
- Separates networks into different zones (e.g., VLANs)
- Limits lateral movement within the network

---

### 5. Guest Network Configuration
- Isolates guest users from internal network resources
- Typically configured with:
  - Internet-only access
  - Client isolation enabled

---

## Open Source Firewall Solutions

Open-source firewalls are widely used for network security, segmentation, and traffic control.

---

### 1. pfSense

- Based on FreeBSD  

- Advanced routing, VPN, and firewall capabilities  

---

### 2. IPFire

- Linux-based firewall distribution  

- Focus on security and ease of use  

---

### 3. ClearOS

- Designed for small businesses  

- Includes gateway, server, and network management features  

---

### 4. OPNsense

- Fork of pfSense  

- Modern UI and frequent updates  

---

### 5. DD-WRT

- Custom router firmware  

- Adds advanced features to consumer routers  

---

## Best Practices

- Deploy WPA2-Personal (AES-CCMP) at minimum; prefer WPA3-Personal (SAE) where clients support it.
- Use WPA-Enterprise (802.1X/EAP-TLS with certificates) for corporate networks so credentials are per-user and revocable.
- Never leave default AP/router administrative credentials in place.
- Treat SSID cloaking and MAC filtering as *obscurity*, not security — layer them on top of strong encryption, never as a substitute.
- Segment guest and IoT devices onto isolated VLANs with client isolation enabled.
- Enable Protected Management Frames (802.11w) to blunt deauthentication attacks.

## Security Considerations

Open, Shared Key, and MAC-based authentication all fail against a passive attacker with a monitor-mode adapter because the identifying material (or an exploitable keystream) travels in the clear. Enterprise EAP raises the bar substantially, but misconfigured supplicants that skip server-certificate validation remain vulnerable to rogue-RADIUS credential theft.

**Detection (blue team):**

- Monitor for MAC addresses appearing from two physical locations or with impossible roaming — a sign of MAC cloning.
- Alert on floods of deauthentication/disassociation frames, which precede handshake-capture and evil-twin attacks. See [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md).
- Watch RADIUS logs for repeated EAP failures or authentications against an unexpected NAS/AP.

**Mitigation:**

- Enforce WPA3-SAE or WPA2 with a long, high-entropy passphrase to make offline cracking infeasible.
- Require server-certificate validation on all EAP supplicants to defeat rogue RADIUS servers.
- Deploy a Wireless IDS and enable 802.11w management-frame protection. See [Wireless-DoS-Mitigation](../Wireless-Denial-of-Service-Attacks/Wireless-DoS-Mitigation.md) and [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md).

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| AP shows `OPN` but no traffic passes | Open auth succeeded but WEP keys mismatch — supply the correct key or the network is captive-portal gated |
| Client rejected despite correct password | MAC filtering enabled — clone an allowed MAC, or the AP uses Enterprise auth requiring 802.1X credentials |
| `airodump-ng` shows `MGT` in ENC column | Network uses WPA-Enterprise (EAP/RADIUS); PSK cracking does not apply — target the EAP exchange instead |
| No four-way handshake captured | No client reauthenticated — send a targeted deauth (authorized only) or wait for a natural join |
| Hidden SSID not visible in scan | SSID cloaking is on — capture a probe/association frame to reveal it. See [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md) |

## References

- [IEEE 802.11-2020 — Wireless LAN MAC and PHY Specifications](https://standards.ieee.org/standard/802_11-2020.html)
- [RFC 3748 — Extensible Authentication Protocol (EAP)](https://www.rfc-editor.org/rfc/rfc3748)
- [Wi-Fi Alliance — Security](https://www.wi-fi.org/discover-wi-fi/security)
- [Aircrack-ng — Cracking WPA/WPA2](https://www.aircrack-ng.org/doku.php?id=cracking_wpa)

## Key Takeaways

- Open and Shared Key authentication are outdated and insecure

- MAC filtering provides minimal protection

- EAP-based authentication is the most secure option

- Default credentials must always be changed

- Network segmentation and guest isolation improve security posture

- Open-source firewalls provide flexible and powerful network protection

## Related
- [Wireless Encryption & Authentication](Readme.md) — parent module index
- [WiFi-Encryption-Protocols](WiFi-Encryption-Protocols.md) — encryption underpins authentication
- [Wi-Fi-Protected-Setup(WPS)](../WPA-WPA2-Cracking/Wi-Fi-Protected-Setup(WPS).md) — WPS authentication shortcut
- [VLAN(Virtual-Local-Area-Network)](../Enterprise-Wireless-Security-and-Reporting/VLAN(Virtual-Local-Area-Network).md) — segmentation with authentication
- [TP-Link-EAP110-Access-Point](../Wireless-Network-Cards-and-Adapters/TP-Link-EAP110-Access-Point.md) — AP authentication configuration
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — attacking PSK authentication
- [MAC-Address-Filtering-and-Spoofing](../Wireless-Security-Measures-and-Bypass/MAC-Address-Filtering-and-Spoofing.md) — bypassing MAC authentication
- [EAP-Methods](../Enterprise-Wireless-Security-and-Reporting/EAP-Methods.md) — EAP-TLS, PEAP, and EAP-TTLS in enterprise auth
- [Four-Way-Handshake-Process](Four-Way-Handshake-Process.md) — how WPA/WPA2-PSK proves identity
