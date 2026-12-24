#!/usr/bin/env bash
#
# af-dnsrecon.sh — AttackFrame DNS / Internet Domain Recon
# ---------------------------------------------------------
# Passive + light-touch DNS reconnaissance for an Internet / DNS
# domain security assessment. Neon-HUD theme to match AttackFrame OS.
#
# Safe by default: pure DNS lookups, email-auth posture, CT subdomain
# pull. Zone-transfer + version.bind probes are gated behind --active.
#
# Usage:
#   ./af-dnsrecon.sh <domain> [--active] [--no-color]
#   ./af-dnsrecon.sh example.com
#
# Results, including a copy of this output, are saved in
# ~/Documents/AttackFrame/dnsrecon/<domain>-<time>/ and never inside a git repo.
# Set AF_OUTPUT to use another base folder.
#
set -uo pipefail

# ─────────────────────────────────────────────────────────────────────────
#  THEME — AttackFrame neon-HUD palette (24-bit truecolor)
# ─────────────────────────────────────────────────────────────────────────
if [[ "${*}" == *--no-color* ]] || [[ ! -t 1 ]]; then
    CYAN= GREEN= MAG= AMBER= RED= GREY= BOLD= RST=
else
    CYAN=$'\e[38;2;0;255;255m'      # neon cyan   — headers / labels
    GREEN=$'\e[38;2;57;255;20m'     # neon green  — results / OK
    MAG=$'\e[38;2;255;0;170m'       # neon magenta— section rules
    AMBER=$'\e[38;2;255;190;0m'     # amber       — warnings / notes
    RED=$'\e[38;2;255;45;85m'       # neon red    — missing / fail
    GREY=$'\e[38;2;120;130;140m'    # dim grey    — step explanations
    BOLD=$'\e[1m'
    RST=$'\e[0m'
fi

# ─────────────────────────────────────────────────────────────────────────
#  HUD helpers
# ─────────────────────────────────────────────────────────────────────────
STEP=0
rule()    { printf '%s%s%s\n' "$MAG" "────────────────────────────────────────────────────────────────────" "$RST"; }
banner()  {
    printf '%s' "$CYAN"
    cat <<'EOF'
    ╔═══════════════════════════════════════════════════════════════╗
    ║   █████╗ ████████╗████████╗ █████╗  ██████╗██╗  ██╗            ║
    ║  ██╔══██╗╚══██╔══╝╚══██╔══╝██╔══██╗██╔════╝██║ ██╔╝            ║
    ║  ███████║   ██║      ██║   ███████║██║     █████╔╝  F R A M E   ║
    ║  ██╔══██║   ██║      ██║   ██╔══██║██║     ██╔═██╗             ║
    ║  ██║  ██║   ██║      ██║   ██║  ██║╚██████╗██║  ██╗            ║
    ║  ╚═╝  ╚═╝   ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝            ║
    ║            D N S   /   I N T E R N E T   R E C O N             ║
    ╚═══════════════════════════════════════════════════════════════╝
EOF
    printf '%s' "$RST"
}
# step <title> <explanation>
step() {
    STEP=$((STEP+1))
    printf '\n%s%s[ STEP %02d ]%s %s%s%s\n' "$BOLD" "$CYAN" "$STEP" "$RST" "$BOLD" "$1" "$RST"
    printf '%s  ╰─ why: %s%s\n' "$GREY" "$2" "$RST"
    rule
}
ok()    { printf '  %s[+]%s %s\n'  "$GREEN" "$RST" "$*"; }
warn()  { printf '  %s[!]%s %s\n'  "$AMBER" "$RST" "$*"; }
bad()   { printf '  %s[-]%s %s\n'  "$RED"   "$RST" "$*"; }
info()  { printf '  %s[*]%s %s\n'  "$CYAN"  "$RST" "$*"; }
val()   { printf '      %s%s%s\n'  "$GREEN" "$*" "$RST"; }

# ─────────────────────────────────────────────────────────────────────────
#  Preflight
# ─────────────────────────────────────────────────────────────────────────
DOMAIN=""
ACTIVE=0
for a in "$@"; do
    case "$a" in
        --active)   ACTIVE=1 ;;
        --no-color) : ;;
        -h|--help)  echo "usage: $0 <domain> [--active] [--no-color]"; exit 0 ;;
        *)          DOMAIN="$a" ;;
    esac
done
[[ -z "$DOMAIN" ]] && { echo "usage: $0 <domain> [--active] [--no-color]"; exit 1; }

need() { command -v "$1" >/dev/null 2>&1; }
DIG=$(need dig && echo dig)
[[ -z "${DIG:-}" ]] && { echo "dig not found — install dnsutils / bind-tools"; exit 1; }

