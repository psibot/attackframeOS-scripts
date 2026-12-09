# MAC Address Filtering and Spoofing

Part of the [Wireless Security Measures & Bypass](Readme.md) module. MAC address filtering restricts Wi-Fi access to an allowlist of known hardware addresses, but because MAC addresses travel unencrypted in every frame and can be changed in one command, it is trivially bypassed and is not a real access control.

## Overview

MAC filtering (an "allowlist" or, historically, "whitelist") configures the access point to accept associations only from a fixed set of client MAC addresses. The intent is that unknown devices are rejected. In practice an attacker sniffs the air, reads the MAC of an already-allowed client from the plaintext 802.11 headers, and reconfigures their own adapter to use that MAC. The AP cannot tell the difference. MAC filtering may deter a casual neighbour but adds no protection against anyone running airodump-ng.

- Works at layer 2; independent of encryption
- Defeated by passive sniffing plus a one-line MAC change
- Common on WEP/WPA2 SOHO networks as a false sense of security

---

## Theory

Every 802.11 frame carries source and destination MAC addresses in its header, and these headers are **never encrypted** — even on WPA2/WPA3, only the payload is protected. Therefore any monitor-mode listener can enumerate the MAC addresses of every associated client on a network without cracking anything.

MAC addresses are also **software-assignable**. The address burned into the NIC is only a default; the OS lets you override it before it hits the air. So the "identity" MAC filtering relies on is both publicly visible and freely forgeable — the two properties that make an access control worthless. To pass the filter, an attacker need only clone an allowed MAC (ideally one that is currently offline, to avoid a MAC conflict on the AP).

---

## How It Works

1. Put the adapter in monitor mode and capture on the target channel/BSSID.
2. Read the `STATION` list in airodump-ng to enumerate allowed client MACs.
3. Pick an allowed MAC — preferably one that has just disconnected, or deauth one to free it.
4. Change your adapter's MAC to the allowed value.
5. Associate/authenticate as normal; the AP accepts you as a "known" device.

---

## Commands

### Discover allowed client MACs

```bash
airmon-ng start wlan0
airodump-ng --channel <CH> --bssid <BSSID> wlan0mon
```

The `STATION` column lists MACs the AP already accepts — these are your allowlist candidates.

### Spoof with macchanger

```bash
ip link set wlan0 down
macchanger -m <ALLOWED_MAC> wlan0
ip link set wlan0 up
```

| Command | Purpose |
|---|---|
| `macchanger -m <MAC>` | Set a specific MAC |
| `macchanger -r wlan0` | Set a fully random MAC |
| `macchanger -p wlan0` | Restore the permanent (hardware) MAC |
| `macchanger -s wlan0` | Show current and permanent MAC |

### Spoof with iproute2 (no extra tools)

```bash
ip link set wlan0 down
ip link set wlan0 address <ALLOWED_MAC>
ip link set wlan0 up
```

### Free up a MAC by deauthenticating its owner

```bash
aireplay-ng -0 5 -a <BSSID> -c <ALLOWED_MAC> wlan0mon
```

Then clone that MAC while the legitimate device is knocked off.

---

## Example / Lab Walkthrough

Target `AP AA:BB:CC:11:22:33` on channel 6 uses MAC filtering. Attacker adapter `wlan0`.

Enumerate the allowlist:

```bash
airmon-ng start wlan0
airodump-ng --channel 6 --bssid AA:BB:CC:11:22:33 wlan0mon
```

```text
BSSID              STATION            PWR   Frames
AA:BB:CC:11:22:33  5E:99:CF:4B:85:5C  -48   210
```

`5E:99:CF:4B:85:5C` is allowed. Deauth it, then clone it:

```bash
aireplay-ng -0 5 -a AA:BB:CC:11:22:33 -c 5E:99:CF:4B:85:5C wlan0mon
ip link set wlan0 down
macchanger -m 5E:99:CF:4B:85:5C wlan0
ip link set wlan0 up
```

```text
Current MAC:   5e:99:cf:4b:85:5c (unknown)
```

The adapter now presents an allowed identity and can associate (subject to the network's encryption, which MAC filtering does not replace).

---

## Best Practices

- Prefer an **offline** allowed MAC to avoid a duplicate-address conflict that alerts the AP/admin.
- Bring the interface **down** before changing the MAC; the kernel rejects a live change.
- If you cloned an online device's MAC, deauth the original first so only one instance is active.
- Record the permanent MAC (`macchanger -s`) so you can restore it with `-p` afterwards.

---

## Security Considerations

> **Warning:** Cloning an allowed MAC and deauthenticating its owner disrupts a legitimate user and produces a detectable MAC conflict. Only perform this against networks you are explicitly authorised to test.

- MAC filtering is **not a security control** — treat it as an inventory/convenience feature and report it as such.
- Real protection comes from strong encryption (WPA2-AES / WPA3) and a strong passphrase, not from filtering.
- 802.1X/RADIUS with certificate-based auth is the enterprise answer to "only known devices".
- A MAC conflict (two identical MACs) can disrupt the legitimate user — a detectable, noisy side effect. Authorised testing only.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `Device or resource busy` on MAC change | Interface still up | `ip link set wlan0 down` first |
| MAC reverts after reboot/reconnect | NetworkManager overriding | Stop NM or set `wifi.mac-address` per-connection |
| Association still refused | Encryption/passphrase, not filtering | MAC filter passed; crack the encryption separately |
| Intermittent connectivity | MAC conflict with live original | Deauth or wait for the real device to leave |

---

## References

- macchanger: https://github.com/alobbs/macchanger
- iproute2 `ip link` manual: https://man7.org/linux/man-pages/man8/ip-link.8.html
- IEEE 802.11 frame format (unencrypted MAC headers)

---

## Related
- [Wireless-Security-Measures-and-Bypass](Wireless-Security-Measures-and-Bypass.md) — overview of Wi-Fi "security" measures
- [Hidden-SSID-and-Network-Cloaking](Hidden-SSID-and-Network-Cloaking.md) — another obscurity control that leaks
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — frees an allowed MAC to clone
- [Caffe-Latte-Attack](../Caffe-Latte-Attack/Caffe-Latte-Attack.md) — client-focused wireless attack
- [WEP-Cracking](../WEP-Cracking-Techniques/WEP-Cracking.md) — encryption bypass that filtering cannot replace
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — the real access controls
