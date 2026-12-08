# Desktop Review prototype

Status: historical, superseded Grid/Detail prototype. It remains runnable as
evidence of the direction rejected after direct operator use. Current authority
is [`../../../docs/product-baseline.md`](../../../docs/product-baseline.md); the
active candidate is
[`../../desktop-review-direct-grid/`](../../desktop-review-direct-grid/).

## Run

From the repository root:

```sh
python3 -m http.server 8807 --bind 127.0.0.1
```

Open:

```text
http://127.0.0.1:8807/prototype/archive/desktop-review-grid-detail-2026-07-27/
```

## Keyboard loop

- `P` Keep
- `H` Highlight
- `X` Reject (`R` remains an unadvertised compatibility alias)
- `U` return the selected clip to undecided
- `Command-Z` / `Control-Z` undo the last decision
- `Up` / `Down` previous or next clip
- `N` next undecided
- `G` / `D` Grid or Detail
- `Space` play or pause
- `J` / `K` / `L` reverse, stop, or forward shuttle
- `Left` / `Right` step one frame in Detail
- `I` / `O` set trim in or out
- `M` mute
- `?` open the full reference

The prototype reads existing local poster frames and proxy media from `data/`.
Decisions and adjustments live only in memory and reset on reload.
