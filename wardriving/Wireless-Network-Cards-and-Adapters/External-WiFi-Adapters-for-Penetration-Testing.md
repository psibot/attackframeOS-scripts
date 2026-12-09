# External WiFi Adapters for Penetration Testing

Part of the [Wireless Network Cards & Adapters](Readme.md) module — how to choose an external USB adapter whose chipset supports monitor mode and packet injection.

## Overview

External wireless adapters are essential for WiFi penetration testing because they provide:

- High transmit power (extended range)

- Monitor mode support

- Packet injection capability (e.g., deauthentication attacks)

- Better antenna performance compared to internal cards

> **Tip:** The single most important selection criterion is the **chipset**, not the brand or model name. Identical-looking adapters frequently ship different chipsets across hardware revisions, and only injection-capable chipsets support attacks like deauth and replay.

## Key Advantages of External Adapters

### Alfa Cards (Industry Preferred)

- Up to ~300 ft broadcast range (environment dependent)

- Reliable packet injection support

- High output power

- Strong Linux / Kali compatibility


---

## Recommended Adapters (Quick Comparison)

|#|Adapter|Chipset|Interface|
|---|---|---|---|
|1|TP-Link TL-WN722N (v1 only)|Atheros AR9271|External|
|2|Alfa AWUS036NHA|Atheros AR9271|External|
|3|Alfa AWUS036NH|Ralink RT3070|External|
|4|Alfa AWUS1900|Realtek RTL88XX|External|
|5|Alfa AWUS036ACH|Realtek RTL8812AU|External|
|6|Panda PAU06|Atheros|External|
|7|Panda PAU09|Ralink RT5572|External|
|8|Alfa AWUS036NEH|Ralink RT3070|External|

---

## Driver Installation (Realtek RTL8812AU Example)

- Install Required Packages

```bash
apt update
```

```bash
apt install dkms git build-essential libelf-dev linux-headers-$(uname -r)
```

- Install Driver

```bash
apt install realtek-rtl88xxau-dkms
```

- Reboot System

```bash
reboot
```

---

## Alternative Driver Method (NDIS Wrapper)

```bash
apt search ndis
```

```bash
apt-get install ndisgtk
```

```bash
ndisgtk
```

---

## Detailed Adapter Breakdown

### 1. Alfa AWUS036NHA

- Standard: 802.11n

- Chipset: Atheros AR9271

- Frequency: 2.4 GHz

- Features:

    - Excellent monitor mode support

    - Strong packet injection

    - Best compatibility with Kali Linux

    - High sensitivity and range


---

### 2. Alfa AWUS036ACH

- Standard: 802.11ac (Dual Band)

- Chipset: Realtek RTL8812AU

- Frequency: 2.4 GHz / 5 GHz

- Features:

    - Monitor mode + injection support

    - Dual-band capability

    - Suitable for modern networks


---

### 3. Alfa AWUS036NH

- Standard: 802.11b/g/n

- Chipset: Ralink RT3070

- Frequency: 2.4 GHz

- Features:

    - Long-range performance

    - Stable injection support

    - Well-supported in Kali


---

### 4. Alfa AWUS036ACM

- Standard: 802.11ac (Dual Band)

- Chipset: Mediatek MT7612U

- Frequency: 2.4 GHz / 5 GHz

- Features:

    - Stable performance

    - Monitor mode support

    - Good modern compatibility


---

### 5. Alfa AWUS036ACHM

- Standard: 802.11ac

- Chipset: Realtek RTL8811AU

- Frequency: Dual Band

- Features:

    - Compact design

    - Good for portable setups

    - Injection supported


---

### 6. Alfa AWUS036ACS

- Standard: 802.11ac

- Chipset: Realtek RTL8811AU

- Frequency: Dual Band

- Features:

    - Budget-friendly

    - Lightweight

    - Basic pentesting capability


---

### 7. Alfa AWUS1900

- Standard: 802.11ac

- Chipset: Realtek RTL8814AU

- Frequency: Dual Band

- Features:

    - Quad-antenna setup

    - High throughput

    - Strong signal capture


---

### 8. Alfa AWUS036EAC

- Standard: 802.11ac

- Chipset: Realtek RTL8812AU

- Frequency: Dual Band

- Features:

    - Portable and lightweight

    - Reliable injection support


---

### 9. Alfa AWUS036NEH

- Standard: 802.11b/g/n

- Chipset: Ralink RT3070

- Frequency: 2.4 GHz

- Features:

    - Compact and reliable

    - Good range

    - Easy to use


---

### 10. Alfa AWUS036NHV

- Standard: 802.11b/g/n

