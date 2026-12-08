# Decision 0070 runtime sizes — measurement receipt, 2026-09-25

Evidence for the "The stack is most of the app" paragraph in
[Decision 0070](../../decisions/0070-retire-local-vision-analysis.md). The
adversarial re-review of 2026-09-25 found that paragraph's figures had no
saved receipt; these are fresh readings, taken with the commands below on the
operator's Mac.

The trees are local build products, not tracked files, so this receipt records
what was on disk that day; it cannot be re-run from a clone. `du -sk` reports
allocated 1024-byte blocks per tree. These are sizes of what ships, not disk
freed: a tree that shares APFS clone extents with another would read the same
here and free less if deleted.

| Tree | Command (from the repository root) | Output (KB) |
| --- | --- | --- |
| Main checkout Mac runtime, torch present (checkout HEAD `db86fadc`) | `du -sk apps/shell/vendor/python-runtime` | 1,191,056 |
| Its torch package | `du -sk apps/shell/vendor/python-runtime/lib/python3.12/site-packages/torch` | 541,620 |
| Main checkout Windows runtime | `du -sk apps/shell/vendor-windows/python-runtime` | 1,101,156 |
| Its torch package | `du -sk apps/shell/vendor-windows/python-runtime/Lib/site-packages/torch` | 479,964 |
| Candidate Mac runtime, torch-free (worktree `.worktrees/candidate-0070`) | `du -sk apps/shell/vendor/python-runtime` | 82,340 |
| Candidate unsigned audit app, built 2026-09-25 08:41 | `du -sk "apps/shell/src-tauri/target/release/bundle/macos/Cutting Board Audit.app"` | 154,436 |

Not measured here: any DMG of the candidate (none has been built) and any
Windows build of the candidate (none exists in this repository's receipts).
