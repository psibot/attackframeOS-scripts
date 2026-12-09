# Aircrack-ng

The core suite behind the [WEP Cracking Techniques](Readme.md) module — it captures 802.11 traffic, injects packets to force initialization vectors, and recovers WEP/WPA keys from what it collects.

## Overview

Aircrack-ng is a powerful open-source suite of tools used for **Wi-Fi network security auditing**. It is widely used by penetration testers and security professionals to analyze wireless networks and identify vulnerabilities.

- The suite focuses on four main areas:

	- Monitoring

	- Attacking

	- Testing

	- Cracking

> **Warning:** Capturing, injecting into, or cracking a wireless network you do not own or have written authorization to test is illegal in most jurisdictions. Use these tools only against your own lab equipment or under an explicit engagement scope.

---

## Installation

```bash
apt install aircrack-ng
```

Build the latest release from source when a distro package lags behind:

```bash
git clone https://github.com/aircrack-ng/aircrack-ng.git
cd aircrack-ng
autoreconf -i
./configure --with-experimental
make && sudo make install
sudo airodump-ng-oui-update
```

---

## Syntax

The suite is a set of separate binaries; the top-level cracking engine follows this shape:

```text
aircrack-ng [options] <capture file(s)>
```

Typical end-to-end invocation order:

```bash
airmon-ng start wlan0            # 1. monitor mode
airodump-ng --write cap wlan0mon # 2. capture + count IVs
aireplay-ng -3 -b <BSSID> wlan0mon   # 3. inject to force IVs
aircrack-ng cap-01.cap           # 4. recover the key
```

---

## Parameters

Most-used flags on the `aircrack-ng` cracking binary:

|Flag|Purpose|
|---|---|
|`-a <1\|2>`|Force attack mode — `1` = WEP (FMS/KoreK/PTW), `2` = WPA/WPA2 PSK|
|`-b <BSSID>`|Target only the AP with this MAC when the capture holds several networks|
|`-w <file>`|Wordlist(s) for WPA/WPA2 dictionary cracking (comma-separate multiple)|
|`-e <ESSID>`|Select the target network by name|
|`-n <bits>`|WEP key length (`64`, `128`, `152`, `256`, `512`)|
|`-K`|Use the older KoreK WEP attack instead of the default PTW|
|`-p <n>`|Number of CPU threads to use|
|`-l <file>`|Write the recovered key to a file|
|`-j` / `-J`|Export a captured handshake to hccap / hccapx for Hashcat|

---

## Components of Aircrack-ng Suite

### 1. Airmon-ng

- Used to enable and manage **monitor mode** on wireless interfaces.

```bash
airmon-ng
```

```bash
airmon-ng start wlan0
```

```bash
airmon-ng stop wlan0mon
```

---

### 2. Airodump-ng

- Used for **packet capturing** of raw 802.11 frames.

```bash
airodump-ng wlan0mon
```

#### Airodump-ng Output Fields

##### Access Point (AP) Information

|Field|Description|
|---|---|
|BSSID|MAC address of the Access Point|
|PWR|Signal strength (higher value = stronger signal)|
|Beacons|Number of beacon frames sent by the Access Point|
|RXQ|Receive Quality (percentage of successfully received packets over last 10 seconds)|
|Data|Number of captured data packets (including broadcast packets)|
|/s|Number of data packets per second (last 10 seconds)|
|CH|Channel number used by the Access Point|
|MB|Maximum data rate supported by the Access Point|
|ENC|Encryption type (WEP, WPA, WPA2, WPA3, Open)|
|CIPHER|Encryption cipher (CCMP, TKIP, WEP, etc.)|
|AUTH|Authentication method (PSK, MGT, OPN)|
|ESSID|Network name (SSID)|

##### Client (Station) Information

|Field|Description|
|---|---|
|STATION|MAC address of the connected client|
|Lost|Number of packets lost in last 10 seconds|
|Packets|Number of packets sent by the client|
|Probes|Network names (ESSIDs) the client is searching for|

###### Notes

- **High PWR** → Better signal quality and easier attack execution

- **High Data count** → Active network (useful for capturing handshakes)

- **Low RXQ** → Poor signal or interference

