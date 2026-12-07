# pluto-archives

Curated archive of evidence from building Pluto, the from-scratch Rust
browser (`infektedpc/pluto`). Reports, test fixtures, captured pages, and
research notes — the readable record behind the code pushes.

## What's here

- `wpt/` — Web Platform Tests harness results: the record-126 first-run
  report (`report-record126.json`), summary, and the 300-file subset list.
- `record91/` — jQuery / shell / CMS fixtures from the DOM-API round.
- `record92/` — captured Facebook and Wikipedia pages behind the
  globe / wrapping / search-button fixes.
- `record117-ci-workflow-diff.md` — the CI workflow change that installs
  lavapipe and requires the GPU gate in CI (cannot land via snapshot push,
  kept here for the record).
- `round0/` — report plus raw captured headers and bodies from the
  Pluto-vs-Chrome comparison round (Google, Yahoo, Microsoft, Apple).
- `round1/scripts/` — scripts collected during the Facebook bisect round.
- `round2/` — headers, cookies, and shell captures from the follow-up round.
- `compat-round1-js/REPORT.md` — JavaScript-compat probe summary.
- `onbox-google-fb/` — on-box captures: fresh Google and Facebook pages
  as Pluto saw them.
- `whatwg-audit/REPORT.md` — WHATWG HTML audit summary.

## Deliberately NOT here

- Raw gate / clippy / run logs — they stay local; the reports above carry
  the substance.
- Binary fixtures (image probes, PNGs, GIFs) — snapshot pushes are UTF-8
  text only.
- `round0/mirror/` — mirrored third-party site assets (34 MB).
- The `pluto-ext-host` / `pluto-vault` / `pluto-archiver` tarballs
  (~1 GB) — binary archives, kept local only.
- Record-128 WPT files — that round is still running; they land here once
  it does.
