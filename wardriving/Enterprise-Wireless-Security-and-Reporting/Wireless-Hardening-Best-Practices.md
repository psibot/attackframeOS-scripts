# Wireless Hardening Best Practices

A defensive baseline that closes the weaknesses uncovered by wireless assessments — strong authentication, protected management frames, segmentation, and monitoring. Part of [Enterprise Wireless Security & Reporting](Readme.md).

## Overview

Most wireless findings trace back to a handful of controls that were never enabled: weak or shared keys, legacy encryption, missing Protected Management Frames, WPS left on, flat networks with no isolation, and unpatched KRACK/Dragonblood vulnerabilities. This note is the counterpart to the attack notes in this module: it collects the hardening measures a tester recommends and a defender implements, organised so each control maps to the attack it neutralises.

The goal is defence in depth. No single setting is sufficient — WPA3 without segmentation, or a strong PSK without PMF, still leaves exploitable gaps.

---

## Theory

### Encryption and authentication baseline

| Deployment | Recommended | Avoid |
|---|---|---|
| Corporate | WPA3-Enterprise (or WPA2-Enterprise + EAP-TLS) | WPA2-PSK, WEP, WPA |
| Small office / guest | WPA3-Personal (SAE) | WPA2-PSK with weak passphrase |
| Transitional | WPA3/WPA2 mixed mode with PMF | WPA/WPA2 mixed, TKIP |

- **Enterprise (802.1X)** authenticates each user individually against RADIUS and is preferred wherever a directory exists — ideally with **EAP-TLS** so there is no crackable password.
- **WPA3-Personal (SAE)** replaces the PSK 4-way-handshake with Simultaneous Authentication of Equals, defeating offline dictionary attacks that plague WPA2-PSK.
- Where a PSK must be used, enforce a **long, random passphrase** (20+ characters) that no dictionary attack will recover.

### Protected Management Frames (802.11w / PMF)

PMF cryptographically protects deauthentication and disassociation frames, defeating the deauth attacks used to force handshakes and evil-twin migration. It is **mandatory in WPA3** and **optional in WPA2**; enable it everywhere clients support it.

> **Tip:** PMF is the single highest-leverage control on this list — it neutralises the deauthentication and disassociation floods that most wireless attacks depend on to force a handshake or herd clients onto a rogue AP.

### Known vulnerabilities to patch

| Vulnerability | Affects | Remediation |
|---|---|---|
| KRACK (2017) | WPA2 4-way handshake key reinstallation | Patch client and AP firmware |
| Dragonblood (2019) | WPA3 SAE side-channels / downgrade | Patch firmware; disable WPA2 transition where possible |
| WPS PIN brute-force | WPS-enabled routers | Disable WPS entirely |

---

## How It Works (defence-in-depth layering)

Effective wireless hardening stacks independent controls so that bypassing one does not grant access:

1. **Authentication layer** — WPA3-Enterprise/EAP-TLS or WPA3-Personal removes the crackable secret.
2. **Frame protection layer** — PMF stops deauth/disassoc abuse and evil-twin herding.
3. **Client isolation** — prevents a compromised or rogue client from reaching peers on the same SSID.
4. **Segmentation layer** — VLANs and firewall rules confine wireless clients (especially guest and IoT) away from the internal LAN.
5. **Monitoring layer** — WIDS/WIPS detects rogue APs and floods that slip past the other layers.
6. **Lifecycle layer** — patching, certificate rotation, and configuration audits keep the baseline from drifting.

Each layer maps to an attack: PMF defeats deauth, EAP-TLS defeats EAP harvesting, segmentation limits post-access lateral movement, and WIDS catches the evil twin.

---

## Commands

### Configure WPA3-Personal (SAE) with PMF required in hostapd

```conf
# /etc/hostapd/hostapd.conf
interface=wlan0
ssid=CORP-SECURE
wpa=2
wpa_key_mgmt=SAE
rsn_pairwise=CCMP
ieee80211w=2          # 2 = PMF required
sae_require_mfp=1
```

### Configure WPA2/WPA3 mixed mode with PMF optional

```conf
wpa=2
wpa_key_mgmt=WPA-PSK SAE
ieee80211w=1          # 1 = PMF capable/optional
rsn_pairwise=CCMP
```

### Enable client isolation

```conf
ap_isolate=1
```

### Verify PMF and encryption of a live network

```bash
# Look for "Management Frame Protection" and RSN/SAE in the scan output
iw dev wlan0 scan | grep -A20 "SSID: CORP-SECURE"
```

### Confirm WPS is disabled

```bash
wash -i wlan0mon
# The target SSID should NOT appear in the WPS-enabled list
```

---

## Example / Lab Walkthrough

> **Note:** Scenario — harden a WPA2-PSK office AP flagged during an assessment. Apply changes only on infrastructure you are authorised to administer.

1. Baseline finding — the AP runs WPA2-PSK with `Company@123`, WPS enabled, no PMF, flat network:

```bash
airodump-ng wlan0mon
wash -i wlan0mon
```

