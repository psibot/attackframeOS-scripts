# Dragonblood WPA3 Attacks

Part of the [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) module. Dragonblood (Mathy Vanhoef and Eyal Ronen, 2019): a family of side-channel, downgrade, and denial-of-service weaknesses in WPA3-SAE (the Dragonfly handshake) and EAP-pwd, showing that WPA3's headline promise — no offline dictionary attacks — can be undermined in transition mode and through implementation side-channels.

## Overview

WPA3-Personal replaced the WPA2 PSK exchange with **SAE (Simultaneous Authentication of Equals)**, a password-authenticated key exchange based on the **Dragonfly** handshake. SAE is designed so that even a full passive capture yields nothing crackable offline. **Dragonblood** is the set of flaws Vanhoef and Ronen found in 2019 that partially defeat this: a **transition-mode downgrade** back to crackable WPA2, **cache- and timing-based side channels** in the password-to-curve derivation that enable an offline password-partitioning attack, and **denial-of-service** against SAE's anti-clogging defense. Full disclosure and tools are at <https://wpa3.mathyvanhoef.com>.

The practical headline: against a *correctly configured, patched, WPA3-only* network the offline dictionary attack is gone — but transition mode and unpatched implementations reopen it. This note extends the WPA3 material in [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) and [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md).

## Theory

SAE/Dragonfly works in two phases — **commit** and **confirm** — and both sides must first derive a shared secret element (a "password element", PWE) on an elliptic curve (ECC group) or in a multiplicative group (MODP). The security depends on:

- Deriving the PWE in **constant time**, so no timing/cache signal leaks which password was used.
- Both peers agreeing on a strong group and not being tricked into a weaker one.
- The AP surviving a flood of commit frames (SAE is computationally expensive, so an anti-clogging token mechanism exists).

Dragonblood breaks each assumption:

| Weakness | Class | Effect |
|---|---|---|
| Transition-mode downgrade | Downgrade | Force a client onto WPA2, capture handshake/PMKID, crack offline |
| SAE group downgrade | Downgrade | Trick peers into a weaker crypto group |
| Hash-to-curve cache side-channel (CVE-2019-9494) | Side channel | Leak branch behavior → password partitioning |
| MODP timing side-channel (CVE-2019-9494 companion) | Side channel | Iteration count depends on password → offline recovery |
| Anti-clogging / resource exhaustion (CVE-2019-9496 area) | DoS | Overload AP CPU with forged commit frames |

## How It Works

- **Transition-mode downgrade (most practical).** WPA3-Transition advertises **WPA3-SAE and WPA2-PSK on the same SSID with the same passphrase** so legacy clients still connect. An attacker stands up a **rogue AP that offers only WPA2** for that SSID; a transition-capable client negotiates down and completes a WPA2 4-way handshake, which the attacker captures and cracks offline exactly as in [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md). SAE is bypassed entirely — the passphrase is the same. See [Fake-Access-Point(Evil-Twin-Attack)](../Wireless-MITM-and-Rogue-Access-Points/Fake-Access-Point(Evil-Twin-Attack).md) for the rogue-AP mechanics.
- **SAE side-channels (Dragonblood proper).** The original **hunting-and-pecking** PWE derivation branches based on whether a candidate value is a valid curve point, and the number of iterations depends on the password and the client MAC address:
  - **Cache-based (CVE-2019-9494):** by co-locating on the AP (or measuring cache behavior), an attacker learns which branch was taken, partitioning the password space. Repeating with different client MACs narrows candidates until an offline dictionary attack recovers the password.
  - **Timing-based:** with MODP groups, the variable iteration count leaks timing, giving the same partitioning oracle remotely.
  Both are **offline dictionary attacks** that SAE was specifically meant to prevent.
- **Downgrade of the SAE group.** By manipulating the commit exchange an attacker can push peers toward a weaker supported group.
- **DoS against anti-clogging.** SAE commit processing is expensive. Forging commit frames from random MACs (the anti-clogging token mechanism can itself be overwhelmed) exhausts the AP's CPU, denying service to legitimate clients — cheaper for the attacker than for the AP.

## Commands

Vanhoef released `dragondrain` (DoS) and `dragontime`/`dragonforce` (side-channel measurement and offline recovery). These are research tools.

- Clone the Dragonblood tooling:

```bash
git clone https://github.com/vanhoefm/dragonslayer.git
git clone https://github.com/vanhoefm/dragondrain-and-time.git
```

- Run the SAE **DoS** (dragondrain) against an AP to test anti-clogging resilience:

```bash
dragondrain -d <AP_BSSID> -i wlan0mon
```

- For the **transition-mode downgrade**, use standard rogue-AP + handshake-capture tooling (SAE is not involved once downgraded):

```bash
hcxdumptool -i wlan0mon -w wpa2_downgrade.pcapng --enable_status=1
hcxpcapngtool -o hash.hc22000 wpa2_downgrade.pcapng
hashcat -m 22000 hash.hc22000 /usr/share/wordlists/rockyou.txt
```

