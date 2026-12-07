# Record 126 — WPT first run (M10 Rec 13)

First real compatibility measurement for Pluto: the new `pluto-wpt` runner
drove Pluto headlessly through a 300-file subset of the Web Platform Tests
(100 css + 100 dom + 100 html, alphabetically first per dir) and recorded
wptreport JSON.

- **Subset:** `~/workspace/pluto-archives/wpt/subset-record126.txt`
  (300 files out of ~18,500 testharness files in the suite)
- **Report:** `~/workspace/pluto-archives/wpt/report-record126.json`
  (wptreport format — the same shape `./wpt run --log-wptreport`
  produces, so it compares against other browsers on wpt.fyi)
- **WPT checkout:** `~/workspace/wpt/`, revision `e5ba6238c`
- **Run:** 2026-12-07, sandbox, SwiftShader (`VK_ICD_FILENAMES`,
  `PLUTO_REQUIRE_GPU=1`), debug build, per-test timeout 30 s
- **Runner:** `crates/pluto-wpt` (`pluto-wpt run ...`), docs in
  `~/workspace/pluto/WPT-RUNNER.md`
- **Round verification:** full gate via `scripts/run-gate.sh`
  (SwiftShader + `PLUTO_REQUIRE_GPU=1`): **1,846 passed, 2 failed,
  11 ignored, 0 SKIP lines** — the 2 failures are the known load
  flakes (`record102_scroll_setter_stages_a_pending_scroll`,
  `host_boundary_benchmark_reports_timing`), both re-run alone
  passing. Suite 1823 → **1848** (25 new tests). Clippy
  `--workspace --all-targets`: 0 warnings. Gate log:
  `~/workspace/pluto-archives/run-logs/gate-record126.log`
  (fail-fast run) and `gate-record126-nofailfast.log` (full counts);
  clippy log `clippy-record126.log`.

## Headline numbers

| | files | subtests |
|---|---|---|
| **Total** | **300** | **1,406** |
| OK / PASS | 201 files OK | **372 PASS (26.5%)** |
| FAIL | — | 915 |
| TIMEOUT | 79 files | 57 subtests |
| ERROR | 19 files | — |
| CRASH | 1 file | — |
| NOTRUN | — | 62 subtests |

By directory (subtest pass rate): **css 238/727 (32.7%)**,
**dom 123/511 (24.1%)**, **html 11/168 (6.5%)**.

These numbers are valid **only for this subset**. There is no
whole-web compatibility percentage here — the subset is 300 named
files, reftests / `.any.js` / `.headers` / HTTPS / multi-origin tests
are not in it, and the run is a debug build under SwiftShader.

## Top failure clusters

1. **`CSS.supports(property, from)` returns false — 90 subtests.**
   All for `empty-cells` (42) and `isolation` (42): properties Pluto
   does not implement at all, so the interpolation harness's
   support assertion fails before measuring anything. Honest
   missing-property failures.
2. **`not a function` — 81 subtests.** Missing JS constructors and
   methods, led by `Event-subclasses-constructors.html` (24 — event
   subclass constructors Pluto lacks, e.g. `FocusEvent`,
   `PointerEvent`), hit-test files (16 — `elementFromPoint` /
   `elementsFromPoint` do not exist), `HTMLCollection` tests (11),
   `EventTarget-this-of-listener` (6).
3. **`defaultPrevented expected false but got true` — 57 subtests**,
   almost all in `dom/events/passive-by-default.html` (57). The
   file also errors with "20 duplicate test names". Needs its own
   look — likely a real dispatch/passive-listener gap.
4. **Interpolation sampled values — ~180 subtests.** `expected
   "initial"/"dotted"/"visible"/"collapse" but got ""`, and the
   reverse. Two causes: (a) the `Animation.currentTime` seek is
   local-only — the host engine is never told, so sampled values
   stay at the pre-seek point (documented gap in WPT-RUNNER.md);
   (b) discrete interpolation of properties Pluto does not
   interpolate.
5. **TIMEOUT — 79 files.** Mostly pages that need what Pluto lacks:
   `html/browsers` 37 (self-navigating history/BFCache tests,
   iframes, multi-frame), `dom/events` 16, `css/CSS2` 16,
   `css/css-align` 10.