[[ "$DOMAIN" =~ ^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?$ ]] || { echo "not a domain name: $DOMAIN"; exit 1; }
OUT="${AF_OUTPUT:-$HOME/Documents/AttackFrame}/dnsrecon/${DOMAIN}-$(date '+%Y%m%d-%H%M%S')"
p="$OUT"; while [[ ! -d "$p" ]]; do p="$(dirname "$p")"; done
if git -C "$p" rev-parse --show-toplevel >/dev/null 2>&1; then
    echo "not saving results to $OUT: it's inside a git repo. Set AF_OUTPUT to a folder outside it."; exit 1
fi
mkdir -p "$OUT" || exit 1
# Show everything on screen and keep a copy without the colour codes.
exec 3>&1
exec > >(tee -a /dev/fd/3 | sed 's/\x1b\[[0-9;]*m//g' > "$OUT/report.txt")
SAVER=$!
# Wait for the copy to finish, or the end of the report can be lost.
trap 'exec >&3; wait "$SAVER"' EXIT

banner
printf '\n%s  TARGET   %s%s\n' "$CYAN" "$GREEN$DOMAIN" "$RST"
printf '%s  MODE     %s%s\n'   "$CYAN" "$GREEN$([[ $ACTIVE -eq 1 ]] && echo 'ACTIVE (zone-transfer + NS probes enabled)' || echo 'PASSIVE (safe recon only)')" "$RST"
printf '%s  DATE     %s%s\n'   "$CYAN" "$GREEN$(date -u '+%Y-%m-%d %H:%M UTC')" "$RST"
printf '%s  TOOLS    %s%s\n'   "$CYAN" "$GREEN$(for t in dig whois curl jq openssl; do need "$t" && printf '%s ' "$t"; done)" "$RST"

# ─────────────────────────────────────────────────────────────────────────
step "Name servers (NS)" \
     "Who is authoritative for the zone. Check provider diversity — a single provider is a single point of failure, and tells us which servers to probe."
NS=$($DIG +short NS "$DOMAIN" | sort)
if [[ -n "$NS" ]]; then
    while read -r n; do val "$n"; done <<<"$NS"
    cnt=$(wc -l <<<"$NS")
    base=$(awk -F. '{print $(NF-1)"."$NF}' <<<"$NS" | sort -u | wc -l)
    [[ "$base" -le 1 ]] && warn "All NS under one provider — single point of failure" \
                        || ok "NS spread across $base provider domains"
else
    bad "No NS records returned"
fi

# ─────────────────────────────────────────────────────────────────────────
step "Start of Authority (SOA)" \
     "Primary master, admin contact, and serial. A non-date serial or odd timers hint at the management style / provider."
SOA=$($DIG +short SOA "$DOMAIN")
[[ -n "$SOA" ]] && val "$SOA" || bad "No SOA"

# ─────────────────────────────────────────────────────────────────────────
step "Apex + www addresses (A / AAAA / CNAME)" \
     "Where the primary web presence lives. CNAMEs to a SaaS/CDN flag hosting dependencies and possible takeover surface."
for host in "$DOMAIN" "www.$DOMAIN"; do
    info "$host"
    chain=$($DIG +short "$host" A; $DIG +short "$host" AAAA; $DIG +short "$host" CNAME)
    [[ -n "$chain" ]] && while read -r r; do [[ -n "$r" ]] && val "$r"; done <<<"$chain" \
                      || warn "no A/AAAA/CNAME"
done

# ─────────────────────────────────────────────────────────────────────────
step "Mail exchangers (MX)" \
     "Inbound mail path. Count of records = redundancy; the host(s) feed the SMTP + DANE checks later."
MX=$($DIG +short MX "$DOMAIN" | sort -n)
if [[ -n "$MX" ]]; then
    while read -r m; do val "$m"; done <<<"$MX"
    [[ $(wc -l <<<"$MX") -eq 1 ]] && warn "Single MX published — no inbound redundancy"
    MXHOST=$(awk '{print $2}' <<<"$MX" | head -1 | sed 's/\.$//')
else
    bad "No MX"; MXHOST=""
fi

# ─────────────────────────────────────────────────────────────────────────
step "SPF — Sender Policy Framework" \
     "Which senders may use the domain. We check the 'all' qualifier (-all = hard fail) and count DNS lookups (RFC 7208 cap is 10)."
