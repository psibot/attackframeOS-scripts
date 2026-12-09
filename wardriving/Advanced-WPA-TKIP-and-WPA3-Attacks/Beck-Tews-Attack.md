# Beck-Tews Attack

The 2008 Beck-Tews attack against WPA/TKIP: a chopchop-style decryption of a single short packet across 802.11e QoS channels that recovers keystream and the Michael MIC key, letting an attacker forge a small number of packets — without ever recovering the WPA passphrase.

## Overview

Presented by **Martin Beck and Erik Tews** in 2008 (*Practical Attacks Against WEP and WPA*), this was the first practical cryptographic attack on WPA1/TKIP. It transplants the WEP **chopchop** technique onto TKIP and works around TKIP's added defenses (the Michael MIC and the TSC replay counter) by abusing the multiple QoS channels introduced by 802.11e. The result is limited but real: decrypt one short frame (typically an ARP packet), recover the MIC key for that direction, and inject a handful of forged frames toward the client.

Crucially, Beck-Tews is **not** a passphrase attack. It never touches the PSK or the pairwise transient key. Its practical use today is educational; for actually compromising WPA networks see [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md).

## Theory

TKIP added three things WEP lacked: a per-packet key, the **Michael** MIC, and the **TSC** replay counter. Beck-Tews defeats each just enough to decrypt one packet:

- **RC4 keystream is still guessable byte-by-byte.** TKIP encrypts with RC4 exactly like WEP, so a chopchop oracle — modify the last byte of the ciphertext, replay, observe whether it is accepted — reveals plaintext/keystream one byte at a time.
- **The replay counter is per-QoS-channel.** 802.11e/WMM defines up to eight priority queues, each with an independent TSC. Normal traffic uses only one channel, so the other channels accept frames with lower sequence numbers. The attacker replays the modified frames on an **idle QoS channel** to bypass replay detection.
- **Michael is invertible.** Once the plaintext of the packet is known, and its Michael MIC has been decrypted, the **Michael MIC key for that traffic direction (AP→client)** can be recovered by running Michael's algorithm backwards — it is not a one-way function.

## How It Works

The attack proceeds in stages:

