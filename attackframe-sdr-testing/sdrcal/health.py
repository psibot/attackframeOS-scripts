"""Fleet health: run a full calibration on every card across the local box
and the configured SSH endpoints, roll each card up to a health status, and
emit one consolidated report to the terminal, Markdown and JSON at once.

Health status per card:
  ok    - ran and every test passed
  warn  - ran, but one or more tests flagged (e.g. the HackRF's expected
          centre-DC spike); the flags and verdicts are kept so you can judge
  fail  - the device did not open / capture at all

The same per-host sweep (`run_local`) runs on this machine directly and, after
being rsynced over, on each endpoint; the endpoint prints its result as one
MARKER-tagged JSON line that the orchestrator captures (see remote.py).
"""
from __future__ import annotations

import json
import os
from datetime import datetime

import numpy as np

from . import devices, outdir
from .reporter import Reporter
from .runner import CalConfig, run_full

MARKER = "@@SDRCAL_HEALTH_JSON@@"
_SYM = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL"}
_EMOJI = {"ok": "✅", "warn": "⚠️", "fail": "❌"}


# ---------------------------------------------------------------- per host ---
def _num(v):
    if isinstance(v, bool) or isinstance(v, str):
        return v
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    return v


def _clean(values: dict) -> dict:
    return {k: _num(v) for k, v in values.items() if not k.startswith("_")}


def _card_config(card, full: bool) -> CalConfig:
    # In full mode, apply each card's DC correction: hardware cal for the
    # bladeRF, software DC block for HackRF-class cards. Cards with "none"
    # already have low DC and are left alone.
    return CalConfig(
        card_key=card.key, freq=card.default_freq, rate=card.default_rate,
        gain=card.default_gain, nsamples=(1 << 20 if full else 1 << 18),
        do_gain_sweep=full,
        dc_correct=(full and card.dc_strategy in ("hardware", "software")))


def _status(ran: bool, results) -> tuple:
    if not ran:
        return "fail", ["device did not open / capture"]
    flags = [r.name for r in results if not r.ok]
    return ("ok", []) if not flags else ("warn", flags)


def run_local(reporter, full: bool = True, host_name: str = "local") -> dict:
    """Health-sweep every detected card on THIS machine. Live text goes to
    `reporter`; returns the structured host dict."""
    host = {"host": host_name, "target": "local", "detected": [], "cards": []}
    ok, err = devices.soapy_available()
    if not ok:
        host["error"] = err
        reporter.log("ERROR: " + err)
        return host

    seen, cards = [], []
    for card, _ in devices.match_cards():
        if card.key not in seen:
            seen.append(card.key)
            cards.append(card)
    host["detected"] = [c.key for c in cards]
    if not cards:
        reporter.log("No cards detected on %s." % host_name)
        return host

    reporter.log("Health sweep on %s: %s (%s)"
                 % (host_name, ", ".join(c.key for c in cards),
                    "full calibrate" if full else "quick"))
    for card in cards:
        child = Reporter(to_stdout=False)
        child.add_sink(reporter.log)          # live text up into the parent
        out = run_full(_card_config(card, full), child)
        status, flags = _status(bool(out), child.results)
        reporter.log("  => %s: %s%s" % (card.key, status.upper(),
                     (" [" + ", ".join(flags) + "]") if flags else ""))
        host["cards"].append({
            "key": card.key, "name": card.name, "status": status, "flags": flags,
            "tests": [{"name": r.name, "ok": bool(r.ok), "verdict": r.verdict,
                       "values": _clean(r.values)} for r in child.results],
        })
    return host


# ---------------------------------------------------------------- fleet ------
def run_fleet(reporter, report_dir: str, full: bool = True,
              include_local: bool = True) -> int:
    """Sweep local + every configured endpoint, write md+json, print summary."""
    from . import remote
    fleet = []
    if include_local:
        fleet.append(run_local(reporter, full, "local"))
    for name, host in remote.load_hosts().items():
        fleet.append(remote.run_remote_health(host, reporter, full))

    doc = {
        "tool": "sdrcal", "report": "fleet-health",
        "generated": datetime.now().isoformat(timespec="seconds"),
        "full_calibrate": full, "fleet": fleet,
    }
    base = write_reports(report_dir, doc)
    print_summary(reporter, doc, base)
    return 0


# ---------------------------------------------------------------- output -----
def _find(card: dict, test_prefix: str, key: str, default=None):
    for t in card.get("tests", []):
        if t["name"].startswith(test_prefix):
            return t["values"].get(key, default)
    return default


def _fmt(v, spec="%+.1f"):
    return (spec % v) if isinstance(v, (int, float)) else "-"