# dig returns long TXT split into 255-char chunks as "a" "b"; join them
# WITHOUT the inter-chunk space, else a mechanism gets cut mid-token.
flatten_txt() { sed 's/" "//g; s/"//g'; }
SPF=$($DIG +short TXT "$DOMAIN" | flatten_txt | grep -i 'v=spf1')
if [[ -n "$SPF" ]]; then
    val "$SPF"
    case "$SPF" in
        *" -all"*|*"-all") ok  "Ends in -all (hard fail)" ;;
        *"~all"*)          warn "Ends in ~all (soft fail) — spoofed mail may still deliver" ;;
        *"?all"*|*"+all"*) bad "Weak/neutral all qualifier" ;;
    esac
    lookups=$(grep -oE 'include:|redirect=|\ba\b|\bmx\b|exists:|ptr' <<<"$SPF" | wc -l)
    info "Lookup-generating mechanisms (flat, recurse manually): $lookups"
    grep -oE 'include:[^ ]+' <<<"$SPF" | sed 's/^/      ↳ /'
else
    bad "No SPF record — domain trivially spoofable"
fi

# ─────────────────────────────────────────────────────────────────────────
step "DMARC — policy & enforcement" \
     "The real anti-spoof control. p= policy, and crucially pct= : a low pct means most failing mail is NOT enforced."
DMARC=$($DIG +short TXT "_dmarc.$DOMAIN" | flatten_txt | grep -i 'v=DMARC1')
if [[ -n "$DMARC" ]]; then
    val "$DMARC"
    pol=$(grep -oE 'p=[a-z]+'  <<<"$DMARC" | cut -d= -f2)
    pct=$(grep -oE 'pct=[0-9]+' <<<"$DMARC" | cut -d= -f2); pct=${pct:-100}
    sp=$(grep -oE  'sp=[a-z]+'  <<<"$DMARC" | cut -d= -f2)
    case "$pol" in
        reject)     ok   "Policy p=reject" ;;
        quarantine) warn "Policy p=quarantine" ;;
        none|"")    bad  "Policy p=none (monitor only — no protection)" ;;
    esac
    [[ "$pct" -lt 100 ]] && bad "pct=$pct — only $pct% of failing mail is enforced; the rest is delivered"
    [[ -z "$sp" ]] && warn "No sp= — subdomains inherit p ($pol) with default relaxed alignment"
else
    bad "No DMARC record"
fi

# ─────────────────────────────────────────────────────────────────────────
step "DKIM — selector sweep + key strength" \
     "Signing keys. We probe common selectors and flag keys under 2048-bit (RFC 8301)."
DKIM_SELECTORS=(selector1 selector2 google default k1 s1 s2 mail dkim smtp mandrill)
found_dkim=0
for s in "${DKIM_SELECTORS[@]}"; do
    rec=$($DIG +short TXT "${s}._domainkey.$DOMAIN"; $DIG +short CNAME "${s}._domainkey.$DOMAIN")
    [[ -z "$rec" ]] && continue
    found_dkim=1
    info "selector: $s"
    while read -r r; do [[ -n "$r" ]] && val "$r"; done <<<"$rec"
    key=$($DIG +short TXT "${s}._domainkey.$DOMAIN" | flatten_txt | grep -oE 'p=[A-Za-z0-9+/=]+' | cut -d= -f2 | head -1)
    if [[ -n "$key" ]] && need openssl; then
        bits=$(printf -- '-----BEGIN PUBLIC KEY-----\n%s\n-----END PUBLIC KEY-----\n' "$key" \
               | openssl pkey -pubin -noout -text 2>/dev/null | grep -oE '[0-9]+ bit' | head -1)
        [[ -n "$bits" ]] && { [[ "${bits%% *}" -lt 2048 ]] && bad "Key is $bits (weak, < 2048)" || ok "Key is $bits"; }
    fi
done
[[ "$found_dkim" -eq 0 ]] && warn "No DKIM found on common selectors (ESP selectors may differ — check headers of real mail)"

# ─────────────────────────────────────────────────────────────────────────
step "MTA-STS & TLS-RPT" \
     "SMTP transport hardening. MTA-STS stops STARTTLS downgrade; TLS-RPT gives failure telemetry. Absence = both missing."
for rec in "_mta-sts.$DOMAIN" "_smtp._tls.$DOMAIN"; do
    r=$($DIG +short TXT "$rec" | tr -d '"')
    [[ -n "$r" ]] && { info "$rec"; val "$r"; } || bad "$rec — not deployed"
done

# ─────────────────────────────────────────────────────────────────────────
step "CAA — certificate issuance control" \
     "Restricts which CAs may issue for the domain. Empty = any public CA can issue."
CAA=$($DIG +short CAA "$DOMAIN")
[[ -n "$CAA" ]] && while read -r c; do val "$c"; done <<<"$CAA" \
                || bad "No CAA — any CA may issue certificates"

# ─────────────────────────────────────────────────────────────────────────
step "DNSSEC — zone signing & chain of trust" \
     "Signed zones resist cache poisoning and enable DANE. We check for a DS at the parent and DNSKEY in the zone."
