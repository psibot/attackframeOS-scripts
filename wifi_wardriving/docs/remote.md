# Remote endpoints (SSH)

Like the SDR tool's fleet mode, afwifi can reach another box over SSH to take
**inventory** (what's installed) or **provision** it (install a tool). It mirrors
the local backend, streaming the endpoint's output back into your terminal / GUI
/ log.

!!! note "Status and install only"
    Launching interactive tools (curses UIs, evil-twin menus) is a local,
    hands-on activity, so remote mode covers `--status` and `--install` only.

## Define endpoints

Endpoints live in `afwifi/hosts.toml`:

```toml
[hosts]
attackframe = "deamon@10.56.2.36"

# table form, with a non-default interpreter / port:
# [hosts.lab2]
# host = "10.56.2.40"
# user = "deamon"
# port = 22
# python = "/usr/bin/python3"
```

Use **key-based** SSH (`ssh-copy-id`) so runs don't prompt for a password. The
pure-python afwifi package is rsynced to `~/.cache/afwifi` on the endpoint on
demand — you never hand-copy it. The endpoint needs only a `python3` and the
system Wi-Fi tools.

## Use

```bash
./afwifi.sh --cli --list-hosts                      # show configured endpoints
./afwifi.sh --cli --host attackframe --status       # inventory a named host
./afwifi.sh --cli --host attackframe --status --category capture
./afwifi.sh --cli --host deamon@10.56.2.40 -i hcxdumptool   # ad-hoc host, install one tool
```

The `--host` value is either a **name** from `hosts.toml` or an ad-hoc
`user@host[:port]`.

In the GUI, pick the endpoint from the **Endpoint** box, then use **Install**.
Switch it back to `local` to launch tools.
