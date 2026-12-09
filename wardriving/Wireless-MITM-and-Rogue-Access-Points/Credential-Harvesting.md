# Credential Harvesting

## Overview

**Credential Harvesting** in a wireless context is the collection of usernames, passwords, Wi-Fi passphrases, session tokens, and **EAP identities/hashes** by luring victims onto an attacker-controlled access point and capturing what they type or transmit.

It is the objective that ties together the rogue-AP toolkit: [Evil Twin](Fake-Access-Point(Evil-Twin-Attack).md) for the lure, [captive portals](Captive-Portal-Attacks.md) for phishing, and rogue **WPA-Enterprise** APs for stealing 802.1X/EAP credentials.

> **Warning:** Credential harvesting captures other people's secrets. Only run these techniques against systems and users covered by explicit written authorization, and handle every captured identity under the engagement's data-handling agreement. Intercepting third-party credentials without consent is a criminal and privacy offence.

---

## Theory

Users and devices *automatically trust* known network names and reconnect to them. An attacker exploits this trust in three main ways:

- **Phishing capture** — a fake portal or login page persuades the human to type a secret directly.

- **Enterprise EAP capture** — a rogue AP impersonating a WPA2/WPA3-Enterprise network with a spoofed RADIUS server coaxes the client's supplicant into sending its **802.1X identity** and a **challenge/response hash** (for example MSCHAPv2), which is then cracked offline.

- **Traffic interception** — once the victim is on the attacker's AP (MITM), cleartext or downgradeable protocols leak cookies, tokens, and credentials in transit.

The value differs: a phished password is immediately usable; an EAP hash must be cracked; an intercepted session cookie may bypass passwords entirely.

---

## How It Works

| Vector | What is captured | How it is used |
|---|---|---|
| Captive-portal phishing | Wi-Fi passphrase, portal login | Direct network/account access |
| Rogue WPA-Enterprise AP | EAP identity + MSCHAPv2 challenge/response | Offline crack → domain/AD credentials |
| Evil Twin MITM | HTTP creds, cookies, tokens, DNS | Session hijack, account takeover |
| Fake corporate SSO page | Email + password, MFA-fatigue codes | Corporate account compromise |

A typical enterprise chain: broadcast the corporate SSID with a rogue AP + rogue RADIUS (hostapd-wpe / eaphammer) → client with weak or no server-certificate validation connects → supplicant sends `username` + MSCHAPv2 handshake → attacker cracks it with `asleap`/`hashcat` mode 5500 → reuse against VPN, email, or AD.

---

## Commands

- Rogue WPA-Enterprise AP that logs EAP credentials (hostapd-wpe)

```bash
hostapd-wpe hostapd-wpe.conf
```

- One-command evil-twin RADIUS with eaphammer

```bash
eaphammer --cert-wizard
eaphammer -i wlan0 --auth wpa-eap --essid CorpWiFi --creds
```

- Crack a captured MSCHAPv2 challenge/response (hashcat mode 5500)

```bash
hashcat -m 5500 captured.hash /usr/share/wordlists/rockyou.txt
```

- Legacy MSCHAPv2 cracker

```bash
asleap -C <challenge> -R <response> -W /usr/share/wordlists/rockyou.txt
```

- Intercept cleartext credentials and cookies on the rogue AP (MITM)

```bash
bettercap -iface wlan0 -eval "set net.sniff.filter 'tcp port 80'; net.sniff on"
```

- Automated portal-based harvesting

```bash
wifiphisher -e "CorpWiFi" -p oauth-login
```

```bash
wifipumpkin3
```

---

## Example / Lab Walkthrough

Goal: steal and crack an EAP credential from a rogue enterprise AP in a lab.

1. In an isolated lab, generate a fake RADIUS server certificate.

```bash
eaphammer --cert-wizard
```

2. Launch the rogue WPA-Enterprise AP cloning the corporate SSID.

