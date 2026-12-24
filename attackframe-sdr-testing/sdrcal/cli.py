"""Terminal front-end for sdrcal."""
from __future__ import annotations

import argparse
import sys

from . import devices, outdir
from .reporter import Reporter
from .runner import CalConfig, run_full


def add_args(p: argparse.ArgumentParser):
    p.add_argument("-d", "--device", help="card key: " + ", ".join(devices.KNOWN_CARDS))
    p.add_argument("-f", "--freq", type=float, help="centre frequency in Hz")
    p.add_argument("-r", "--rate", type=float, help="sample rate in Hz")
    p.add_argument("-g", "--gain", default=None, help="RX gain dB, or 'agc'")
    p.add_argument("-c", "--channel", type=int, default=0, help="RX channel (B210/Pluto have 2)")
    p.add_argument("-n", "--nsamples", type=int, default=1 << 20, help="samples to capture")
    p.add_argument("--ref-freq", type=float, default=None,
                   help="known reference carrier (Hz) for frequency-error / ppm")
    p.add_argument("--extra", default="", help="extra Soapy args, e.g. master_clock_rate=23.04e6")
    p.add_argument("--no-sweep", action="store_true", help="skip the gain sweep")
    p.add_argument("--dc-correct", action="store_true",
                   help="run hardware DC-offset calibration first (bladeRF)")
    p.add_argument("--all", action="store_true",
                   help="quick-check every detected card")
    p.add_argument("--list", action="store_true", help="list known cards and attached devices")
    p.add_argument("--host", default=None,
                   help="run on a remote endpoint over SSH: a name from hosts.toml "
                        "or an ad-hoc user@host[:port]")
    p.add_argument("--list-hosts", action="store_true",
                   help="list configured remote endpoints and exit")
    p.add_argument("--fleet", action="store_true",
                   help="health-sweep & calibrate every card on the local box AND "
                        "every configured endpoint; writes a consolidated md + json")
    p.add_argument("--health", action="store_true",
                   help="health-sweep & calibrate every detected card (one machine)")
    p.add_argument("--quick-health", action="store_true",
                   help="with --fleet/--health: skip the gain sweep for a faster pass")
    p.add_argument("--emit-json", action="store_true",
                   help=argparse.SUPPRESS)   # used by remote orchestration
    p.add_argument("--report-dir", default=str(outdir.default_dir("sdrcal")),
                   help="where to save the report (default %(default)s)")


def _quick_check_all(args) -> int:
    """Run a short calibration on every detected card (no gain sweep)."""
    found = devices.match_cards()
    seen = set()
    cards = []
    for card, _ in found:
        if card.key not in seen:
            seen.add(card.key)
            cards.append(card)
    if not cards:
        print("No cards detected. Plug one in, or use --list.")
        return 1
    print("Quick-checking detected cards: " + ", ".join(c.key for c in cards) + "\n")
    rc = 0
    for card in cards:
        rep = Reporter(to_stdout=True)
        cfg = CalConfig(card_key=card.key, freq=card.default_freq, rate=card.default_rate,
                        gain=card.default_gain, nsamples=1 << 18, do_gain_sweep=False)
        out = run_full(cfg, rep)
        rep.save(args.report_dir, card.key)
        rc = rc or (0 if out else 1)
    return rc


def run(args) -> int:
    rep = Reporter(to_stdout=True)
    try:                                  # before any work, not after it
        outdir.check(args.report_dir)
    except outdir.OutputError as e:
        rep.log(str(e))
        return 2

    if getattr(args, "list_hosts", False):
        from . import remote
        hosts = remote.load_hosts()
        if not hosts:
            rep.log("No endpoints configured. Add them to %s" % remote.hosts_file())
        else:
            rep.log("Configured endpoints:")
            for name, h in hosts.items():
                rep.log("  %-14s %-22s python=%s" % (name, h.target, h.python))
        return 0

    if getattr(args, "fleet", False):
        from . import health
        return health.run_fleet(rep, args.report_dir, full=not args.quick_health)

    if getattr(args, "health", False):
        from . import health
        full = not args.quick_health
        if args.host:
            from . import remote
            doc = remote.run_remote_health(remote.resolve(args.host), rep, full)
        else:
            doc = health.run_local(rep, full)
        if args.emit_json:
            import json
            rep.log(health.MARKER + json.dumps(doc, default=str))
            return 0
        fleet_doc = {"tool": "sdrcal", "report": "health",
                     "generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                     "full_calibrate": full, "fleet": [doc]}
        base = health.write_reports(args.report_dir, fleet_doc)
        health.print_summary(rep, fleet_doc, base)
        return 0

    if getattr(args, "host", None):
        from . import remote
        host = remote.resolve(args.host)
        ok = remote.run_remote(
            host, rep, args.report_dir,
            device=args.device, freq=args.freq, rate=args.rate, gain=args.gain,
            channel=args.channel, nsamples=(args.nsamples if args.device else None),
            ref_freq=args.ref_freq, extra=args.extra, no_sweep=args.no_sweep,
            dc_correct=args.dc_correct, do_all=args.all, do_list=args.list)
        return 0 if ok else 1

    if args.list:
        rep.log("Known cards:")
        for k, c in devices.KNOWN_CARDS.items():
            rep.log("  %-9s %-28s %s" % (k, c.name, c.soapy_args))
        ok, err = devices.soapy_available()
        if ok:
            rep.log("\nAttached now:")
            found = devices.match_cards()
            if not found:
                rep.log("  (none detected)")
            for card, dev in found:
                rep.log("  %-9s %s" % (card.key, dict(dev)))
        else:
            rep.log("\n" + err)
        return 0

    if args.all or not args.device:
        return _quick_check_all(args)

    card = devices.KNOWN_CARDS.get(args.device)
    if card is None:
        rep.log("Unknown card '%s'. Known: %s" % (args.device, ", ".join(devices.KNOWN_CARDS)))
        return 2

    cfg = CalConfig(
        card_key=args.device,
        freq=args.freq if args.freq else card.default_freq,
        rate=args.rate if args.rate else card.default_rate,
        gain=args.gain if args.gain is not None else card.default_gain,
        channel=args.channel,
        nsamples=args.nsamples,
        extra_args=args.extra,
        ref_freq=args.ref_freq,
        do_gain_sweep=not args.no_sweep,
        dc_correct=args.dc_correct,
    )
    out = run_full(cfg, rep)
    base = rep.save(args.report_dir, args.device)
    rep.log("\nSaved report: %s.txt / .json" % base)
    return 0 if out else 1