2. Apply the hardened configuration:

```conf
ssid=CORP-SECURE
wpa=2
wpa_key_mgmt=SAE
ieee80211w=2
ap_isolate=1
# WPS: not configured / disabled
```

3. Put guest and IoT SSIDs on separate VLANs with an ACL blocking the internal subnet (see [VLAN](VLAN(Virtual-Local-Area-Network).md)).

4. Patch AP and client firmware to remediate KRACK and Dragonblood.

5. Re-test: deauth no longer forces a handshake (PMF), no PSK dictionary attack is possible (SAE), WPS is gone, and guest clients cannot reach `10.0.0.0/8`.

---

## Remediation Checklist

| # | Control | Mitigates | Priority |
|---|---|---|---|
| 1 | Deploy WPA3-Enterprise / EAP-TLS (or WPA2-Enterprise) for corporate SSIDs | EAP harvesting, PSK cracking | High |
| 2 | Use WPA3-Personal (SAE) or a 20+ char random PSK where PSK is required | Offline dictionary attacks | High |
| 3 | Enable PMF (802.11w), required where clients allow | Deauth / disassoc / evil-twin herding | High |
| 4 | Disable WPS on all APs | WPS PIN brute-force | High |
| 5 | Enable client isolation on guest/IoT SSIDs | Peer-to-peer client attacks | Medium |
| 6 | Segment guest/IoT onto separate VLANs with ACLs | Lateral movement to internal LAN | High |
| 7 | Deploy WIDS/WIPS with an accurate authorized-AP baseline | Rogue / evil-twin APs | Medium |
| 8 | Patch firmware for KRACK and Dragonblood | Key reinstallation, SAE side-channels | High |
| 9 | Validate server certificates on supplicants (pin CA + CN) | Rogue RADIUS credential theft | High |
| 10 | Disable legacy WEP/WPA/TKIP; require CCMP/GCMP | Weak-cipher attacks | High |
| 11 | Rotate PSKs/secrets and audit AP configs periodically | Config drift, credential exposure | Medium |
| 12 | Hide/limit management interfaces; use a management VLAN | Exposed AP admin access | Medium |

---

## Best Practices

- Standardise a hardened AP configuration template and deploy it centrally so every AP is consistent.
- Prefer certificate-based authentication (EAP-TLS) over passwords wherever the PKI supports it.
- Treat guest and IoT as untrusted: always isolate, always segment.
- Re-baseline the WIDS authorized-AP list whenever APs are added or replaced.
- Schedule periodic firmware patching and configuration audits to prevent drift.

---

## Security Considerations

- WPA3 transition (mixed) mode reintroduces WPA2 attack surface and Dragonblood downgrade risk — retire it once clients support WPA3-only.
- PMF can break legacy clients and WIPS deauth-based containment; test compatibility before enforcing `ieee80211w=2` fleet-wide.
- A strong PSK does not help if it is shared widely and never rotated — prefer per-user Enterprise auth.
- Hardening is only verified by re-testing; a configuration change is not a proven remediation until an assessment confirms it.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Older clients cannot connect after enabling PMF | Client lacks 802.11w support | Set `ieee80211w=1` (optional) instead of `2` |
| WPA3-Personal clients fail to associate | Firmware without SAE support | Update client drivers/firmware or use mixed mode temporarily |
| Guest clients still reach internal hosts | VLAN/ACL misconfigured | Verify trunk tagging and inter-VLAN ACLs |
| WPS still appears in `wash` | WPS re-enabled by firmware/default | Disable in AP admin and confirm after reboot |
| WIDS floods with rogue alerts after change | Authorized list not updated | Re-baseline authorized BSSIDs |

---

## References

- NIST SP 800-153 — Guidelines for Securing WLANs
- Wi-Fi Alliance — WPA3 Specification
- IEEE 802.11w-2009 — Protected Management Frames
- Vanhoef & Piessens (2017) — KRACK
- Vanhoef & Ronen (2019) — Dragonblood

## Related
- [Enterprise Wireless Security & Reporting](Readme.md) — parent module MOC
- [Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md) — the EAP attacks these controls neutralise
- [RADIUS-Server-Assessment](RADIUS-Server-Assessment.md) — RADIUS/cert hardening detail
- [Wireless-Intrusion-Detection-Systems](Wireless-Intrusion-Detection-Systems.md) — the monitoring layer of this baseline
- [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md) — SAE and PMF background
- [KRACK-Attack](../Advanced-WPA-TKIP-and-WPA3-Attacks/KRACK-Attack.md) — the WPA2 handshake flaw to patch
- [Dragonblood-WPA3-Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/Dragonblood-WPA3-Attacks.md) — the WPA3 SAE flaws to patch
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — authentication method background
- [VLAN (Virtual Local Area Network)](VLAN(Virtual-Local-Area-Network).md) — segmentation control
- [Penetration-Test-Reporting-and-Remediation](Penetration-Test-Reporting-and-Remediation.md) — how these map to report remediation guidance
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — findings these controls resolve
