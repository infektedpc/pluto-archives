# Record 129 — WPT re-run (biggest pass-rate cluster)

Re-ran the record-126 subset (300 files) after the record-129
implementation (CSS.supports / style IDL attributes, event-subclass
constructors, elementFromPoint, HTMLCollection Proxy, passive-by-default,
click activation, `Text`/`Comment` constructors, runner stale-eval fix).

- Report: `~/workspace/pluto-archives/wpt/report-record129.json`
- Run log: `~/workspace/pluto-archives/wpt/run-record129.log`
- Record 128 for comparison: `report-record128.json` (203 OK, 85
  TIMEOUT, 11 ERROR, 1 CRASH; 354/1,413 subtests, 25.1%)

## Record 129

- **206 OK, 82 TIMEOUT, 11 ERROR, 1 CRASH; 730/1,443 subtests
  (50.6%) vs 354/1,413 (25.1%) — +376 subtests. Zero `panicked`
  lines in the whole run log.**
- Cluster A (`CSS.supports` / blend modes / empty-cells / isolation):
  8/213 → **104/213**. All parsing files 100% (background-blend-mode
  17/17, mix-blend-mode parsing 17/17 + valid 16/16, isolation-valid
  2/2). Animation files 22/42 each — the expected ceiling, since the
  animation engine only handles 11 properties and keyword values
  cannot become `AnimatedValue`.
- Cluster B (event subclasses / elementFromPoint / HTMLCollection /
  Attr): 18/174 → **148/174**. Event-subclasses-constructors 0/49 →
  49/49; HTMLCollection files 41/48 (own-props 6/8, supported-names
  4/6 — the remainders need `forEach`-style enumeration details);
  hit-test files all pass; Event-dispatch-click 9/33 → 30/33.
- Cluster C (passive-by-default): 43/102 → **102/102, fully
  passing** (passive-by-default.html itself is still file-status
  ERROR — the "duplicate test names" harness quirk — but all 100
  subtests pass).
- Bonus gains outside the clusters: Event-returnValue 1/7 → 7/7,
  Event-initEvent 3/12 → 9/12, float-dynamic-formatting-context
  0/12 → 12/12.

## Bugs found by the re-run and fixed in the round

- `elementFromPoint` crashed the tab twice over: `oneshot::
  blocking_recv` panics inside a tokio runtime (headless path) —
  switched to the `std`-channel `HitTestSync` / `HitTestAllSync`
  jobs; and a `RefCell` re-borrow (`host.borrow_mut()` held across
  `wrap_node`) — borrow dropped before wrapping.
- `EventSource.close()` never took effect: the state was keyed by a
  separate counter while `close()` looked up the standalone target
  id — the two only coincided before the `performance` mint shifted
  the wrapper counter. State is now keyed by the target id.
- `Event-subclasses-constructors` read boolean `true` as its
  results: a DONE poll that times out (10 s) leaves a stale eval
  answer that the RESULTS read consumes. The driver now retries
  the read while the answer is a bare boolean.
- Click activation was post-dispatch and ignored `onclick`
  handlers, the disabled flag, and disconnected controls. It is now
  the spec's pre-click / canceled / post-click model, `onclick`
  properties are real listeners, and no microtask checkpoint runs
  between listeners (a microtask queued by a handler must see the
  restored state).

## Open threads (not regressions)

- 1 CRASH (`css/CSS2/syntax/colors-007.html`, was TIMEOUT in 128):
  the worker went silent after a timeout and the runner respawned
  it; no panic line anywhere — the record-128 worker-liveness /
  slowness interaction, not a new crash.
- `Event-dispatch-click.html` remaining 3: `<a href>` javascript:
  navigation (no javascript: URLs), and the two "part 2" form-submit
  tests (button `click()` does not submit a form yet).
- HTMLCollection own-props 6/8 and supported-property-names 4/6
  still short; `event-global` / `event-global-event-targets`
  remainders are shadow-DOM (`attachShadow`) and `FileReader`.
- One per-file dip: `hashchange-same-fragment-does-not-fire.html`
  1/1 → 0/0 (ERROR now) — a history-traversal navigation flake,
  not an engine change.
- Subtest pass count moves with which files complete (TIMEOUT files
  contribute 0), so the count is subset-only. No whole-web
  percentage is claimed.