6. **`page never committed` — 17 files.** Mostly a consequence of
   cluster 7 (the layout panic poisons the tab; the runner now
   respawns it, so the damage is one file, not the rest of the run)
   plus navigation-test interference (a test that navigates itself
   while the runner is waiting on the commit).

## The catch of the round: incremental-layout panic

Eight layout panics in this run, all the same assertion:

```
thread 'pluto-layout' panicked at crates/pluto-layout/src/incremental.rs:2234:9:
assertion `left == right` failed: incremental==cold:
incremental produced N boxes, cold produced M
```

Files that trigger it (deterministic — `colors-007.html` crashed
in both runs): `css/CSS2/syntax/colors-007.html` (the CRASH),
`css/compositing/mix-blend-mode/mix-blend-mode-parsing.html`,
`css/compositing/parsing/mix-blend-mode-invalid.html`,
`dom/events/event-listener-not-fully-active-adopted-node.html`,
`html/.../history-traversal/api-availability.html`,
`html/.../history-traversal/window-name-after-cross-origin-sub-frame-navigation.sub.html`,
`html/.../navigating-across-documents/003.html`,
`007.html`, `011.html`.

The panic kills the layout thread; the worker then answers evals
but can never commit a navigation. In the first run (before the
respawn fix) one panic voided the next 121 files as NOCOMMIT; with
the respawn fix the damage is one file. **Fixing the
incremental-vs-cold mismatch itself is the top follow-up round —
it is a real layout-core bug, not a harness artifact.**

## Engine gaps fixed to make any file complete (record 126)

Running real testharness.js exposed these; each is a real engine
gap, with its own tests:

- No `window` `load` event (testharness.js completes only on
  `load` + `setTimeout(0)`); `window.onload` / `window.onstorage`
  handler properties added with it.
- `clearTimeout`/`clearInterval`/`cancelAnimationFrame`/
  `cancelIdleCallback` threw on `null` (bare `f64` bindings);
  `setTimeout`/`setInterval` delays too. All six now take
  `Coerced<f64>` (WebIDL `long`).
- `window.parent` / `window.top` were `undefined`.
- `Node.parentElement` did not exist.
- `Animation.currentTime` was getter-only.
- No `CSS` namespace (`CSS.supports` reuses the `@supports`
  evaluator; `CSS.escape` added; `KNOWN_PROPERTIES` refreshed
  with 92 properties the cascade handles but the list lacked).
- `document.createEvent` (+ `initEvent` / `initCustomEvent` /
  `initMouseEvent` / `initUIEvent`) did not exist.
- Runner fixes: poll-deadline accounting (a slow commit used to
  eat the poll budget) and respawn-after-NoCommit (see above);
  `HeadlessTab::eval_outcome` distinguishes a busy worker from a
  dead one, so a slow layout no longer reports as a crash.

## Known limitations (for the next round, not this one)

- `load` fires at parse completion, not after subresources;
  `document.readyState` unimplemented.
- `Animation.currentTime` seek is local-only (see cluster 4).
- `CSS.supports` answers `false` for string-valued properties
  (`grid-template-areas: "a b"`), because `parse_value` leaves
  quoted strings `Raw`.
- No iframes, no BFCache, no `elementFromPoint`, no Web Animations
  seek op, no `.any.js` / `.headers` / HTTPS / reftest support in
  the runner.
- The incremental-layout panic above.

## Reproducing

```sh
cd ~/workspace/pluto
export VK_ICD_FILENAMES=/opt/meta-chromium/vk_swiftshader_icd.json
export PLUTO_REQUIRE_GPU=1
./target/debug/pluto-wpt run \
  --wpt-root ~/workspace/wpt \
  --subset-file ~/workspace/pluto-archives/wpt/subset-record126.txt \
  --out ~/workspace/pluto-archives/wpt/report-record126.json \
  --per-test-timeout 30
```

One file, with the full log:

```sh
printf 'css/CSS2/borders/discrete-no-interpolation.html\n' > /tmp/one.txt
./target/debug/pluto-wpt run --wpt-root ~/workspace/wpt \
  --subset-file /tmp/one.txt --out /tmp/one.json --per-test-timeout 30
```
