# Wifipumpkin3

Part of the [Wireless MITM & Rogue Access Points](Readme.md) module — a turnkey rogue-AP framework for building evil twins, captive portals, and credential-harvesting flows during authorized assessments.

## Overview

**Wifipumpkin3** is a rogue access point framework used during authorized wireless security assessments. It is designed to create fake Wi-Fi access points and perform phishing, captive portal, and traffic interception attacks in controlled environments.

- It is commonly used for:
	- Evil Twin attacks
	- Captive portal phishing
	- Credential harvesting
	- Traffic monitoring
	- Rogue AP testing
	- Wireless client behavior analysis

> **Warning:** Wifipumpkin3 impersonates real networks and captures credentials from clients. Operate it only against networks and devices you own or are explicitly authorized to test, inside an isolated lab or a scoped engagement. Running a rogue AP against third parties is illegal in most jurisdictions.

---

## Features

| Feature | Description |
|---|---|
| Rogue Access Point | Creates fake Wi-Fi networks |
| Captive Portal | Displays phishing login pages |
| DNS Spoofing | Redirects victims to fake pages |
| DHCP Server | Assigns IP addresses to clients |
| NAT Support | Internet forwarding through attacker machine |
| Proxy Integration | Intercepts web traffic |
| Plugin Support | Modular attack framework |
| Multi-Interface Support | Separate AP and internet interfaces |

---

## Installation

- Clone Repository

```bash
git clone https://github.com/P0cL4bs/wifipumpkin3.git
```

- Navigate to Directory

```bash
cd wifipumpkin3
```

- Install Python Requirements

```bash
pip install -r requirements.txt
```

- Run Installer

```bash
sudo python3 setup.py install
```

### Install on Debian / Kali Linux

```bash
apt update
```

```bash
apt install -y python3 python3-pip hostapd dnsmasq
```

```bash
apt install wifipumpkin3
```

---

## Verify Installation

```bash
wifipumpkin3 --help
```

---

## Basic Architecture

| Component | Purpose |
|---|---|
| hostapd | Creates fake access point |
| dnsmasq | DHCP and DNS services |
| iptables | NAT and traffic forwarding |
| Captive Portal | Phishing page delivery |
| Proxy Modules | Monitor web traffic |

---

## Syntax

