# Wifiphisher

Part of [Wireless MITM & Rogue Access Points](Readme.md) — **Wifiphisher** is an automated rogue-access-point framework used in wireless penetration testing to run phishing and man-in-the-middle attacks against Wi-Fi users. Unlike WPA cracking tools, it attacks the *human* rather than the encryption: it stands up an evil twin, deauthenticates victims off the real network, and serves a convincing captive portal to harvest credentials.

> **Warning:** Wifiphisher jams legitimate clients and captures credentials. Only run it against networks and users you are explicitly authorized to test. Deauthentication and rogue-AP operation are illegal against third-party networks in most jurisdictions.

---

## Overview

Wifiphisher automates the full evil-twin workflow — reconnaissance, rogue-AP creation, client deauthentication, captive-portal delivery, and credential capture — into a single interactive tool. It ships with pre-built phishing scenarios (firmware upgrade, network manager login, OAuth login, plugin update) and requires no internet uplink, since the whole attack runs on attacker-controlled infrastructure.

Typical uses:

- Harvest a WPA/WPA2 passphrase via a fake "router firmware upgrade" page.
- Capture web credentials (email, social, corporate SSO) through a cloned login portal.
- Deliver a malicious "plugin/driver update" payload as part of a red-team engagement.

---

## Installation

Wifiphisher is included in Kali Linux and Parrot OS. Install or update it as follows:

```bash
# Debian / Kali / Parrot
sudo apt update && sudo apt install wifiphisher

# From source (latest release)
git clone https://github.com/wifiphisher/wifiphisher.git
cd wifiphisher
sudo python3 setup.py install
```

Verify the install and check available options:

```bash
wifiphisher --version
wifiphisher --help
```

> **Note:** Wifiphisher depends on `hostapd` and `dnsmasq` for the AP and DHCP/DNS services, and on Python 3. `apt install` pulls these in automatically; a source install may require them separately.

---

## Attack Techniques

Wifiphisher chains several techniques into one automated flow:

| Technique | Purpose |
| --- | --- |
| **Evil Twin** | Broadcasts a rogue AP with the same SSID as the target network to lure clients. See [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md). |
| **Deauthentication** | Floods the real AP/clients with deauth frames to knock victims off and force reconnection to the twin. See [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md). |
| **Captive Portal Phishing** | Serves a fake login/update page after the victim associates to the rogue AP. |
| **Credential Harvesting** | Logs submitted credentials locally for analysis. See [Credential-Harvesting](Credential-Harvesting.md). |

---

## How It Works

1. Scan nearby Wi-Fi networks and enumerate access points.
2. Select a target SSID.
3. Launch a fake access point (evil twin) with the same SSID via `hostapd`.
4. Deauthenticate connected clients off the legitimate AP.
5. Victims re-associate to the attacker's fake AP.
6. `dnsmasq` hands out an IP and redirects all DNS to the attacker; a captive portal appears.
7. The victim submits credentials, which Wifiphisher captures and stores.

---

## Syntax

```bash
sudo wifiphisher [options]
```

Running `wifiphisher` with no arguments launches the fully interactive menu, which walks through interface selection, target choice, and phishing scenario. Flags below drive it non-interactively.

---

## Parameters

| Flag | Purpose |
| --- | --- |
| `-i`, `--interface` | Wireless interface used to spawn the rogue access point. |
| `-jI`, `--jamminginterface` | Interface used to jam/deauthenticate the target network. |
| `-eI`, `--extensionsinterface` | Interface dedicated to running attack extensions (deauth, etc.). |
| `-aI`, `--apinterface` | Interface dedicated to spawning the AP (split-interface mode). |
| `-e`, `--essid` | ESSID (SSID) of the rogue access point to create. |
| `-p`, `--phishingscenario` | Choose the phishing scenario non-interactively (e.g. `firmware-upgrade`). |
| `-pK`, `--presharedkey` | Add WPA/WPA2 protection to the rogue AP with the given passphrase. |
| `-nD`, `--nodeauth` | Skip the deauthentication phase (passive lure only). |
| `-kN`, `--keepnetworkmanager` | Do not kill NetworkManager on startup. |
| `-dK`, `--disable-karma` | Disable the KARMA-style probe-response attack. |
| `--force-hostapd` | Force use of the system-installed `hostapd`. |
| `-hC`, `--handshake-capture` | Capture a WPA handshake and validate submitted passphrases against it. |

---

## Examples

Basic interactive launch (guided menu):

```bash
sudo wifiphisher
```

Two-adapter attack — one interface for the AP, one for jamming:

```bash
sudo wifiphisher -i wlan0 -jI wlan1mon
```

Targeted, non-interactive firmware-upgrade phishing against a named SSID:

```bash
sudo wifiphisher -e "Home_WiFi" -p firmware-upgrade
```

Validate captured passphrases against a real handshake (reduces false credentials):

```bash
sudo wifiphisher -e "Corp-WiFi" -p firmware-upgrade -hC
```

Passive lure without deauth (stealthier, relies on auto-join):

```bash
sudo wifiphisher -i wlan0 -nD
```

---

## Practical Usage

**Objective:** Recover the WPA2 passphrase for an authorized lab network by tricking a client into re-entering it on a fake firmware page.

