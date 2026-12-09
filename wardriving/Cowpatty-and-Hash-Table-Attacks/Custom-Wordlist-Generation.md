# Custom Wordlist Generation

**A custom wordlist is a candidate-passphrase list built to fit one target — its SSID, locale, and organization — using `crunch`, `cewl`, and hashcat rules, so cracking tests the passwords a human at that network would actually pick instead of a generic dump.**

## Overview

Generic wordlists like `rockyou.txt` crack lazy passwords, but real WPA/WPA2 PSKs are often shaped by the target: the company name, the venue, a local sports team, a phone number, a founding year. A **targeted wordlist** encodes those clues, so it tests likely candidates first and cracks faster with a fraction of the keyspace.

This note covers the three core techniques — pattern generation with **`crunch`**, site-scraping with **`cewl`**, and **rule-based mangling** with hashcat — and how to combine them into a list tailored to the target. The output feeds any of the offline crackers in [the offline WPA workflow](Offline-WPA-Cracking.md).

## Theory

WPA2 passphrases are 8–63 characters, and the 8-character minimum is the single most exploited fact: most human PSKs sit right at or near that floor and follow predictable structures — a word plus digits, a name plus a year, a phone number. Effective wordlist generation is about **modeling the target's likely password structure** rather than enumerating brute keyspace:

- **Locale and language** — a network in Mumbai draws from different words and number formats than one in Berlin.
- **Organizational context** — company name, product names, street address, staff names, founding year.
- **Human mangling habits** — capitalizing the first letter, appending `123` or `!`, leetspeak substitutions (`a→@`, `o→0`).

`crunch` handles pure pattern/keyspace generation, `cewl` harvests organization-specific vocabulary, and hashcat **rules** apply the human mangling on top — turning a base word into hundreds of realistic variants without storing them all on disk.

> **Tip:** The 8-character WPA2 minimum is your single biggest lever. Filtering every candidate through `awk 'length($0) >= 8'` guarantees you never spend PBKDF2 iterations on a key the standard forbids.

## How It Works

1. **Gather context.** Note the SSID, the org name, the locale, and any structural hints (Do keys look numeric? Is there a house style?).
2. **Seed base words.** Scrape the org's website with `cewl`; add manual terms (SSID, brand, address, names, years).
3. **Generate patterns.** Use `crunch` for structured keyspaces you can describe (e.g. `Company` + 4 digits, or 10-digit phone numbers).
4. **Mangle.** Apply hashcat rules to the base words to produce capitalization, digit-append, and leet variants.
5. **Combine and dedupe.** Merge the sources, sort unique, and order likely candidates first.
6. **Feed the cracker.** Hand the list to [hashcat](Hashcat-WPA-WPA2-Cracking.md), [aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md), or [cowpatty](Cowpatty.md) — or precompute a [PMK table](Rainbow-Table-Generation.md) from it.

## Tools

| Tool | Role | Strength |
|------|------|----------|
| `crunch` | Generate lists by charset + pattern/length | Precise structured keyspaces (phone numbers, prefixes) |
| `cewl` | Spider a website into a wordlist | Organization- and locale-specific vocabulary |
| `hashcat -r` (rules) | Mangle base words on the fly | Human variants (case, append, leet) without extra disk |
| `hashcat --stdout` | Preview/materialize rule output | Turn rules into a static list when a tool needs one |
| `john --rules --stdout` | Alternative rule engine | Portable mangling for non-hashcat crackers |

## Commands

### crunch — pattern and keyspace generation

```bash
# Every 8-char lowercase-alpha string (huge — illustrative only)
crunch 8 8 abcdefghijklmnopqrstuvwxyz -o wl.txt

# A fixed prefix + 4 digits: Corp0000..Corp9999
crunch 8 8 -t Corp%%%% -o corp_digits.txt

# 10-digit phone-number keyspace (India-style, leading 9)
crunch 10 10 -t 9%%%%%%%%% -o phones.txt
```

`crunch` placeholders: `@` lowercase, `,` uppercase, `%` digit, `^` symbol.

### cewl — scrape the target's own words

```bash
# Words >=5 chars, spidering 2 links deep
cewl -d 2 -m 5 -w cewl.txt https://targetcompany.example

# Include email addresses and show a word-frequency count
cewl -d 2 -m 5 -e --with-numbers https://targetcompany.example -w cewl.txt
```

### hashcat rules — mangle base words

```bash
# Wordlist + best64 rules, straight into a WPA crack
hashcat -m 22000 corp.22000 cewl.txt -r /usr/share/hashcat/rules/best64.rule

# Materialize the mangled candidates to a file for another tool
hashcat --stdout cewl.txt -r /usr/share/hashcat/rules/best64.rule > mangled.txt
```

### Combine, mangle, and dedupe

```bash
# 1. Merge base sources
cat cewl.txt corp_digits.txt manual_seed.txt > base.txt

# 2. Mangle with rules
hashcat --stdout base.txt -r /usr/share/hashcat/rules/best64.rule > mangled.txt

# 3. Drop candidates shorter than the WPA2 8-char minimum, then dedupe
awk 'length($0) >= 8' mangled.txt | sort -u > wpa_targeted.txt
```

