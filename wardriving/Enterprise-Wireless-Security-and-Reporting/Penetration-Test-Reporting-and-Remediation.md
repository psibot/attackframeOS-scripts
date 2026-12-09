# Penetration Test Reporting and Remediation

A structured methodology for scoping, executing, and reporting a wireless penetration test so that findings are reproducible, risk-rated, and paired with actionable remediation.

## Overview

The report is the product a client actually pays for — the exploitation is only the means to produce evidence. A good wireless report follows a clear methodology (scope and rules of engagement, reconnaissance, attack, evidence, remediation), rates every finding by risk, backs each claim with reproducible evidence, and gives the client a prioritised path to fix the issues.

This note ties the module together: the attack notes ([Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md), [RADIUS-Server-Assessment](RADIUS-Server-Assessment.md)) supply findings, the hardening note supplies remediation, and this note is the framework that turns raw results into a professional deliverable.

---

## Theory

### Assessment methodology (phases)

| Phase | Objective | Output |
|---|---|---|
| 1. Pre-engagement | Define scope, RoE, authorization | Signed scope + RoE |
| 2. Reconnaissance | Enumerate SSIDs, BSSIDs, encryption, clients | Site RF inventory |
| 3. Attack / exploitation | Test PSK/EAP, rogue AP, segmentation, WPS | Proof-of-access, captures |
| 4. Post-exploitation | Assess reach after access (lateral, internal) | Impact evidence |
| 5. Analysis | Rate risk, deduplicate, correlate | Findings register |
| 6. Reporting | Write executive + technical report | Final deliverable |
| 7. Remediation / retest | Verify fixes | Retest report |

### Scope and Rules of Engagement (RoE)

The RoE is what keeps the test legal and safe. It must fix:

- **In-scope SSIDs/BSSIDs and physical locations** — and explicitly excluded neighbours.
- **Permitted techniques** — is deauthentication allowed? evil-twin/rogue AP? credential capture?
- **Testing window** — hours that avoid business disruption.
- **Handling of captured credentials/data** — storage, encryption, destruction.
- **Emergency contacts and stop conditions** — who to call, when to abort.
- **Written authorization** — signed by someone empowered to grant it.

> Never begin RF attacks without signed authorization. Deauthentication and rogue APs disrupt production and can affect systems and people outside the intended scope.

### Risk rating

Rate each finding on **likelihood × impact**. A common qualitative scale:

| Rating | Meaning | Example |
|---|---|---|
| Critical | Trivial exploitation, severe impact | EAP-TTLS/PAP leaking cleartext domain passwords |
| High | Practical exploitation, significant impact | Weak WPA2-PSK crackable offline |
| Medium | Conditional or limited impact | Guest VLAN reaches internal LAN |
| Low | Hard to exploit or low impact | Legacy WPA supported alongside WPA2 |
| Informational | No direct risk | Vendor OUI disclosure |

> Where the client uses CVSS, map each finding to a CVSS v3.1 vector and score in addition to the qualitative rating.

---

## How It Works (finding structure)

Each finding in the technical section should follow a consistent, reproducible structure:

1. **Title** — concise, specific (e.g. "WPA2-Enterprise clients do not validate the RADIUS server certificate").
2. **Severity / risk rating** — with CVSS vector if used.
3. **Affected assets** — SSIDs, BSSIDs, locations.
4. **Description** — what the weakness is and why it matters.
5. **Evidence** — commands run, captured output, screenshots, hash/handshake artifacts (sanitised).
6. **Reproduction steps** — enough for the client to confirm the issue.
7. **Impact** — what an attacker gains (e.g. domain credentials, internal access).
8. **Remediation** — specific, actionable fix referencing the hardening baseline.
9. **References** — standards/CVEs.

---

## Commands

> Evidence collection should be reproducible and timestamped. Capture raw artifacts, then reference them in the report.

### Capture the reconnaissance inventory

```bash
airodump-ng wlan0mon --output-format csv -w engagement_survey
```

### Preserve a handshake / capture as evidence

```bash
airodump-ng -c 6 --bssid AA:BB:CC:11:22:33 -w corp_handshake wlan0mon
```

### Record command output with timestamps

```bash
# script logs the whole session to a timestamped file for the evidence appendix
script -a engagement_$(date +%F_%H%M).log
```

### Hash / integrity-stamp evidence files

```bash
sha256sum corp_handshake.cap engagement_survey-01.csv > evidence.sha256
```

---

## Example / Lab Walkthrough

> Scenario: assemble the findings register for the `ARMOUR-CORP` engagement.

1. From reconnaissance and attack phases, collect raw results into a register.

2. Rate and structure each finding, then present a summary table for the executive section:

