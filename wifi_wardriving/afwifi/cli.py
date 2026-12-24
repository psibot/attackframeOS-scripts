"""Terminal front-end for afwifi."""
from __future__ import annotations

import argparse

from . import adapters, outdir, runner, tools
from .reporter import Reporter


def add_args(p: argparse.ArgumentParser):
    p.add_argument("--status", action="store_true",
                   help="show every tool and whether it is installed (default action)")
    p.add_argument("--category", default=None,
                   help="limit --status to one category: "
                        + ", ".join(k for k, _ in tools.CATEGORIES))

    p.add_argument("--adapters", action="store_true",
                   help="list Wi-Fi adapters, drivers, chipsets and modes")
    p.add_argument("--monitor", metavar="IFACE",
                   help="put IFACE into monitor mode (needs root)")
    p.add_argument("--managed", metavar="IFACE",
                   help="return IFACE to managed mode and restart networking")
    p.add_argument("--airmon", action="store_true",
                   help="use airmon-ng for --monitor instead of the iw path")
    p.add_argument("--txpower", type=int, metavar="MBM", default=None,
                   help="with --monitor: also set TX power in mBm (e.g. 3000)")

    p.add_argument("-i", "--install", metavar="TOOL",
                   help="install a tool by key (see --status)")
    p.add_argument("-l", "--launch", metavar="TOOL",
                   help="launch a tool by key")
    p.add_argument("--terminal", action="store_true",
                   help="with --launch: open it in a new terminal window")
    p.add_argument("args", nargs="*",
                   help="extra arguments passed through to the launched tool")

    p.add_argument("--host", default=None,
                   help="run --status/--install on a remote endpoint over SSH "
                        "(a name from hosts.toml or an ad-hoc user@host[:port])")
    p.add_argument("--list-hosts", action="store_true",
                   help="list configured remote endpoints and exit")
    p.add_argument("--log-dir", default=str(outdir.default_dir("afwifi")),
                   help="where to save the action log (default %(default)s)")


def _resolve_tool(key: str, rep: Reporter):
    t = tools.TOOLS.get(key)
    if t is None:
        rep.log("Unknown tool '%s'. Known keys:" % key)
        rep.log("  " + ", ".join(sorted(tools.TOOLS)))
    return t


def run(args) -> int:
    rep = Reporter(to_stdout=True)
    try:                                  # before any work, not after it
        outdir.check(args.log_dir)
    except outdir.OutputError as e:
        rep.log(str(e))
        return 2

    if args.list_hosts:
        from . import remote
        hosts = remote.load_hosts()
        if not hosts:
            rep.log("No endpoints configured. Add them to %s" % remote.hosts_file())
        else:
            rep.log("Configured endpoints:")
            for name, h in hosts.items():
                rep.log("  %-14s %-22s python=%s" % (name, h.target, h.python))
        return 0

    # ---- remote: forward status/install over SSH ----
    if args.host:
        from . import remote
        host = remote.resolve(args.host)
        if args.install:
            ok = remote.run_remote(host, rep, ["--install", args.install])
        else:
            rargs = ["--status"]
            if args.category:
                rargs += ["--category", args.category]
            ok = remote.run_remote(host, rep, rargs)
        return 0 if ok else 1

    # ---- adapters ----
    if args.adapters:
        adaps = adapters.list_adapters()
        if not adaps:
            rep.log("No Wi-Fi interfaces found (need `iw`; check the adapter is plugged in).")
            return 1
        rep.section("Wi-Fi adapters")
        for a in adaps:
            rep.log("  %-10s %-5s mode=%-9s driver=%-12s %s"
                    % (a.name, a.phy, a.mode, a.driver or "?",
                       "MONITOR-OK" if a.monitor_capable else "no-monitor"))
            rep.log("        mac=%s  modes=[%s]" % (a.mac, ",".join(a.modes)))
            if a.chipset:
                rep.log("        %s" % a.chipset)
        return 0

    if args.monitor:
        ok, newif = adapters.set_monitor(args.monitor, rep, use_airmon=args.airmon)
        if ok and args.txpower:
            adapters.set_txpower(newif, args.txpower, rep)
        if ok:
            rep.log("-> monitor interface: %s" % newif)
        return 0 if ok else 1

    if args.managed:
        ok, _ = adapters.set_managed(args.managed, rep)
        return 0 if ok else 1

    # ---- install / launch ----
    if args.install:
        t = _resolve_tool(args.install, rep)
        if t is None:
            return 2
        ok = runner.install(t, rep)
        rep.save(args.log_dir, "install-%s" % t.key)
        return 0 if ok else 1

    if args.launch:
        t = _resolve_tool(args.launch, rep)
        if t is None:
            return 2
        return runner.launch(t, rep, extra_args=args.args, in_terminal=args.terminal)

    # ---- default: status ----
    runner.status(rep, category=args.category)
    rep.log("")
    rep.log("Install:  afwifi --cli -i <tool>      Launch: afwifi --cli -l <tool> [-- args]")
    rep.log("Adapters: afwifi --cli --adapters     Monitor: sudo afwifi --cli --monitor <iface>")
    return 0