Wifipumpkin3 launches into an **interactive console** (similar to Metasploit's `msfconsole`). You configure the rogue AP by setting options, then start it.

- Start Wifipumpkin3

```bash
wifipumpkin3
```

- Configure and launch from the console

```text
wp3 > set interface wlan0
wp3 > set ssid ARMOUR-CORP
wp3 > set proxy captiveflask
wp3 > start
```

- Run non-interactively from a session file

```bash
wifipumpkin3 --session <session-name> --pulp <script.pulp>
```

---

## Parameters

Common console commands and options inside the Wifipumpkin3 shell:

| Command / Flag | Purpose |
|---|---|
| `set interface <iface>` | Wireless interface used to broadcast the rogue AP |
| `set ssid <name>` | Network name (ESSID) to advertise for the evil twin |
| `set bssid <mac>` | Optional MAC address of the fake AP |
| `set channel <n>` | Wi-Fi channel to broadcast on |
| `set proxy <module>` | Select a proxy/plugin (e.g. `captiveflask`, `noproxy`, `pumpkinproxy`) |
| `mode <accesspoint\|eviltwin>` | Choose AP operating mode |
| `proxies` | List available proxy modules |
| `plugins` | List and toggle attack plugins |
| `start` / `ap` | Launch the rogue access point |
| `clients` | Show currently associated clients |
| `stop` | Tear down the AP and services |
| `--session <name>` | Named session for saved configuration |
| `--pulp <file>` | Run a `.pulp` batch script of console commands |

---

## Basic Usage

- Start Wifipumpkin3

```bash
wifipumpkin3
```

---

## Common Workflow

### 1. Identify Target Network

- Use:

```bash
airodump-ng wlan0mon
```

> Example:

```text
ESSID: ARMOUR-CORP
Channel: 6
```

### 2. Configure Rogue AP

> Set:

| Setting | Example |
|---|---|
| SSID | `ARMOUR-CORP` |
| Channel | `6` |
| Interface | `wlan0` |

### 3. Enable Internet Forwarding

```bash
echo 1 | tee /proc/sys/net/ipv4/ip_forward
```

### 4. Configure NAT

```bash
iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
```

### 5. Launch Fake AP

- Wifipumpkin3 creates:
	- Fake access point
	- DHCP service
	- DNS redirection
	- Captive portal

---

## Captive Portal Attacks

### Typical Scenario

- Victim connects to:

```text
ARMOUR-CORP
```

- Victim is redirected to:
	- Fake login page
	- Fake Microsoft 365 login
	- Fake Wi-Fi password portal

---

## Example Captive Portal Modules

| Portal Type | Purpose |
|---|---|
| Wi-Fi Login | Capture Wi-Fi passwords |
| Office365 | Credential phishing |
| Google Login | Account harvesting |
| Facebook Login | Social engineering |
| Router Login | Credential capture |

---

## DNS Spoofing

- Redirect victims to attacker-controlled pages.

> Example:

```text
facebook.com → attacker IP
```

---

## Deauthentication Integration

- Often combined with:

```bash
aireplay-ng --deauth 0 -a <target-bssid> wlan0mon
```

- Purpose:
	- Disconnect legitimate users
	- Force reconnection to rogue AP

See [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) for the full deauth technique.

---

## Logging and Captured Data

- Wifipumpkin3 may log:
	- HTTP requests
	- DNS requests
	- Captured credentials
	- User agents
	- Connected devices

---

## Example Attack Flow

```text
1. Scan nearby Wi-Fi networks
2. Clone target SSID
3. Launch rogue AP
4. Deauthenticate clients
5. Victim reconnects
6. Captive portal displayed
7. Credentials captured
```

---

## Practical Usage

- Use two interfaces: one dedicated to broadcasting the AP (`wlan0`) and one for upstream internet (`eth0`). Providing real connectivity keeps victims associated and reduces suspicion.
- Match the rogue SSID, channel, and (optionally) BSSID to the target so remembered-network auto-join fires. See [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md).
- Pair the rogue AP with a proxy plugin (`pumpkinproxy`, `captiveflask`) to inspect or modify web traffic in transit, and route captured creds into [Credential-Harvesting](Credential-Harvesting.md).
- Compare against sibling tools: [Wifiphisher](Wifiphisher.md) automates the deauth-plus-portal chain, while [Hostapd](Hostapd.md) + [dnsmasq](dnsmasq.md) give the same primitives with full manual control.

---

## Tips

> **Tip:** Free the wireless stack before starting — run `airmon-ng check kill` so `NetworkManager`/`wpa_supplicant` don't fight hostapd for the interface.

- Confirm the adapter supports AP mode with `iw list` (look for `AP` under *Supported interface modes*) before troubleshooting hostapd failures.
- Save a working configuration as a named `--session` (or a `.pulp` script) so you can relaunch a repeatable lab quickly.
- Keep captured data organized per engagement and purge it securely afterwards — you are holding real credentials.

---

## Security Considerations

Rogue-AP and captive-portal attacks are high-impact and easy to detect if defenders are watching. Document the defensive angle in every report.

**Detection (blue team):**

- A Wireless Intrusion Detection System (WIDS) flags two APs advertising the same SSID with different BSSIDs, sudden signal-strength anomalies, or a known SSID appearing on an unexpected channel.
- Deauthentication floods (the usual precursor) are visible in the air and in AP logs; see [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md).
- Clients receiving a certificate/portal mismatch or an unexpected captive portal on a normally 802.1X/WPA2 network is a strong signal of an evil twin.

**Mitigation (defense):**

- Deploy WPA2/WPA3-Enterprise with 802.1X and server-certificate validation so clients refuse to auto-join a rogue open twin.
- Enable Protected Management Frames (802.11w) to blunt the deauth precursor.
- User awareness: never enter credentials into an unexpected Wi-Fi captive portal; verify HTTPS and certificate warnings.
- See [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md) and [Wireless-DoS-Mitigation](../Wireless-Denial-of-Service-Attacks/Wireless-DoS-Mitigation.md) for the full defensive posture.

---

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| hostapd fails to start | Adapter unsupported, driver issue, or interface busy. Check `systemctl status hostapd`; run `airmon-ng check kill`; verify AP mode with `iw list`. |
| DHCP not working (no client IPs) | dnsmasq conflict or firewall blocking. Restart with `systemctl restart dnsmasq` and confirm no other DHCP server is bound to the interface. |
| No internet for victims | NAT/forwarding not configured. Verify `iptables -t nat -L` and that `net.ipv4.ip_forward` is `1`; confirm the upstream (`eth0`) interface has connectivity. |
| Clients don't associate | SSID/channel mismatch, weak signal, or PMF on the real AP. Match the SSID/channel and deauth clients off the legitimate AP first. |
| Captive portal not shown | Proxy/plugin not selected or DNS not redirecting. Check `set proxy captiveflask` and that dnsmasq answers with the attacker IP. |

---

## Useful Linux Commands

- Check Wireless Interfaces

```bash
iwconfig
```

- Monitor Wireless Devices

```bash
airmon-ng
```

- Kill Conflicting Services

```bash
airmon-ng check kill
```

- Restart NetworkManager

```bash
systemctl restart NetworkManager
```

---

## References

- [Wifipumpkin3 GitHub Repository](https://github.com/P0cL4bs/wifipumpkin3)
- [Wifipumpkin3 Documentation](https://wifipumpkin3.github.io/)
- [hostapd Documentation](https://w1.fi/hostapd/)
- [dnsmasq man page](https://thekelleys.org.uk/dnsmasq/doc.html)

---

## Related

- [Wireless MITM & Rogue Access Points](Readme.md) — module index
- [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — rogue AP technique
- [Wifiphisher](Wifiphisher.md) — comparable phishing framework
- [WiFi-Pineapple](WiFi-Pineapple.md) — hardware rogue AP platform
- [Airbase-ng](Airbase-ng.md) — low-level AP creation
- [Hostapd](Hostapd.md) — full-featured software access point
- [dnsmasq](dnsmasq.md) — DHCP and DNS for the rogue AP
- [Captive-Portal-Attacks](Captive-Portal-Attacks.md) — cloning portals to harvest credentials
- [Credential-Harvesting](Credential-Harvesting.md) — collecting captured credentials
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — deauth to capture clients
- Social Engineering — captive-portal credential theft

---
