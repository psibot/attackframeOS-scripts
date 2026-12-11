"""Remote control: run sdrcal on another endpoint over SSH, streaming its
output back into the local Reporter (terminal + GUI + saved file).

The endpoint must already have the *hardware* stack installed - SoapySDR,
the card drivers, numpy, and a python3 that imports them. The pure-python
sdrcal package itself is rsynced to the endpoint on demand (into
~/.cache/sdrcal), so you never hand-copy it; only the driver stack is a
per-endpoint install.

Endpoints come from hosts.toml next to this file, or an ad-hoc
"user@host[:port]" passed on the command line / GUI.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
from dataclasses import dataclass

try:                                 # py3.11+
    import tomllib
except ModuleNotFoundError:          # pragma: no cover
    tomllib = None

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
REMOTE_DIR = "~/.cache/sdrcal"       # remote scratch; ~ expanded by remote shell
_SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]


@dataclass
class Host:
    name: str
    host: str
    user: str = ""
    port: int = 22
    python: str = "python3"

    @property
    def target(self) -> str:
        return ("%s@%s" % (self.user, self.host)) if self.user else self.host

    def ssh_base(self):
        cmd = ["ssh"] + _SSH_OPTS
        if self.port and self.port != 22:
            cmd += ["-p", str(self.port)]
        cmd.append(self.target)
        return cmd

    def rsh(self):
        r = "ssh " + " ".join(_SSH_OPTS)
        if self.port and self.port != 22:
            r += " -p %d" % self.port
        return r


def hosts_file() -> str:
    return os.path.join(PKG_DIR, "hosts.toml")


def parse_spec(spec: str, name: str = None) -> Host:
    """Parse 'user@host:port' / 'host:port' / 'host' into a Host."""
    user, port, rest = "", 22, spec.strip()
    if "@" in rest:
        user, rest = rest.split("@", 1)
    if ":" in rest:
        rest, p = rest.rsplit(":", 1)
        if p.isdigit():
            port = int(p)
        else:
            rest = rest + ":" + p
    return Host(name=name or rest, host=rest, user=user, port=port)


def load_hosts(path: str = None) -> dict:
    path = path or hosts_file()
    hosts: dict = {}
    if tomllib is None or not os.path.exists(path):
        return hosts
    with open(path, "rb") as f:
        data = tomllib.load(f)
    for name, v in (data.get("hosts") or {}).items():
        if isinstance(v, str):
            hosts[name] = parse_spec(v, name)
        elif isinstance(v, dict):
            hosts[name] = Host(name=name, host=v.get("host", name),
                               user=v.get("user", ""), port=int(v.get("port", 22)),
                               python=v.get("python", "python3"))
    return hosts


def resolve(spec: str) -> Host:
    """A host NAME from hosts.toml, otherwise an ad-hoc user@host[:port]."""
    return load_hosts().get(spec) or parse_spec(spec)


def rsync_package(host: Host, reporter=None) -> bool:
    """Push the local sdrcal package to the endpoint (idempotent)."""
    subprocess.run(host.ssh_base() + ["mkdir -p %s/sdrcal" % REMOTE_DIR],
                   capture_output=True, text=True)
    cmd = ["rsync", "-az", "--delete",
           "--exclude", "reports", "--exclude", "__pycache__", "--exclude", "*.pyc",
           "-e", host.rsh(),
           PKG_DIR.rstrip("/") + "/", "%s:%s/sdrcal/" % (host.target, REMOTE_DIR)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0 and reporter is not None:
        reporter.log("  rsync error: " + (p.stderr.strip() or "unknown"))
    return p.returncode == 0


def _remote_argv(*, device=None, freq=None, rate=None, gain=None, channel=0,
                 nsamples=None, ref_freq=None, extra="", no_sweep=False,
                 dc_correct=False, do_all=False, do_list=False):
    a = ["--cli"]
    if do_list:
        a.append("--list")
        return a
    if do_all or not device:
        a.append("--all")                 # all-mode uses each card's defaults
        return a
    a += ["-d", str(device)]
    if freq:
        a += ["-f", repr(float(freq))]
    if rate:
        a += ["-r", repr(float(rate))]
    if gain is not None and gain != "":
        a += ["-g", str(gain)]
    a += ["-c", str(int(channel or 0))]
    if nsamples:
        a += ["-n", str(int(nsamples))]
    if ref_freq:
        a += ["--ref-freq", repr(float(ref_freq))]
    if extra:
        a += ["--extra", str(extra)]
    if no_sweep:
        a.append("--no-sweep")
    if dc_correct:
        a.append("--dc-correct")
    return a


def run_remote(host: Host, reporter, report_dir: str = "reports", **kw) -> bool:
    """Sync the package, run sdrcal on the endpoint, stream output back.

    kw are the calibration options forwarded to the remote CLI (device, freq,
    rate, gain, channel, nsamples, ref_freq, extra, no_sweep, dc_correct,
    do_all, do_list). A local copy of the transcript is saved unless do_list.
    """
    do_list = kw.get("do_list", False)
    reporter.log("")
    reporter.log("#" * 60)
    reporter.log("# Remote endpoint: %s  (%s)" % (host.name, host.target))
    reporter.log("#" * 60)
    reporter.log("Syncing sdrcal -> %s:%s/sdrcal ..." % (host.target, REMOTE_DIR))
    if not rsync_package(host, reporter):
        reporter.log("Package sync failed. Check key-based SSH and rsync: "
                     "ssh %s" % host.target)
        return False

    argv = _remote_argv(**kw)
    inner = "cd %s && %s -u -m sdrcal %s" % (
        REMOTE_DIR, host.python, " ".join(shlex.quote(x) for x in argv))
    reporter.log("$ ssh %s %s\n" % (host.target, shlex.quote(inner)))

    try:
        proc = subprocess.Popen(host.ssh_base() + [inner],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
    except FileNotFoundError:
        reporter.log("ssh client not found on this machine.")
        return False

    for line in proc.stdout:
        reporter.log(line.rstrip("\n"))
    proc.wait()

    if not do_list:
        base = reporter.save(report_dir, "remote-%s" % host.name)
        reporter.log("\nLocal transcript saved: %s.txt "
                     "(the endpoint also keeps its own report under "
                     "%s/reports)" % (base, REMOTE_DIR))
    reporter.log("# Remote %s finished (exit %d)" % (host.name, proc.returncode))
    return proc.returncode == 0


def run_remote_health(host: Host, reporter, full: bool = True) -> dict:
    """Health-sweep an endpoint: sync, run `sdrcal --health --emit-json` there,
    stream the human text back, and return the parsed host health dict."""
    from .health import MARKER
    reporter.log("")
    reporter.log("#" * 60)
    reporter.log("# Remote endpoint: %s  (%s)" % (host.name, host.target))
    reporter.log("#" * 60)
    reporter.log("Syncing sdrcal -> %s:%s/sdrcal ..." % (host.target, REMOTE_DIR))
    if not rsync_package(host, reporter):
        reporter.log("Package sync failed; skipping %s." % host.name)
        return {"host": host.name, "target": host.target, "cards": [],
                "error": "ssh/rsync to %s failed" % host.target}

    argv = ["--cli", "--health", "--emit-json"] + ([] if full else ["--quick-health"])
    inner = "cd %s && %s -u -m sdrcal %s" % (
        REMOTE_DIR, host.python, " ".join(shlex.quote(x) for x in argv))
    try:
        proc = subprocess.Popen(host.ssh_base() + [inner],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
    except FileNotFoundError:
        reporter.log("ssh client not found on this machine.")
        return {"host": host.name, "target": host.target, "cards": [],
                "error": "ssh client not found locally"}

    doc = None
    for line in proc.stdout:
        line = line.rstrip("\n")
        if line.startswith(MARKER):
            try:
                doc = json.loads(line[len(MARKER):])
            except Exception as e:
                reporter.log("  (could not parse remote health JSON: %s)" % e)
            continue
        reporter.log(line)
    proc.wait()

    if doc is None:
        doc = {"host": host.name, "target": host.target, "cards": [],
               "error": "no health data returned (exit %d)" % proc.returncode}
    else:
        doc["host"], doc["target"] = host.name, host.target
    reporter.log("# Remote %s health done (exit %d)" % (host.name, proc.returncode))
    return doc
