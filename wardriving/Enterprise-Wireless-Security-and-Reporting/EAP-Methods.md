# EAP Methods

This note in the [Enterprise Wireless Security & Reporting](Readme.md) module compares the Extensible Authentication Protocol (EAP) methods used by WPA/WPA2/WPA3-Enterprise — PEAP, EAP-TLS, EAP-TTLS, and the inner MSCHAPv2 — and where each is strong or exploitable.

## Overview

WPA-**Enterprise** (802.1X) replaces the shared passphrase of WPA-Personal with per-user authentication against a [RADIUS](RADIUS-Server-Assessment.md) server. The client (supplicant), AP (authenticator), and RADIUS server (authentication server) negotiate an **EAP method** — the actual authentication conversation. The chosen method decides almost everything about the network's security:

- **How the user proves identity** — password, certificate, or token.
- **Whether the tunnel is authenticated** — i.e. whether the client verifies the server's certificate before sending credentials.

That second point is the crux of every enterprise wireless attack: if the supplicant does **not** validate the RADIUS server certificate, an attacker can stand up a [rogue RADIUS/AP](Enterprise-WPA-Attacks-EAP.md) and harvest credentials.

> **Note:** "WPA2-Enterprise" is not one thing — its security is entirely determined by the EAP method and the client's certificate-validation configuration, not by the WPA2 label.

## Theory / Method Comparison

| EAP method | Client credential | Server auth | Client auth | Relative security | Main weakness |
|------------|-------------------|-------------|-------------|-------------------|----------------|
| **EAP-TLS** | Client certificate | Cert (mutual) | Cert (mutual) | **Strongest** | Complex PKI; cert provisioning/management |
| **EAP-TTLS** | Password (or cert) inside TLS tunnel | Server cert | Tunnelled (PAP/CHAP/MSCHAPv2) | Strong *if* cert validated | Inner PAP sends cleartext password inside the tunnel |
| **PEAP** (PEAPv0/EAP-MSCHAPv2) | Username + password | Server cert | MSCHAPv2 inside TLS | Common but risky | Credential theft if server cert not validated |
| **EAP-MSCHAPv2** (inner) | Username + NT hash challenge/response | — | Challenge/response | Weak on its own | Offline crackable; effectively DES-weak |

### PEAP

PEAP (Protected EAP) builds a TLS tunnel using the RADIUS **server** certificate, then runs an inner authentication — almost always **EAP-MSCHAPv2** — inside it. Ubiquitous in Windows/AD environments because it needs no client certificates, just AD username/password. Secure **only** when the supplicant is configured to validate the server certificate and pin the CA + expected server name.

### EAP-TLS

Mutual certificate authentication: both the server *and* the client present X.509 certificates. There is no password to phish or crack, so it is immune to the rogue-AP credential-capture attack. The cost is running a PKI and distributing/rotating client certificates — the reason it is less common despite being the gold standard.

### EAP-TTLS

Tunneled TLS: like PEAP, it establishes a server-authenticated TLS tunnel, then runs a legacy inner method (PAP, CHAP, MSCHAP, or MSCHAPv2). Flexible (can authenticate against non-EAP back ends), but inner **PAP** transmits the password in cleartext *inside* the tunnel — safe only while the tunnel's server certificate is genuinely validated.

### MSCHAPv2 (the inner weakness)

MSCHAPv2 is a challenge/response using the user's NT hash. Its cryptography is broken: the response can be reduced to a single DES key recovery (100% success via cloud crackers such as chapcrack/CloudCracker, or offline with hashcat mode 5500). Captured inside a rogue-AP tunnel, MSCHAPv2 challenge/response pairs yield the user's credentials.

## Commands

Inspect what a client offers and crack captured MSCHAPv2 exchanges.

```bash
# See the EAP method a client negotiates (monitor mode capture in Wireshark)
# Display filter:
#   eap                     -> all EAP frames
#   eap.type == 25          -> PEAP
#   eap.type == 13          -> EAP-TLS
#   eap.type == 21          -> EAP-TTLS
#   eap.type == 26          -> EAP-MSCHAPv2

# Crack a captured MSCHAPv2 challenge/response with hashcat (mode 5500)
hashcat -m 5500 -a 0 mschapv2.hash /usr/share/wordlists/rockyou.txt
```