## Example / Lab Walkthrough

Goal: build a targeted list for `AcmeCorp-WiFi`, a company in Pune whose site is `acme.example`.

1. **Scrape the company site** for its own vocabulary:

```bash
cewl -d 2 -m 5 -w acme_words.txt https://acme.example
```

2. **Add manual, high-signal seeds** — SSID, brand, city, and a plausible founding year:

```bash
printf '%s\n' AcmeCorp acme Pune acme2015 AcmeWiFi >> acme_words.txt
```

3. **Add a structured keyspace** — brand prefix plus four digits, a very common PSK shape:

```bash
crunch 8 8 -t Acme%%%% -o acme_digits.txt
```

4. **Mangle, filter to the 8-char WPA2 floor, and dedupe:**

```bash
cat acme_words.txt acme_digits.txt > acme_base.txt
hashcat --stdout acme_base.txt -r /usr/share/hashcat/rules/best64.rule \
  | awk 'length($0) >= 8' | sort -u > acme_targeted.txt
```

5. **Crack the captured handshake** with the tailored list:

```bash
hashcat -m 22000 acme.22000 acme_targeted.txt
```

A list of a few hundred thousand *relevant* candidates like this routinely beats a 14-million-line generic dump, because it front-loads the passwords an Acme employee would actually choose.

## Best Practices

- **Start from the target, not the tool.** Collect SSID, org name, locale, and address before generating anything.
- **Enforce the 8-char WPA2 floor** — filter out shorter candidates (`awk 'length($0) >= 8'`) so you never waste rate on impossible keys.
- **Let rules do the mangling.** Store small base lists and expand with hashcat rules at crack time rather than saving giant materialized files.
- **Layer sources.** `cewl` for vocabulary, `crunch` for structure, rules for human habits — combine, then `sort -u`.
- **Order likely candidates first.** Cracking stops at the first hit, so putting probable passphrases early saves time.
- **Keep and reuse per-target lists** — an engagement's `cewl` output is a reusable asset for related targets.

## Security Considerations

- Only build and use targeted lists against networks you are explicitly authorized to test — scraping and cracking are legal only within an engagement's scope.
- **Defense — avoid contextual passwords:** a PSK derived from the company name, SSID, address, or year is exactly what these techniques catch. Use a random, unrelated passphrase.
- **Defense — length and entropy:** a long, high-entropy PSK sits outside any practical wordlist or mask and cannot be recovered offline, no matter how well-targeted the list.
- **Defense — minimize public seed material:** the more org vocabulary exposed on public sites, the richer a `cewl` list becomes; awareness training reduces predictable, contextual passwords.

## Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| `crunch` output is astronomically large | Constrain length and use `-t` templates; don't brute a full charset for WPA |
| `cewl` returns almost nothing | Site is JS-heavy or blocks spidering — lower `-d`/`-m`, or seed words manually |
| Wordlist has sub-8-char entries | WPA2 minimum is 8; filter with `awk 'length($0) >= 8'` |
| Duplicates bloat the list | Pipe through `sort -u` after merging sources |
| Rules produce too many candidates | Use a smaller ruleset (e.g. `best64.rule`) or fewer base words |
| Crack still fails | The passphrase may not be contextual — widen with a generic list or a mask, or accept it may be high-entropy |

## References

- crunch (wordlist generator): <https://sourceforge.net/projects/crunch-wordlist/>
- CeWL (Custom Word List generator, Robin Wood): <https://github.com/digininja/CeWL>
- hashcat rule-based attack: <https://hashcat.net/wiki/doku.php?id=rule_based_attack>
- hashcat mode 22000 (WPA): <https://hashcat.net/wiki/doku.php?id=cracking_wpawpa2>
- John the Ripper rules: <https://www.openwall.com/john/doc/RULES.shtml>

## Related
- [Cowpatty & Hash-Table Attacks](Readme.md) — module index
- [Offline-WPA-Cracking](Offline-WPA-Cracking.md) — the end-to-end workflow this wordlist feeds
- [Dictionary-Attacks](../WPA-WPA2-Cracking/Dictionary-Attacks.md) — the candidate-list attack targeted lists sharpen
- [Hashcat-WPA-WPA2-Cracking](Hashcat-WPA-WPA2-Cracking.md) — applies these lists and rules on GPU
- [Cowpatty](Cowpatty.md) — CPU cracker that consumes wordlists and precomputed tables
- [Aircrack-ng](../WEP-Cracking-Techniques/Aircrack-ng.md) — CPU wordlist cracker for the same lists
- [Rainbow-Table-Generation](Rainbow-Table-Generation.md) — precompute a PMK table from a targeted list
- [Rainbow-Tables-and-PMK-Precomputation](Rainbow-Tables-and-PMK-Precomputation.md) — why tables are ESSID-specific
- [Four-Way-Handshake-Capture](../WPA-WPA2-Cracking/Four-Way-Handshake-Capture.md) — captures the handshake these lists crack
- [WPA-and-WPA2-Cracking](../WPA-WPA2-Cracking/WPA-and-WPA2-Cracking.md) — the broader WPA/WPA2 attack context
