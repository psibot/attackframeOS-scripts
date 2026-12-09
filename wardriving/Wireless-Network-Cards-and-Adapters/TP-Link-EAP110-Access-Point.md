# TP-Link EAP110 Access Point

The TP-Link EAP110 is an entry-level indoor wireless access point used as the target AP for the labs in [Wireless Network Cards & Adapters](Readme.md). It is part of TP-Link’s Omada ecosystem, enabling centralized management of multiple devices, and its simple 802.11b/g/n radio makes it an ideal, controllable subject for WPA/WPA2 and 802.1X practice.

## Overview

- Designed for indoor wireless coverage.
- Supports centralized management via the Omada Controller.
- Suitable for small-scale deployments and lab environments.
- Single-band 2.4 GHz radio — predictable for capture and injection exercises.

> **Note:** The EAP110 is not a penetration-testing adapter. It is the *access point* (the target) in the lab, not the attacker's radio. The attacking client still needs a monitor-mode-capable adapter — see [Monitor Mode Activation](Monitor-Mode-Activation.md).

## Technical Specifications

| Feature | Details |
|---|---|
| Wireless Standard | IEEE 802.11b/g/n |
| Frequency Band | 2.4 GHz |
| Maximum Throughput | Up to 300 Mbps |
| Antennas | 2× Internal Omni-directional |
| Ethernet Port | 1× Fast Ethernet (10/100 Mbps) |
| Power Supply | Passive PoE (adapter included) |
| Mounting Options | Ceiling / Wall |
| Management | Standalone or Omada Controller |

## Architecture

The EAP110 operates as a thin access point that bridges wireless clients onto a wired Ethernet segment. It can run **standalone** (configured directly through its own web UI) or **controller-managed** (adopted by an Omada Controller — software, hardware, or cloud — which pushes SSID, VLAN, and security policy). In a lab, standalone mode is simplest: you set an SSID and encryption, and the AP begins beaconing on a 2.4 GHz channel. Wireless clients associate through the standard 802.11 process — beacon, probe, authentication, association — and, for WPA/WPA2-PSK, complete the [four-way handshake](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md) that offensive tooling targets.

## Key Features

### Centralized Management

- Managed using the TP-Link Omada Controller.
- Supports:
    - Device monitoring
    - Configuration management
    - Firmware updates
    - Remote access

### Wireless Capabilities

- Supports multiple SSIDs (up to 8).
- Guest network support with captive portal.
- Basic load balancing features.

### Security Features

- Supported encryption protocols:
    - WEP
    - WPA/WPA2-PSK
    - WPA/WPA2-Enterprise (802.1X)
- Additional controls:
    - MAC address filtering
    - VLAN tagging
    - Basic rogue AP detection

## Deployment Use Cases

- Small office / home office (SOHO).
- Retail shops and cafes.
- Educational labs and testing environments.
- Entry-level enterprise deployments.

## Limitations

- Operates only on 2.4 GHz (no dual-band support).
- Limited throughput due to the Fast Ethernet port.
- No WPA3 support.
- Not suitable for high-density or high-performance environments.

## Pentesting and Lab Relevance

> **Warning:** Only attack an access point you own or are explicitly authorized to test. The credentials and scenarios below apply to a private lab AP. Running these techniques against third-party networks is illegal.

The EAP110 is a safe, controllable target for practising core wireless attacks in an isolated lab:

- WPA/WPA2 handshake capture — see [Four-Way Handshake Capture](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md) and [WPA and WPA2 Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md).
- Deauthentication testing — see [Deauthentication Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md).
- Evil twin / rogue AP simulations — see [Fake Access Point (Evil Twin Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md).
- Testing weak-password configurations against a dictionary.
- Basic 802.1X authentication scenarios — see [Enterprise WPA Attacks (EAP)](../Enterprise-Wireless-Security-and-Reporting/Enterprise-WPA-Attacks-EAP.md).

Limitations for security testing:

- Does not support WPA3-related attack scenarios (no SAE/Dragonblood practice — use a WPA3-capable AP instead; see [WPA3 Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md)).
- Limited advanced enterprise security features.

## Comparison with Other Models

| Model | Band | Speed | WPA3 Support | Use Case |
|---|---|---|---|---|
| EAP110 | 2.4 GHz | 300 Mbps | No | Basic / Lab |
| EAP225 | Dual Band | 1200 Mbps | Limited | SMB |
| EAP610 | Dual Band (WiFi 6) | 1800+ Mbps | Yes | Enterprise |

## Best Practices

- **Isolate the lab.** Keep the EAP110 on a segregated VLAN or a stand-alone switch so attack traffic (deauth floods, evil-twin beacons) never leaks onto production or neighbouring networks. See [VLAN (Virtual Local Area Network)](../Enterprise-Wireless-Security-and-Reporting/VLAN(Virtual-Local-Area-Network).md).
- **Choose a quiet channel.** On 2.4 GHz pick channel 1, 6, or 11 and avoid overlapping with nearby APs to keep captures clean.
- **Change default credentials.** Replace the factory web-UI login before use; even a lab AP left on defaults is a soft target.
- **Cycle test SSIDs and PSKs.** Use deliberately weak keys for cracking labs, then reset to strong ones so the device is not a standing liability.
- **Keep firmware current** for controller-managed deployments to close known management-plane flaws.

## Security Considerations

Because the EAP110 predates WPA3, its strongest realistic protection is WPA2-AES with a long random passphrase (or WPA2-Enterprise with 802.1X). WPA/TKIP and WEP should never be enabled outside a deliberate cracking exercise.

- **Detection:** A wireless IDS (see [Wireless Intrusion Detection Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md)) can flag the deauthentication floods, spoofed-BSSID evil twins, and abnormal association rates generated during testing. The EAP110's own "basic rogue AP detection" can surface a cloned SSID broadcasting on a different BSSID.
- **Mitigation:** Enable 802.11w (management frame protection) where the client base supports it to blunt deauthentication attacks; enforce WPA2-AES/WPA2-Enterprise; disable WEP/TKIP; apply MAC filtering as defence-in-depth (not a primary control — MACs are trivially spoofed, see [MAC Address Filtering and Spoofing](../Wireless-Security-Measures-and-Bypass/MAC-Address-Filtering-and-Spoofing.md)); and segment guest traffic with VLAN tagging and a captive portal.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Web UI at `tplinkeap.net` unreachable | Client not on the AP's subnet — connect via Ethernet or the default SSID first, then browse to the IP (e.g. `https://192.168.2.254/`). |
| Cannot capture a handshake | No client is associated, or no client re-authenticates — send a targeted deauth to force a reconnection, then re-capture. |
| Handshake capture shows WPA but crack fails | Wrong/weak wordlist, or the captured handshake is incomplete — recapture and confirm all four EAPOL frames are present. |
| AP not visible in scans | SSID broadcast disabled (hidden network) or wrong band — the EAP110 is 2.4 GHz only; scan channels 1–13. |
| 802.1X clients rejected | RADIUS server unreachable or shared-secret mismatch between AP and RADIUS. |
| Adopted AP shows "Managed by Others" | Previously bound to another Omada Controller — factory-reset before re-adopting. |

## References

- [TP-Link EAP110 Product Page](https://www.tp-link.com/us/business-networking/omada-sdn-access-point/eap110/)
- [TP-Link Omada Controller Documentation](https://www.tp-link.com/us/support/download/omada-software-controller/)
- [Aircrack-ng — WPA/WPA2 Cracking Tutorial](https://www.aircrack-ng.org/doku.php?id=cracking_wpa)
- [IEEE 802.11 Standard](https://standards.ieee.org/ieee/802.11/7028/)

## Lab Access Details

> **Note:** These credentials are for the private course lab AP only.

- Management URL: [http://tplinkeap.net/](http://tplinkeap.net/) or [https://192.168.2.254/](https://192.168.2.254/)
- Username: `ArmourWifiAPAdmin`
- Password: `@rmour123`
- SSID: `AI-Test`
- Wi-Fi Password: `@rmour123`

## Key Takeaways

- The EAP110 is a cost-effective access point for basic networking needs.
- Suitable for small deployments and learning environments.
- Lacks modern features such as WPA3 and dual-band connectivity.
- Best used as a controlled lab target for entry-level WPA/WPA2 and 802.1X testing.

## Related

- [Wireless Network Cards & Adapters](Readme.md) — parent module index.
- [VLAN(Virtual-Local-Area-Network)](../Enterprise-Wireless-Security-and-Reporting/VLAN(Virtual-Local-Area-Network).md) — EAP110 supports VLAN segmentation.
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — AP authentication configuration.
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — AP encryption settings.
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](../Enterprise-Wireless-Security-and-Reporting/Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — practical AP testing setup.
- [Monitor-Mode-Activation](Monitor-Mode-Activation.md) — putting the attacking adapter into monitor mode.