- **Probes field** → Useful for identifying previously connected networks (useful in Evil Twin attacks)

#### Capture Specific Target

```bash
airodump-ng --channel 1 wlan0mon
```

```bash
airodump-ng --channel 1 --bssid <BSSID> wlan0mon
```

#### Save Capture

```bash
airodump-ng --write capture wlan0mon
```

---

### 3. Aireplay-ng

- Aireplay-ng is used to **inject packets and generate traffic** for wireless attacks such as WEP cracking and WPA/WPA2 handshake capture.

---

#### Attack Modes

|Mode|Command Option|Description|
|---|---|---|
|-0|`--deauth`|Deauthenticate one or all clients from the Access Point|
|-1|`--fakeauth`|Perform fake authentication with the Access Point|
|-2|`--interactive`|Interactive packet replay and frame selection|
|-3|`--arpreplay`|Standard ARP request replay attack (used in WEP cracking)|
|-4|`--chopchop`|Decrypt a WEP packet using chop-chop attack|
|-5|`--fragment`|Generate a valid keystream (used in WEP attacks)|
|-6|`--caffe-latte`|Exploit client to generate new IVs (WEP attack)|
|-7|`--cfrag`|Fragmentation attack against a client|
|-8|`--migmode`|Attack WPA/WPA2 migration mode networks|
|-9|`--test`|Test packet injection and adapter capability|
|N/A|`--help`|Display help and usage information|

---

#### Commonly Used Modes

- Injection Test

```bash
aireplay-ng -9 wlan0mon
```

> Verifies if the wireless adapter supports packet injection
> Should be performed before launching attacks

---

- Deauthentication Attack

```bash
aireplay-ng -0 10 -a <BSSID> wlan0mon
```

> Forces clients to disconnect from the Access Point
> Helps capture WPA/WPA2 handshake during reconnection

---

- ARP Replay Attack (WEP)

```bash
aireplay-ng -3 -b <BSSID> wlan0mon
```

> Generates a large number of IVs (Initialization Vectors)
> Significantly speeds up WEP key cracking

---

#### Additional Examples

```bash
aireplay-ng --test wlan0mon
```

```bash
aireplay-ng -9 wlan0mon
```

```bash
aireplay-ng -0 10 -a <BSSID> wlan0mon
```

---

#### Notes

- `-0` (Deauthentication) is the most commonly used attack for WPA/WPA2 testing

- `-3`, `-4`, `-5`, `-6` are primarily used for WEP attacks

- Always run `-9` before attacks to confirm injection capability

- Modern networks typically require **client interaction (via deauth)** to capture handshakes


---

### 4. Aircrack-ng

- Used to **crack WEP and WPA/WPA2 keys** from captured packets.

```bash
aircrack-ng capture.cap
```

- With Wordlist (WPA/WPA2)

```bash
aircrack-ng -w wordlist.txt capture.cap
```

---

## Workflow

1. Enable monitor mode using `airmon-ng`

2. Capture packets using `airodump-ng`

3. Generate traffic using `aireplay-ng`

4. Crack password using `aircrack-ng`

---

## Practical Usage

Crack a WEP key from a saved capture, forcing PTW and pinning the target BSSID:

```bash
aircrack-ng -a 1 -b <BSSID> wep-cap-01.cap
```

Crack a WPA/WPA2 handshake against a wordlist:

```bash
aircrack-ng -a 2 -w /usr/share/wordlists/rockyou.txt -b <BSSID> wpa-cap-01.cap
```

Export a captured WPA handshake for GPU cracking in Hashcat:

```bash
aircrack-ng -J wpa-hccapx wpa-cap-01.cap
```

> **Tip:** When several APs share a channel, always pass `-b <BSSID>` so aircrack-ng attacks the intended network rather than the strongest one in the file.

---

## Key Features

- Supports WEP, WPA, and WPA2 cracking

- Packet capture and analysis

- Deauthentication attacks

- Packet injection support

- Works with compatible wireless adapters


---

## Tips

