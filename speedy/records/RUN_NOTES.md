# Changes made while the SPEEDY runs were in progress

From the run log (2026-11-21, 10:08 JST), translated:

- The workstation had rebooted unexpectedly at 23:30 on 2026-11-20. All 29 `UNSAT_VERIFIED` rows written before
  that had both hashes and a `drat-trim` log with `s VERIFIED`. The four jobs interrupted by the reboot were
  reset (partial proof and CNF deleted) and queued again.
- **Coverage fix.** `src/enqueue_plan.py` splits on the last layer with the ranges {1},{2},{3},{4},{>=5}, which
  miss the value 0 there. The 426 queued jobs were rewritten to {0,1},{2},{3},{4},{>=5}. One cube had already been
  split with the old ranges (`T1_025_s0v0`); it received the extra piece `T1_025_s0v0_s7vz` for x8 = 0.
  The same change applies to the last layer of the three-round weight computation (T3).
  `enqueue_plan.py` is published as it was written, before this change; the constraints actually used are in
  the header line of each CNF, which is what `speedy/coverage/speedy_cover.py` reads.
- When a piece has no planned split left, the worker splits on an inner layer not yet constrained alone
  (order 3, 4, 2, 5, 1, 6; ranges {0-2},{3-4},{5-6},{7-8},{>=9}).

Region (a) of the four-round proof: the piece x8 = 0 was missing from the first version of that split and was
added on 2026-12-01 after the coverage check reported it (`p3split.tsv`, line marked `reviewer_gap_fix`).

The window lemmas (`lemmas.tsv`) and the region (a) pieces (`p3split.tsv`) were first run without recording
hashes or times. They were run again on 2026-12-02 with the same CNFs: `lemmas_and_region_a_rerecord.tsv`
(script `rerecord_one.sh`). All fourteen are unsatisfiable and DRAT-checked; the proof of `sp4_p3_x8_0`, the
only one with a hash from the first run, is identical.
