# WPA3 Concepts

WPA3 is the 2018 Wi-Fi Alliance certification that replaces the WPA2 pre-shared-key handshake with the password-authenticated SAE exchange, adding forward secrecy and mandatory management-frame protection.

## Overview

WPA3 keeps AES as its cipher but re-engineers **how devices authenticate and derive keys**, directly targeting WPA2's biggest weakness: offline dictionary attacks against captured handshakes. Its centerpiece is **SAE (Simultaneous Authentication of Equals)**, also called the **Dragonfly** handshake, which resists offline cracking even when the passphrase is weak.

- **WPA3-Personal** replaces WPA2-PSK's 4-Way Handshake with **SAE/Dragonfly**.
- **WPA3-Enterprise** retains 802.1X/EAP and offers an optional **192-bit security suite** (CNSA) for high-assurance environments.
- **Protected Management Frames (PMF / 802.11w)** are **mandatory** in WPA3, defeating classic deauthentication attacks.
- **OWE (Opportunistic Wireless Encryption)** brings encryption to open networks; **transition mode** allows WPA2/WPA3 coexistence during migration.
- WPA3 still uses **AES-CCMP (128-bit)**, or **GCMP-256** in the 192-bit suite.

> Note: WPA3 improves the *handshake and management-frame* security, not the bulk cipher. The confidentiality primitive is still AES.

## Theory

WPA3's improvements cluster around authentication, forward secrecy, and management-frame integrity.

### SAE / Dragonfly handshake

SAE is a **balanced Password-Authenticated Key Exchange (PAKE)** based on a Diffie-Hellman exchange over elliptic curves (or finite fields), mixed with the password. Both peers prove they know the passphrase **without ever transmitting anything that can be tested offline**:

- Each party commits to and confirms a shared key derived from the password and fresh per-session DH values.
- An attacker who captures the exchange **cannot mount an offline dictionary attack** — every password guess requires a fresh, active, online interaction with the AP, which is rate-limited and detectable.
- This directly neutralizes the WPA2 capture-and-crack model.

### Forward secrecy

Because SAE injects **fresh ephemeral Diffie-Hellman values** into every session, the session keys are not derivable from the passphrase alone. If the passphrase is later compromised, **previously recorded traffic stays confidential** — a property WPA2-PSK lacks entirely (there, knowing the PSK plus a captured handshake reveals the session keys).

### Protected Management Frames (802.11w)

WPA2 left management frames (deauth, disassociation) unauthenticated, enabling trivial deauth-based DoS and handshake-capture triggers. WPA3 **mandates PMF**, cryptographically protecting these frames so forged deauthentication frames are rejected.

### OWE (Opportunistic Wireless Encryption)

Defined in RFC 8110 (Wi-Fi CERTIFIED Enhanced Open), OWE gives **open/public networks unauthenticated encryption**: each client performs an anonymous Diffie-Hellman with the AP, so traffic is encrypted per-client even though no password is used — replacing the fully cleartext open network.

### Transition mode

To ease migration, **WPA3-Personal Transition Mode** lets a single SSID accept both WPA2-PSK and WPA3-SAE clients. This is convenient but weakens guarantees, because a downgrade to WPA2 reintroduces offline-crackability.

## How It Works

A WPA3-Personal association proceeds roughly as follows.

1. **SAE Commit exchange.** Client and AP each derive a password element from the passphrase, generate ephemeral DH values, and exchange **Commit** messages.
2. **SAE Confirm exchange.** Each side sends a **Confirm** message proving it derived the same key, authenticating the peer without exposing the password to offline testing.
3. **PMK established.** SAE outputs a high-entropy **Pairwise Master Key (PMK)** — independent of how weak the passphrase was.
4. **4-Way Handshake for key install.** The familiar [4-Way Handshake](Four-Way-Handshake-Process.md) then runs on top of the SAE-derived PMK to install the PTK/GTK for CCMP. (WPA3 replaces *how the PMK is obtained*, and keeps the 4-way handshake to install session keys.)
5. **PMF-protected session.** Management frames are now authenticated, so deauth attacks fail.

### Improvements over WPA2

- **No offline dictionary attack** against captured exchanges — the dominant WPA2-Personal risk is removed.
- **Forward secrecy** protects past traffic even after passphrase disclosure.
- **Mandatory PMF** blocks deauthentication-based DoS and capture triggers.
- **Encrypted open networks** via OWE.
- **Optional 192-bit suite** (WPA3-Enterprise) for regulated/high-security use.

### Known issues (Dragonblood and others)

- **Dragonblood (2019):** Vanhoef and Ronen disclosed a family of flaws in SAE implementations:
  - **Side-channel leaks** (timing and cache-based) in the password-to-curve "hunting-and-pecking" element derivation could leak enough to enable a partial **offline dictionary/password-partitioning attack** — an implementation weakness, largely mitigated by **Hash-to-Element (H2E)** and vendor patches.
  - **Downgrade attacks** against transition mode: an attacker forces a client onto WPA2, restoring offline crackability.
  - **Denial-of-service** by overloading the AP with SAE Commit frames (the handshake is computationally expensive).
