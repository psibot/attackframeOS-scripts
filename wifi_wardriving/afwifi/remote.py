"""Remote control: run afwifi on another endpoint over SSH, streaming its
output back into the local Reporter (terminal + GUI + saved log).

Good for inventory and provisioning across a fleet: `--status` to see what is
installed on each box, `--install <tool>` to provision one. Interactive launch
(curses tools, evil-twin menus) is a local, hands-on activity, so remote mode
covers status and install only.

The pure-python afwifi package is rsynced to the endpoint on demand (into
~/.cache/afwifi); the endpoint needs only a python3 and the system Wi-Fi tools.

Endpoints come from hosts.toml next to this file, or an ad-hoc
"user@host[:port]" passed on the command line / GUI.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass

try:                                 # py3.11+
    import tomllib
except ModuleNotFoundError:          # pragma: no cover
    tomllib = None

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
REMOTE_DIR = "~/.cache/afwifi"       # remote scratch; ~ expanded by remote shell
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
    """Push the local afwifi package to the endpoint (idempotent)."""
    subprocess.run(host.ssh_base() + ["mkdir -p %s/afwifi" % REMOTE_DIR],
                   capture_output=True, text=True)
    cmd = ["rsync", "-az", "--delete",
           "--exclude", "logs", "--exclude", "__pycache__", "--exclude", "*.pyc",
           "-e", host.rsh(),
           PKG_DIR.rstrip("/") + "/", "%s:%s/afwifi/" % (host.target, REMOTE_DIR)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0 and reporter is not None:
        reporter.log("  rsync error: " + (p.stderr.strip() or "unknown"))
    return p.returncode == 0


def run_remote(host: Host, reporter, argv: list[str]) -> bool:
    """Sync the package, run `afwifi --cli <argv>` on the endpoint, stream back."""
    reporter.log("")
    reporter.log("#" * 60)
    reporter.log("# Remote endpoint: %s  (%s)" % (host.name, host.target))
    reporter.log("#" * 60)
    reporter.log("Syncing afwifi -> %s:%s/afwifi ..." % (host.target, REMOTE_DIR))
    if not rsync_package(host, reporter):
        reporter.log("Package sync failed. Check key-based SSH and rsync: "
                     "ssh %s" % host.target)
        return False

    full = ["--cli", *argv]
    inner = "cd %s && %s -u -m afwifi %s" % (
        REMOTE_DIR, host.python, " ".join(shlex.quote(x) for x in full))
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
    reporter.log("# Remote %s finished (exit %d)" % (host.name, proc.returncode))
    return proc.returncode == 0
