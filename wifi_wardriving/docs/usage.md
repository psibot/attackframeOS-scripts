# Usage

afwifi has two front-ends that drive the same backend. With a display present,
`./afwifi.sh` opens the GUI; otherwise it runs the CLI. Force either with
`--gui` / `--cli`.

```bash
/usr/bin/python3 -m afwifi [--gui | --cli] ...
```

## The GUI

```bash
./afwifi.sh
```

- **Left — Wi-Fi adapters:** every interface with its mode, driver and whether
  it is monitor-capable. Select one and hit **Monitor mode** / **Managed mode**
  (tick *use airmon-ng* to take the `airmon-ng` path).
- **Left — Endpoint:** `local`, or a remote endpoint for install/status.
- **Right — Tools:** the whole [registry](tools.md), grouped by category, with
  live installed / missing / **STALE** marks. Select one and hit **Install** or
  **Launch (new terminal)**.
- **Bottom — Output:** the same text that goes to the terminal; every action is
  logged here.

Interactive tools (airodump-ng, wifite, airgeddon, …) launch in their own
terminal window so they keep their curses UI.

## The CLI

### Status

```bash
./afwifi.sh --cli --status                 # every tool, installed or not
./afwifi.sh --cli --status --category wps  # one category only
```

Categories: `recon`, `capture`, `wps`, `cracking`, `eviltwin`, `framework`,
`disruption`, `drivers`.

### Adapters & monitor mode

```bash
./afwifi.sh --cli --adapters                       # list interfaces
sudo ./afwifi.sh --cli --monitor wlan0             # monitor mode (iw path)
sudo ./afwifi.sh --cli --monitor wlan0 --airmon    # via airmon-ng
sudo ./afwifi.sh --cli --monitor wlan0 --txpower 3000   # also set TX power (mBm)
sudo ./afwifi.sh --cli --managed wlan0mon          # back to managed + restart networking
```

See [Adapters & monitor mode](adapters.md) for details.

### Install & launch

```bash
./afwifi.sh --cli -i hcxdumptool            # install by key
sudo ./afwifi.sh --cli -l wifite            # launch by key
sudo ./afwifi.sh --cli -l reaver -- -i wlan0mon -b AA:BB:CC:DD:EE:FF -vv
```

Everything after `--` (or any trailing args) is passed straight through to the
launched tool. From the CLI a tool takes over your terminal; add `--terminal`
to open it in a new window instead.

### Remote endpoints

```bash
./afwifi.sh --cli --list-hosts
./afwifi.sh --cli --host attackframe --status
./afwifi.sh --cli --host deamon@10.56.2.40 -i hcxdumptool
```

See [Remote endpoints](remote.md).

## Logs

Each `--install` writes a timestamped transcript (`.txt` + `.json`) under
`~/Documents/AttackFrame/afwifi/`. Use `--log-dir` to pick another folder
outside any git repo.
