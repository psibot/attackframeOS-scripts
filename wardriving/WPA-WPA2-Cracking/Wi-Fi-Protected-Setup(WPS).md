# Wi-Fi Protected Setup (WPS)

Part of the [WPA/WPA2 Cracking](Readme.md) module. Wi-Fi Protected Setup (WPS) is a feature designed to simplify the process of connecting devices to a wireless network without manually entering the Wi-Fi password. While convenient, it introduces significant security vulnerabilities that let an attacker recover the WPA/WPA2 passphrase even when that passphrase is long and complex.

---

## Overview

WPS enables quick connection between a client device and a router using alternative authentication methods instead of a traditional password. It was introduced by the Wi-Fi Alliance in 2006 to make home networking approachable for non-technical users. The problem is that the most common WPS method — the external registrar PIN — reduces the effective strength of a strong WPA2 passphrase to that of a short, guessable number, and once the PIN is recovered the router hands over the real PSK.

> **Warning:** WPS is an authentication *bypass* of your carefully chosen passphrase. A 63-character WPA2 password provides no protection if WPS PIN registration is enabled and unlocked.

---

## Background

The WPS specification defines several ways to enrol a new device (an "enrollee") with a network's registrar. The two you will encounter in practice are the PIN method and Push Button Configuration.

- **PIN Method**

  - Uses an 8-digit PIN to authenticate the device.

  - Vulnerable to brute-force attacks due to design flaws.

- **Push Button Configuration (PBC)**

  - User presses a button on the router and the device to connect.

  - Safer than PIN but still not recommended.

- **NFC / USB (Rare)**
  - Uses Near Field Communication or USB drives for setup.

---

## How It Works

The fatal flaw lives in how the external-registrar PIN is validated during the WPS handshake (the M1–M8 EAP-WSC message exchange):

1. The 8-digit PIN is not checked as a single 8-digit value. The last digit is a checksum, so there are only **10^7 = 10,000,000** meaningful PINs.
2. The router validates the PIN in **two independent halves**. After message M4 it reveals whether the **first 4 digits** are correct; after M6 it reveals whether the **remaining 3 digits** (the 8th being the checksum) are correct.
3. This splits the search space into **10^4 (10,000) + 10^3 (1,000) = 11,000** guesses at most, instead of 10 million.
4. On routers with no lockout or rate limiting, an online brute-force with Reaver recovers the PIN — and therefore the full WPA/WPA2 PSK returned in message M7 — typically within a few hours.

> **Note:** The offline **Pixie Dust** variant is even faster. Many chipsets (Ralink, Broadcom, Realtek) generate the WPS nonces `E-S1`/`E-S2` from a weak or zero-seeded PRNG, letting an attacker compute the PIN offline from a single handshake in seconds. See [Pixie-Dust-Attack](Pixie-Dust-Attack.md).

---

## Common Tools

| Tool | Role |
| --- | --- |
| [Wash](Wash.md) | Scan for and enumerate WPS-enabled access points. |
| [Reaver](Reaver.md) | Online WPS PIN brute-force and Pixie Dust attack. |
| [Bully](Bully.md) | Alternative WPS brute-force implementation, tolerant of noisy links. |

---

## Commands

> **Note:** Your interface must be in monitor mode (e.g. `wlan0mon`). Run these only against networks you own or are authorized to test.

Scan for WPS-enabled networks:

```bash
wash -i wlan0mon
```

Brute-force the WPS PIN and recover the PSK:

```bash
reaver -i wlan0mon -b <BSSID> -vv
```

Attempt the offline Pixie Dust attack (fast, chipset-dependent):

```bash
reaver -i wlan0mon -b <BSSID> -c <channel> -K 1 -vv
```

Use Bully as an alternative when Reaver stalls:

```bash
bully -b <BSSID> -c <channel> wlan0mon
```

---

## Example / Lab Walkthrough

**Objective:** Recover the WPA2 PSK of an authorized lab router via its WPS PIN.

**Requirements:**

- A WNIC in monitor mode supporting packet injection.
- A lab AP with WPS PIN registration enabled and no lockout.
- Written authorization to test the target.

**Steps:**

1. Enumerate WPS-capable APs:

   ```bash
   wash -i wlan0mon
   ```

2. Note the target BSSID, channel, and that the **WPS Locked** column reads `No`.

3. Launch Reaver, trying Pixie Dust first:

   ```bash
   reaver -i wlan0mon -b AA:BB:CC:DD:EE:FF -c 6 -K 1 -vv
   ```

4. If Pixie Dust fails, fall back to online PIN brute force:

   ```bash
   reaver -i wlan0mon -b AA:BB:CC:DD:EE:FF -c 6 -vv
   ```

**Expected output:** Reaver prints `WPS PIN: 'NNNNNNNN'` and `WPA PSK: '<passphrase>'` once the PIN is recovered.

**Cleanup:** Stop monitor mode, delete any `.wpc` session files under `/etc/reaver/` or `/usr/local/etc/reaver/`, and disable WPS on the lab AP.

---

## Mobile WPS Testing Apps

### Wps Wpa Tester Premium

**Wps Wpa Tester Premium** is a mobile application used to analyze the security of Wi-Fi networks, particularly focusing on WPS (Wi-Fi Protected Setup) vulnerabilities.

