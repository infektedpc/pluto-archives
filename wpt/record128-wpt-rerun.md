# Record 128 — WPT re-run (panic gone)

Re-ran the record-126 subset (300 files) after the record-128 fix
(mid-navigation ticks take the full-build path; the incremental
path only runs against the committed document).

- Report: `~/workspace/pluto-archives/wpt/report-record128.json`
- Run log: `~/workspace/pluto-archives/wpt/run-record128.log`
- Record 126 for comparison: `report-record126.json` (201 OK, 79
  TIMEOUT, 19 ERROR, 1 CRASH; 372/1,406 subtests, 26.5%)

## Record 128

- **203 OK, 85 TIMEOUT, 11 ERROR, 1 CRASH; 354/1,413 subtests
  (25.1%). Zero `panicked` lines in the whole run log** — the
  `incremental==cold` panic is gone.
- The 9 files that panicked in record 126: colors-007,
  mix-blend-mode-parsing, mix-blend-mode-invalid all complete
  (OK in the 9-file run); the history-traversal /
  navigating-across-documents files now TIMEOUT instead of
  panicking (they need iframes / navigation, a known limitation).
- The mid-parse tick now logs `incremental=false` / `FullLayout`,
  as designed.

## Open threads (not the panic — separate, undiagnosed)

- `colors-007.html` TIMED OUT in the full run (OK in the 9-file
  run): its ~700 subtests exceed the 30 s per-test timeout in
  debug under full-run load. Mid-navigation ticks now pay a cold
  build each, so script-heavy pages are slower per tick.
- 1 CRASH (`css/CSS2/tables/border-collapse-no-interpolation.html`,
  "renderer worker died or stopped answering", 0 subtests): the
  worker went silent after the colors-007 timeout and the runner
  respawned it; the run continued to 300/300. No panic line
  anywhere — this is a worker-liveness / slowness interaction,
  not the incremental panic.
- Subtest pass count dipped 372 → 354: TIMEOUT files contribute
  0 subtests, so the count moves with which files complete, not
  with engine behavior. No whole-web percentage is claimed.
