# Pluto site-compatibility — Round 0 diagnosis (FINAL 2026-11-30; render probes done)

Date: 2026-11-29 ~23:00 MST. Coordinator report to main chat.
Status: DIAGNOSIS PARTIAL. Raw-fetch analysis complete and grounded. Live render
probes NOT yet run — the mirror-download step raised an approval that timed out
(see §6); do not retry it unless Joel asks.

## 0. Sandbox network limit (established, not a site bug)

- This VM reaches the internet only through an HTTP proxy
  (`https_proxy=http://hatch-egress-proxy:3128`). curl honours it; Pluto's
  hyper client does not speak proxies, so live TLS fetches fail in the
  sandbox with `client error (Connect)` after DNS resolves. Documented in
  `crates/pluto-net/src/lib.rs:22`: live-fetch proof belongs on Joel's box.
- Probe evidence: `site_probe_google` (scratch test, since deleted) drove the
  real no-socket renderer + real broker at https://www.google.com/ — 1 request,
  0 bytes, `LoadFailed: request failed: client error (Connect)`, error page
  only (118 glyphs). The pipeline itself works (broker gates all pass, error
  page renders); the connect failure is the sandbox proxy limit.
- Consequence for Round 0: live-site rendering must be probed against
  real page bytes fetched with curl and served from localhost. Dynamic
  fetch/XHR to real hosts during a probe will fail with Connect in the
  sandbox — those are sandbox artifacts, NOT site gaps, and must be
  classified as such in any probe log.

## 1. What the servers actually send (curl, both UAs; full bodies saved)

Raw bodies + headers: `~/workspace/pluto-archives/round0/raw/`
(`body-<site>-<pluto|chrome>.html`, `hdr-<site>-<pluto|chrome>.txt`).
Pluto sends `User-Agent: Pluto/0.1.0` (`service.rs:1833`).