- Chipset: Ralink RT5370

- Frequency: 2.4 GHz

- Features:

    - Stable performance

    - Cost-effective

    - Suitable for beginners


---

## Chipset Recommendations (Important)

### Best for Stability

- Atheros AR9271

    - Native support in Kali

    - No driver issues

    - Highly reliable injection


### Best for Dual-Band Testing

- Realtek RTL8812AU / RTL8814AU

    - Supports 5 GHz

    - Requires drivers

    - High performance


### Budget / Legacy Option

- Ralink RT3070 / RT5370

    - Good support

    - Limited to 2.4 GHz


---

## Verifying Adapter Capability

Before relying on an adapter in an engagement, confirm the chipset and test both monitor mode and injection.

```bash
# Identify the USB chipset
lsusb
```

```bash
# Inspect the interface and current mode
iw dev
iwconfig
```

```bash
# Enable monitor mode
sudo airmon-ng start wlan0
```

```bash
# Confirm injection works against a nearby AP
sudo aireplay-ng --test wlan0mon
```

> **Note:** A successful injection test reports lines such as `Injection is working!` and a non-zero percentage of packets received from the tested access point. If injection fails, the chipset or its driver does not support it.

## Pro Tips

- Always verify **chipset**, not just adapter model

- Avoid TP-Link TL-WN722N v2/v3 (no monitor mode)

- Use **USB extension cable** for better signal positioning

- Prefer **Atheros chipset** for hassle-free setup

- Keep drivers updated for Realtek adapters

## Security Considerations

> **Warning:** Monitor mode and packet injection are only lawful against networks you own or are explicitly authorized to test. Injection-based attacks such as deauthentication are disruptive and, in many jurisdictions, illegal without written permission. Keep engagement scope and authorization documented.

- **High-power adapters and regulatory domains.** Alfa-class cards can transmit above the legal power limit for your region. Set the correct regulatory domain (`iw reg set <CC>`) so transmit power and channel usage stay within legal bounds.
- **Defensive angle.** The same adapters defenders use to run a [Wireless IDS](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md) are the ones attackers use. Blue teams can detect the effects of injection-capable adapters — floods of deauth/disassoc frames, rogue beacons, or spoofed source MACs — as indicators of an active wireless attack.
- **Attribution.** An adapter's MAC address is visible in every injected frame. Testers spoof it during authorized work; defenders correlate anomalous or randomized source MACs during incident response.

## Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Adapter not listed by `lsusb` | Faulty cable/port, or unpowered USB hub. Try a direct port or a powered USB extension cable. |
| Interface appears but no monitor mode | Chipset/driver lacks monitor support (e.g., TL-WN722N v2/v3 with Realtek RTL8188EUS). Use an Atheros AR9271 adapter instead. |
| `airmon-ng start` fails or interface disappears | Interfering processes. Run `sudo airmon-ng check kill`, then restart monitor mode. |
| `aireplay-ng --test` reports 0% / injection not working | Driver does not support injection, or no AP in range on the current channel. Verify chipset and set the channel with `iw dev wlan0mon set channel <n>`. |
| Realtek dual-band card missing after reboot | DKMS driver not rebuilt against the new kernel. Reinstall `realtek-rtl88xxau-dkms` and reboot. |
| 5 GHz networks not visible | Adapter is 2.4 GHz-only (Ralink RT3070/RT5370), or regulatory domain blocks the channels. Use a dual-band card and set `iw reg set <CC>`. |

## References

- [Aircrack-ng — Compatible Adapters / Chipsets](https://www.aircrack-ng.org/doku.php?id=compatibility_drivers)
- [Aircrack-ng — Injection Test](https://www.aircrack-ng.org/doku.php?id=injection_test)
- [Linux Wireless Driver Support (wireless.wiki.kernel.org)](https://wireless.wiki.kernel.org/en/users/drivers)
- [Alfa Network — Official Product Pages](https://www.alfa.com.tw/)
- [aircrack-ng/rtl8812au Driver Repository](https://github.com/aircrack-ng/rtl8812au)

## Related
- [Wireless-Network-Interface-Cards(WNICs)](Wireless-Network-Interface-Cards(WNICs).md) — monitor mode and injection basics
- [Monitor-Mode-Activation](Monitor-Mode-Activation.md) — putting the adapter into monitor mode
- [Packet-Injection-Capabilities](Packet-Injection-Capabilities.md) — testing and using injection
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — adapters driven via airmon/aireplay
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — needs injection-capable adapter
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — capture requires compatible adapter
- [Wireless Network Cards & Adapters](Readme.md) — module index
