# Pixie Dust Attack

This note in the [WPA/WPA2 Cracking](Readme.md) module covers the Pixie Dust attack — an **offline** brute force of the WPS registration protocol that recovers the WPS PIN (and therefore the WPA/WPA2 passphrase) in seconds to minutes on vulnerable access points.

> **Warning:** Pixie Dust recovers a network's WPA/WPA2 passphrase — live credentials. Run it only against access points you own or are explicitly authorized to test in a written engagement scope. Unauthorized use is illegal in most jurisdictions.

## Overview

[Wi-Fi Protected Setup (WPS)](Wi-Fi-Protected-Setup(WPS).md) lets a client join a WPA2 network with an 8-digit PIN instead of the passphrase. The classic Reaver attack brute-forces that PIN **online**, one guess at a time, which is slow and easily rate-limited. The **Pixie Dust** attack, discovered by Dominique Bongard in 2014, is far faster: it attacks the *cryptographic* weakness in how many chipsets generate the nonces (`E-S1` and `E-S2`) used in the WPS exchange. On affected devices these nonces are predictable (zero, a weak PRNG seed, or derived from known values), so the attacker can recover the PIN **offline** from a single handshake — no repeated guessing against the AP.

> **Note:** Pixie Dust does not attack WPS itself — it attacks weak nonce generation in specific Wi-Fi chipset SDKs (notably Ralink, Realtek, Broadcom, and MediaTek reference implementations). Patched or well-designed devices are immune; the offline brute force simply fails.

## Theory

During the WPS "in-band" registration, the AP (the *registrar/enrollee*) proves knowledge of the PIN by sending two hashes, `E-Hash1` and `E-Hash2`, that commit to the two halves of the PIN. These hashes are built from:

- `E-S1`, `E-S2` — two 128-bit nonces chosen by the AP.
- `PSK1`, `PSK2` — derived from the two halves of the PIN.
- Public Diffie-Hellman values exchanged earlier.

If `E-S1` and `E-S2` are predictable (e.g. all zeros, or output of a PRNG seeded with the known `E-Nonce`), the attacker knows everything in the hash inputs except the PIN halves — a tiny keyspace (10⁴ + 10³ = 11,000 candidates). They brute-force those offline in milliseconds and recover the full PIN, then use the PIN to have the AP hand over the WPA2 PSK.

## How It Works

1. Capture a single WPS exchange up to message M3 from the AP.
2. Extract `E-Hash1`, `E-Hash2`, `E-Nonce`, `authkey`, and the DH public keys.
3. Offline, guess `E-S1`/`E-S2` from the known weak-PRNG model, then brute-force the PIN halves.
4. Replay the recovered PIN to the AP to retrieve the WPA/WPA2 passphrase.

## Commands

**Reaver** (with the t6x fork) implements Pixie Dust via `-K`; it calls the **pixiewps** solver internally.

```bash
# Enable monitor mode
sudo airmon-ng start wlan0

# Find WPS-enabled APs and note which are NOT locked
sudo wash -i wlan0mon

# Run Pixie Dust against a target (-K 1 triggers the pixie attack)
sudo reaver -i wlan0mon -b AA:BB:CC:DD:EE:FF -c 6 -K 1 -vvv
```

**Bully** is an alternative front end that also drives pixiewps:

```bash
sudo bully wlan0mon -b AA:BB:CC:DD:EE:FF -c 6 -d -v 3
#   -d   run the Pixie Dust attack
```

**pixiewps** can be run standalone if you already have the parameters from a capture:

```bash
pixiewps -e <PKE> -r <PKR> -s <E-Hash1> -z <E-Hash2> -a <AuthKey> -n <E-Nonce>
```

The all-in-one wrapper **OneShot** / `wifite --pixie` automates capture → pixiewps → PIN → PSK.

## Example / Lab Walkthrough

**Objective:** recover a WPA2 PSK from a WPS-vulnerable AP offline.

- **Requirements:** injection-capable adapter, Kali (`reaver`, `pixiewps`, `bully` preinstalled), a lab AP with WPS enabled and a vulnerable chipset.
- **Steps:**
  1. `sudo airmon-ng start wlan0`
  2. `sudo wash -i wlan0mon` → identify the target BSSID/channel; confirm **WPS Locked = No**.
  3. `sudo reaver -i wlan0mon -b <BSSID> -c <chan> -K 1 -vvv`
- **Expected output:** within seconds to a few minutes Reaver prints:
  ```text
  [+] WPS PIN: '12345670'
  [+] WPA PSK: 'CorrectHorseBattery'
  [+] AP SSID: 'LabNet'
  ```
- **Cleanup:** `sudo airmon-ng stop wlan0mon`; on the AP, **disable WPS**.

## Best Practices

- Always run `wash` first — a **locked** WPS state or a patched chipset means Pixie Dust will fail; do not waste hours on the online brute force.
- Prefer `wifite --pixie` for a quick pass across many APs; drop to raw `reaver -K` for control/debugging.
- Record the recovered PIN — even after a passphrase change, the PIN often still works until WPS is disabled.

## Security Considerations (Blue Team)

- **Root cause:** weak nonce generation in WPS chipset firmware. The definitive fix is to **disable WPS entirely** on the AP; if WPS is required, ensure firmware is patched and use push-button (PBC) rather than PIN mode.
- **Detection:** an EAP-WSC / M1–M3 exchange from an unknown MAC, especially a burst followed by successful association, is a strong indicator. WLAN controllers log WPS registration attempts.
- Disabling WPS also closes the slower online Reaver PIN brute force and the WPS lock-out DoS.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `[!] WPS pin not found!` | Chipset not vulnerable, or nonces are strong — abandon Pixie Dust. |
| WPS shows **Locked** in `wash` | AP rate-limited/locked WPS; wait, or the target is not exploitable. |
| Reaver hangs at "Sending M2" | Weak signal or channel drift — get closer, lock `-c`, retry. |
| No WPS APs in `wash` | WPS disabled network-wide (good defence) — no attack surface. |

## References

- [pixiewps — GitHub (wiire-a)](https://github.com/wiire-a/pixiewps)
- [Reaver-WPS-fork-t6x — GitHub](https://github.com/t6x/reaver-wps-fork-t6x)
- [Bongard — Offline bruteforce attack on WPS (2014)](https://passingthehash.blogspot.com/2014/09/offline-bruteforce-attack-on-wifi.html)

## Related

- [WPA/WPA2 Cracking](Readme.md) — module index.
- [Wi-Fi Protected Setup (WPS)](Wi-Fi-Protected-Setup(WPS).md) — the protocol Pixie Dust abuses.
- [Reaver](Reaver.md) — online PIN brute force and Pixie Dust driver.
- [Bully](Bully.md) — alternative WPS/Pixie Dust implementation.
- [Wash](Wash.md) — enumerate WPS-enabled APs and their lock state.
