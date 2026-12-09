# Four-Way Handshake Process

The 4-Way Handshake is the WPA/WPA2/WPA3 key-exchange that derives and installs per-session encryption keys, and capturing it is the foundation of offline PSK cracking.

## Overview

After a station authenticates and associates, WPA-family networks run a four-message EAPOL exchange to prove both sides know the **Pairwise Master Key (PMK)** and to derive fresh session keys — the **Pairwise Transient Key (PTK)** for unicast and the **Group Temporal Key (GTK)** for broadcast/multicast — without transmitting the PMK or passphrase.

- It confirms mutual knowledge of the PMK, derives the PTK from nonces and MAC addresses, and delivers the GTK.
- It runs on top of **any** WPA key source: a PSK-derived PMK (Personal), an EAP/RADIUS-derived PMK (Enterprise), or an SAE-derived PMK (WPA3).
- Because the handshake exposes the two nonces, both MAC addresses, and a **MIC** computed under the PTK, an attacker who captures it can **verify passphrase guesses offline**.

> Note: The handshake never sends the passphrase or the PMK. What leaks is enough material to *test* passphrase guesses offline against the captured MIC.

## Theory

The handshake exists to turn a long-lived master key into fresh, per-session keys and to authenticate both peers.

### Key hierarchy: PMK → PTK

The **PMK** is the root secret. In WPA2-Personal it is derived once from the passphrase and SSID:

```text
PMK = PBKDF2(HMAC-SHA1, passphrase, SSID, 4096 iterations, 256 bits)
```

The **PTK** is then derived fresh for each session by a pseudo-random function (PRF) that mixes the PMK with two random nonces and both MAC addresses:

```text
PTK = PRF(PMK, "Pairwise key expansion",
          min(AA,SA) || max(AA,SA) || min(ANonce,SNonce) || max(ANonce,SNonce))
```

where `AA` = Authenticator (AP) MAC, `SA` = Supplicant (client) MAC, `ANonce`/`SNonce` are the AP and client nonces. Because both nonces are fresh each time, **every session gets a unique PTK** even with the same passphrase.

### PTK sub-keys

The PTK is split into functional sub-keys:

| Sub-key | Name | Purpose |
|---|---|---|
| KCK | Key Confirmation Key | Computes the MIC that authenticates handshake messages |
| KEK | Key Encryption Key | Encrypts the GTK when it is delivered to the client |
| TK | Temporal Key | The actual key used by CCMP/TKIP to encrypt data frames |

### ANonce, SNonce, and the MIC

- **ANonce:** random nonce chosen by the AP, sent first.
- **SNonce:** random nonce chosen by the client, sent in reply.
- **MIC (Message Integrity Code):** a keyed hash over each EAPOL frame using the KCK, proving the sender derived the same PTK — and therefore knows the PMK.

## How It Works

The exchange is four EAPOL-Key messages. After messages 1 and 2, both sides can compute the PTK; messages 3 and 4 confirm it and install the keys.

### Message-by-message

| Msg | Direction | Contains | Purpose |
|---|---|---|---|
| 1 | AP → Client | ANonce, no MIC | AP sends its nonce so the client can derive the PTK |
| 2 | Client → AP | SNonce, MIC | Client sends its nonce + first MIC; AP can now derive and verify the PTK |
| 3 | AP → Client | ANonce, GTK (encrypted with KEK), MIC | AP confirms it holds the PTK and delivers the group key |
| 4 | Client → AP | MIC (ACK) | Client acknowledges; both install the keys |

Step by step:

1. **Message 1 (AP → Client):** The AP generates the **ANonce** and sends it. There is no MIC yet because the client has not produced its nonce.
2. **Message 2 (Client → AP):** The client generates the **SNonce**, now has both nonces + both MACs + PMK, and **computes the PTK**. It returns the SNonce protected by a **MIC** (keyed with the KCK). The AP now also computes the PTK and verifies the MIC — if it matches, the client knows the PMK.
3. **Message 3 (AP → Client):** The AP sends a MIC-protected frame containing the **GTK** (encrypted under the KEK) and instructs the client to install the keys. The client verifies this MIC, confirming the AP knows the PMK too.
4. **Message 4 (Client → AP):** The client sends a final MIC-protected acknowledgment. Both sides **install the TK/GTK**, and encrypted data can flow.

### Group key handshake

