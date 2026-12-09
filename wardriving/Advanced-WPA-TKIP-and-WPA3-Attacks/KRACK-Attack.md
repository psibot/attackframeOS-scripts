# KRACK Attack

The Key Reinstallation Attack (Mathy Vanhoef, 2017): by replaying a handshake message an attacker forces a victim to reinstall an already-in-use session key, resetting the encryption nonce and enabling replay, decryption, and in some cases forgery of Wi-Fi traffic — a flaw in the WPA/WPA2 protocol standard itself, not any one implementation.

## Overview

**KRACK** (Key Reinstallation AttaCK), disclosed in October 2017 as CVE-2017-13077 through CVE-2017-13088, broke a core assumption of the WPA2 4-way handshake. Because the weakness is in the **802.11 standard**, essentially every correct WPA/WPA2 implementation was affected at disclosure — Android, Linux (wpa_supplicant), Windows, iOS, macOS, and many APs. The attack does **not** recover the Wi-Fi passphrase; instead it manipulates the handshake so a key already in use gets **reinstalled**, resetting the packet number (nonce) counter and destroying the confidentiality guarantees of the stream cipher. Full details and the demo are at <https://www.krackattacks.com>.

KRACK is the most impactful WPA2 attack of its era and is the natural successor to the limited TKIP forgery attacks — see [WPA-TKIP-Attack-Methodology](WPA-TKIP-Attack-Methodology.md).

## Theory

WPA2 confidentiality (CCMP/AES-CCM, and TKIP) depends on a **nonce that must never repeat under the same key**. The nonce is a packet number (PN/IV) that increments per frame. Reusing a nonce with the same key is catastrophic for a stream-cipher-like construction: XORing two ciphertexts encrypted with the same keystream cancels the keystream and leaks plaintext.

The [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) installs the Pairwise Transient Key (PTK) and resets nonces to a known starting value. KRACK's insight: **message 3 of the 4-way handshake can be replayed**, and a standards-compliant client will, on receiving a retransmitted message 3, **reinstall the same PTK** — which **resets the transmit nonce and replay counter back to their initial values**. Now the client encrypts new frames reusing nonce values that were already used, producing the keystream reuse the attacker wants.

The attacker's leverage is that message 4 (the client's acknowledgement of message 3) can be blocked, so the AP keeps retransmitting message 3, and the attacker can deliver these retransmissions at a chosen moment to force the reinstallation.

## How It Works

- **Man-in-the-middle position.** The attacker sets up a channel-based MITM (a rogue AP clone of the real network on a different channel) so it can selectively block, delay, and replay handshake frames between AP and client. This is a *forwarding* MITM — it does not need the passphrase.
- **Block message 4.** The attacker forwards messages 1-3 but withholds the client's message 4 from reaching the AP. The AP, not seeing the acknowledgement, **retransmits message 3**.
- **Force reinstallation.** The attacker delivers the retransmitted message 3 to the client after the client has already installed the PTK and begun sending data. The client reinstalls the PTK, **resetting nonce and replay counters**.
- **Exploit nonce reuse.** With counters reset, the client re-uses keystream. The attacker can now:
  - **Decrypt** frames sent by the client (recover plaintext via keystream reuse),
  - **Replay** captured frames (the replay counter was reset),
  - **Forge/inject** frames in some configurations — notably against **TKIP and GCMP**, where nonce reuse also breaks integrity, allowing packet forgery, not just decryption.
- **Worst case — the all-zero key.** A bug in **wpasupplicant 2.4/2.5 (Android 6.0+ and some Linux)** made reinstallation install an **all-zero encryption key**, making decryption trivial. This made Android/Linux the easiest targets.

Different handshakes are affected beyond the 4-way handshake: the **group key handshake**, the **FT (fast BSS transition / 802.11r) handshake**, the **PeerKey handshake**, and the **TDLS** handshake all have key-reinstallation variants covered by the CVE set.

## Commands

The proof-of-concept scripts are Vanhoef's `krackattacks-scripts` (research code, Linux, specific driver requirements).

- Clone the test scripts:

```bash
git clone https://github.com/vanhoefm/krackattacks-scripts.git
```

- Test whether a **client** reinstalls the pairwise key (run against a device you control):

```bash
cd krackattacks-scripts/krackattack
./krack-test-client.py
```

