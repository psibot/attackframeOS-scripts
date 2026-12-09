# Access Point Identification

Access point identification is the fingerprinting phase of a wireless assessment, where you profile a target AP by its BSSID, vendor, ESSID, channel, encryption suite, and WPS state to decide which attack path fits. It is part of the [Wireless Security Measures & Bypass](Readme.md) module.

## Overview

Before attacking a wireless network you must know exactly what it is. Each AP broadcasts a rich set of identifying attributes in its beacon frames: a hardware address (BSSID), a network name (ESSID), an operating channel, and its security configuration (encryption, cipher, authentication, WPS). Reading these correctly turns a wall of noise into a ranked target list — a WEP network is trivially crackable, a WPS-enabled AP invites a PIN attack, and a WPA3-SAE network needs a very different approach. This note covers how to collect and interpret those fingerprints with [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) and [Wash](../WPA-WPA2-Cracking/Wash.md).

## Theory

An 802.11 AP advertises itself in **beacon frames** roughly ten times a second. The most useful fields:

| Attribute | Meaning | Attack relevance |
|---|---|---|
| BSSID | AP's 48-bit MAC address | Uniquely targets the AP |
| OUI | First 3 bytes of BSSID | Reveals hardware vendor |
| ESSID | Human-readable network name | Identifies the target; may be hidden |
| Channel | Operating channel (freq band) | Must lock here to capture/attack |
| Encryption | OPN / WEP / WPA / WPA2 / WPA3 | Determines crack feasibility |
| Cipher | TKIP / CCMP (AES) / GCMP | Protocol weaknesses |
| Auth | PSK / MGT (802.1X/EAP) / SAE | Personal vs enterprise attack path |
| WPS | Present and locked/unlocked | Enables PIN / Pixie-Dust attacks |

The **OUI** (Organizationally Unique Identifier) maps the BSSID to a manufacturer, which hints at default configurations, known default PINs, and firmware CVEs.

## How It Works

1. The adapter is placed in monitor mode (see [Monitor-Mode-Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md)).
2. `airodump-ng` passively decodes beacons and populates a table of every AP in range with its BSSID, PWR, channel, encryption, cipher, auth, and ESSID.
3. `wash` separately parses WPS information elements to show which APs have WPS enabled and whether it is locked.
4. The BSSID's OUI is resolved to a vendor to inform default-credential and known-vulnerability checks.

## Commands

### Enumerate all APs

```bash
sudo airodump-ng wlan0mon
```

### Filter to a band and write output

```bash
sudo airodump-ng --band a wlan0mon        # 5 GHz only
sudo airodump-ng -w survey wlan0mon       # save CSV/cap for later analysis
```

### Scan for WPS-enabled APs

```bash
sudo wash -i wlan0mon
```

### Resolve a vendor from a BSSID

```bash
macchanger -l | grep -i "11:22:33"
```

Or query the local IEEE OUI database:

```bash
grep -i "112233" /var/lib/ieee-data/oui.txt
```

## Example / Lab Walkthrough

Profile a single target AP end to end:

```bash
# 1. Monitor mode
sudo airmon-ng check kill
sudo airmon-ng start wlan0

# 2. Survey the air
sudo airodump-ng wlan0mon
```

Sample airodump-ng output:

```text
 BSSID              PWR  Beacons  CH  ENC   CIPHER  AUTH  ESSID
 11:22:33:44:55:66  -42     120    6  WPA2  CCMP    PSK   CorpWiFi
 AA:BB:CC:DD:EE:FF  -71      54   11  WPA3  CCMP    SAE   Guest
 00:11:22:33:44:55  -80      20    1  WEP           OPN   OldPrinter
```

Interpretation:

- `CorpWiFi` — WPA2-PSK/CCMP, strong signal, channel 6 → capture handshake and offline crack.
- `Guest` — WPA3-SAE → not vulnerable to handshake cracking; consider other vectors.
- `OldPrinter` — WEP → crack immediately with IV capture.

Check WPS on the strong target:

```bash
sudo wash -i wlan0mon
```

```text
BSSID              Ch  RSSI  WPS  Lck  Vendor    ESSID
11:22:33:44:55:66   6   -42  2.0  No   AtherosC  CorpWiFi
```

WPS 2.0 present and unlocked (`Lck No`) → a WPS PIN / Pixie-Dust attack is viable. The `AtherosC` vendor (from the OUI) hints at possible default settings.

