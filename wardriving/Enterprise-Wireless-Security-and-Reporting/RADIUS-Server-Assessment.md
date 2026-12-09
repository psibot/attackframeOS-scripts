# RADIUS Server Assessment

Assessing the RADIUS server means evaluating the backend authentication authority that makes every 802.1X accept/reject decision on a WPA2/WPA3-Enterprise network.

## Overview

**RADIUS (Remote Authentication Dial-In User Service)** is the AAA (Authentication, Authorization, Accounting) server that sits behind enterprise Wi-Fi. When a client connects to a WPA-Enterprise SSID, the access point forwards the EAP exchange to RADIUS, which checks the credentials against a user store (local, LDAP, or Active Directory) and returns `Access-Accept` or `Access-Reject`. **FreeRADIUS** is the most common open-source implementation.

Because RADIUS is the trust anchor, misconfiguration here undermines the whole network: a weak shared secret exposes the AP-to-server channel, a poorly issued or unvalidated server certificate enables rogue-AP credential theft, and permissive EAP settings allow weak inner methods that leak crackable hashes.

---

## Theory

### RADIUS in the 802.1X flow

```text
Supplicant  <-- EAP over 802.11 -->  Authenticator (AP)  <-- RADIUS/EAP -->  RADIUS Server
```

- The AP and the RADIUS server authenticate each other with a **shared secret** (a password configured on both ends).
- EAP messages are tunnelled inside RADIUS `Access-Request` / `Access-Challenge` packets (UDP 1812 auth, 1813 accounting).
- The server presents a TLS **certificate** during PEAP/TTLS/EAP-TLS; supplicants are supposed to validate it.

### What can be weak

| Component | Weakness | Impact |
|---|---|---|
| Shared secret | Short/dictionary word, reused across APs | Offline crack of RADIUS auth, packet forgery |
| Server certificate | Self-signed, expired, wrong CN, no chain | Clients accept a rogue server |
| EAP settings | EAP-MD5 / TTLS-PAP allowed | Cleartext or easily cracked credentials |
| User store | Passwords stored as NT hash only | MSCHAPv2 replay/crack feasible |
| Accounting/logging | Disabled | No visibility into rogue-AP or brute-force |
| Network exposure | RADIUS reachable from client VLAN | Direct attack on the AAA service |

---

## How It Works

An assessment of a RADIUS deployment has two angles:

- **Configuration review (white-box):** read `radiusd.conf`, `clients.conf`, `eap.conf`/`mods-enabled/eap`, and the certificate files to confirm strong secrets, restricted client entries, disabled weak EAP methods, and a properly issued certificate.
- **Rogue-server / client-side testing (black-box):** stand up a RADIUS impersonator (`hostapd-wpe`, `eaphammer`) to prove that clients will complete EAP against an untrusted server — this tests supplicant certificate validation, which is the real-world break.

A rogue RADIUS server does not need the real shared secret: it terminates the EAP tunnel with its own certificate, so if the client does not validate that certificate, the inner MSCHAPv2 credentials are surrendered to the attacker (see [Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md)).

---

## Commands

### Review the key FreeRADIUS files

```bash
# Shared secrets and which NAS/APs may talk to RADIUS
cat /etc/freeradius/3.0/clients.conf

# EAP method configuration (TLS version, default method, cert paths)
cat /etc/freeradius/3.0/mods-enabled/eap

# Certificate details
openssl x509 -in /etc/freeradius/3.0/certs/server.pem -noout -text
```

### Run FreeRADIUS in debug to observe the exchange

```bash
freeradius -X
```

### Test authentication and the shared secret with a known user

```bash
# radtest <user> <pass> <server> <nas-port> <shared-secret>
radtest alice Password123 127.0.0.1 0 testing123
```

### Attempt to crack a captured RADIUS shared secret

```bash
# Capture RADIUS traffic, then brute-force the secret offline
# (a Response Authenticator + request packet is enough)
radcrack -w /usr/share/wordlists/rockyou.txt radius_capture.pcap
```

### Stand up a rogue RADIUS to test client cert validation

```bash
hostapd-wpe /etc/hostapd-wpe/hostapd-wpe.conf
# or
eaphammer -i wlan0 --channel 6 --auth wpa-eap --essid CORP-WIFI --creds
```

---

## Example / Lab Walkthrough

> Scenario: white-box review of a FreeRADIUS 3.0 server plus a client-validation test.

1. Inspect `clients.conf` and find a weak, shared secret reused across all APs:

```conf
client corp-aps {
    ipaddr = 10.0.10.0/24
    secret = testing123
    nastype = other
}
```

> Finding: `testing123` is a default/dictionary secret and is shared by every AP. Recommend a unique, 22+ character random secret per NAS.

2. Inspect the EAP module and find a weak default method allowed:

```conf
eap {
    default_eap_type = md5
    ...
}
```

> Finding: EAP-MD5 exposes an offline-crackable hash and provides no server authentication. Recommend restricting to PEAP/EAP-TLS.

3. Check the certificate — it is the FreeRADIUS bootstrap snake-oil cert:

```bash
openssl x509 -in server.pem -noout -subject
```

```text
subject=C = FR, ST = Radius, O = Example Inc., CN = Example Server Certificate
```