> The side-channel tools require precise measurement conditions and unpatched targets; the downgrade path is by far the most reliable in the field.

## Example / Lab Walkthrough

- **Downgrade lab:** configure an AP in **WPA3-Transition mode** (WPA3-SAE + WPA2-PSK, same passphrase). Stand up a rogue AP cloning the SSID but offering **WPA2 only**. Deauth the client from the real AP; when it reconnects to the rogue WPA2 SSID, capture the 4-way handshake and crack it offline with hashcat mode 22000. Confirm the recovered passphrase is identical to the WPA3 one.
- **DoS lab:** point `dragondrain` at a WPA3-SAE AP and watch legitimate clients fail to authenticate as the AP's CPU saturates on forged commit frames.
- **Side-channel (advanced):** against an AP running a known-vulnerable SAE implementation, use `dragontime`/`dragonforce` to collect timing/cache measurements and demonstrate password partitioning — then repeat against a patched build (Hash-to-Element PWE) and confirm the leak is gone.

## Best Practices

- **Deploy WPA3 in WPA3-only mode, not Transition mode**, once the client fleet supports SAE. This closes the single most practical Dragonblood path.
- **Patch APs and clients** to implementations using the **Hash-to-Element (H2E)** password-element derivation, which is constant-time and eliminates the hunting-and-pecking side channels. H2E was made mandatory in later WPA3 revisions.
- **Enable Protected Management Frames (PMF/802.11w)** (mandatory in WPA3) to blunt the deauth frames used to force downgrades.
- **Use a long, high-entropy passphrase.** Both the downgrade and the side-channel end in an offline dictionary attack — passphrase strength is still the last line of defense. See Password Cracking.
- **Rate-limit SAE commit processing / enable robust anti-clogging** to reduce DoS exposure.

## Security Considerations

- **WPA3-only + patched resists offline cracking.** The clean "capture and crack the PSK offline" primitive does **not** apply to a correctly configured, patched, WPA3-only network — that is the whole point of SAE. Treat WPA3 cracking as *situational*.
- **Transition mode is the weak link.** As long as WPA2 is advertised alongside SAE with a shared passphrase, WPA3's protections can be sidestepped without touching SAE at all.
- **Side channels need proximity/measurement and unpatched targets** — real but higher-effort than the downgrade, and largely closed by H2E patches.
- **DoS is availability-only** and detectable, but cheap. Ensure it is in scope before testing.

## Troubleshooting

| Symptom | Cause / Fix |
| --- | --- |
| Client won't downgrade | It may be pinned to WPA3-only, or PMF is blocking the deauth used to force reconnection. A true WPA3-only client has no WPA2 path to downgrade to — the attack is inapplicable. |
| No side-channel signal | The target likely uses H2E (patched) — expected on current firmware. The side channel only exists in the legacy hunting-and-pecking derivation. |
| `dragondrain` has no effect | The AP may enforce effective anti-clogging/commit rate-limiting, or PMF/hardware offload absorbs the load. This is the intended hardened behavior. |
| Downgraded handshake won't crack | Same as any WPA2 crack — it comes down to passphrase strength and wordlist quality, not the downgrade itself. See Password Cracking. |

## References

- Mathy Vanhoef and Eyal Ronen, *Dragonblood: Analyzing the Dragonfly Handshake of WPA3 and EAP-pwd* (IEEE S&P 2020): <https://wpa3.mathyvanhoef.com>
- CVE-2019-9494 (SAE cache/timing side-channel), CVE-2019-9496 (SAE downgrade/DoS), plus companion EAP-pwd CVEs
- Dragonblood tooling: <https://github.com/vanhoefm/dragonslayer> and <https://github.com/vanhoefm/dragondrain-and-time>
- Wi-Fi Alliance guidance on Hash-to-Element (H2E) and WPA3 hardening

## Related
- [Advanced WPA/TKIP & WPA3 Attacks](Readme.md) — parent module index
- [WPA3-and-PMKID-Attacks](WPA3-and-PMKID-Attacks.md) — the WPA3/PMKID overview this note extends
- [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md) — SAE/Dragonfly fundamentals and WPA3 design
- [KRACK-Attack](KRACK-Attack.md) — Vanhoef's earlier WPA2 key-reinstallation work
- [Four-Way-Handshake-Process](../Wireless-Encryption-and-Authentication/Four-Way-Handshake-Process.md) — the WPA2 handshake captured after a transition-mode downgrade
- [WPA-TKIP-Attack-Methodology](WPA-TKIP-Attack-Methodology.md) — legacy TKIP attacks for historical contrast
- [WiFi-Encryption-Protocols](../Wireless-Encryption-and-Authentication/WiFi-Encryption-Protocols.md) — where WPA3-SAE fits in the encryption landscape
