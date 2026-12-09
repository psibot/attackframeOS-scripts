# WiFi Pineapple

A hardware rogue-AP and wireless-auditing platform from the [Wireless MITM & Rogue Access Points](Readme.md) module, purpose-built to run evil-twin and man-in-the-middle attacks out of the box.

## Overview

- **WiFi Pineapple** is a specialized wireless auditing device developed by Hak5, widely used in **penetration testing and red team operations** to assess WiFi security.

- It is designed to **simulate rogue access points** and exploit how devices automatically connect to known or trusted networks.

- Compared to a Kali laptop with USB adapters, the Pineapple bundles the radios, the OS (a purpose-built OpenWrt fork), and an integrated attack framework (**PineAP**) into a single plug-and-play appliance managed through a web UI.

> **Warning:** A WiFi Pineapple impersonates real networks and can intercept client traffic and credentials. Operate it **only** against SSIDs and clients you are explicitly authorized to test, inside a scoped engagement — running PineAP in a populated area will capture bystander devices and is unlawful without consent.

## Core Concept

- The WiFi Pineapple works by abusing a behavior in WiFi clients:

	- Devices constantly send **probe requests** (e.g., "Is my home WiFi here?")

	- Pineapple responds: "Yes, I am that network"

	- Device connects automatically → attacker gains control point

- This technique is known as:

	- **Evil Twin Attack**

	- **Rogue Access Point Attack**

- The auto-response engine that answers probe requests for any SSID is historically called the **Karma attack**; on the Pineapple it is exposed through **PineAP**.

## Installation / Setup

The Pineapple ships with firmware pre-installed; "installation" here means initial provisioning and connecting the device to your attack host.

```bash
# Connect the Pineapple over USB-C (Mark VII) or USB (Nano/Tetra).
# The device presents a network interface to the host, typically 172.16.42.1.

# Bring up the host-side interface (interface name varies)
sudo ip link set eth1 up
sudo ip addr add 172.16.42.42/24 dev eth1

# First-boot provisioning wizard (set admin password, SSID, root shell)
# Open the web UI in a browser:
#   http://172.16.42.1:1471
```

```bash
# SSH access for CLI control after provisioning
ssh root@172.16.42.1
```

```bash
# Share the host's internet to the Pineapple so victim traffic can be relayed.
# Hak5 provides wp7.sh (Mark VII) / wp6.sh for NAT/masquerade setup:
sudo ./wp7.sh
```

> **Note:** Modules (phishing portals, credential loggers, DNS tools) are installed from the **Modules** section of the web UI and require the Pineapple to have internet connectivity through the shared host uplink.

## Key Features

### 1. Rogue Access Point (Evil Twin)

- Mimics legitimate WiFi networks
- Tricks devices into connecting automatically
- Enables traffic interception

### 2. Karma / PineAP (Auto-Response)

- Responds to all probe requests
- Captures devices searching for known SSIDs

### 3. Packet Capture & Analysis

- Captures network traffic
- Supports tools like [tcpdump](../Wireless-Reconnaissance-and-Traffic-Analysis/Tcpdump-Wireless-Capture.md) and [Wireshark](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireshark-for-WiFi-Analysis.md)

### 4. Deauthentication Attacks

- Forces clients off real AP
- Pushes them toward the Pineapple

### 5. Modular Framework

- Install modules for:
    - Phishing portals
    - Credential harvesting
    - DNS spoofing
    - Traffic logging

### 6. Web-Based Management UI

- Easy-to-use dashboard
- Remote management capability

## Popular Models

| Model | Bands | Notes |
|---|---|---|
| **Mark VII** | Dual-band 2.4 / 5 GHz | Latest generation, improved performance/UI, USB-C powered |
| **Nano** | 2.4 GHz | Compact and portable, good for field testing, limited vs Mark VII |
| **Tetra** (legacy) | Dual-band 2.4 / 5 GHz | Multiple radios, more powerful than Nano, discontinued but still used |

## Basic Attack Workflow

1. Power on Pineapple
2. Connect via web UI (`http://172.16.42.1:1471`)
3. Enable **Recon mode** (scan nearby APs and clients)
4. Start **PineAP (Karma engine)**
5. Launch **Deauth attack** (optional — push clients off the real AP)
6. Capture connections
7. Analyze traffic / credentials