| site | Pluto UA | Chrome UA | notes |
|---|---|---|---|
| google.com / | 87,323 B, ISO-8859-1, 10 inline scripts, 0 ext, 124 vis chars | 228,954 B, UTF-8, 14 scripts (2 ext), 411 vis chars | Google serves Pluto a MUCH smaller, simpler page (classic homepage) and a legacy charset. UA-dependent serving is real. |
| google.com/search?q=yo | 92,618 B, ISO-8859-1 | 94,538 B, UTF-8 | IDENTICAL content both UAs. Body is ONLY the noscript redirect shell: 168 vis chars, 1 `<noscript>` (333 chars), `<meta http-equiv="refresh" content="0;url=/httpservice/retry/enablejs?...">` INSIDE the noscript block (inert text), 5 inline scripts (all nonce'd), 0 ext scripts, 0 CSS, 0 images, 3 links. Results are 100% JS. |
| yahoo.com / | 1,192,852 B, 53 scripts (36 ext), 180 imgs, 312 links, 11,440 vis chars | 697,868 B, 58 scripts (36 ext), 38 imgs, 70 links, 2,858 vis chars | Pluto gets MORE server-rendered content than Chrome. Yahoo may work better in Pluto than expected — or the extra payload is ads. Heaviest page of the five. |
| microsoft.com / | 201,253 B, identical both UAs | | **Bot-blocked via this egress proxy**: `<title>Your request has been blocked. This could be due to several reasons.</title>`. The sandbox fetch does NOT represent what Joel's box gets. Real Microsoft test must be on-box. |
| apple.com / | 252,774 B, identical both UAs, enforcing CSP | | 18 scripts (13 ext), 9 CSS, 97 imgs, 144 links, **48 `<noscript>` blocks** (noscript-fallback stress test for the 7f7efbb9 fix). CSP: `default-src 'self' ...` with `script-src 'unsafe-inline' 'unsafe-eval' blob: *.apple.com ...` — no nonces. |
| facebook.com / | 367,183 B, 200 OK, full login page | 1,542 B, **400 Bad Request** | Pluto UA gets the real login page (server-rendered form: "Log into Facebook / Email or mobile number / Password / Log in", 510 vis chars, 98 scripts (48 ext), 1 noscript with refresh to `/?_fb_noscript=1`). Chrome UA via this proxy got a 400 — proxy artifact, not a Facebook verdict. Login itself needs Joel (no credentials in probe). |

## 2. Google search bootstrap (the reported bug's input)

- The 5 inline scripts on the search page: tiny `window.google` setup (81 B),
  a tick stub (92 B), a 63,724 B obfuscated Closure bundle (uses
  `trustedTypes`/`createPolicy` defensively — absence handled), a 27,254 B
  bundle, and a 236 B `sendBeacon` timer. All carry CSP nonces.
- Pluto's CSP DOES implement nonces, hashes and `'strict-dynamic'`
  (`crates/pluto-net/src/csp.rs:14-16,185-242,805-807`). So the search
  scripts should not be CSP-blocked on paper — whether the element nonce
  actually reaches `inline_script_allowed` is still unproven and is a
  probe question, not a conclusion.
- The search results page has ZERO server-rendered result links. Results
  appear only if: (a) the inline scripts execute, (b) their data fetches
  succeed, (c) rendering works. The earlier headless probe (9 glyphs after
  10 s, zero console lines, no JS errors) says scripts run silently and
  render nothing — the gap is in execution/fetch/rendering, not in
  fetching the document.

## 3. Error-page bug (confirmed in code, matches Joel's screenshot)

- Template `crates/pluto-browser/src/page.rs:1978`: `<h1>Could not load
  {url}</h1>`, white background, no wrapping CSS. The ~1 KB Google search
  URL is one unbreakable string; `overflow-wrap` is NOT implemented (one
  of the 8 deliberately-left `#[ignore]`d repros), so it paints as a
  giant block running off the right edge. Matches Joel's 21:19 screenshot.
- Joel's evening sequence (his words, 22:43-22:44): raw markup flashed
  ~1 s, then blank white, then the "Could not load" page. So the 7f7efbb9
  noscript fix is at best partial on-box: the block still paints on
  first paint. (Whether that flash is the UA rule applying late, or the
  redirect page painting before the rule, is a probe question.)

## 4. Blocker lead — NOT reproduced in the probes; downgraded (see §9.2)

- Status bar on both 2026-11-29 Google failures: `blocked_by_filter:
  EasyList:114: /a/?ad=`. The same status appeared the afternoon of
  11-29 while the page DID load, and `LoadFailed` carries no epoch, so a
  stale failure can overwrite the status bar. True cause of the search
  failure is NOT established: candidate causes are (i) the giant `iflsig`
  token literally containing the rule substring, (ii) a blocked
  subresource being blamed on the main navigation, (iii) over-broad
  substring matching (`bare_pattern_is_a_substring_match` exists in
  blocker tests).
- Probe evidence (2026-11-30): zero `blocked_by_filter` in ~400 probe
  requests, including 332 search navigations. The blocker did not fire
  on any probed load. Most likely remaining explanations: stale
  `LoadFailed` epoch, or a block from the results phase (never ran in
  the sandbox). The epoch fix (round order #3) is the way to tell the
  two apart on-box.

## 5. Mirror status (COMPLETE for probe purposes, 2026-11-30)

`~/workspace/pluto-archives/round0/mirror/` (wget -p -k, Pluto UA):
- google: OK (4 files, 104 K). googlesearch: OK (1 file, 92 K).
  yahoo: OK (53 files, 3.8 M).
- microsoft: wget exit 8 (3 files, 260 K) — the bot-block page mirrored;
  render probe would test the block page, not the real homepage.
- apple: COMPLETE — re-run with per-request timeouts (10 s, tries 1),
  exit 0, 214 files, 28 M. facebook: COMPLETE for probe purposes —
  first re-run exit 4 (robots.txt read timeout + a junk `&` URL);
  retry with `-e robots=off` exit 0 (index.html + junk `&` copy).
  Facebook inlines its scripts as data: URIs, so wget -p found
  almost no requisites; the only real externals were 4 URLs on
  static.xx.fbcdn.net (1 CSS 1.4 MB, 2 favicons, 1 webp), curled in
  directly, index.html URLs rewritten to relative paths, junk `&`
  file deleted. Final: 5 files, 1.8 M.

## 6. Approval — resolved (Joel approved 2026-11-30 ~00:13 MST)

- The mirror-download step raised an approval; Joel said "start
  again, I'll approve it" and tapped it. Apple + Facebook mirrors
  completed (see §5); the render probes ran (see §9).

## 7. Round order — REVISED after the render probes (2026-11-30, see §9)

Most load-bearing first — each unblocks several sites. Supersedes the
provisional order above.
1. **JS parse gaps — bisect + fix** (Facebook: ALL inline scripts fail
   to parse, `expecting ';'` ×49; Apple: `SyntaxError: expecting ';'`
   ×9, `require is not defined` ×2, `module rejected`) — unblocks
   Facebook entirely and much of Apple. Concrete and sandbox-testable:
   feed the failing scripts to QuickJS, find the first parse-error
   position, identify the construct.
2. **Google search results path** (scripts execute cleanly — zero
   console errors, they drive the sg_ss/sei navigation; the gap is
   downstream: the server token handshake + data fetches, untestable
   in the sandbox) — surface/verify script data-fetch failures and
   rendering; live phase needs on-box proof.
3. **Error-page URL wrapping + `LoadFailed` epoch** (wrap the long URL
   on the "Could not load" page; give `LoadFailed` an epoch so a stale
   failure can't overwrite the status bar) — small, visible on every
   failure, and kills the stale-status confusion behind the
   EasyList:114 lead.
4. **Noscript first-paint flash** (why the block paints for ~1 s
   on-box despite the UA rule) — unprobed by the mirrors (no settled
   search page in the sandbox); verify on-box, Apple's 48 noscript
   blocks are the stress test.
5. **Per-site verification passes** (Yahoo already paints 7,715
   glyphs; re-probe Yahoo/Apple/Facebook after 1–3) — verification,
   not new feature work.
6. **Microsoft** — on-box only (sandbox fetch is bot-blocked); do not
   burn sandbox rounds on it.
7. **UA string** (consider a browser-like UA) — only if probes show
   UA-dependent serving hurts (Google serves Pluto a smaller page; that
   currently helps, so do NOT change the UA blindly).

## 8. Files (final)

- Raw fetches: `~/workspace/pluto-archives/round0/raw/`
- Mirrors (complete for probe purposes): `~/workspace/pluto-archives/round0/mirror/` (apple 28 MB, facebook 1.8 MB, google 104 KB, googlesearch 92 KB, yahoo 3.8 MB, microsoft 260 KB block page)
- Probe logs: `~/workspace/pluto-archives/run-logs/site-probe-google-20261129.log` (google, connect-failed as expected), `site-probe-round0-20261130.log` (full mirror run), `site-probe-round0-search-fb-20261130.log` (search + Facebook re-run), `site-probe-round0-search2-20261130.log` (search redirect-loop run)
- Scratch probe test `crates/pluto-browser/tests/site_probe.rs` — deleted;
  tree left clean (verify with `git status` at push time).
- No implementation code was changed. No push made. Suite not re-run
  (no code changed since head 7f7efbb9, 1299 tests).

## 9. Final probe results (2026-11-30, localhost mirrors)

Probe: recreated scratch test `crates/pluto-browser/tests/site_probe.rs`
(real no-socket renderer + real broker, 40 s per site, deleted after
the run; tree left clean, no implementation code changed). First full
run was void — every document 404'd because the probe server's mirror
root pointed at `~/workspace/pluto/pluto-archives/` (one `..` short);
fixed (`../../../pluto-archives/round0/mirror`) with a startup
assertion so a bad root can never silently 404 again, and re-run.

### Per-site (40 s each)

| site | reqs | errors | title | glyphs | console | verdict |
|---|---|---|---|---|---|---|
| google home | 5 local, 0 err | 0 | "Google" | 123 | 3 × `not a function` | Static homepage paints fully (123 ≈ 124 visible chars). Inline scripts throw `not a function` ×3 but the visible page doesn't depend on them. |
| google search | 1 (+332 in loop run, see §9.1) | 0 | — | 9 (404 body) / 0 (loop) | 0 | Scripts execute cleanly; results phase untestable in sandbox. |
| yahoo | 249 (99 local, 150 remote) | 150, all `request` (Connect to real hosts — sandbox artifacts) | correct Yahoo title | 7,715 | 10 (`expecting ';'` ×3, `$RT/$RB/$RC is not defined`, one script over wall-clock budget) | Server-rendered page paints extensively. Local 99 all 200. Renderer did NOT exit clean on shutdown (`closed_clean=false`) — possibly the over-budget script or the 150 outstanding Connect failures; minor, note for later. |
| apple | 72 local, 0 err | 0 | "Apple" | 6,070 | 17 (`indexOf` of undefined ×3, `expecting ';'` ×5, `require is not defined` ×2, `SyntaxError: expecting ';'` ×4, `module rejected`, `not a function` ×2) | Server-rendered content paints fully; interactive scripts mostly fail (UMD `require`, parse errors, module rejection). |
| facebook | 5 local, 0 err | 0 | "Facebook" | 481 | 49, ALL `JS exception: Error: expecting ';'` | Server-rendered login form paints (481 ≈ 510 visible chars). Every inline script fails to PARSE — no Facebook JS runs at all. |

### 9.1 Google search — what the probes actually proved

- First run: the mirror file `search?q=yo` has no extension, so the
  probe server sent `application/octet-stream` and Pluto treated the
  document as a download (`load_failed: "download: search (93321
  bytes) ... saving needs the download prompt (M10)"`). That was a
  MIRROR artifact (real Google serves text/html), fixed by content
  sniffing in the probe server — but it also documents real Pluto
  behaviour: an octet-stream Document goes to the download flow.
- Second run (MIME fixed): the document committed, and the page's
  inline scripts immediately rewrote the URL, appending fresh
  `sg_ss`/`sei` session tokens — proof the scripts parse AND execute
  with zero console errors. The re-navigation 404'd in the mirror
  (9 glyphs = the "not found" body).
- Third run (mirror serves the shell for any query on /search): the
  script rewrites the URL on EVERY load with a fresh token — 332
  document requests in 40 s, 0 commits, 0 display lists, 0 console
  lines. On real Google the second load's server-generated shell
  matches the token, so it settles; the static mirror can never
  match, so it loops forever. Mirror artifact — but it proves the
  bootstrap executes and drives navigation.
- Net: Google search scripts are NOT the problem — they run clean.
  The results gap is downstream (server token handshake + data
  fetches), and it cannot be probed in this sandbox. Round 2's job is
  to make that downstream path observable (do script data-fetch
  failures surface anywhere? the earlier headless probe had zero
  console lines) and verifiable, with on-box proof for the live phase.

### 9.2 Blocker lead — not reproduced, downgraded

Zero `blocked_by_filter` in ~400 probe requests, including 332 Google
search navigations each carrying a giant `sg_ss` token. The blocker
did not fire on any document or subresource load as probed. The
on-box EasyList:114 status is therefore more likely the stale
`LoadFailed` epoch (the same status appeared while the page loaded)
or a block from the results phase, which never ran here. The epoch
fix (round order #3) is the way to tell the two apart on-box.

### 9.3 What the probes did NOT establish

- The noscript first-paint flash: no search page ever settled to a
  painted frame in the sandbox, so there is no mirror evidence for or
  against the 7f7efbb9 fix holding on first paint. Stays an on-box
  question (Apple's 48 noscript blocks are the stress test).
- CSP nonce enforcement on the search scripts: the mirror server
  sends no CSP header, so whether the element nonce reaches
  `inline_script_allowed` is still unproven.
- Microsoft: on-box only, unchanged.
- Minor mirror gaps (not site gaps): Yahoo woff2 fonts 404 (absolute
  /media/... paths wget didn't fetch — text falls back, paints fine);
  2 Apple scripts 404 (dynamically loaded, wget missed them); Apple
  fetched a base64 1×1 GIF as a path (a script turned a data URI
  into a fetch); /favicon.ico 404s at the mirror root.