- **Target an ARP packet.** ARP frames are short and almost entirely known plaintext (fixed header, known IP/MAC of AP and client), leaving only a few unknown bytes.
- **Chopchop against QoS channels.** The attacker chops the last byte of the encrypted ICV/MIC, guesses it, and replays the frame on a QoS channel where the TSC will accept it. A correct guess is not silently dropped; a wrong one is. Because the AP would trip the Michael countermeasure after two MIC failures in 60 seconds, the attacker must **pace each guess ~60 seconds apart**, making the attack slow (roughly 12-15 minutes for a short ARP packet). See [Michael-Reset-Attack](Michael-Reset-Attack.md) for the countermeasure detail.
- **Recover keystream + MIC key.** Fully decrypting the ARP packet yields the RC4 keystream for that TSC/QoS channel and, via Michael inversion, the AP→client MIC key.
- **Forge packets.** With the keystream and MIC key, the attacker can now compute valid MICs and encrypt new frames on the remaining unused QoS channels — typically enough for a **few forged packets** (e.g. a spoofed ARP reply to poison the client's ARP cache, a small DNS response, or ICMP). The number of forgeries is bounded by the number of unused QoS channels and the reusable keystream length.

The direction matters: the recovered MIC key is for **AP→client** traffic, so forged frames flow toward the client, not toward the network. This is why Beck-Tews cannot be used to inject arbitrary traffic into the LAN.

## Commands

The reference implementation is `tkiptun-ng` in the aircrack-ng suite. It is experimental and driver-sensitive.

- Enable monitor mode:

```bash
airmon-ng start wlan0
```

- Confirm the target is **WPA1/TKIP with QoS/WMM** enabled:

```bash
airodump-ng wlan0mon
```

- Run the Beck-Tews attack (recover keystream / MIC key for a client):

```bash
tkiptun-ng -h <client_MAC> -a <AP_BSSID> -m 80 -n 100 wlan0mon
```

- Once keystream is recovered, forge and inject a packet with the recovered keystream file:

```bash
packetforge-ng -0 -a <AP_BSSID> -h <client_MAC> -k <dest_ip> -l <src_ip> -y <keystream_file> -w forged.cap
aireplay-ng -2 -r forged.cap wlan0mon
```

> **Warning:** `tkiptun-ng` frequently fails on modern drivers/firmware and against APs with short rekey intervals. Verify injection with `aireplay-ng --test wlan0mon` before troubleshooting the attack itself. Only run this against networks you are explicitly authorized to test.

## Example / Lab Walkthrough

- Configure a lab AP for **WPA-only, TKIP cipher, WMM/QoS on**, with a short rekey interval disabled (e.g. group rekey set high) so the key is stable long enough to attack.
- Associate a client and generate light traffic so an ARP exchange is present to capture.
- Start `tkiptun-ng` targeting the client MAC and AP BSSID; watch it chop bytes off the ARP packet, pacing guesses to avoid the Michael countermeasure.
- After ~12-15 minutes it recovers the keystream and MIC key and writes a keystream file.
- Use `packetforge-ng` + `aireplay-ng` to inject a forged ARP reply toward the client and observe the poisoned ARP cache on the victim.
- Note what you *cannot* do: decrypt the client→AP direction, read arbitrary session traffic, or recover the passphrase.

## Best Practices

For defenders, the mitigations that neutralize Beck-Tews:

- **Retire TKIP** — use WPA2-CCMP (AES) or WPA3-SAE. CCMP is not vulnerable to this attack.
- **Shorten the rekey interval.** Beck-Tews needs a stable key for ~15 minutes; a group/pairwise rekey interval of **120 seconds or less** makes it impractical. This was the standard interim mitigation in 2008 for networks that could not immediately drop TKIP.
- **Disable QoS/WMM** where not needed — removing the extra QoS channels closes the replay bypass.

## Security Considerations

- **Very limited impact.** A few forged packets toward one client, no key recovery, no full decryption. As an offensive primitive it is weak; its historical importance is proving TKIP was breakable at all.
- **Superseded.** For key/passphrase recovery use handshake/PMKID capture ([WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md)); for full traffic decryption on WPA2 the relevant modern attack is [KRACK-Attack](KRACK-Attack.md), which is far more powerful.
- **Noisy and detectable.** Repeated MIC failures, QoS-channel replay, and injection are all visible to WIDS/WIPS. Only run against authorized targets.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Countermeasure keeps firing (TKIP shut down) | Guesses are landing closer than 60 s apart. Pace them; the attack is inherently slow. See [Michael-Reset-Attack](Michael-Reset-Attack.md). |
| No QoS channels available | WMM is disabled on the AP — the replay bypass is gone and the attack cannot proceed as designed. |
| Key changes mid-attack | The rekey interval is too short (this is exactly the defensive mitigation). You will never finish before the key rotates. |
| Injection test fails | Fix driver/adapter injection support first with `aireplay-ng --test`; TKIP forgery cannot work if basic injection does not. |
| `tkiptun-ng` errors immediately | Target is WPA2-CCMP, not WPA1/TKIP — confirm the cipher in `airodump-ng` before starting. |

## References

- Martin Beck and Erik Tews, *Practical Attacks Against WEP and WPA* (2008/2009): <https://dl.aircrack-ng.org/breakingwepandwpa.pdf>
- aircrack-ng `tkiptun-ng` documentation: <https://www.aircrack-ng.org/doku.php?id=tkiptun-ng>
- aircrack-ng `packetforge-ng` documentation: <https://www.aircrack-ng.org/doku.php?id=packetforge-ng>

## Related
- [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) — parent module index
- [WPA-TKIP-Attack-Methodology](WPA-TKIP-Attack-Methodology.md) — where this attack fits in the overall TKIP approach
- [Michael-Reset-Attack](Michael-Reset-Attack.md) — the MIC countermeasure that paces and bounds this attack
- [MIC-Failure-Exploitation](../WPA-WPA2-Cracking/MIC-Failure-Exploitation.md) — abusing Michael MIC failures
- [Chop-Chop-Attack](../Chop-Chop-and-Packet-Replay-Attacks/Chop-Chop-Attack.md) — the WEP byte-at-a-time primitive Beck-Tews adapts to TKIP
- [WPA-Encryption-TKIP](../Wireless-Encryption-and-Authentication/WPA-Encryption-TKIP.md) — TKIP/RC4/Michael internals this attack exploits
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — the modern, higher-impact path to WPA key recovery
- [KRACK-Attack](KRACK-Attack.md) — the far more powerful modern nonce-reuse attack on WPA2
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — protocol landscape context
