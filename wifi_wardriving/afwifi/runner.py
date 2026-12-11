"""Glue: check / install / launch a tool, reporting through a Reporter.

Both the CLI and the GUI call this, so they behave identically - the same
rule sdrcal follows with run_full. Nothing here is interactive; prompts and
confirmations belong to the front-ends.

Install strategy, in order of preference:
  1. distro package  (apt on Debian/Kali/Parrot, pacman on Arch/BlackArch)
  2. pip package      (into a shared venv under INSTALL_BASE/venv)
  3. git clone + build (into INSTALL_BASE/<key>)

Launch strategy:
  - from the CLI we exec the tool in place (it takes over the terminal)
  - from the GUI we open it in a new terminal window (xterm/x-terminal-emulator)
    because most of these are curses / interactive programs
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

from . import adapters, tools
from .tools import Tool, INSTALL_BASE


# ---------------------------------------------------------------- package mgr
def _pkg_mgr() -> str:
    for mgr in ("apt-get", "pacman"):
        if shutil.which(mgr):
            return mgr
    return ""


def _run(cmd, reporter, cwd=None, env=None) -> int:
    """Run a command, streaming each line to the reporter."""
    reporter.log("$ " + " ".join(cmd) + (("   (in %s)" % cwd) if cwd else ""))
    try:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
    except FileNotFoundError:
        reporter.log("  ! %s not found" % cmd[0])
        return 127
    except Exception as e:
        reporter.log("  ! %s" % e)
        return 1
    for line in p.stdout:
        reporter.log("  " + line.rstrip("\n"))
    p.wait()
    return p.returncode


def _sudo(cmd):
    """Prefix with sudo when we are not already root and sudo exists."""
    if os.geteuid() != 0 and shutil.which("sudo"):
        return ["sudo"] + cmd
    return cmd


# ---------------------------------------------------------------- status
def status(reporter, category: str | None = None):
    """List tools (optionally one category) with installed / missing marks."""
    mgr = _pkg_mgr() or "none"
    reporter.log("Package manager: %s    Source dir: %s" % (mgr, INSTALL_BASE))
    for key, title, items in tools.by_category():
        if category and key != category:
            continue
        if not items:
            continue
        reporter.section(title)
        for t in items:
            mark = "[installed]" if t.installed() else "[   -   ]"
            flags = []
            if t.needs_root:
                flags.append("root")
            if t.needs_monitor:
                flags.append("monitor")
            if t.gui:
                flags.append("gui")
            if t.stale:
                flags.append("STALE")
            tail = ("  (%s)" % ",".join(flags)) if flags else ""
            reporter.log("  %-16s %s %s%s" % (t.key, mark, t.name, tail))
            reporter.log("        %s" % t.desc)
            if t.stale and t.note:
                reporter.log("        ! %s" % t.note)


# ---------------------------------------------------------------- install
def install(tool: Tool, reporter) -> bool:
    reporter.section("Install: %s" % tool.name)
    reporter.log("Upstream: %s" % tool.url)
    if tool.installed():
        reporter.log("Already installed (found on PATH / expected location).")
        reporter.event("install", tool=tool.key, result="already")
        return True

    mgr = _pkg_mgr()

    # 1) distro package
    pkgs = tool.apt if mgr == "apt-get" else tool.pacman if mgr == "pacman" else ()
    if pkgs:
        if mgr == "apt-get":
            cmd = _sudo(["apt-get", "install", "-y", *pkgs])
        else:
            cmd = _sudo(["pacman", "-S", "--noconfirm", *pkgs])
        rc = _run(cmd, reporter)
        if rc == 0 and tool.installed():
            reporter.event("install", tool=tool.key, result="pkg", pkgs=list(pkgs))
            reporter.log("-> installed via %s" % mgr)
            return True
        reporter.log("  (package route did not satisfy it; trying source)")

    # 2) pip
    if tool.pip:
        py = _ensure_venv(reporter)
        rc = _run([py, "-m", "pip", "install", *tool.pip], reporter)
        if rc == 0:
            reporter.event("install", tool=tool.key, result="pip", pkgs=list(tool.pip))
            reporter.log("-> installed via pip into %s" % os.path.dirname(os.path.dirname(py)))
            return True

    # 3) git clone + build
    if tool.git:
        dest = tool.install_dir(INSTALL_BASE)
        _run(_sudo(["mkdir", "-p", INSTALL_BASE]), reporter)
        if os.path.isdir(os.path.join(dest, ".git")):
            reporter.log("Updating existing clone in %s" % dest)
            _run(_sudo(["git", "-C", dest, "pull", "--ff-only"]), reporter)
        else:
            rc = _run(_sudo(["git", "clone", "--depth", "1", tool.git, dest]), reporter)
            if rc != 0:
                reporter.event("install", tool=tool.key, result="fail-clone")
                return False
        for step in tool.build:
            step = list(step)
            # build steps that write system files need root
            rc = _run(_sudo(step) if _needs_root_step(step) else step, reporter, cwd=dest)
            if rc != 0:
                reporter.log("  ! build step failed: %s" % " ".join(step))
                reporter.event("install", tool=tool.key, result="fail-build")
                return False
        ok = tool.installed() or bool(tool.launch)
        reporter.event("install", tool=tool.key, result="git" if ok else "git-partial",
                       dest=dest)
        reporter.log("-> source in %s%s" % (dest, "" if ok else " (verify manually)"))
        return ok

    reporter.log("No install method defined for this entry (reference-only).")
    reporter.event("install", tool=tool.key, result="noop")
    return False


def _needs_root_step(step: list[str]) -> bool:
    joined = " ".join(step)
    return any(w in joined for w in ("install", "dkms", "make install", "setup.py"))


def _ensure_venv(reporter) -> str:
    """Create (once) a shared venv under INSTALL_BASE and return its python."""
    venv = os.path.join(INSTALL_BASE, "venv")
    py = os.path.join(venv, "bin", "python3")
    if os.path.exists(py):
        return py
    _run(_sudo(["mkdir", "-p", INSTALL_BASE]), reporter)
    _run(_sudo([sys.executable, "-m", "venv", venv]), reporter)
    return py if os.path.exists(py) else sys.executable


# ---------------------------------------------------------------- launch
def _terminal_wrap(cmd: list[str]) -> list[str] | None:
    """Wrap a command so it opens in a new terminal window (for the GUI)."""
    for term in ("x-terminal-emulator", "xterm", "konsole", "gnome-terminal"):
        if shutil.which(term):
            if term == "gnome-terminal":
                return [term, "--", *cmd]
            return [term, "-e", " ".join(_shq(c) for c in cmd)]
    return None


def _shq(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'" if (" " in s or "'" in s) else s


def preflight(tool: Tool, reporter, monitor_iface: str | None = None) -> bool:
    """Check root / monitor-mode prerequisites; warn but don't hard-block."""
    ok = True
    if tool.needs_root and os.geteuid() != 0 and not shutil.which("sudo"):
        reporter.log("! %s needs root and sudo is not available." % tool.name)
        ok = False
    if tool.needs_monitor:
        mons = [a for a in adapters.list_adapters() if a.is_monitor]
        if not mons:
            reporter.log("! %s expects a monitor-mode interface; none is in monitor "
                         "mode right now (set one from the Adapters panel/`--monitor`)."
                         % tool.name)
    return ok


def launch(tool: Tool, reporter, extra_args=None, in_terminal: bool = False) -> int:
    if not tool.launch:
        reporter.log("%s has no runnable entry (library / reference only)." % tool.name)
        return 1
    if not tool.installed():
        reporter.log("%s is not installed yet - install it first." % tool.name)
        return 1
    preflight(tool, reporter)
    cmd = list(tool.launch) + list(extra_args or [])
    if tool.needs_root:
        cmd = _sudo(cmd)
    reporter.event("launch", tool=tool.key, cmd=cmd, terminal=in_terminal)

    if in_terminal:
        wrapped = _terminal_wrap(cmd)
        if wrapped is None:
            reporter.log("No terminal emulator found; running inline instead.")
        else:
            reporter.log("Launching in a new terminal: " + " ".join(cmd))
            try:
                subprocess.Popen(wrapped)
                return 0
            except Exception as e:
                reporter.log("  ! %s" % e)
                return 1

    reporter.log("Launching: " + " ".join(cmd))
    reporter.log("(this hands the terminal over to %s; Ctrl-C to stop)" % tool.name)
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 130
    except Exception as e:
        reporter.log("  ! %s" % e)
        return 1
