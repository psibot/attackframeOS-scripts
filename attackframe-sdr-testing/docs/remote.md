# Remote control (SSH)

Test cards attached to **other endpoints** over SSH. The same `sdrcal` runs on
the remote box and its output streams back into the local terminal/GUI and a
saved transcript. Set up key-based auth first (`ssh-copy-id <host>`).

```mermaid
flowchart LR
    A[Local sdrcal] -->|rsync package| B[~/.cache/sdrcal on endpoint]
    A -->|ssh, run CLI| B
    B -->|stream stdout| A
    A -->|save| C[Documents/AttackFrame/sdrcal/cal_remote-&lt;name&gt;_&lt;ts&gt;.txt]
```

Each endpoint needs the *hardware* stack installed (SoapySDR + card drivers +
numpy + a `python3` that imports them); the `sdrcal` package itself is rsynced
over on demand into `~/.cache/sdrcal`, so you never hand-copy it.

## Define endpoints

In `sdrcal/hosts.toml`:

```toml
[hosts]
attackframe = "deamon@10.56.2.36"
```

## Drive a remote card

```bash
./sdrcal.sh --cli --list-hosts                 # show configured endpoints
./sdrcal.sh --cli --host attackframe --list    # cards attached to that box
./sdrcal.sh --cli --host attackframe --all     # quick-check all its cards
./sdrcal.sh --cli --host attackframe -d hackrf --dc-correct
./sdrcal.sh --cli --host deamon@10.56.2.40:22 -d bladerf   # ad-hoc, no config
```

## In the GUI

Pick the endpoint from the **Endpoint** box (`local`, a configured name, or a
typed `user@host`); **Run** / **Check all** then execute there.

A local copy of each remote run is saved as
`~/Documents/AttackFrame/sdrcal/cal_remote-<name>_<timestamp>.txt`, and the endpoint also keeps its
own report in its own `~/Documents/AttackFrame/sdrcal`.