### Sample Findings Table

| ID | Finding | Severity | Affected | Remediation |
|---|---|---|---|---|
| WLAN-01 | Weak WPA2-PSK cracked offline (`Summer@2025`) | High | `ARMOUR-CORP` | Move to WPA3-Enterprise/EAP-TLS; interim 20+ char PSK |
| WLAN-02 | Supplicants do not validate RADIUS server certificate | Critical | `CORP-WIFI` | Pin internal CA + CN on all clients via MDM/GPO |
| WLAN-03 | Weak RADIUS shared secret reused across APs (`testing123`) | High | RADIUS | Unique 22+ char secret per NAS |
| WLAN-04 | WPS enabled — PIN brute-force possible | High | `ARMOUR-CORP` | Disable WPS on all APs |
| WLAN-05 | Guest VLAN can reach internal LAN | Medium | `ARMOUR-GUEST` | Enforce VLAN ACLs and client isolation |
| WLAN-06 | No PMF (802.11w); deauth forces handshakes | Medium | All SSIDs | Enable PMF where clients support it |
| WLAN-07 | No rogue-AP detection (WIPS did not react) | Medium | Site-wide | Deploy WIDS/WIPS with authorized-AP baseline |
| WLAN-08 | Legacy WPA/TKIP supported | Low | `ARMOUR-CORP` | Require CCMP/GCMP; disable TKIP |

3. Write the executive summary (business-language risk, no jargon), the methodology, the detailed findings, and a prioritised remediation roadmap.

4. Deliver, then schedule a **retest** to verify each remediation before closing the engagement.

---

## Best Practices

- Write two layers: an **executive summary** for management (risk in business terms) and a **technical section** for engineers (reproducible detail).
- Prioritise the remediation roadmap — fix Critical/High first; give quick wins and strategic items separately.
- Make every finding **reproducible**: exact commands, sanitised output, and affected asset identifiers.
- Sanitise sensitive evidence — mask full passwords/hashes in the body, store raw artifacts in a protected appendix.
- Always offer a **retest** to validate fixes; a remediation is unproven until re-tested.
- Map findings to a recognised framework (OWASP, PTES, NIST) so clients can benchmark.

---

## Security Considerations

- The report itself is sensitive: it documents how to break the client's network. Encrypt it in transit and at rest, and restrict distribution.
- Captured credentials and handshakes are live secrets — store encrypted, reference by hash, and securely destroy per the RoE after delivery.
- Keep raw evidence tamper-evident (hashes, chain of custody) so findings withstand scrutiny.
- Do not include exploitable secrets (full PSKs, private keys) in widely-distributed executive copies.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Client disputes a finding | Evidence not reproducible | Provide exact commands + timestamped capture from the appendix |
| Severity challenged | Rating not justified | Show likelihood × impact reasoning and/or CVSS vector |
| Remediation ineffective at retest | Fix misapplied or partial | Re-verify config; confirm PMF/segmentation actually enforced |
| Scope creep during test | RoE too vague | Pause, clarify RoE in writing before continuing |
| Evidence integrity questioned | No hashing/chain of custody | Provide `sha256sum` manifest captured at collection time |

---

## References

- PTES — Penetration Testing Execution Standard
- OWASP Testing Guide — reporting principles
- NIST SP 800-115 — Technical Guide to Information Security Testing
- NIST SP 800-153 — Guidelines for Securing WLANs
- CVSS v3.1 Specification (FIRST.org)

## Related
- [Enterprise Wireless Security & Reporting](Readme.md) — parent module MOC
- [Real-Life-Wi-Fi-Penetration-Testing-Scenario](Real-Life-Wi-Fi-Penetration-Testing-Scenario.md) — a worked engagement that feeds this report structure
- [Enterprise-WPA-Attacks-EAP](Enterprise-WPA-Attacks-EAP.md) — source of EAP/credential findings
- [RADIUS-Server-Assessment](RADIUS-Server-Assessment.md) — source of RADIUS configuration findings
- [Wireless-Intrusion-Detection-Systems](Wireless-Intrusion-Detection-Systems.md) — detection-gap findings
- [Wireless-Hardening-Best-Practices](Wireless-Hardening-Best-Practices.md) — the remediation catalogue referenced by findings
- [Credential-Harvesting](../Wireless-MITM-and-Rogue-Access-Points/Credential-Harvesting.md) — handling captured credentials as evidence
- [VLAN (Virtual Local Area Network)](VLAN(Virtual-Local-Area-Network).md) — segmentation remediation background
- [WPA3-Concepts](../Wireless-Encryption-and-Authentication/WPA3-Concepts.md) — remediation target for legacy-encryption findings
