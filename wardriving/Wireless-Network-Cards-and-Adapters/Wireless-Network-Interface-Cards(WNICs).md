# Wireless Network Interface Cards (WNICs)

Part of the [Wireless Network Cards & Adapters](Readme.md) module — this note covers what a WNIC is, the modes it can operate in, and how to drive it from Linux for wireless assessments.

## Overview

- A Wireless Network Interface Card (WNIC) is a hardware component that enables a system to connect to wireless networks. In penetration testing, the capabilities of the wireless card—especially support for monitor mode and packet injection—are critical.
- The chipset (not the brand on the box) determines whether an adapter can enter monitor mode and inject frames. See [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md) for chipset selection guidance.

> **Note:** Managed mode is enough to *use* Wi-Fi. Almost every wireless *attack* requires monitor mode, and many require packet injection on top of it.

## Operating Modes

- A wireless network interface can operate in three primary modes:

### 1. Managed Mode

- Default operating mode

- Connects to a specific Access Point (AP)

- Used for normal network communication (internet access)

---

### 2. Promiscuous Mode

- Captures all packets within a network segment

- Primarily relevant for wired networks

- Limited use in wireless testing without monitor mode

---

### 3. Monitor Mode

- Allows capturing all wireless traffic in the air

- Not restricted to a single network

- Essential for:

  - Packet capture
  
  - WPA/WPA2 handshake collection
  
  - Deauthentication attacks
  
  - Wireless reconnaissance

---

## Identifying Network Interfaces

> Use the following commands to identify available interfaces and hardware:

- List PCI devices

```bash
lspci
```

- List USB devices (external adapters)

```bash
lsusb
```

- Display network interfaces (deprecated)

```bash
ifconfig
```

- Display wireless interface details

```bash
iwconfig
```

- Modern alternatives:

```bash
ip link
```

```bash
iw dev
```

---

## Enabling Monitor Mode (Manual Method)

- Bring interface down

```bash
ifconfig wlan0 down
```

- Verify mode

```bash
iwconfig wlan0
```

- Set monitor mode

```bash
iwconfig wlan0 mode monitor
```

- Bring interface up

```bash
ifconfig wlan0 up
```

- Verify mode

```bash
iwconfig wlan0
```

---

## Reverting to Managed Mode

- Bring interface down

```bash
ifconfig wlan0 down
```

- Set managed mode

```bash
iwconfig wlan0 mode managed
```

- Bring interface up

```bash
ifconfig wlan0 up
```

- Verify mode

```bash
iwconfig wlan0
```

---

## MAC Address Manipulation

- Changing the MAC address can help with:

	- Anonymity

	- Bypassing MAC filtering

	- Avoiding device tracking


---

### Using macchanger

- Help menu

```bash
macchanger -h
```

- Assign random MAC address

```bash
ifconfig wlan0 down
```

```bash
macchanger -r wlan0
```

```bash
ifconfig wlan0 up
```

- Reset to original MAC

```bash
macchanger -p wlan0
```

- Show current MAC address

```bash
macchanger -s wlan0
```

- Set specific MAC address

```bash
macchanger -m 58:a0:23:dd:a3:12 wlan0
```

```bash
macchanger --mac=58:a0:23:dd:a3:09 wlan0
```

---

### Using ifconfig (Manual Method)

- Bring interface down

```bash
ifconfig wlan0 down
```

- Change MAC address manually

```bash
ifconfig wlan0 hw ether 58:a0:23:dd:a3:13
```

- Bring interface up

```bash
ifconfig wlan0 up
```

---

## Using Aircrack-ng Suite

The Aircrack-ng suite simplifies wireless interface management.

- Enable monitor mode

```bash
airmon-ng start wlan0
```

> This may create a new interface such as `wlan0mon`.

- Disable monitor mode

```bash
airmon-ng stop wlan0mon
```

> **Tip:** Run `airmon-ng check kill` before starting monitor mode to stop `NetworkManager` and `wpa_supplicant` processes that would otherwise reset the interface out from under you.