```text
# hashcat 5500 input format:
# username::::response:challenge
```

## Example / Lab Walkthrough

**Objective:** identify the EAP method in use and assess client cert validation.

1. Put the adapter in monitor mode and capture on the enterprise SSID's channel.
2. Trigger a client to (re)authenticate (deauth is one way, in an authorised test).
3. In Wireshark, filter `eap` and read the **EAP Type** in the Request/Response — this reveals PEAP/TLS/TTLS.
4. If PEAP/TTLS, stand up a rogue RADIUS with **hostapd-wpe** ([FreeRADIUS](FreeRADIUS.md)/hostapd-wpe) using an *untrusted* self-signed cert. If clients connect and submit credentials, they are **not validating** the server cert — a critical finding.
5. Crack any captured MSCHAPv2 hash with `hashcat -m 5500` to demonstrate impact.

See [Enterprise WPA Attacks (EAP)](Enterprise-WPA-Attacks-EAP.md) for the full rogue-AP walkthrough.

## Best Practices (Hardening)

- Prefer **EAP-TLS** where a PKI exists — it removes the phishable password entirely.
- If using PEAP/EAP-TTLS, **enforce server certificate validation** on every client via GPO/MDM: pin the trusted root CA *and* the expected RADIUS server name (`ServerNames`). This single setting defeats the rogue-AP attack.
- Never allow inner **PAP** on untrusted tunnels; disable legacy inner methods.
- Use a dedicated private CA for the RADIUS cert — not a public CA — so clients only trust the one issuer.
- Rotate credentials and monitor RADIUS logs for auth attempts against rogue authenticators.

## Security Considerations

- The attack surface is almost entirely **missing/misconfigured server-certificate validation**, not the TLS tunnel itself.
- MSCHAPv2 must be treated as cleartext-equivalent once captured.
- WPA3-Enterprise's optional 192-bit mode mandates stronger cipher suites but does **not** fix a client that ignores the server certificate.

> **Warning:** Rogue-RADIUS credential capture and any deauth used to trigger re-authentication are intrusive and harvest real user credentials. Only run them against networks you are explicitly authorised to test.

**Blue-team detection.** From the defender's side, watch for the early signs of an EAP downgrade or rogue authenticator:

- A [WIDS/WIPS](Wireless-Intrusion-Detection-Systems.md) alerting on a duplicate SSID/BSSID or an AP advertising the enterprise SSID from an unexpected radio or location.
- RADIUS logs showing bursts of failed EAP authentications, or clients attempting an inner method (e.g. cleartext PAP) that policy does not permit.
- Association attempts against an authentication server whose certificate does **not** chain to the corporate CA — a sign a supplicant reached a rogue AP first.
- Correlate with [deauthentication](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) floods, which frequently precede a rogue-AP capture to force re-authentication.

**Mitigation** is covered under [Best Practices](#best-practices-hardening): enforce server-certificate validation (pin CA + `ServerNames`), prefer EAP-TLS, and disable legacy inner methods.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| Client won't connect to rogue AP | Cert validation *is* enforced (good defence) — no easy credential capture. |
| Wireshark shows EAP but no method | Capture started after negotiation — re-trigger auth and recapture from M1. |
| hashcat 5500 rejects the hash | Wrong field order — format is `user::::response:challenge`. |

## References

- [RFC 5216 — EAP-TLS](https://datatracker.ietf.org/doc/html/rfc5216)
- [RFC 5281 — EAP-TTLS](https://datatracker.ietf.org/doc/html/rfc5281)
- [hostapd-wpe — GitHub](https://github.com/OpenSecurityResearch/hostapd-wpe)
- [Marlinspike & Hulton — Divide and Conquer: Cracking MS-CHAPv2](https://www.cloudcracker.com/blog/2012/07/29/cracking-ms-chap-v2/)

## Related

- [Enterprise Wireless Security & Reporting](Readme.md) — module index.
- [Enterprise WPA Attacks (EAP)](Enterprise-WPA-Attacks-EAP.md) — rogue-RADIUS credential capture.
- [FreeRADIUS](FreeRADIUS.md) — the RADIUS server used for both defence and rogue-AP labs.
- [RADIUS Server Assessment](RADIUS-Server-Assessment.md) — testing the authentication server.