**Requirements**

- Linux host (Kali/Parrot recommended).
- Two Wi-Fi adapters supporting monitor mode and packet injection (one for the AP, one for jamming) — see [External-WiFi-Adapters-for-Penetration-Testing](../Wireless-Network-Cards-and-Adapters/External-WiFi-Adapters-for-Penetration-Testing.md).
- Written authorization for the target network and its users.

**Steps**

```bash
# 1. Identify wireless interfaces
iwconfig

# 2. Launch Wifiphisher against the lab SSID with the firmware-upgrade scenario
sudo wifiphisher -i wlan0 -jI wlan1 -e "Lab_WiFi" -p firmware-upgrade
```

1. Wifiphisher enumerates APs; confirm the target if prompted.
2. It clones the SSID, deauthenticates clients, and starts the captive portal.
3. A victim reconnects, sees a "router firmware update requires your Wi-Fi password" page, and submits the passphrase.

**Expected output**

The terminal dashboard shows connected victims, DHCP leases, and — on submission — the captured credentials in the *"Victims"* / *"HTTP POST"* panel.

**Cleanup**

```bash
# Stop with Ctrl+C, then restore normal networking
sudo systemctl restart NetworkManager
# Securely delete captured credential logs after reporting
sudo shred -u /tmp/wifiphisher-*.log 2>/dev/null
```

---

## Tips

- Use **two adapters**: dedicating one interface to jamming and one to the AP dramatically improves reliability over single-interface mode.
- The `-hC` handshake-capture flag validates submitted passphrases against a real 4-way handshake, filtering out wrong guesses a nervous victim might type. See [Four-Way-Handshake-Capture](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md).
- Choose the phishing scenario that matches the victim's context — `firmware-upgrade` for router passphrase capture, `oauth-login`/`plugin_update` for web credentials.
- Set the rogue AP to **open** (no `-pK`) so clients that remember an open SSID auto-join without a prompt.
- Test adapter capability first (`aireplay-ng --test`) so you don't discover an injection failure mid-engagement.

---

## Security Considerations

Wifiphisher is a credential-capture and MITM tool; run it strictly within an authorized scope, and delete harvested credentials after reporting.

**Detection (blue team)**

- Multiple APs advertising the **same SSID with different BSSIDs** is a classic evil-twin indicator — flag it in a [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md).
- A burst of **deauthentication/disassociation frames** precedes most Wifiphisher attacks; monitor for management-frame floods.
- Watch for a known SSID suddenly appearing as an **open** network, or with an unexpected captive portal on a network that normally has none.

**Mitigation**

- Deploy **802.11w (Management Frame Protection / PMF)** to blunt the deauth phase that lures clients.
- Prefer **WPA3-SAE**, which resists the offline passphrase validation these attacks depend on — see [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md).
- Use **802.1X/EAP** with server-certificate validation so clients reject rogue APs that can't present the enterprise cert — see [Enterprise-WPA-Attacks-EAP](../Enterprise-Wireless-Security-and-Reporting/Enterprise-WPA-Attacks-EAP.md).
- Train users never to submit Wi-Fi passwords or credentials to a captive/"firmware" page, and configure devices to not auto-join open networks.
- See broader guidance in [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md) and [Wireless-DoS-Mitigation](../Wireless-Denial-of-Service-Attacks/Wireless-DoS-Mitigation.md).

---

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| `Could not find a suitable interface` | Adapter lacks monitor mode/injection, or is busy. Verify with `iw list`; use a supported adapter. |
| Rogue AP starts but no clients connect | Jamming interface too weak or too far; get closer to victims, or use a stronger antenna and a dedicated jamming adapter. |
| Deauth has no effect | Target uses 802.11w/PMF, or the adapter can't inject. Test with `aireplay-ng --test`. |
| `hostapd` fails to start | NetworkManager or `wpa_supplicant` holds the interface. Run `sudo airmon-ng check kill` first, or use `-kN` carefully. |
| Captive portal never appears | DNS redirection failed; ensure `dnsmasq` is installed and no other DHCP server is running on the interface. |
| Only one adapter available | Use single-interface mode, but expect reduced reliability; a second adapter for jamming is strongly recommended. |

---

## References

- [Wifiphisher — GitHub repository](https://github.com/wifiphisher/wifiphisher)
- [Wifiphisher Documentation](https://wifiphisher.org/)
- [hostapd Documentation](https://w1.fi/hostapd/)
- [Kali Tools — wifiphisher](https://www.kali.org/tools/wifiphisher/)
- [IEEE 802.11w — Management Frame Protection](https://standards.ieee.org/ieee/802.11w/3717/)

---

## Related

- [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — underlying evil-twin technique
- [Wifipumpkin3](Wifipumpkin3.md) — alternative rogue AP framework
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — deauth to lure clients
- [Airbase-ng](Airbase-ng.md) — manual rogue AP creation
- [Captive-Portal-Attacks](Captive-Portal-Attacks.md) — the phishing portals Wifiphisher serves
- [Credential-Harvesting](Credential-Harvesting.md) — collecting the captured credentials
- Social Engineering — phishing credential capture
- [Wireless MITM & Rogue Access Points](Readme.md) — module index
