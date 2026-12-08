# Claude Frame-Read Ranking — Exp 2 (Leg A)

Ground-truth baseline from 12-frame contact sheets only (no audio, no video). Corpus: 14 clips, men's outdoor grass volleyball, 120fps, shallow depth of field with multiple adjacent courts. Only foreground-court action was scored. Sorted by excitement (desc).

| Rank | Clip | Excite | Top tags | One-line summary | Conf |
|------|------|:------:|----------|------------------|------|
| 1 | C1918 | 9 | dive, attack, set | Diving dig + jump set + clean spike at the net in one rally | high |
| 2 | C1935 | 9 | dive, dig, set | Two separate diving digs in one extended rally | high |
| 3 | C1893 | 7 | attack, block, set | Clean set-to-spike sequence met by a block at the net | medium |
| 4 | C1927 | 7 | serve, attack, block | Full point: framed serve through a high spike at the net | high |
| 5 | C1898 | 6 | attack, set, rally | Sustained rally of jump sets and attacks, ends on ball held | medium |
| 6 | C1913 | 6 | dive, dig, rally | Mostly static, but a genuine full-extension diving dig | medium |
| 7 | C1921 | 6 | serve, attack, set | Jump serve opens a point that builds to net attacks | medium |
| 8 | C1955 | 6 | attack, block, set | Multiple jumps and attacks at the net in a lively rally | medium |
| 9 | C1964 | 6 | attack, block, set | Continuous setting and an attack-vs-block net exchange | medium |
| 10 | C1911 | 5 | serve, attack, rally | Serve-to-attack rally; one ambiguous big-gesture frame | medium |
| 11 | C1943 | 5 | serve, set, receive | Clean jump serve and set sequence, no spike/dig in-frame | medium |
| 12 | C1973 | 5 | serve, attack, set | Full point, but a third is static serve prep + post occludes | medium |
| 13 | C1979 | 4 | serve, set, receive | Full point, but static serve prep + foreground post occludes | medium |
| 14 | C1870 | 3 | rally, dead_time | Only the tail of a rally, then players standing/walking | low |

## Notes on reliability
- **Excitement / peak moment** reads well from 12 frames: dives, spikes, and serves surface as discrete peak frames.
- **rally_complete** is a low-confidence inference throughout — ball trajectory between frames is lost, so "full point" is judged from serve-starts and dead-time resets, not from watching the point end.
- **C1870** is the only low-confidence clip: distant camera, small figures, ambiguous middle frames.
- Shallow depth of field + multiple background courts is the main hallucination risk; foreground-court action was scored, background rallies ignored.

---

# Craft re-rank (Exp 2c)

Second scoring pass on the same 14 sheets, judging **photographic craft of the peak moment** as a sports photographer choosing reel-openers — gameplay drama contributes nothing. Scored blind to the excitement numbers above. Full per-clip sub-scores in `derived/claude-craft-read.json`. Sub-scores: proximity / isolation / frozen-action / background, each 1-5 (sum max 20, used as the tiebreak). ★ = one of the operator's three reel picks (C1870, C1964, C1955).

| Rank | Clip | Craft | Sub-sum | Peak | Money frame | ★ |
|------|------|:-----:|:-------:|:----:|-------------|:-:|
| 1 | C1964 | 8 | 20 | 1 | Tight leaping player, ball frozen directly above vs clean overcast sky | ★ |
| 2 | C1943 | 8 | 19 | 3 | Tight jump serve, ball at apex, cleanest green tree-wall of the set | |
| 3 | C1927 | 7 | 17 | 10 | Tack-sharp server portrait + frozen spike/block at the net | |
| — plateau — | | | | | *(4th slot is arbitrary; six clips at craft 6)* | |
| 4 | C1918 | 6 | 16 | 7 | Elevated spiker, ball at apex vs soft trees; row-1 tent clutter | |
| 5 | C1979 | 6 | 16 | 5 | Jump serve vs clean sky; blurred foreground post intrudes below | |
| 6 | C1898 | 6 | 15 | 4 | Tight jump-set at apex vs clean sky; cluttered elsewhere | |
| 7 | C1921 | 6 | 15 | 4 | Frozen jump serve against clean lush-green tree backdrop | |
| 8 | C1955 | 6 | 15 | 4 | Net jumps at apex silhouetted vs clean overcast sky | ★ |
| 9 | C1973 | 6 | 15 | 8 | Sharp server + elevated net set; foreground post cuts across | |
| 10 | C1935 | 5 | 14 | 3 | Two frozen diving digs, but low/medium subjects, some spectators | |
| 11 | C1893 | 5 | 13 | 7 | Net spike-and-block vs soft trees; houses/tents/spectators clutter | |
| 12 | C1911 | 4 | 12 | 8 | Medium net action; apartment buildings and adjacent courts behind | |
| 13 | C1913 | 4 | 11 | 9 | Close diving dig, but tan houses + tents sit right behind the court | |
| 14 | C1870 | 3 | 9 | 4 | Wide establishing shot; small subjects, multi-court/tent clutter | ★ |

## What the craft pass shows
- **Shape of the result: three clear leaders, then a plateau.** C1964, C1943, C1927 separate cleanly; ranks 4-9 are a six-clip flat band at craft 6 where ordering is a sub-sum tiebreak, not a real gap. Top and bottom are rankable from stills; the middle is not.
- **Operator picks: only 1 of 3 surfaced.** C1964 rose from mid-pack (excitement) to #1 on craft. C1955 stayed mid-pack (craft 6, ~8th) — flat, and below four clips he did *not* pick. C1870 stayed dead last. The rubric captured one of his three, not two.
- **The `subject_proximity` confound.** The server is physically closest to camera exactly when he is doing the least interesting thing — standing holding the ball. That inflates the static server-portrait clips (C1943/C1927/C1973/C1979) into the top tier, and those are precisely the frame-type the operator rejected. Down-weight raw proximity, or gate it on apex-action, when tuning the next rubric.
- **Stills can't see motion-craft.** The operator selected from video. C1870's wide, multi-court movement likely reads as kinetic tournament energy in motion while scoring as clutter in a frozen frame — a plausible (inferred, not confirmed) reason a frame-sampling rubric structurally cannot recover that pick.