Separately, a **2-message Group Key Handshake** periodically distributes a refreshed GTK (encrypted under each client's KEK) so the broadcast key can be rotated — for example when a device leaves the network.

### Why capturing it enables offline cracking

The captured handshake reveals **ANonce, SNonce, both MAC addresses, and the MIC** from message 2 (and 3/4). An attacker can then, entirely offline:

1. Guess a passphrase and compute a candidate PMK (`PBKDF2(guess, SSID)`).
2. Derive the candidate PTK from the known nonces and MACs.
3. Compute the MIC over the captured EAPOL frame with the candidate KCK.
4. **Compare** it to the captured MIC — a match reveals the passphrase.

Only **message 2 (with its SNonce and MIC)** plus **message 1's ANonce** are strictly required to attempt cracking; tools accept partial handshakes. No further interaction with the AP is needed, which is why the attack is silent and unlimited in guessing speed. WPA3's SAE defeats this by making the PMK independent of an offline-testable value.

## Commands

Capturing the handshake and cracking it offline.

```bash
# Monitor mode
sudo airmon-ng start wlan0

# Capture, writing frames (including EAPOL) to disk
sudo airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w handshake wlan0mon

# Force a client to reconnect so the 4-way handshake is re-sent
sudo aireplay-ng -0 3 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan0mon

# Verify a usable handshake was captured
aircrack-ng handshake-01.cap            # shows "1 handshake" if captured

# Isolate just the EAPOL/handshake frames
tshark -r handshake-01.cap -Y eapol

# Crack offline (aircrack-ng or hashcat)
aircrack-ng -w rockyou.txt -b AA:BB:CC:DD:EE:FF handshake-01.cap
hcxpcapngtool -o hash.22000 handshake-01.cap && hashcat -m 22000 hash.22000 rockyou.txt
```

> Tip: Watch the top-right of `airodump-ng` for `WPA handshake: <BSSID>` — that confirms message 2 was captured and the file is crackable.

## Example / Lab Walkthrough

Capturing and cracking a handshake on a network you own.

1. **Start capture** locked to the target channel/BSSID: `sudo airodump-ng -c <ch> --bssid <bssid> -w handshake wlan0mon`.
2. **Trigger a reconnect** with a brief targeted deauth so a client redoes the handshake. Aim the deauth at a specific client, not broadcast, to be surgical.
3. **Confirm capture** — the `WPA handshake:` banner appears. Stop capturing.
4. **Inspect** the EAPOL messages with `tshark -r handshake-01.cap -Y eapol` to see messages 1-4, the nonces, and the MIC.
5. **Crack offline** with `aircrack-ng` or `hashcat -m 22000`. A weak PSK reveals quickly; a strong random one resists — demonstrating that the handshake's safety reduces to passphrase entropy.
6. **Report** the risk (weak PSK → full network compromise) and recommend a strong passphrase, WPA3-SAE, and 802.11w PMF to hinder the deauth trigger.

## Best Practices

Defensive guidance for the handshake's inherent capturability.

- **Assume the handshake will be captured** — a deauth forces it in seconds — so make offline cracking futile with a **long, high-entropy passphrase**.
- **Enable 802.11w (PMF)** to authenticate management frames and blunt deauthentication-driven capture.
- **Prefer WPA3-SAE**, which makes the derived PMK immune to offline dictionary attacks.
- **Use WPA2/WPA3-Enterprise (802.1X)** so the PMK comes from per-user EAP rather than a shared passphrase.
- **Rotate the GTK** and disable WPS, which sidesteps the handshake's protection entirely.

## Security Considerations

- The handshake is **necessary and unavoidable**; its security depends entirely on the **entropy of the PMK source** (passphrase, EAP, or SAE).
- Handshake capture is **passive after a single deauth** and undetectable to most users — treat any WPA2-PSK handshake in range as compromised material.
- **Message 2's MIC is the oracle** for offline guessing; nothing else about the exchange needs to be attacked.
- **KRACK** abused handshake **retransmissions** (message 3) to reinstall keys and force nonce reuse — a protocol flaw fixed in patches, distinct from cracking.
- Only capture handshakes on networks you own or are authorized to test.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No `WPA handshake` banner | No client reconnected during capture | Targeted deauth; wait for a natural reconnect; capture longer |
| Handshake captured but won't crack | Incomplete handshake / strong PSK | Ensure msg 1+2 present; verify with `aircrack-ng`; try a better wordlist |
| Deauth has no effect | Target uses 802.11w PMF | Cannot force via deauth; wait for natural reconnect |
| `hashcat` rejects the capture | Old conversion tool | Use current `hcxpcapngtool` and `-m 22000` format |
| Wrong/partial nonces in capture | Mixed frames from retries | Filter strictly by `--bssid` and client MAC; recapture cleanly |

## References

- IEEE 802.11i-2004 — defines the 4-Way Handshake and RSN key hierarchy.
- IETF RFC 2898 — PBKDF2 (PMK derivation).
- Vanhoef, Piessens (2017) — "Key Reinstallation Attacks" (KRACK, handshake retransmission abuse).
- Aircrack-ng / hashcat documentation — https://www.aircrack-ng.org/ , https://hashcat.net/

## Related

- [Wireless Encryption & Authentication](Readme.md) — module index for this topic
- [WiFi Encryption Protocols](WiFi-Encryption-Protocols.md) — the protocols the handshake keys
- [WPA2 Encryption (AES-CCMP)](WPA2-Encryption-AES-CCMP.md) — consumes the Temporal Key the handshake derives
- [WPA Encryption (TKIP)](WPA-Encryption-TKIP.md) — also keyed by this handshake
- [WPA3 Concepts](WPA3-Concepts.md) — SAE supplies the PMK, defeating offline cracking of this handshake
- [Wireless Authentication](Wireless-Authentication.md) — where the handshake fits after authentication/association
- [Four-Way Handshake Capture](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md) — hands-on capture technique
- [WPA and WPA2 Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — cracking the captured handshake offline
