# Adding a tool

A tool is one `Tool(...)` record in `afwifi/tools.py`, registered with `_add()`.
Add or edit that one record and it shows up in both the CLI and the GUI, with
install and launch wired in.

## The fields

```python
_add(Tool(
    key="hcxdumptool",            # unique short key (what you type after -i / -l)
    name="hcxdumptool",           # display name
    category="capture",           # one of the CATEGORIES keys
    desc="Modern PMKID / EAPOL capture for offline cracking.",
    url="https://github.com/ZerBea/hcxdumptool",   # upstream

    # detection: installed if ANY of these is present.
    # a bare name is looked up on PATH; an absolute path is checked on disk.
    check=("hcxdumptool",),

    # install methods, tried in order (distro pkg -> pip -> git+build):
    apt=("hcxdumptool",),         # Debian / Kali / Parrot package(s)
    pacman=("hcxdumptool",),      # Arch / BlackArch package(s)
    pip=(),                       # pip package(s), into /opt/afwifi/venv
    git="https://github.com/ZerBea/hcxdumptool.git",
    build=(("make",), ("make", "install")),   # steps run inside the clone

    launch=("hcxdumptool",),      # command to launch; () = library / reference only

    needs_root=True,              # afwifi sudo-wraps launch and warns if not root
    needs_monitor=True,           # warns if no monitor-mode interface is up
    gui=False,                    # opens its own GUI window
    note="",                      # shown in --status; required note for stale tools
    stale=False,                  # abandoned upstream: flagged, not removed
))
```

## Categories

Presentation order comes from `CATEGORIES` at the top of `tools.py`:

`recon`, `capture`, `wps`, `cracking`, `eviltwin`, `framework`, `disruption`,
`drivers`.

To add a category, add a `(key, "Title")` pair there.

## Notes on the install methods

- **Prefer `apt` / `pacman`.** On Kali / Parrot most tools are packaged, so the
  distro route is the fast, clean path. afwifi only falls through to source if
  the package route doesn't satisfy `check`.
- **Source installs** land in `/opt/afwifi/<key>`. If the repo is already
  cloned there, afwifi does a `git pull --ff-only` instead of re-cloning.
- **Build steps** that write system files (anything containing `install`,
  `dkms`, `setup.py`) are auto-run under `sudo` when you aren't root.
- For a tool with **no runnable entry** (a wordlist generator used by hand, or a
  reference list), leave `launch=()`; afwifi will still install it and tell the
  user where it landed.

## Marking a tool stale

If an upstream dies, don't delete the record — set `stale=True` and put the
maintained alternative in `note`. It stays visible (flagged **STALE**) so the
old muscle-memory still finds it, but everyone is pointed at the live tool:

```python
_add(Tool(
    key="wifijammer", name="wifijammer", category="disruption",
    desc="Continuously deauth all nearby APs/clients on hopping channels.",
    url="https://github.com/DanMcInerney/wifijammer",
    check=("/opt/afwifi/wifijammer/wifijammer.py",),
    git="https://github.com/DanMcInerney/wifijammer.git",
    launch=("python3", "/opt/afwifi/wifijammer/wifijammer.py"),
    needs_root=True, needs_monitor=True, stale=True,
    note="Upstream is old (py2-era) and unmaintained. Prefer `mdk4 d`.",
))
```
