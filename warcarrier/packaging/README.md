# Packaging WarCarrier

Distro packages for WarCarrier. Both build the same Python wheel from `../` and install the
`warcarrier` command, an app-menu entry and the README. Runtime tools (Kismet, gpsd, and the SDR
tools for the spectrum view) are optional dependencies, matching WarCarrier's hands-off stance:
it runs them, it never bundles or drives them.

Bump the version in `src/warcarrier/__init__.py`, `pyproject.toml`, `arch/PKGBUILD` (`pkgver`)
and `debian/changelog` together.

## Arch (attackframeOS / BlackArch)

```bash
cd packaging/arch
makepkg -si
```

Dependencies come from the official repos: `python`, `python-textual`, `python-httpx`
(`python-textual` is in `extra`). The PKGBUILD builds in a scratch copy, so the source tree
stays clean.

## Debian / Ubuntu / Kali

`debian/` lives under `packaging/` to keep the project root tidy; link it into place first:

```bash
cd ..                       # the project root (where pyproject.toml is)
ln -s packaging/debian debian
dpkg-buildpackage -b -us -uc
rm debian                   # remove the symlink when done
```

The `.deb` lands in the parent directory.

> **`python3-textual`:** Textual is not in Debian or current Kali apt repositories, so the
> declared dependency is unsatisfiable on a stock system and `apt install ./warcarrier_*.deb`
> will fail until Textual is available (your own repo, a backport, or
> `pip install --break-system-packages textual`). On those systems the simplest path is the
> top-level `install.sh`, which puts WarCarrier and its Python deps in a venv under
> `/opt/warcarrier` and needs nothing from apt beyond Python. The Debian packaging is here for
> environments that do provide `python3-textual`.