**Features**

- Scans nearby Wi-Fi networks
- Detects WPS-enabled routers
- Attempts connection using known default WPS PINs
- Displays network security status
- Shows saved Wi-Fi passwords (root required)

**Requirements**

- Android device
- Root access (for advanced features)
- Location permission (required for Wi-Fi scanning)

**Use Cases**

- Testing personal network security
- Identifying weak router configurations
- Educational purposes in wireless security

### Wps Wpa Tester (Free)

**Wps Wpa Tester** is the free version of the application with similar core functionality, primarily focused on checking if a Wi-Fi network is vulnerable to WPS attacks.

**Features**

- Scan for nearby Wi-Fi networks
- Identify WPS status (enabled/disabled)
- Attempt connection using common PIN algorithms
- Basic vulnerability assessment

**Limitations (Compared to Premium)**

- Limited features
- Ads included
- Fewer advanced testing options

> **Warning:** These tools should only be used on networks you own or have explicit permission to test. Unauthorized access to networks is illegal and unethical.

---

## Best Practices

- **Disable WPS entirely** on production access points — it is the single highest-impact fix.
- Prefer **PBC over PIN** where WPS cannot be disabled, and enable it only for the brief moment a device is enrolled.
- Verify that "WPS disabled" in the admin UI actually disables the external registrar; some firmware leaves the PIN method active regardless.
- Deploy WPA3 (SAE), which does not carry the legacy WPS PIN registrar flaw in the same way.
- During an engagement, always confirm the **WPS Locked** state in Wash before attempting a brute force to set expectations.

---

## Security Considerations

The WPS PIN weakness matters because it defeats an otherwise strong passphrase. Attack impact ranges from full network access to lateral movement into internal resources once the PSK is disclosed.

**Detection (blue team)**

- Monitor for a burst of **EAP-WSC / WPS registration attempts** from an unknown MAC — a Wireless IDS (see [Wireless-Intrusion-Detection-Systems](../Enterprise-Wireless-Security-and-Reporting/Wireless-Intrusion-Detection-Systems.md)) will flag repeated M1–M8 exchanges.
- Watch router logs for repeated failed WPS PIN attempts and lockout events.
- Alert on association attempts from MACs that never complete a normal four-way handshake.

**Mitigation**

- Disable WPS on the router.
- Use WPA2/WPA3 with a strong password (see [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md)).
- Enable WPS lockout / rate limiting on firmware that still supports WPS.
- Keep router firmware updated to patch weak-nonce Pixie Dust chipsets.
- Monitor connected devices regularly.

---

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Wash shows no networks | Interface not in monitor mode, or you are out of range — enable monitor mode and move closer / add an antenna. |
| `WPS Locked` reads `Yes` | AP has rate-limited after failed attempts — wait for the lockout to expire, or the target is not viable for online brute force. |
| Reaver receives no M5/M7 | Weak signal or aggressive AP; add `-d 5` delay, use `-N` (no NACK), or switch to Bully. |
| `WARNING: Failed to associate` | Reaver cannot associate; run `aireplay-ng --fakeauth` first, or pass `-A` and associate manually. |
| Pixie Dust returns no PIN | Chipset patched or not vulnerable — fall back to the online PIN brute force. |
| Attack extremely slow | AP throttles per-PIN delay; this is expected — consider Pixie Dust or the offline handshake path in [WPA-and-WPA2-Cracking](WPA-and-WPA2-Cracking.md). |

---

## Conclusion

WPS improves usability but compromises security. Because the external-registrar PIN can be brute-forced (or computed offline via Pixie Dust) to reveal the real PSK, it is recommended to disable WPS entirely to prevent unauthorized access.

---

## References

- [Viehböck — Brute Forcing Wi-Fi Protected Setup (2011)](https://sviehb.wordpress.com/wp-content/uploads/2011/12/viehboeck_wps.pdf)
- [US-CERT VU#723755 — WPS PIN brute force](https://www.kb.cert.org/vuls/id/723755)
- [Reaver WPS fork (t6x)](https://github.com/t6x/reaver-wps-fork-t6x)
- [Bully WPS attack tool](https://github.com/aanarchyy/bully)
- [Aircrack-ng — Cracking WPA/WPA2](https://www.aircrack-ng.org/doku.php?id=cracking_wpa)

---

## Related

- [WPA/WPA2 Cracking](Readme.md) — parent module.
- [Pixie-Dust-Attack](Pixie-Dust-Attack.md) — offline WPS PIN recovery via weak chipset nonces.
- [Reaver](Reaver.md) — WPS PIN brute-force and Pixie Dust tool.
- [Bully](Bully.md) — alternative WPS brute-force implementation.
- [Wash](Wash.md) — scan for and enumerate WPS-enabled access points.
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — WPS within WPA security.
- [WPA-and-WPA2-Cracking](WPA-and-WPA2-Cracking.md) — PIN brute-force yields the PSK.
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — suite tooling for WPS and handshake attacks.
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — authentication weakness context.
- [Wireless-Hardening-Best-Practices](../Enterprise-Wireless-Security-and-Reporting/Wireless-Hardening-Best-Practices.md) — disabling WPS and hardening APs.