## Practical Usage

- **Penetration testing** — assess enterprise WiFi security and test employee awareness against rogue APs.
- **Red team engagements** — simulate real-world rogue AP attacks and capture credentials via phishing portals.
- **Security research** — study client probe/auto-join behavior and analyze wireless protocols.
- **Training & labs** — hands-on learning for evil-twin and MITM attacks.

## Advantages

- Plug-and-play compared to manual tools
- No complex setup like Kali + adapters
- Integrated attack framework (PineAP + modules)
- Highly portable

## Limitations

- Expensive compared to USB adapters
- Limited customization vs full Kali Linux
- Some attacks ineffective against:
    - WPA3 (SAE) networks
    - Clients that enforce proper certificate validation (HTTPS / HSTS)
    - Modern devices using **MAC randomization**, which weakens probe-based Karma targeting

## Comparison with External Adapters

| Feature | WiFi Pineapple | External Adapter (Kali) |
|---|---|---|
| Ease of Use | High | Medium |
| Flexibility | Medium | Very High |
| Automation | Built-in | Manual |
| Cost | High | Low |
| Learning Value | Moderate | High |

## Tips

- Combine Pineapple with **Kali Linux** for advanced attacks the appliance can't script natively.
- Use directional antennas for better targeting and to reduce collateral captures.
- Monitor logs continuously during engagements.
- Always inform stakeholders and confirm scope **before** enabling PineAP.

## Security Considerations

**Detection (blue team)**

- Deploy a **Wireless Intrusion Detection System (WIDS)** to flag duplicate SSIDs advertised from an unexpected BSSID/OUI, or a known SSID appearing on an anomalous channel.
- Watch for **excessive deauthentication frames** — the common precursor that pushes clients onto the twin.
- Alert on APs whose BSSID does not match the authorized corporate AP inventory, and on a flood of probe-response frames answering arbitrary SSIDs (Karma/PineAP signature).

**Mitigation (defense)**

- Deploy **WPA3-SAE** or **802.1X (WPA2/3-Enterprise)** with server-certificate validation so clients authenticate the network, not just the SSID.
- Enable **Protected Management Frames (802.11w)** to blunt deauthentication attacks.
- Configure managed clients to **disable auto-join** for open networks and to forget stale/open SSIDs, defeating Karma-style probe abuse.
- Enforce HTTPS-only (HSTS preload) so intercepted portals cannot silently downgrade or spoof trusted sites.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Web UI unreachable at `172.16.42.1:1471` | Host-side interface not up or wrong IP — bring the USB interface up and assign `172.16.42.42/24` |
| Clients connect but have no internet | Uplink sharing/NAT not configured — run `wp7.sh`/`wp6.sh` and verify masquerade rules on the host |
| PineAP captures nothing | Recon/PineAP daemon disabled, or modern clients use MAC randomization — target specific SSIDs and pair with a deauth |
| Deauth has no effect | Target network enforces 802.11w (PMF) — deauth injection is blocked; pivot to a different technique |
| Modules fail to install | Pineapple has no internet — ensure host uplink sharing is active before opening the Modules page |
| Device overheating / reboots | Insufficient USB power — use a powered hub or the supplied USB-C adapter |

## References

- [Hak5 WiFi Pineapple](https://shop.hak5.org/products/wifi-pineapple) — official product page and hardware specs.
- [WiFi Pineapple Documentation](https://docs.hak5.org/wifi-pineapple/) — setup, PineAP, and module guides.
- [Karma Attack (original research)](https://theta44.org/karma/) — the probe-response technique PineAP is built on.
- [IEEE 802.11w-2009](https://standards.ieee.org/ieee/802.11w/3623/) — Protected Management Frames, the deauth defense.

## Related

- [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — evil-twin platform use
- [Wifipumpkin3](Wifipumpkin3.md) — software rogue AP equivalent
- [Wifiphisher](Wifiphisher.md) — phishing automation alternative
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — client deauth capability
- [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md) — adapter alternatives
- [Wireless MITM & Rogue Access Points](Readme.md) — module index