def _rows(doc: dict):
    for host in doc["fleet"]:
        hn = host.get("host", "?")
        if host.get("error") and not host.get("cards"):
            yield (hn, "(host)", "fail", None, None, None, None, host["error"])
            continue
        if not host.get("cards"):
            yield (hn, "(no cards)", "warn", None, None, None, None,
                   "nothing detected")
            continue
        for c in host["cards"]:
            yield (hn, c["key"], c["status"],
                   _find(c, "Signal level", "rms_dbfs"),
                   _find(c, "DC offset", "dc_rel_db"),
                   _find(c, "IQ", "image_rejection_db"),
                   _find(c, "Gain response", "total_span_db"),
                   ", ".join(c.get("flags", [])))


def print_summary(reporter, doc: dict, base: str):
    reporter.log("")
    reporter.log("=" * 72)
    reporter.log("FLEET HEALTH SUMMARY  (%s)" % doc["generated"])
    reporter.log("=" * 72)
    reporter.log("%-12s %-8s %-6s %8s %7s %8s %8s  %s"
                 % ("host", "card", "stat", "RMS", "DCrel", "imgrej", "gspan", "flags"))
    reporter.log("-" * 72)
    counts = {"ok": 0, "warn": 0, "fail": 0}
    for hn, card, st, rms, dcr, irr, span, flags in _rows(doc):
        counts[st] = counts.get(st, 0) + 1
        reporter.log("%-12s %-8s %-6s %8s %7s %8s %8s  %s"
                     % (hn, card, _SYM.get(st, st), _fmt(rms), _fmt(dcr),
                        _fmt(irr, "%.0f"), _fmt(span, "%+.0f"), flags))
    reporter.log("-" * 72)
    reporter.log("totals: %d ok, %d warn, %d fail"
                 % (counts["ok"], counts["warn"], counts["fail"]))
    reporter.log("")
    reporter.log("Saved: %s.md  and  %s.json" % (base, base))


def to_markdown(doc: dict) -> str:
    out = []
    out.append("# SDR Fleet Health Report")
    out.append("")
    out.append("- **Generated:** %s" % doc["generated"])
    out.append("- **Mode:** %s" % ("full calibrate" if doc.get("full_calibrate") else "quick"))
    out.append("- **Tool:** sdrcal (receive-side calibration)")
    out.append("")

    out.append("## Summary")
    out.append("")
    out.append("| Host | Card | Status | RMS dBFS | DC vs sig (dB) | "
               "Image rej (dB) | Gain span (dB) | Flags |")
    out.append("|------|------|--------|---------:|---------------:|"
               "---------------:|---------------:|-------|")
    counts = {"ok": 0, "warn": 0, "fail": 0}
    for hn, card, st, rms, dcr, irr, span, flags in _rows(doc):
        counts[st] = counts.get(st, 0) + 1
        out.append("| %s | `%s` | %s %s | %s | %s | %s | %s | %s |"
                   % (hn, card, _EMOJI.get(st, ""), st, _fmt(rms), _fmt(dcr),
                      _fmt(irr, "%.0f"), _fmt(span, "%+.0f"), flags or ""))
    out.append("")
    out.append("**Totals:** %d ok · %d warn · %d fail" %
               (counts["ok"], counts["warn"], counts["fail"]))
    out.append("")
    out.append("> `warn` means the card ran but a test flagged something; read the "
               "verdicts below. A high DC offset on an 8-bit card (HackRF/RTL-SDR) "
               "with no hardware DC correction is expected, not a fault.")
    out.append("")

    for host in doc["fleet"]:
        out.append("## %s (`%s`)" % (host.get("host", "?"), host.get("target", "")))
        out.append("")
        if host.get("error") and not host.get("cards"):
            out.append("> **Unavailable:** %s" % host["error"])
            out.append("")
            continue
        if not host.get("cards"):
            out.append("> No cards detected.")
            out.append("")
            continue
        for c in host["cards"]:
            out.append("### %s — `%s` — %s %s"
                       % (c["name"], c["key"], _EMOJI.get(c["status"], ""), c["status"]))
            out.append("")
            for t in c["tests"]:
                mark = "" if t["ok"] else " ⚠️"
                out.append("- **%s**%s — %s" % (t["name"], mark, t["verdict"]))
            out.append("")
    return "\n".join(out) + "\n"


def write_reports(report_dir: str, doc: dict) -> str:
    report_dir = str(outdir.prepare(report_dir))
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.join(report_dir, "health_%s" % stamp)
    with open(base + ".json", "w") as f:
        json.dump(doc, f, indent=2, default=str)
    with open(base + ".md", "w") as f:
        f.write(to_markdown(doc))
    return base