- Test the **group key** handshake reinstallation:

```bash
./krack-test-client.py --group
```

- Test an **AP** for the FT (802.11r) key reinstallation:

```bash
./krack-ft-test.py
```

> **Note:** These scripts require a specific patched driver setup and a second interface to build the channel-based MITM. They are diagnostic tools for verifying patch status, not a turnkey traffic-decryption weapon.

## Example / Lab Walkthrough

- Use one adapter to clone the target SSID on a different channel (channel-based MITM) and a second adapter to relay frames between the real AP and the victim client.
- Run `krack-test-client.py` against a deliberately **unpatched** client (e.g. an old Android 6 device or a VM running wpa_supplicant 2.4).
- Block the client's message 4 so the AP retransmits message 3; deliver the retransmission to force PTK reinstallation.
- Observe the nonce/replay counter reset. On the all-zero-key builds, confirm you can decrypt the client's subsequent traffic outright.
- Re-run the same test against a **patched** client and confirm the reinstallation no longer occurs (the retransmitted message 3 is accepted without resetting the counters) — this is exactly how the scripts are meant to be used: as a before/after patch check.

## Best Practices

- **Patch everything.** KRACK is fixed on both sides; the standards body and vendors shipped fixes in late 2017. Ensure clients *and* APs/controllers are updated — an unpatched client is vulnerable even against a patched AP, and vice-versa for the FT variant.
- **The patch is backward-compatible.** Patched and unpatched devices interoperate, so there is no reason to delay deployment.
- **Prefer WPA3/PMF where possible**, but note the core fix for KRACK is the patch, not a protocol upgrade — patched WPA2 is not vulnerable.
- **Do not rely on changing the Wi-Fi password** — KRACK never needed the password, so rotating it does nothing. Only the software/firmware patch mitigates it.

## Security Considerations

- **No passphrase recovery.** KRACK does not crack the PSK; it defeats confidentiality/integrity of the session for as long as the victim is unpatched and the attacker holds the MITM.
- **HTTPS/TLS still protects application data.** KRACK decrypts the Wi-Fi layer; properly configured TLS above it remains protected (though the disclosure demonstrated sslstrip-style downgrades against poorly configured sites).
- **Historical relevance today.** The realistic modern population of exploitable devices is small because patching was widespread — but legacy/embedded/IoT devices that never received updates remain at risk. Treat it as a checklist item for old gear.
- **Authorization.** Building the MITM and forcing reinstallation disrupts and intercepts a victim's traffic; test only devices/networks you are authorized to assess.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Client never reinstalls the key | It is patched — the expected result on modern devices. This is a pass, not a tooling failure. |
| MITM won't establish | Channel-based MITM needs the clone AP on a *different* channel and correct dual-interface setup; verify both adapters support the needed modes and the drivers match the script requirements. |
| No decryptable traffic despite reinstallation | The target may use CCMP (decryption/replay possible, but no forgery) rather than TKIP/GCMP (forgery possible), or it re-randomized correctly. Confirm the cipher and re-check nonce reuse. |
| Scripts error on driver/hostapd version | The `krackattacks-scripts` are pinned to specific versions; use the documented environment rather than the latest hostapd/wpa_supplicant. |

## References

- Mathy Vanhoef and Frank Piessens, *Key Reinstallation Attacks: Forcing Nonce Reuse in WPA2* (CCS 2017): <https://www.krackattacks.com>
- KRACK CVE set: CVE-2017-13077 through CVE-2017-13088 (pairwise, group, FT, PeerKey, TDLS reinstallations)
- Vanhoef `krackattacks-scripts`: <https://github.com/vanhoefm/krackattacks-scripts>

## Related
- [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) — parent module index
- [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) — the handshake KRACK manipulates via message-3 replay
- [WPA-TKIP-Attack-Methodology](WPA-TKIP-Attack-Methodology.md) — the earlier, weaker TKIP attacks KRACK supersedes
- [Beck-Tews-Attack](Beck-Tews-Attack.md) — historical TKIP forgery, contrasted with KRACK's broad impact
- [Dragonblood-WPA3-Attacks](Dragonblood-WPA3-Attacks.md) — Vanhoef's follow-on work against WPA3
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — modern WPA cracking paths
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA2/CCMP/TKIP sit in the encryption landscape