> Finding: the default self-signed certificate is in production. Clients cannot meaningfully validate it, enabling rogue-AP credential theft. Recommend a certificate from the organisation's internal CA with a unique CN and CA pinning on clients.

4. Confirm the client-side impact with a rogue RADIUS:

```bash
eaphammer -i wlan0 --channel 6 --auth wpa-eap --essid CORP-WIFI --creds
```

```text
[+] Captured MSCHAPv2: alice / <challenge>:<response>
```

> Confirmed: supplicants do not validate the server certificate, so credentials can be harvested by any rogue AP.

---

## Best Practices (RADIUS hardening)

- Use a **unique, long, random shared secret** per NAS/AP (22+ characters); never reuse or use defaults like `testing123`.
- Replace the bootstrap/snake-oil certificate with one from the organisation's **internal CA**, with a distinct CN, and configure clients to pin that CA and CN.
- Restrict `clients.conf` to specific AP IPs/subnets — never `0.0.0.0/0`.
- Disable weak EAP methods (EAP-MD5, TTLS-PAP); allow only **PEAP-MSCHAPv2** or, preferably, **EAP-TLS**.
- Enforce **TLS 1.2+** for the EAP tunnel; disable SSLv3/TLS 1.0.
- Place RADIUS on a management VLAN unreachable from client subnets; filter UDP 1812/1813 to known APs.
- Enable accounting and forward logs to a SIEM to detect brute-force and rogue-AP activity.

---

## Security Considerations

> **Warning:** Cracking a shared secret or standing up a rogue RADIUS server captures live credentials. Perform these actions only against systems explicitly named in your engagement scope and rules of engagement.

- Cracking a shared secret or running a rogue RADIUS may be out of scope — confirm authorization before client-side credential capture.
- Debug mode (`freeradius -X`) prints credentials and secrets to the console; run it only on systems you are authorized to touch and scrub the output before storing.
- Harvested inner credentials are usually domain credentials — treat as sensitive per [Credential-Harvesting](../Wireless-MITM-and-Rogue-Access-Points/Credential-Harvesting.md).

**Blue-team detection & mitigation:**

- **Detection:** enable RADIUS accounting and forward `Access-Accept`/`Access-Reject` and EAP failure logs to a SIEM; alert on authentication attempts from unknown NAS IPs, sudden bursts of `Access-Reject` (brute-force), and EAP negotiations that terminate before the inner method (rogue-AP probing). A [WIDS/WIPS](Wireless-Intrusion-Detection-Systems.md) can flag the rogue AP that fronts a rogue RADIUS.
- **Mitigation:** enforce server-certificate validation and CA/CN pinning on every supplicant, allow only EAP-TLS or PEAP-MSCHAPv2, and pin `clients.conf` to known AP subnets so an attacker cannot register a new NAS.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| `radtest` returns Access-Reject for a valid user | Wrong shared secret or user store misconfig | Verify `clients.conf` secret and backend module |
| No RADIUS packets seen | AP not pointed at server, or firewall on 1812/1813 | Check AP RADIUS config and UDP rules |
| FreeRADIUS won't start | Missing/expired certificate or syntax error | `freeradius -XC` to check config; regenerate certs |
| Rogue RADIUS never captures creds | Clients validate the certificate | Expected on hardened clients — a passing result |
| radcrack finds nothing | Strong secret or wrong packet pair | Larger wordlist; ensure Request + Response Authenticator captured |

---

## References

- RFC 2865 / RFC 2866 — RADIUS and RADIUS Accounting
- FreeRADIUS Documentation — configuration and EAP modules
- IEEE 802.1X-2020 — Port-Based Network Access Control
- NIST SP 800-153 — Guidelines for Securing WLANs

## Related
- [Enterprise Wireless Security & Reporting](Readme.md) — parent module MOC
- [FreeRADIUS](FreeRADIUS.md) — the RADIUS server under assessment; lab setup and rogue-RADIUS capture
- [EAP-Methods](EAP-Methods.md) — PEAP/EAP-TLS/TTLS/MSCHAPv2 compared and where each is exploitable
- [Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md) — the client-side EAP attacks that exploit RADIUS/cert weaknesses
- [Wireless-Authentication](../Wireless-Encryption-and-Authentication/Wireless-Authentication.md) — 802.1X authentication framework background
- [Hostapd](../Wireless-MITM-and-Rogue-Access-Points/Hostapd.md) — base daemon behind the hostapd-wpe RADIUS impersonator
- [Credential-Harvesting](../Wireless-MITM-and-Rogue-Access-Points/Credential-Harvesting.md) — handling captured RADIUS/EAP credentials
- [Wireless-Hardening-Best-Practices](Wireless-Hardening-Best-Practices.md) — where RADIUS hardening fits the defensive baseline
- [Wireless-Intrusion-Detection-Systems](Wireless-Intrusion-Detection-Systems.md) — detecting rogue RADIUS/AP activity
- [VLAN (Virtual Local Area Network)](VLAN(Virtual-Local-Area-Network).md) — segmenting the RADIUS management network
- [Penetration-Test-Reporting-and-Remediation](Penetration-Test-Reporting-and-Remediation.md) — reporting RADIUS findings
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — engagement context