---

## Important Notes

- Always bring the interface down before changing mode or MAC address

- Not all wireless adapters support monitor mode or packet injection

- External adapters are often preferred for penetration testing

- Conflicts may occur with network managers; consider stopping them if needed


---

## Practical Notes

- Monitor mode is required for most wireless attacks and analysis

- Managed mode is required to connect to networks

- Switching between modes is a common task during wireless assessments

- Always verify interface state after making changes

## Security Considerations

> **Warning:** Only place an adapter into monitor mode and capture or inject traffic on networks you own or are explicitly authorized to test. Passive capture of third-party wireless traffic and MAC spoofing to bypass access controls are illegal in most jurisdictions without written permission.

- **MAC spoofing detection (blue team):** Randomized or manufacturer-mismatched MACs, and two devices presenting the same MAC (the spoofer and the legitimate client), are visible to a WIDS. Correlate MAC OUI against expected vendor inventory and alert on OUI/vendor changes on a known port.
- **Monitor-mode detection:** A purely passive card is hard to detect on the wire, but the injection and deauthentication that usually follow are not — see [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) for signature and anomaly detection of these frames.
- **Mitigation:** Do not rely on MAC filtering as a security control; it is trivially bypassed with `macchanger`. Enforce WPA2/WPA3 with strong PSKs or 802.1X, and use management-frame protection (802.11w) to blunt deauthentication attacks that depend on injection-capable WNICs.
- **Operational hygiene:** Reset the adapter to managed mode and restore the original MAC (`macchanger -p`) at the end of an engagement so the test host does not carry a spoofed identity into other networks.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| `iwconfig wlan0 mode monitor` returns "Operation not supported" | The chipset/driver does not support monitor mode. Use a supported adapter — see [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md). |
| Interface flips back to managed mode after a few seconds | `NetworkManager`/`wpa_supplicant` is reclaiming it. Run `airmon-ng check kill` first, or stop the service. |
| `wlan0mon` created but no traffic captured | Interface is on the wrong channel. Set it with `iwconfig wlan0mon channel <n>` or let `airodump-ng` hop channels. |
| `macchanger` reports "Device or resource busy" | Bring the interface down first: `ifconfig wlan0 down`. |
| Adapter missing from `iw dev` / `ip link` | Driver not loaded. Check `lsusb`/`dmesg` for the chipset and install the correct driver/firmware. |
| Injection fails during an attack | Adapter or driver lacks injection support. Confirm with `aireplay-ng --test wlan0mon`. |

## References

- [Aircrack-ng — airmon-ng documentation](https://www.aircrack-ng.org/doku.php?id=airmon-ng)
- [Aircrack-ng — Compatible Adapters & Drivers](https://www.aircrack-ng.org/doku.php?id=compatibility_drivers)
- [Linux Wireless — Modes of Operation](https://wireless.wiki.kernel.org/en/users/documentation/iw)
- [macchanger — GNU MAC Changer](https://github.com/alobbs/macchanger)

## Related
- [External-WiFi-Adapters-for-Penetration-Testing](External-WiFi-Adapters-for-Penetration-Testing.md) — choosing capable adapters
- [Monitor-Mode-Activation](Monitor-Mode-Activation.md) — dedicated walkthrough for enabling monitor mode
- [Packet-Injection-Capabilities](Packet-Injection-Capabilities.md) — testing whether the card can inject frames
- [iw-and-iwconfig](../Wireless-Reconnaissance-and-Traffic-Analysis/iw-and-iwconfig.md) — configuring the interface with modern and legacy tools
- [MAC-Address-Filtering-and-Spoofing](../Wireless-Security-Measures-and-Bypass/MAC-Address-Filtering-and-Spoofing.md) — bypassing MAC allowlists with a spoofed WNIC
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — airmon-ng enables monitor mode
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — injection mode required
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — monitor mode captures handshake
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — monitor mode for IV capture
- [Wireless Network Cards & Adapters](Readme.md) — module index
