# Wireless DoS Mitigation

The blue-team counterpart to the attacks in [Wireless Denial-of-Service Attacks](Readme.md) — how to detect, blunt, and design around 802.11 availability attacks.

## Overview

**Wireless DoS Mitigation** covers the blue-team controls, monitoring, and design choices that reduce the impact of 802.11 denial-of-service attacks — deauthentication, management-frame floods, MAC-layer jamming, and physical RF jamming.

No single control defeats every attack; effective defence layers **protocol hardening (802.11w/WPA3)**, **detection (WIDS/WIPS)**, **rate limiting**, and **RF monitoring**.

---

## Theory

Wireless DoS attacks exploit weaknesses at different layers, and each layer needs its own countermeasure:

| Layer | Example Attack | Primary Defence |
|---|---|---|
| Physical (RF) | [RF jamming](RF-Jamming-Attacks.md) | Spectrum monitoring, directional antennas, shielding — cannot be "fixed" in protocol |
| MAC / virtual carrier | [CSMA/CA jamming](CSMA-CA-Jamming.md) | WIPS anomaly detection; no protocol fix (control frames unauthenticated) |
| Management (protected) | [Deauth/disassoc](Deauthentication-Attacks.md) | **802.11w PMF**, WPA3 |
| Management (pre-session) | [Auth/assoc/beacon floods](Channel-and-Association-Flooding.md) | AP rate limiting, client-count thresholds, WIPS |

The single most impactful control is **802.11w Protected Management Frames (PMF)**, which cryptographically protects deauthentication and disassociation frames so they cannot be spoofed.

> **Note:** PMF closes only the *management-frame* attack class. Pre-association floods, MAC-layer (NAV) jamming, and physical RF jamming remain unaffected — availability defence must be layered, not point-solution.

---

## How It Works

**802.11w (PMF)** adds integrity protection to unicast/broadcast management frames using the existing pairwise keys, plus a **Security Association (SA) Query** mechanism. When a client receives a deauth, the AP challenges it with an SA Query; a spoofed deauth fails the query and is ignored, so the connection survives.

**WPA3** makes PMF **mandatory**, closing the deauth attack class for compliant devices. WPA2 supports PMF as *optional* or *required* — it must be explicitly enabled.

**WIPS (Wireless Intrusion Prevention Systems)** deploy dedicated sensor radios that continuously monitor the air, fingerprint attack signatures (deauth storms, beacon floods, NAV anomalies, rogue BSSIDs), alert, and can automatically contain rogue devices.

---

## Commands

- Verify PMF status on an AP (hostapd config)

```conf
# /etc/hostapd/hostapd.conf
wpa=2
wpa_key_mgmt=WPA-PSK-SHA256
ieee80211w=2          # 0=disabled, 1=optional, 2=required
```

- Check whether a client negotiated PMF (RSN Capabilities: MFPC/MFPR)

```bash
iw dev wlan0 link
```

- Detect a deauthentication flood live with tshark

```bash
tshark -i wlan0mon -Y "wlan.fc.type_subtype == 0x0c" -T fields -e wlan.sa -e wlan.da
```

- Detect beacon/SSID flooding by counting unique BSSIDs over time

```bash
airodump-ng wlan0mon
```

- Alert on excessive deauth frames per second with a simple watch

```bash
tshark -i wlan0mon -q -z io,stat,1,"COUNT(frame)wlan.fc.type_subtype==0x0c"
```

- Confirm WPA3/PMF is required when connecting (wpa_supplicant)

```conf
network={
    ssid="CorpSecure"
    key_mgmt=SAE
    ieee80211w=2
}
```

---

## Example / Lab Walkthrough

Goal: prove PMF stops a deauthentication attack.

1. Configure a WPA2 AP with `ieee80211w=2` (PMF required) and connect a modern client.

2. From an attacker adapter, run a standard deauth flood against the client.

```bash
aireplay-ng --deauth 0 -a <BSSID> -c <CLIENT_MAC> wlan0mon
```

3. Observe: with PMF the client **stays connected** — the AP ignores the forged frames after SA Query. Repeat with `ieee80211w=0` and the client drops immediately, proving the control's value.

4. Stand up a detection pipeline: run the `tshark` deauth counter on a monitor interface and confirm it alerts during the attack even though the client is protected — detection and prevention working together.

Expected result: PMF-required = connection survives; PMF-disabled = disconnect. Detection fires in both cases.

---

## Best Practices

- **Enable WPA3** where clients support it; where not, set **WPA2 with `ieee80211w=2` (PMF required)** or at least optional.

- Deploy a **WIDS/WIPS** with dedicated monitor radios; do not rely on serving APs to also do full-time scanning.

- Configure APs with **client-count limits and management-frame rate limiting** to blunt auth/association floods.

- Establish an **RF baseline** (noise floor, channel utilisation) so jamming and floods stand out as anomalies.

- Use **band steering and 5/6 GHz** where possible — the wider, less-congested spectrum is harder to jam broadly.

- Prepare an **incident runbook**: how to triangulate a jammer/rogue with directional antennas, and when to escalate to physical response.

---

## Security Considerations

- **PMF does not stop everything.** It protects deauth/disassoc but not pre-association floods, CSMA/CA (NAV) jamming, or physical RF jamming.

- **Physical jamming has no protocol countermeasure** — mitigation is detection, spectrum monitoring, directional/sectorised antennas, shielding, and locating the source. Treat availability of Wi-Fi as best-effort for safety-critical systems and provide wired fallbacks.

- WIPS **auto-containment** itself sends deauths and can be abused or cause collateral disruption — tune it carefully and scope its containment ranges.

- Detection depends on **continuous monitoring**; a WIPS that only samples channels will miss short, targeted attacks.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Clients still deauth despite PMF | Legacy client negotiated no PMF | Enforce `ieee80211w=2`; some old devices then cannot connect |
| PMF breaks older devices | Client lacks 802.11w support | Use optional PMF (`=1`) as a transition, plan upgrades |
| WIPS floods alerts | Threshold too low / noisy neighbours | Baseline and tune per-site thresholds |
| Cannot locate jammer | Omnidirectional sensing only | Use a directional antenna + RSSI sweep to triangulate |
| Deauth detection misses attack | Sensor not on the affected channel | Add channel-locked sensors or more radios |

---

## References

- IEEE 802.11w-2009 — Protected Management Frames
- Wi-Fi Alliance — WPA3 Specification
- NIST SP 800-153 — Guidelines for Securing Wireless Local Area Networks (WLANs)
- hostapd documentation: https://w1.fi/hostapd/

---

## Related
- [Wireless Denial-of-Service Attacks](Readme.md)
- [Deauthentication-Attacks](Deauthentication-Attacks.md) — the attack PMF/WPA3 defeats
- [Channel-and-Association-Flooding](Channel-and-Association-Flooding.md) — floods PMF does *not* stop
- [CSMA-CA-Jamming](CSMA-CA-Jamming.md) — MAC-layer DoS with no protocol fix
- [RF-Jamming-Attacks](RF-Jamming-Attacks.md) — physical-layer DoS requiring RF-level defence