- Run `aireplay-ng -9 wlan0mon` first — if injection fails, no WEP/handshake attack will work.
- For WEP, the goal is **unique IVs**, not raw packet count; PTW needs roughly 40,000–85,000 IVs for a 128-bit key.
- Watch the `#Data` column in airodump-ng — it is your live IV counter.
- Hand the same capture to Hashcat with `-J`/`-j` export when a CPU dictionary run on a large wordlist is too slow.
- Keep aircrack-ng running while airodump-ng captures; it re-reads the growing `.cap` file and retries automatically as IVs accumulate.

---

## Security Considerations

Aircrack-ng attacks are noisy and leave clear signatures a defender can catch.

- **Detection**
	- Floods of deauthentication/disassociation management frames from `aireplay-ng -0` are the classic Evil-Twin / handshake-capture tell. A [WIDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) flags these immediately.
	- Sudden bursts of near-identical ARP frames (ARP replay) and abnormal IV growth on a WEP network indicate injection.
	- Fake-authentication (`-1`) requests from a MAC never seen before associate without completing a normal client lifecycle.
- **Mitigation**
	- Retire WEP entirely; migrate to [WPA2-AES](../Wireless-Encryption-and-Authentication/WPA2-Encryption-AES-CCMP.md) or [WPA3](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md), which are not vulnerable to IV/statistical key recovery.
	- Enable **802.11w Management Frame Protection (PMF)** to blunt deauthentication attacks.
	- Deploy a wireless IDS/IPS and monitor for deauth floods, rogue APs, and MAC spoofing.
	- Use strong, long WPA2/WPA3 passphrases so captured handshakes resist offline dictionary cracking.

---

## Requirements

- Wireless adapter with **monitor mode and packet injection support**

- Root or sudo privileges

- Linux-based system (recommended: Kali Linux)

---

## Troubleshooting

|Symptom|Cause / Fix|
|---|---|
|`No such device wlan0mon`|Monitor mode not enabled — run `airmon-ng start wlan0` and use the reported interface name|
|`aireplay-ng -9` reports "Injection is NOT working!"|Adapter/driver lacks injection support, or you are too far from the AP — get closer or use a known-good adapter|
|Interfering processes warning|Kill NetworkManager/wpa_supplicant with `airmon-ng check kill` before capturing|
|`Got no data packets`|AP has no active clients or is idle — deauth a client (`-0`) or wait for traffic|
|WEP crack stalls with too few IVs|Not enough unique IVs — accelerate with ARP replay (`aireplay-ng -3`) until `#Data` climbs|
|`Passphrase not in dictionary` (WPA)|Handshake captured but key absent from wordlist — try a larger list or export to Hashcat|
|`Unsupported KDF type` / no handshake found|Capture lacks a complete 4-way handshake — re-capture and confirm the `WPA handshake` banner in airodump-ng|

---

## References

- [Aircrack-ng — Official Documentation](https://www.aircrack-ng.org/documentation.html)
- [Aircrack-ng — Simple WEP Crack Tutorial](https://www.aircrack-ng.org/doku.php?id=simple_wep_crack)
- [Aircrack-ng — GitHub Repository](https://github.com/aircrack-ng/aircrack-ng)
- [Tews & Beck — PTW Attack (Breaking 104-bit WEP in under a minute)](https://eprint.iacr.org/2007/120.pdf)

---
## Related
- [Wireless-Penetration-Testing](../Introduction-to-Wireless-Networks/Wireless-Penetration-Testing.md) — parent MOC for the wireless assessment workflow
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — step-by-step WPA handshake capture and cracking; Aircrack-ng is the primary tool
- [WEP-Cracking](WEP-Cracking.md) — WEP attack workflow also uses Aircrack-ng's PTW/FMS engines
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — aireplay-ng deauth is used to force a WPA handshake capture
- Hashcat — GPU-accelerated offline cracking of captured handshakes as an alternative to Aircrack-ng's CPU cracker
- Creating Wordlist — dictionary wordlists are fed to Aircrack-ng and Hashcat for the cracking phase
- [Aireplay-ng](Aireplay-ng.md) — injection and replay engine used within the WEP-cracking loop
- [Airodump-ng](../Wireless-Reconnaissance-and-Traffic-Analysis/Airodump-ng.md) — capture and IV counting that feeds the cracker