```bash
eaphammer -i wlan0 --auth wpa-eap --essid CorpWiFi --creds
```

3. On a test client with **server-certificate validation disabled** (the common misconfiguration), connect to `CorpWiFi`. The supplicant transmits its identity and MSCHAPv2 handshake to the rogue RADIUS.

4. eaphammer logs `username` and the challenge/response. Crack it offline.

```bash
hashcat -m 5500 loot/CorpWiFi.hash rockyou.txt
```

5. Document the recovered plaintext credential and demonstrate reuse against another in-scope service.

Expected result: captured EAP identity + hash, a cracked password, and proof that missing certificate validation enables full credential theft.

---

## Best Practices

- Capture only **in-scope** identities; wireless harvesting frequently pulls in bystanders — filter and discard out-of-scope data immediately.

- Store loot **encrypted**, minimise what you retain, and purge after the report per the engagement's data-handling agreement.

- Report the **root cause** (no server-cert validation, HTTP logins, weak passphrase) rather than just the trophy — that is what the client fixes.

- Validate captured secrets before reporting (crack the hash, confirm the passphrase against a handshake) so findings are concrete, not speculative.

- Pair with an awareness metric (how many users submitted) for social-engineering deliverables.

---

## Security Considerations

- **Enterprise defence**: enforce **server-certificate validation** on every supplicant (via MDM/GPO), pin the RADIUS CA, and prefer **EAP-TLS** (client certificates, nothing to phish) over PEAP/EAP-MSCHAPv2.

- **General defence**: HTTPS/HSTS everywhere, disable auto-join to open/known SSIDs, WPA3, 802.11w, and WIDS/WIPS to spot the rogue BSSID.

- Harvested corporate credentials often unlock **VPN, email, and AD** — treat this class of finding as high severity.

- Capturing third-party credentials without authorization is a serious legal and privacy violation; written authorization and scoping are mandatory.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Client refuses to connect to rogue enterprise AP | Server-cert validation enabled (good defence) | Expected on hardened clients; note as positive finding |
| No EAP hash captured | Client using EAP-TLS (client certs) | EAP-TLS is not phishable; document as a strength |
| Hash will not crack | Strong passphrase / wrong wordlist | Try rules/larger lists; report as resistant |
| Portal creds not logged | Web server/form misconfigured | Verify the form POSTs to the capture endpoint |
| Only sees HTTPS traffic | Modern sites use TLS/HSTS | Rely on portal phishing or EAP capture instead of sniffing |

---

## References

- hostapd-wpe: https://github.com/OpenSecurityResearch/hostapd-wpe
- eaphammer: https://github.com/s0lst1c3/eaphammer
- hashcat mode 5500 (NetNTLMv1 / MSCHAPv2): https://hashcat.net/wiki/
- Wifiphisher: https://wifiphisher.org/

---

## Related
- [Wireless MITM & Rogue Access Points](Readme.md)
- [Captive-Portal-Attacks](Captive-Portal-Attacks.md) — the phishing front-end that feeds harvesting
- [Fake-Access-Point(Evil-Twin-Attack)](Fake-Access-Point(Evil-Twin-Attack).md) — the rogue AP that lures victims
- [Enterprise-WPA-Attacks-EAP](../Enterprise-Wireless-Security-and-Reporting/Enterprise-WPA-Attacks-EAP.md) — deeper detail on stealing and cracking EAP credentials
- [Hostapd](Hostapd.md) — base daemon behind hostapd-wpe rogue enterprise APs
- [Wifiphisher](Wifiphisher.md) — automated portal credential harvesting
- [Wifipumpkin3](Wifipumpkin3.md) — rogue-AP framework with credential capture
- [WiFi-Pineapple](WiFi-Pineapple.md) — hardware platform for rogue-AP harvesting
- [Deauthentication-Attacks](../Wireless-Denial-of-Service-Attacks/Deauthentication-Attacks.md) — forces clients onto the rogue AP
