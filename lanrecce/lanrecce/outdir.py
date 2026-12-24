"""Where results are saved: ~/Documents/AttackFrame/<tool>, never inside a git repo.

Scan output can hold client data, so it must not end up in version control.
Set AF_OUTPUT to use another base folder for every AttackFrame tool.
"""
from __future__ import annotations

import os
import pwd
from pathlib import Path


class OutputError(Exception):
    """The chosen folder isn't safe to write results to."""


def _home() -> Path:
    # Under sudo, results belong to the person who ran it, not to root.
    user = os.environ.get("SUDO_USER")
    if user and os.geteuid() == 0:
        try:
            return Path(pwd.getpwnam(user).pw_dir)
        except KeyError:
            pass
    return Path.home()


def default_dir(tool: str) -> Path:
    base = os.environ.get("AF_OUTPUT")
    root = Path(base).expanduser() if base else _home() / "Documents" / "AttackFrame"
    return root / tool


def git_root(path) -> Path | None:
    """The git repo that holds this path, whether or not the path exists yet."""
    p = Path(path).expanduser().resolve()
    return next((d for d in (p, *p.parents) if (d / ".git").exists()), None)


def check(path) -> Path:
    """Return the path, or raise if results saved there could be committed."""
    p = Path(path).expanduser()
    repo = git_root(p)
    if repo:
        raise OutputError(f"not saving results to {p}: it's inside the git repo {repo}. "
                          "Pick a folder outside it, such as ~/Documents/AttackFrame.")
    return p


def prepare(path) -> Path:
    """Check the folder, create it, and give any new folders to the sudo user."""
    p = check(path)
    new = [d for d in (p, *p.parents) if not d.exists()]
    p.mkdir(parents=True, exist_ok=True)
    uid, gid = os.environ.get("SUDO_UID"), os.environ.get("SUDO_GID")
    if os.geteuid() == 0 and uid and gid:
        for d in new:
            os.chown(d, int(uid), int(gid))
    return p
