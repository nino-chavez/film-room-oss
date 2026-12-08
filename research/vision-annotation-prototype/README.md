# Film Room Vision annotation prototype

This is the approved interaction foundation for the human-verification step in
Decision 0042. The static prototype still writes no product database, training
dataset, or readiness evidence. The operational local reviewer will retain
this interaction contract while reading the private 864-frame pilot described
in `../vision-dataset/pilot-v1.json`.

Run from the Film Room repository:

```sh
python3 -m http.server 8765
```

Then open:

`http://127.0.0.1:8765/research/vision-annotation-prototype/`

The tracked Film Room sample clip supplies private practice media. The
prototype deliberately distinguishes machine suggestions from verified
annotations and demonstrates event-separated dataset membership.
