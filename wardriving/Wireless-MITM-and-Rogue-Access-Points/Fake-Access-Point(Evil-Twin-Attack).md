# Fake Access Point (Evil Twin Attack)

Part of the [Wireless MITM & Rogue Access Points](Readme.md) module — the end-to-end evil-twin technique that impersonates a trusted SSID to intercept traffic and harvest credentials.

## Overview

A **Fake Access Point (Fake AP)** — also known as an **Evil Twin Attack** — is a wireless attack in which a rogue Wi-Fi access point is stood up to impersonate a legitimate network. The attacker clones the target's **SSID**, presents a stronger or more attractive signal, and lures clients into associating so their traffic can be monitored, modified, or redirected to a phishing captive portal.

The attack exploits a fundamental design gap in Wi-Fi: **clients trust an SSID (network name), not the specific access point (BSSID) that advertises it.** Devices configured to auto-join a remembered network will happily associate with any AP broadcasting that name, regardless of the underlying hardware.

> **Warning:** Running an evil twin against a network you do not own or lack written authorization to test is illegal in most jurisdictions. This note is for authorized penetration testing, red-team engagements, and lab research only. See [Legal and Ethical Considerations](#legal-and-ethical-considerations).

## Theory

An evil twin does **not** need the real network's password. It relies on two behaviours:

- **SSID trust** — the client identifies networks by name, so a matching SSID looks legitimate.
- **Signal preference and auto-join** — most clients associate with the strongest matching AP and reconnect automatically. Boosting the rogue AP's signal (or deauthenticating clients from the real AP) tips that choice toward the attacker.

Once a client associates, the attacker sits inline as a **man-in-the-middle (MITM)**, controlling DHCP, DNS, and the default gateway. From that position they can capture cleartext traffic, strip or downgrade TLS, inject content, or serve a captive portal that phishes the Wi-Fi passphrase or account credentials.

## How It Works

1. **Clone the target network** — copy the SSID (network name); optionally match the channel and encryption type, or run the twin open to reduce friction.
2. **Boost or match signal** — position the rogue AP closer or at higher transmit power so it is the preferred association target.
3. **Deauthenticate clients (optional)** — force devices off the real AP with [deauth frames](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) so they roam to the twin.
4. **Clients reconnect** — devices auto-associate with the stronger fake AP, believing it is legitimate.
5. **Intercept traffic** — capture credentials and session cookies, run DNS spoofing, or inject malicious content as the MITM.

### Key Characteristics

| Property | Evil Twin behaviour |
| --- | --- |
| SSID | **Same** as the target network |
| BSSID (MAC) | **Different** from the legitimate AP |
| Encryption | Often weaker or open (in downgrade / captive-portal scenarios) |
| Captive portal | Frequently hosted to harvest Wi-Fi or login credentials |

### Potential Impacts

- **Credential harvesting** — Wi-Fi passphrases, login credentials via a fake portal.
- **Session hijacking** — stealing cookies or active sessions.
- **Traffic interception** — monitoring HTTP, DNS, and metadata.
- **Content injection** — inserting malicious scripts or redirects.

## Commands

Bring up the wireless interface in monitor mode with `airmon-ng`, then create the rogue AP with [airbase-ng](Airbase-ng.md):

```bash
# Enable monitor mode
airmon-ng start wlan0

# Create a fake AP named "FreeWifi" on channel 6
airbase-ng -e "FreeWifi" -c 6 wlan0mon
```

`airbase-ng` creates a tap interface (`at0`). Give it an address and enable routing to provide (optional) upstream Internet:

```bash
# Bring up and address the tap interface
ifconfig at0 up
ifconfig at0 10.0.0.1 netmask 255.255.255.0

# Enable IPv4 forwarding
echo 1 > /proc/sys/net/ipv4/ip_forward

# NAT client traffic out through the uplink (eth0)
iptables --flush
iptables --table nat --append POSTROUTING --out-interface eth0 -j MASQUERADE
iptables --append FORWARD --in-interface at0 -j ACCEPT
```

Hand out DHCP leases and control DNS with [dnsmasq](dnsmasq.md) to redirect victims to a captive/login page:

```bash
# Start dnsmasq from a config that sets DHCP range + DNS overrides
dnsmasq -C dnsmasq.conf
```

> **Tip:** For a more capable software AP with WPA2/WPA-Enterprise support and fine-grained control, use [hostapd](Hostapd.md) instead of `airbase-ng`, paired with `dnsmasq` for DHCP/DNS.

## Example / Lab Walkthrough

**Objective:** Stand up an open evil twin of a lab SSID and confirm a test client auto-associates and receives a lease.

**Requirements:**
- A monitor-mode-capable adapter (see [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md)).
- Aircrack-ng suite (`airmon-ng`, `airbase-ng`), `dnsmasq`, `iptables`.
- A controlled lab SSID and a disposable test client. **Authorized environment only.**

**Steps:**
1. `airmon-ng start wlan0` to enter monitor mode.
2. `airbase-ng -e "LabSSID" -c 6 wlan0mon` to broadcast the twin.
3. Address `at0`, enable forwarding, and configure NAT (see [Commands](#commands)).
4. Start `dnsmasq` to serve DHCP and DNS.
5. (Optional) Deauth the client from the real AP with [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md) so it roams to the twin.

**Expected output:** The client associates with the twin's BSSID, receives a `10.0.0.x` lease, and its DNS/HTTP requests appear on the attacker host.

**Cleanup:**
```bash
airmon-ng stop wlan0mon
iptables --flush
iptables --table nat --flush
echo 0 > /proc/sys/net/ipv4/ip_forward
```

### Automated Frameworks

Turnkey tools chain deauth, AP creation, DHCP/DNS, and captive portals automatically:

- [Wifiphisher](Wifiphisher.md) — phishing-driven evil-twin framework with prebuilt portal scenarios.
- [Wifipumpkin3](Wifipumpkin3.md) — modular rogue-AP framework with plugins and proxies.
- [bettercap](../Wireless-Reconnaissance-and-Traffic-Analysis/Bettercap.md) — MITM, sniffing, and traffic manipulation once clients are connected.
- [WiFi Pineapple](WiFi-Pineapple.md) — hardware rogue-AP and auditing platform.
- **Fluxion** — automated Evil Twin + captive-portal handshake capture:

```bash
git clone https://github.com/FluxionNetwork/fluxion.git
cd fluxion
./fluxion.sh
```

## Best Practices

- Test in a controlled lab or an engagement with explicit scope covering wireless and rogue-AP attacks.
- Match the target channel and, where relevant, the encryption type so the twin is convincing to both clients and analysts reviewing the assessment.
- Pair the twin with a realistic [captive portal](Captive-Portal-Attacks.md) and document every credential captured for the client report.
- Clean up interfaces, `iptables`, and forwarding after each run to avoid leaving a live open AP.

## Security Considerations

Evil-twin attacks capture credentials and intercept traffic; treat all captured data as sensitive and handle it under the engagement's rules of engagement.

### Detection (Blue Team)

- Identify **duplicate SSIDs advertising different BSSIDs (MAC addresses)**.
- Monitor for abnormal signal-strength variations for a known SSID.
- Deploy a [Wireless Intrusion Detection System (WIDS/WIPS)](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) to flag rogue APs.
- Watch for unexpected certificate or captive-portal warnings on client devices.

### Mitigation

**For users:**
- Avoid connecting to unknown or open Wi-Fi networks.
- Verify network authenticity before connecting.
- Use a VPN on untrusted networks.
- Heed HTTPS and certificate warnings.

**For organizations:**
- Deploy **WPA3** or **WPA2-Enterprise (802.1X)** with server-certificate validation so clients authenticate the network, not just vice versa.
- Enforce certificate-based authentication and disable insecure EAP fallbacks.
- Deploy WIDS/WIPS to detect and locate rogue APs.
- Disable automatic Wi-Fi connection to open/known SSIDs on managed devices.

> **Note:** WPA3-Transition mode can be abused by a rogue AP to force a WPA3 → WPA2 downgrade — see [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md).

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| `airbase-ng` fails to start | Interface not in monitor mode — run `airmon-ng start wlan0` and target `wlan0mon`. |
| Clients see the twin but won't associate | Real AP signal is stronger — increase TX power or deauth clients with [aireplay-ng](../WEP-Cracking-Techniques/Aireplay-ng.md). |
| Client associates but has no IP | `dnsmasq` not serving DHCP on `at0` — check the config's `dhcp-range` and that `at0` is up and addressed. |
| No Internet for connected clients | IP forwarding disabled or NAT missing — `echo 1 > /proc/sys/net/ipv4/ip_forward` and re-apply the `iptables` MASQUERADE rule for the correct uplink. |
| Interference from `NetworkManager` | Managed processes reclaim the interface — `airmon-ng check kill` before starting. |
| Captive portal not loading | DNS not redirected — point `dnsmasq` DNS answers to the attacker IP (`10.0.0.1`). |

## Legal and Ethical Considerations

- Performing evil-twin attacks without permission is **illegal**.
- Always obtain **explicit written authorization** before testing.
- Use controlled lab environments for learning and research.

## Summary

A **Fake Access Point (Evil Twin Attack)** exploits user trust in familiar Wi-Fi networks. It is effective against weak configurations and unaware users, but strong authentication (WPA3 / WPA2-Enterprise with certificate validation), encryption, and WIDS/WIPS monitoring significantly reduce the risk.

## References

- [aircrack-ng: airbase-ng documentation](https://www.aircrack-ng.org/doku.php?id=airbase-ng)
- [Wifiphisher](https://github.com/wifiphisher/wifiphisher)
- [WiFiPumpkin3](https://github.com/mh4x0f/wifipumpkin3)
- [hostapd Documentation](https://w1.fi/hostapd/)
- [dnsmasq Manual](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html)

## Related
- [Airbase-ng](Airbase-ng.md) — creates the rogue access point
- [Hostapd](Hostapd.md) — full-featured software AP alternative
- [dnsmasq](dnsmasq.md) — DHCP and DNS services for the twin
- [Wifiphisher](Wifiphisher.md) — automates evil-twin phishing
- [Wifipumpkin3](Wifipumpkin3.md) — rogue AP attack framework
- [Bettercap](../Wireless-Reconnaissance-and-Traffic-Analysis/Bettercap.md) — MITM and traffic manipulation once clients connect
- [WiFi-Pineapple](WiFi-Pineapple.md) — hardware evil-twin platform
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces clients onto the twin
- [Captive-Portal-Attacks](Captive-Portal-Attacks.md) — harvests credentials via a fake portal
- [Credential-Harvesting](Credential-Harvesting.md) — collecting captured credentials
- Social Engineering — captive-portal credential harvesting
- [WPA3-and-PMKID-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — rogue AP used to force a WPA3-Transition downgrade to WPA2
- [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) — blue-team detection of rogue APs
- [Wireless MITM & Rogue Access Points](Readme.md) — module index
