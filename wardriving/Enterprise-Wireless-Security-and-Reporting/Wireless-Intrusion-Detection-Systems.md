# Wireless Intrusion Detection Systems

A Wireless Intrusion Detection/Prevention System (WIDS/WIPS) monitors the RF environment to detect and optionally block rogue access points, spoofing, and Layer 2 attacks that traditional wired security cannot see.

## Overview

A **WIDS (Wireless Intrusion Detection System)** passively listens to 802.11 traffic across channels and raises alerts when it observes attack signatures — rogue or evil-twin APs, deauthentication floods, MAC spoofing, or abnormal management-frame volumes. A **WIPS (Wireless Intrusion Prevention System)** adds active response, most commonly transmitting deauthentication frames to knock clients off a rogue AP or suppressing the rogue's transmissions.

For a penetration tester, the WIDS/WIPS is both an obstacle and a scoping factor: noisy attacks (deauth floods, rogue APs, EAP harvesting) are exactly what these systems are built to catch, so understanding their detection logic informs both stealth and the defensive recommendations in the final report.

---

## Theory

### WIDS vs WIPS

| Capability | WIDS | WIPS |
|---|---|---|
| Passive monitoring | Yes | Yes |
| Alerting | Yes | Yes |
| Active containment (deauth rogue) | No | Yes |
| Rogue AP classification | Yes | Yes |
| Typical deployment | Sensors / overlay | Sensors or AP-integrated |

### Architecture models

- **Overlay (dedicated sensors):** standalone radios placed throughout a site that do nothing but monitor — best coverage, higher cost.
- **Integrated (AP time-slicing):** production APs periodically scan off-channel between serving clients — cheaper, partial coverage.
- **Cloud-managed:** APs/sensors report to a controller (e.g. Cisco, Aruba, Meraki, Ekahau) that correlates events site-wide.

### What a WIDS detects

| Attack | Signature the WIDS looks for |
|---|---|
| Rogue / evil-twin AP | Known SSID from an unknown BSSID, or BSSID not in the authorized list |
| Deauthentication flood | High rate of deauth/disassoc management frames |
| Beacon/probe flood | Abnormal volume of beacon or probe frames (e.g. mdk3/mdk4) |
| MAC spoofing | Duplicate MAC seen from different RF fingerprints / sequence-number anomalies |
| Karma / MANA | AP responding "yes" to every probed SSID |
| EAP / RADIUS abuse | Repeated 802.1X failures, unknown RADIUS server |
| Honeypot / ad-hoc | Unauthorized ad-hoc networks, soft APs on client machines |

---

## How It Works

A WIDS sensor keeps a baseline of the authorized wireless environment — a whitelist of sanctioned BSSIDs, SSIDs, channels, and vendor OUIs. It then classifies every observed AP as *authorized*, *rogue* (unauthorized and on the wired network), *interfering* (neighbour, not on your wire), or *external*. Signature and anomaly engines flag management-frame floods and spoofing by watching frame rates and 802.11 sequence numbers.