## Best Practices

- Lock airodump-ng to the target channel (`-c`) once identified, so you do not miss frames while hopping (see [Channel-Hopping](../Wireless-Reconnaissance-and-Traffic-Analysis/Channel-Hopping.md)).
- Record BSSID, channel, and encryption for every in-scope AP before touching any of them.
- Always run `wash` alongside airodump-ng — WPS state is invisible in the standard AP table.
- Cross-reference the OUI against known default-credential and CVE lists for that vendor.
- Watch for multiple BSSIDs sharing one ESSID — that is a multi-AP roaming deployment, not one target.

> **Tip:** WPS state is the highest-value fingerprint on a WPA2 network — an unlocked WPS AP often falls to a PIN or Pixie-Dust attack far faster than an offline handshake crack, so always confirm it with `wash` before committing to a slower path.

## Security Considerations

- AP identification is passive reconnaissance, but it must still stay within an authorized scope.
- Hidden ESSIDs appear blank until a client associates; do not assume an unnamed network is out of scope (see [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md)).
- BSSIDs can be spoofed — an Evil Twin or rogue AP may mimic a legitimate BSSID/ESSID, so corroborate signal and channel.

### Detection (blue team)

- Pure beacon collection is passive and leaves no trace; the observable signal is what follows it — a channel lock followed by deauthentication or WPS PIN attempts.
- A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) can flag repeated WPS registration failures and unexpected new BSSIDs advertising a corporate ESSID (a hallmark of an Evil Twin).
- Monitor for association attempts against a hidden SSID from unknown clients, which indicate someone has already recovered the cloaked name.

### Mitigation

- Disable WPS entirely — it is the single attribute that most often converts a fingerprint into a compromise.
- Prefer WPA3-SAE (or WPA2-Enterprise/802.1X) over WPA2-PSK so a captured handshake has no practical offline path.
- Do not rely on SSID cloaking or MAC filtering as controls; they are obscurity, not security (see [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md)).
- Deploy a WIDS to detect the active attacks that follow reconnaissance rather than the reconnaissance itself.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| ESSID shows `<length: 0>` | Hidden SSID — wait for a client to associate or deauth to force a probe |
| AP never appears | Wrong band or channel — scan `--band abg`, verify antenna |
| `wash` shows nothing | AP has WPS disabled, or you are hopping — lock the channel |
| Duplicate BSSIDs | Same physical AP on 2.4 and 5 GHz radios — treat as one device |
| Vendor lookup empty | OUI database missing — `sudo update-oui` / `apt install ieee-data` |

## References

- Aircrack-ng airodump-ng documentation: https://www.aircrack-ng.org/doku.php?id=airodump-ng
- IEEE OUI registry: https://standards-oui.ieee.org/
- Wash (Reaver-WPS) documentation: https://github.com/t6x/reaver-wps-fork-t6x
- IEEE Std 802.11-2020 (management/beacon frame format): https://standards.ieee.org/ieee/802.11/7028/

## Related

- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — primary tool for reading AP attributes
- [Wash](../WPA-WPA2-Cracking/Wash.md) — enumerates WPS-enabled access points
- [Access-Point-and-Client-Enumeration](../Wireless-Reconnaissance-and-Traffic-Analysis/Access-Point-and-Client-Enumeration.md) — extends fingerprinting to associated clients
- [Signal-Strength-Analysis](../Wireless-Reconnaissance-and-Traffic-Analysis/Signal-Strength-Analysis.md) — using PWR to gauge proximity to the AP
- [Hidden-SSID-Discovery](../Wireless-Reconnaissance-and-Traffic-Analysis/Hidden-SSID-Discovery.md) — revealing cloaked ESSIDs
- [Frequency-Bands-and-Channels](../Introduction-to-Wireless-Networks/Frequency-Bands-and-Channels.md) — mapping channel numbers to bands
- [Monitor-Mode-Activation](../Wireless-Network-Cards-and-Adapters/Monitor-Mode-Activation.md) — prerequisite capture mode
- [Wireless-Reconnaissance-Methodology](../Wireless-Reconnaissance-and-Traffic-Analysis/Wireless-Reconnaissance-Methodology.md) — where fingerprinting fits overall
- [Wireless Security Measures & Bypass](Readme.md) — parent module index