DS=$($DIG +short DS "$DOMAIN")
DNSKEY=$($DIG +short DNSKEY "$DOMAIN")
AD=$($DIG +dnssec "$DOMAIN" SOA | grep -q 'flags:.* ad' && echo yes || echo no)
if [[ -n "$DS" && -n "$DNSKEY" ]]; then
    ok "DNSSEC deployed (DS + DNSKEY present; AD flag: $AD)"
else
    bad "DNSSEC not deployed (no DS / DNSKEY) — DANE impossible, spoofing risk"
fi

# ─────────────────────────────────────────────────────────────────────────
step "DANE / TLSA on MX" \
     "TLSA pins the MX certificate. Only meaningful with DNSSEC; recommended by BSI TR-03108."
if [[ -n "$MXHOST" ]]; then
    TLSA=$($DIG +short TLSA "_25._tcp.$MXHOST")
    [[ -n "$TLSA" ]] && val "$TLSA" || warn "No TLSA on _25._tcp.$MXHOST"
else
    warn "No MX host to test"
fi

# ─────────────────────────────────────────────────────────────────────────
step "Certificate Transparency — subdomain inventory" \
     "CT logs leak every hostname a cert was issued for — the fastest passive subdomain source, no traffic to the target."
if need curl && need jq; then
    CT=$(curl -s "https://crt.sh/?q=%25.$DOMAIN&output=json" \
         | jq -r '.[].name_value' 2>/dev/null \
         | tr 'A-Z' 'a-z' | tr ',' '\n' | sed 's/^\*\.//' | sort -u | grep "$DOMAIN")
    if [[ -n "$CT" ]]; then
        n=$(wc -l <<<"$CT")
        ok "$n unique names from crt.sh:"
        while read -r h; do val "$h"; done <<<"$CT"
        echo "$CT" > "$OUT/subdomains.txt"
        info "Saved → $OUT/subdomains.txt"
    else
        warn "crt.sh returned nothing (rate-limited? retry, or use Cert Spotter API)"
    fi
else
    warn "curl + jq required for CT enumeration"
fi

# ─────────────────────────────────────────────────────────────────────────
step "Verification / ownership TXT tokens" \
     "SaaS verification tokens reveal which third-party platforms the org uses — useful context and phishing pretext intel."
$DIG +short TXT "$DOMAIN" | flatten_txt | grep -iE 'verification|verify|site-verification|=' \
    | grep -ivE 'v=spf1' | while read -r t; do [[ -n "$t" ]] && val "$t"; done

# ─────────────────────────────────────────────────────────────────────────
#  ACTIVE probes — only with --active and explicit RoE authorisation
# ─────────────────────────────────────────────────────────────────────────
if [[ "$ACTIVE" -eq 1 ]]; then
    step "Zone transfer (AXFR) — AUTHORISED ONLY" \
         "A misconfigured NS that allows AXFR dumps the entire zone. Throttled, one query per NS. Requires RoE sign-off."
    while read -r ns; do
        ns=${ns%.}
        info "AXFR @ $ns"
        out=$($DIG AXFR "$DOMAIN" "@$ns" +time=5 +tries=1 2>/dev/null)
        if grep -qE "IN\s+(SOA|A|MX)" <<<"$out"; then
            bad "ZONE TRANSFER ALLOWED by $ns — full zone disclosure!"
            echo "$out" > "$OUT/axfr_${ns}.txt"
            info "Saved → $OUT/axfr_${ns}.txt"
        else
            ok "$ns refused AXFR"
        fi
    done <<<"$NS"

    step "NS fingerprint & open-recursion — AUTHORISED ONLY" \
         "version.bind leaks the resolver build; open recursion on an authoritative NS enables amplification/poisoning."
    while read -r ns; do
        ns=${ns%.}
        ver=$($DIG +short CH TXT version.bind "@$ns" +time=3 +tries=1 2>/dev/null | tr -d '"')
        [[ -n "$ver" ]] && warn "$ns version.bind: $ver" || ok "$ns hides version.bind"
        rec=$($DIG +short A www.google.com "@$ns" +time=3 +tries=1 2>/dev/null)
        [[ -n "$rec" ]] && bad "$ns answers recursive queries (open recursion)" || ok "$ns refuses recursion"
    done <<<"$NS"
fi

# ─────────────────────────────────────────────────────────────────────────
printf '\n'; rule
printf '%s%s  RECON COMPLETE%s  — %s%s%s\n' "$BOLD" "$GREEN" "$RST" "$CYAN" "$DOMAIN" "$RST"
printf '%s  Results saved in: %s%s\n' "$GREY" "$OUT" "$RST"
[[ "$ACTIVE" -eq 0 ]] && printf '%s  Run with --active (RoE permitting) for AXFR + NS probes.%s\n' "$GREY" "$RST"
rule