A WIPS containment action typically works by spoofing deauthentication frames toward clients of a classified rogue AP, forcing them to disconnect — the same primitive an attacker uses, turned defensive. Note that Protected Management Frames (802.11w / PMF) break this containment method because deauth frames become authenticated, which is why modern WIPS increasingly rely on wired-side detection (finding the rogue's uplink on a switch).

---

## Commands

> **Note:** The tester's side — minimal WIDS-style monitoring can be reproduced with open-source tools to understand what defenders see.

### Passive discovery / airborne monitoring with Kismet

```bash
kismet -c wlan0mon
```

> Kismet logs every AP and client it hears and can alert on deauth floods and rogue SSIDs — the same primitives a commercial WIDS uses.

### Watch for deauthentication frames in real time

```bash
# Capture only deauth (0x0c) and disassoc (0x0a) management frames
tshark -i wlan0mon -Y "wlan.fc.type_subtype == 0x0c || wlan.fc.type_subtype == 0x0a"
```

### Detect duplicate/spoofed BSSIDs

```bash
airodump-ng wlan0mon --output-format csv -w survey
# Compare BSSIDs of a given ESSID; two BSSIDs for one corporate SSID = likely evil twin
```

### Trigger (for authorized testing) so you can observe detection

> **Warning:** Transmitting deauthentication frames is destructive and disrupts live clients. Run it only against networks you are explicitly authorized to test, within the agreed Rules of Engagement and time window.

```bash
# Deauth flood — a WIDS should alert on this within seconds
aireplay-ng --deauth 0 -a AA:BB:CC:11:22:33 wlan0mon
```

---

## Example / Lab Walkthrough

> Scenario: verify whether the client's WIPS detects and contains a rogue AP during an authorized test.

1. Baseline the environment with Kismet and note the authorized BSSIDs for `CORP-WIFI`.

2. Launch an evil-twin AP for the same SSID:

```bash
hostapd-wpe /etc/hostapd-wpe/hostapd-wpe.conf
```

3. Observe the defender's reaction. Within seconds a WIPS may begin containment, visible as a burst of deauth frames targeting the rogue's clients:

```bash
tshark -i wlan0mon -Y "wlan.fc.type_subtype == 0x0c"
```

```text
Deauthentication, SN=..., BSSID=<rogue>, DA=<client>  (rapid, repeating)
```

4. Record the detection/containment behaviour as evidence for the report:

| Test | Detected | Contained | Time to alert |
|---|---|---|---|
| Evil-twin AP | Yes | Yes | ~8 s |
| Deauth flood | Yes | No | ~5 s |
| Rogue on wired uplink | Yes | Yes | ~30 s |

> If the WIPS did not react, that absence is itself a high-value finding: the site lacks effective rogue-AP monitoring.

---

## Best Practices (deploying WIDS/WIPS)

- Maintain an accurate **authorized BSSID/SSID whitelist**; stale baselines cause false positives and missed rogues.
- Combine **RF detection with wired-side detection** so PMF-protected rogues are still found by their switch uplink.
- Tune thresholds to the environment to reduce alert fatigue while keeping deauth/flood sensitivity high.
- Integrate alerts into the SIEM and on-call workflow — detection without response has limited value.
- Enable PMF (802.11w) on production networks and rely on wired containment, since RF deauth containment no longer works against PMF clients.

---

## Security Considerations (for the tester)

- Assume you are being watched: enterprise WIPS logs BSSIDs, MACs, and timestamps — your rogue AP's MAC and your test window will appear in defender logs.
- Randomize/rotate MACs and minimize airtime to reduce your footprint, but never rely on evading a WIPS to justify out-of-scope actions.
- WIPS containment can knock your own rogue AP and test clients offline, disrupting the test — coordinate a monitoring window with the blue team where appropriate.
- Legally, transmitting deauth to contain APs you do not own can be problematic; ensure the RoE covers any active RF response you observe or perform.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| No alerts when testing | WIDS coverage gap or sensor off-channel | Test near a sensor; confirm the monitored channel |
| Flood of false positives | Stale/empty authorized list | Rebuild the AP whitelist baseline |
| WIPS won't contain a rogue | PMF (802.11w) blocks deauth containment | Use wired-side rogue detection instead |
| Kismet sees nothing | Interface not in monitor mode | `airmon-ng start wlan0`; verify `wlan0mon` |
| Cannot tell rogue from neighbour | No wired correlation | Trace the suspect AP's uplink on switch MAC tables |

---

## References

- [NIST SP 800-153 — Guidelines for Securing WLANs](https://csrc.nist.gov/pubs/sp/800/153/final)
- [IEEE 802.11w-2009 — Protected Management Frames](https://standards.ieee.org/ieee/802.11w/3717/)
- [Kismet Wireless Documentation](https://www.kismetwireless.net/docs/)
- [Cisco Wireless IPS / Rogue Management](https://www.cisco.com/c/en/us/td/docs/wireless/controller/technotes/8-0/wIPS_deployment/b_wIPS_deployment.html)
- [Aruba WIP / RFProtect Overview](https://www.arubanetworks.com/techdocs/ArubaOS_86_Web_Help/Content/arubaos-solutions/wip/wip-overview.htm)

## Related
- [Enterprise Wireless Security & Reporting](Readme.md) — parent module MOC
- [Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md) — rogue-AP EAP attacks that a WIDS is designed to catch
- [RADIUS-Server-Assessment](RADIUS-Server-Assessment.md) — rogue RADIUS activity also surfaces in WIDS logs
- [Wireless-Hardening-Best-Practices](Wireless-Hardening-Best-Practices.md) — WIDS/WIPS as part of the defensive baseline
- [Hostapd](../Wireless-MITM-and-Rogue-Access-Points/Hostapd.md) — the rogue-AP daemon used to test detection
- [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md) — PMF context that changes WIPS containment
- [KRACK-Attack](../Advanced-WPA-TKIP-and-WPA3-Attacks/KRACK-Attack.md) — a Layer 2 attack class defenders monitor for
- [Penetration-Test-Reporting-and-Remediation](Penetration-Test-Reporting-and-Remediation.md) — reporting detection gaps as findings
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — deauth and rogue-AP steps that WIDS observes
