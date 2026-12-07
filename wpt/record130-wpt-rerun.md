# WPT re-run — record 130 (more biggest-pass-rate-cluster work)

Subset: the same 300 files as records 126–129 (`subset-record126.txt`:
100 css + 100 dom + 100 html, alphabetically first per dir).
Numbers are subset-only — never a whole-web compatibility percentage.

## Total

| | passed | total | rate |
|---|---|---|---|
| Record 129 | 730 | 1,443 | 50.6% |
| Record 130 run 1 | 788 | 1,443 | 54.6% |
| **Record 130 run 2 (final)** | **787** | **1,442** | **54.6%** |

Net **+57 subtests** (+58 in run 1; the 1-subtest delta is a
history-traversal TIMEOUT↔ERROR flip — see Flakiness below, not a
regression). File outcomes run 2: 206 OK, 12 ERROR, 81 TIMEOUT,
1 CRASH (same CRASH as 129: colors-007 worker liveness). Zero panics.

## Cluster D3 — event dispatch correctness: DELIVERED (+58)

What landed: `dispatchEvent` throws a real `InvalidStateError`
(`DOMException`) for uninitialized `createEvent` events; `createEvent`
gains `HTMLEvents`, `SVGEvents`, `DeviceMotionEvent`,
`DeviceOrientationEvent`; `PageTransitionEvent` constructor;
`cancelBubble` as a set-true-only latch; `initEvent` requires a type
and clears flags; dispatch pre-checks stop flags; a real
`DOMException` global (constructor, legacy codes, static constants)
backs all 71 `throw_dom` call sites.

| File | 129 | 130 | Δ |
|---|---|---|---|
| `dom/events/EventTarget-dispatchEvent.html` | 3/25 | 24/25 | +21 |
| `html/browsers/history/the-history-interface/events.html` | 0/16 | 16/16 | +16 |
| `dom/events/Event-propagation.html` | 1/7 | 7/7 | +6 |
| `dom/events/Event-cancelBubble.html` | 4/8 | 8/8 | +4 |
| `dom/events/Event-initEvent.html` | 9/12 | 12/12 | +3 |
| `dom/attributes-are-nodes.html` | 1/4 | 4/4 | +3 |
| 5 single-subtest gains (hashchange-same-fragment, dispatch/stopPropagation variants) | — | — | +5 |

One subtest remains in `EventTarget-dispatchEvent.html`: a dispatch-flag
case whose thrown error is still not recognised as a DOMException by
the harness in that path.

## Cluster D1 — discrete animation interpolation: ENGINE DONE, 0 WPT MOVEMENT

What landed: `AnimatedValue::Keyword`, `discrete_sample()` with the
`visibility` special rule (visible if either endpoint is visible in
(0,1)) and the plain 0.5 flip, 10 discrete properties added to the
animatable set (`visibility`, `float`, `clear`, `border-collapse`,
`empty-cells`, `isolation`, 4 border styles), `transition-behavior:
allow-discrete` parsing (shorthand + longhand), and the detector gate
(discrete props only transition under `allow-discrete`). 6 new
animation regression tests, all passing.

| File | 129 | 130 | Δ |
|---|---|---|---|
| `css/CSS2/visufx/animation/visibility-interpolation.html` | 52/134 | 52/134 | 0 |
| `css/CSS2/borders/discrete-no-interpolation.html` | 88/168 | 88/168 | 0 |
| `css/CSS2/floats/float-no-interpolation.html` | 28/66 | 28/66 | 0 |
| `css/CSS2/floats-clear/clear-no-interpolation.html` | 22/42 | 22/42 | 0 |
| `css/CSS2/tables/border-collapse-no-interpolation.html` | 22/42 | 22/42 | 0 |
| `css/CSS2/tables/empty-cells-no-interpolation.html` | 22/42 | 22/42 | 0 |
| `css/compositing/isolation/animation/isolation-no-interpolation.html` | 22/42 | 22/42 | 0 |

## Cluster D2 — computed-style coverage: CACHE DONE, 0 WPT MOVEMENT

What landed: `border-collapse` as a real computed property
(inherited, initial `separate`, in `to_pairs()`), the four border
longhands in `to_pairs()`, `transition-behavior` longhand, and the
incremental restyle loop now ships the full computed style
(`new.to_pairs()`) instead of the animatable subset — including for
freshly-inserted elements (previously skipped by the loop's `else
{ continue; }`).

| File | 129 | 130 | Δ |
|---|---|---|---|
| `css/compositing/parsing/background-blend-mode-computed.html` | 0/19 | 0/19 | 0 |
| `css/compositing/parsing/mix-blend-mode-computed.html` | 0/16 | 0/16 | 0 |
| `css/compositing/parsing/background-blend-mode-computed-multiple.html` | 0/7 | 0/7 | 0 |
| `css/compositing/inheritance.html` | 0/6 | 0/6 | 0 |
| `css/CSS2/floats/inheritance.html` | 0/4 | 0/4 | 0 |

## Why D1/D2 did not move (diagnosed, not guessed)

A 2-file debug probe (background-blend-mode-computed + float-no-interpolation,
temporary `eprintln` logging, since removed) showed, across both files:

- **3 layout outcomes total, all bare load layouts** (1 ColdBuild +
  2 FullLayout, `incremental=false`), every one with
  `changed_styles=0`.
- **Zero incremental outcomes, zero firings of the inserted-element
  arm** — the fix is in the binary (mtime-verified) but the path never
  runs during test execution: no post-mutation layout tick happens
  before the test bodies read computed style.
- Failure signatures match: CSS Transitions read the TO value (the
  transition never held the FROM value); CSS/Web Animations read `""`
  (property absent from cache and inline fallback); D2 fails on the
  very first `property in getComputedStyle(target)` assertion.

Two distinct gaps, both follow-ups, not this round:

1. **Initial load never populates the computed-style cache.**
   `full_rebuild` / the bare outcome emits no `changed_styles`, so an
   element present at page load (D2's `#target`, D1's reference
   elements) has no cache entry and is never dirty afterwards, so no
   later pass ever emits it.
2. **`getComputedStyle` is a pure cache read — no forced style
   recalc.** The test harness's "force a style recalc" call does
   nothing in Pluto, so setup + interpolate style changes batch into
   one layout pass and the FROM value is never laid out separately.
   The browser-correct fix is synchronous style resolution on demand
   in `getComputedStyle` (style resolution is pure computation — no
   layout needed — but it must be callable synchronously from the JS
   binding). That is a distinct architectural round.

The D1 engine and D2 cache work in this round is correct, unit-tested,
and required for the follow-up to have anything to expose; it simply
cannot show in WPT until a recalc path exists.

## Flakiness

Run 1 (788/1,443) vs run 2 (787/1,442): one history-traversal file
flipped TIMEOUT→ERROR and the subtest total dropped by one. ERROR-file
churn vs 129 is entirely inside `html/browsers/browsing-the-web/
history-traversal/` (event-order, persisted-user-state-restoration)
navigation files — none in any file this round touched. D3 gains hold
in both runs.

## Files

- Report (run 2): `report-record130.json`
- Run log: `run-record130.log` (run 1's log/report overwritten by run 2;
  run-1 numbers above survive from the analysis output)