- **Transition-mode downgrade:** the coexistence convenience is itself an attack surface; a WPA3-only network is stronger.
- **PMKID does not apply to SAE**, but transition-mode or misconfigured networks may still expose WPA2 handshakes/PMKID.

## Commands

WPA3-SAE resists offline cracking, so testing focuses on fingerprinting, transition-mode downgrade, and DoS — not passive handshake cracking.

```bash
# Monitor mode
sudo airmon-ng start wlan0

# Identify AKM/cipher — SAE shows under AUTH; look for PMF (MFP) capability
sudo airodump-ng wlan0mon

# Detailed RSN/AKM inspection (SAE vs PSK, PMF required/capable)
sudo wash -i wlan0mon                 # WPS status
sudo tshark -i wlan0mon -Y "wlan.rsn.akms.type" -T fields -e wlan.ssid -e wlan.rsn.akms.type

# Dragonblood tooling (research/PoC against unpatched SAE implementations)
# https://github.com/vanhoefm/dragonblood
python3 dragonslayer.py wlan0mon <bssid>
```

> Warning: Against a fully patched WPA3-SAE network with PMF, the WPA2 capture-and-crack workflow does not work. There is no equivalent offline attack on the passphrase.

## Example / Lab Walkthrough

Assessing a WPA3 deployment you own.

1. **Fingerprint the AKM.** Inspect beacons/probe responses (airodump-ng or tshark) to confirm **SAE** authentication and whether **PMF is required vs capable**.
2. **Check for transition mode.** If the SSID advertises both WPA2-PSK and WPA3-SAE, note the **downgrade risk** — an attacker can push clients to WPA2 and then capture-and-crack.
3. **Test deauth resistance.** With PMF required, `aireplay-ng -0` deauth frames should be **ignored** by clients (contrast with a WPA2 network where they disconnect). This validates 802.11w.
4. **Assess SAE patch level.** On lab hardware, Dragonblood tooling can demonstrate timing side channels on **unpatched** implementations; patched (H2E) stacks resist it.
5. **Report.** Recommend WPA3-only (disable transition mode), require PMF, and confirm firmware includes Dragonblood mitigations.

## Best Practices

- **Deploy WPA3-only** where the client fleet supports it; disable transition mode to remove downgrade risk.
- **Require PMF (802.11w)**, not merely "capable."
- **Patch to Hash-to-Element (H2E)** SAE implementations to close Dragonblood side channels.
- **Use OWE (Enhanced Open)** for public/guest networks instead of a truly open SSID.
- **Use WPA3-Enterprise 192-bit** (GCMP-256) for high-assurance / regulated environments.
- **Still choose a good passphrase** — SAE removes offline cracking, but a trivial password remains guessable via online, rate-limited attempts.

## Security Considerations

- WPA3 **shrinks the offline attack surface dramatically**, shifting attackers toward online guessing (rate-limited/detectable), transition-mode downgrades, and implementation bugs.
- **Transition mode is the practical weak point** — treat a mixed WPA2/WPA3 SSID as offering WPA2-level security.
- **Forward secrecy** is a major gain: recorded traffic is not retroactively decryptable if the passphrase leaks later.
- **Mandatory PMF** ends the era of trivial deauth DoS, but SAE's compute cost introduces a new **resource-exhaustion DoS** vector to monitor.
- Test only networks you own or are authorized to assess.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Old clients can't join WPA3-only SSID | No SAE support in client | Use transition mode temporarily, or upgrade clients |
| Deauth attack still disconnects clients | PMF only "capable," not required, or client ignores PMF | Set PMF to required; verify client 802.11w support |
| Can't tell SAE from PSK in capture | Reading wrong field | Inspect RSN AKM suite (`wlan.rsn.akms.type`): SAE = type 8 |
| Dragonblood PoC fails | Target is patched (H2E) | Expected on modern firmware; not a vulnerability |
| Frequent SAE auth failures under load | SAE compute DoS / overloaded AP | Enable anti-clogging tokens; rate-limit Commit frames |

## References

- Wi-Fi Alliance — WPA3 Specification and Enhanced Open (OWE).
- RFC 7664 — Dragonfly Key Exchange (SAE basis).
- RFC 8110 — Opportunistic Wireless Encryption.
- Vanhoef, Ronen (2019) — "Dragonblood: Analysing WPA3's SAE Handshake."
- IEEE 802.11w — Protected Management Frames.

## Related

- [Wireless Encryption & Authentication](Readme.md) — module index for this topic
- [WiFi Encryption Protocols](WiFi-Encryption-Protocols.md) — WPA3 as the latest step after WPA2
- [WPA2 Encryption (AES-CCMP)](WPA2-Encryption-AES-CCMP.md) — the baseline WPA3 hardens
- [Four-Way Handshake Process](Four-Way-Handshake-Process.md) — still used to install keys atop the SAE-derived PMK
- [Wireless Authentication](Wireless-Authentication.md) — how SAE and EAP fit among auth methods
- [WPA3 and PMKID Attacks](../Advanced-WPA-TKIP-and-WPA3-Attacks/WPA3-and-PMKID-Attacks.md) — attacking WPA3, transition mode, and PMKID
