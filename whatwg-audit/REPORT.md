# WHATWG parser audit — Pluto `pluto-html`

**Date:** 2026-12-01 · **Auditor:** subagent (audit-only round) · **Tree:** head `5984d7de`
(record 79, suite 1376) — **no production code changed**; see
[Tree integrity](#tree-integrity) below.
**Spec:** WHATWG HTML Living Standard, "Last Updated 27 November 2026"
(verified live 2026-12-01); report under audit:
`~/workspace/research_notes/whatwg-html-spec-pluto-20261201-0906/report.md` §2.

## Method

- Read `crates/pluto-html/src/` (`builder.rs` 4883 lines, `tokenizer.rs` 1940,
  `scanner.rs` 1830, `lib.rs` 2409, `streaming.rs` 1498, `scripts.rs` 1049,
  `observers.rs` 334, `entities.rs` 69) against each of the report's 7
  priorities.
- Ran the vendored html5lib tree-construction corpus
  (`crates/pluto-html/tests-data/*.dat`, 62 files, copied 2026-11-24 from
  WPT `html/syntax/parsing/resources/`; harness `tests/html5lib.rs`).
- Wrote 62 targeted probe tests in a scratch file
  (`crates/pluto-html/tests/audit_probe.rs`, since deleted) driving the real
  parser on small inputs and comparing the produced tree against the
  WHATWG-expected tree, reusing the corpus harness serializer
  (`serialize_document` / `serialize_fragment`). Probes used
  `parse_detailed_with_opts` / `parse_fragment_detailed` / `parse` /
  `streaming::Parser`.
- **Probe result: 56 passed, 6 failed.** All 6 failures are real bugs
  (4 distinct bugs — see below). Seven of the first run's 14 failures were
  my own wrong expectations, corrected after checking the spec/corpus; each
  correction is noted inline so the next reader doesn't re-litigate it.
  The corrected expectations are themselves evidence Pluto is right in
  those spots (e.g. AAA cloning, quirks-mode table nesting, SVG script
  parsed as markup — §13.2.6.5 verified against the live spec text).
- Serializer gaps (item 6) are **code-verified, not probe-run**: the
  serializer lives in `pluto-browser` (`js_host.rs`), not `pluto-html`,
  so the probe file couldn't reach it. The cited code paths are short and
  unambiguous; a builder round should still add regression tests there.

## Corpus baseline (verified, not assumed)

`html5lib_tree_construction_corpus`: **1965/1973 (99.6%)** — claim confirmed.
The 8 misses:

| File | Misses | Verdict |
|---|---|---|
| `scripted_adoption01.dat` | 0/1 | Harness limit, not a parser bug — needs JS execution (`document.write`) |
| `scripted_ark.dat` | 0/1 | Same |
| `scripted_foster01.dat` | 0/2 | Same |
| `scripted_webkit01.dat` | 0/2 | Same (`getElementById` mutation, `setAttribute`) |
| `search-element.dat` | 6/8 | **Real parser bug** — `<search>` (item 2) |

The 6 scripted cases run without a JS engine in the harness, so they can
never pass there; do not "fix" them in the parser. The 2 `search-element`
cases are the only genuine corpus failures, and they are the `<search>` bug
below.

---

## Item 1 — Tokenizer state switching + character references: **DONE**

**Evidence (probes, all pass).** `audit_t1` title RCDATA, `audit_t2` textarea
RCDATA, `audit_t3` script data, `audit_t4` script escaped/double-escaped,
`audit_t5` style RAWTEXT, `audit_t6` char refs in text
(`&amp; &copy; &copy &notit; &notin; &#65; &#x41; &#0; &amp` at EOF),
`audit_t7` ambiguous ampersand in attribute stays literal (`?a=1&copy=2`),
`audit_t8` plaintext, `audit_t9` xmp RAWTEXT, `audit_t10` CDATA in HTML
content is a bogus comment, `audit_t11` numeric refs incl. `&#x80;`→€ and
surrogates→U+FFFD, `audit_t12`/`t13` noscript script-off/on.

**Code.** Content-model switching via `pending_content`
(`title`/`textarea` → Rcdata, `style`/`xmp`/`iframe` → RawText,
`script` → ScriptData, `plaintext` → PlainText, `noscript` → RawText when
scripting enabled); states Data, Rcdata, RawText, ScriptData,
ScriptDataEscaped, ScriptDataDoubleEscaped, PlainText; `cdata_allowed` flag
for foreign content.

**Correction to my first probe (Pluto right):** `audit_t5` — I forgot the
implied empty `<body>` in the expected tree. `audit_t12` — with scripting
off, `<p>` inside head `<noscript>` pops the noscript and the `<p>` lands in
`<body>` (in-head-noscript rule); Pluto does exactly that.

**Gap (testing, not parser):** there is **no tokenizer corpus harness**.
`tests-data/` holds 62 tree-construction `.dat` files and zero tokenizer
files, so the "99.6%" claim is tree-construction only; tokenizer
conformance was never run. See [Extra findings](#extra-findings).

No fix needed for the parser itself.

---

## Item 2 — `in body` + implied end tags + AFE reconstruction: **PARTIAL**

**Evidence (probes).** Pass: `audit_b1` bold reconstructed across `<p>`
(AFE reconstruction), `audit_b2` li closes li, `audit_b3` div closes p,
`audit_b4` second `<a>` closes first, `audit_b5` button + p, `audit_b7`
pre closes p, `audit_b8` hr closes p, `audit_b9` listing closes p,
`audit_b6` table closes p (no-quirks), `audit_b6b` table nests inside p in
quirks mode.

**Fail (2 probes, one bug):**

- `audit_b10_search_closes_p` — input
  `<!doctype html><p>foo<search>bar<p>baz`.
  Expected (corpus `search-element.dat` #0): `<p>foo</p>` then `<search>bar</search>`
  then `<p>baz</p>` (siblings). Actual: `<search>` nested **inside** the
  `<p>`, `bar` inside `<search>`.
- `audit_b11_search_end_tag_closes_p` — input
  `<!doctype html><search><p>foo</search>bar`.
  Expected (corpus #1): `<search><p>foo</p></search>` then text `bar` at body
  level. Actual: `bar` stays inside the `<p>` (`"foobar"`).

**Root cause (exact).** The p-closing start-tag list at
`crates/pluto-html/src/builder.rs:2545-2548`
(`address, article, aside, blockquote, center, details, dialog, dir, div,
dl, fieldset, figcaption, figure, footer, header, hgroup, main, menu, nav,
ol, p, section, summary, ul`) lacks `search`. The block end-tag list at
`builder.rs:3002-3003` (same set plus `listing`, `pre`) also lacks `search`,
so `</search>` falls through to `generic_end_tag` (`builder.rs:1182`),
whose walk stops at the first special element — the open `<p>` — and
ignores the token. (`search` is otherwise correctly classified as a
special element, `builder.rs:1549`.)

**Correction to my first probe (Pluto right):** `audit_b6` — my original
input had no doctype, i.e. quirks mode, where the spec says `<table>` does
**not** close `<p>` (table arm, `builder.rs:2692`, cites quirks01 #1/#2/#3,
tests3 #23, tests20 #41). With a doctype the table closes the paragraph;
without one it nests. Both behaviours now have probes (`b6`, `b6b`).

**Fix sketch (tiny — two one-word edits, one builder round).**
Add `"search"` to the p-closing start-tag list (`builder.rs:2545`) and to
the block end-tag list (`builder.rs:3002`). Nothing else: `search` is
already special, and the block arm already does
`generate_implied_end_tags` + `pop_until_tag`. Expected effect:
`search-element.dat` 8/8, corpus 1967/1973. Regression risk ~nil.

---

## Item 3 — Adoption agency algorithm + foster parenting: **DONE**

**Evidence (probes, all pass).** `audit_a1` classic `<b>1<p>2</b>3</p>`,
`audit_a2` `<b><i></b></i>`, `audit_a3` `<b><p></b></p>`, `audit_a4` Noah's
Ark (4 nested `<b>`), `audit_a5` foster text, `audit_a6` foster `<hr>`,
`audit_a7` foster text-in-row, `audit_a8` nested `<a>` in a `<div>`.
Corpus `adoption01.dat` / `adoption02.dat` pass in full.

**Code.** `reconstruct_afe` (`builder.rs:1127`), `adoption_agency`
(`builder.rs:1206`, outer loop `0..8`), `generate_implied_end_tags`
(`builder.rs:989`), `generate_implied_end_tags_thoroughly`
(`builder.rs:1006`), `close_p_element` (`builder.rs:1021`),
`reset_insertion_mode` (`builder.rs:1461`), `foster_parent_place`
(`builder.rs:561`). Noah's Ark **is** implemented in `afe_push`
(`builder.rs:1047`: counts identical tag+attrs+ns since the last marker,
removes the earliest when the count reaches 3).

**Correction to my first probe (Pluto right):** `audit_a8` — input
`<a href=1><div>one<a href=2>two</div>`. I expected the first `<a>` left
empty with `one` a bare child of the div. Pluto clones the first `<a>`
around `one` (AAA furthest-block rewrite). The corpus proves Pluto right:
`adoption02.dat` case 1 (`<a><div><style></style><address><a>`) expects
exactly that shape — an empty first `<a>`, the div containing a cloned
`<a>` around the earlier content plus the new `<a>`.

No fix needed.

---

## Item 4 — `initial` mode / DOCTYPE → quirks-mode flag: **PARTIAL**

**Evidence (probes).** Pass: `audit_q1` no doctype → Quirks,
`audit_q2` `<!DOCTYPE html>` → NoQuirks, `audit_q3` HTML 4.01
Transitional + system id → LimitedQuirks, `audit_q4` Transitional without
system id → Quirks, `audit_q5` `about:legacy-compat` → NoQuirks,
`audit_q6` `<!DOCTYPE foo>` → Quirks, `audit_q7` XHTML 1.0 Frameset +
system id → LimitedQuirks, `audit_q8` HTML 4.01 Strict without system id
→ NoQuirks (Strict 4.01 public id is not in the spec's quirks list).

**Fail (1 probe — the BOM, see also item 7):**

- `audit_q9_leading_bom_sets_quirks` — input
  `"\u{FEFF}<!DOCTYPE html><p>x"`. Expected: `NoQuirks`. Actual:
  **`Quirks`**. The U+FEFF character token hits "initial" mode's
  "anything else" arm (spec §13.2.6.4.1), which sets quirks — and the
  following DOCTYPE token is then dropped as ignored in "before html"
  mode, so the document also loses its doctype node.

**Code.** Quirks lists implemented: `quirks_public_id` (long lowercase
prefix list + exact matches) and `limited_quirks_public_id` (XHTML 1.0
Frameset/Transitional prefixes). The lists themselves are correct; the
failure is entirely the missing BOM strip (item 7).

**Fix sketch.** Same fix as the BOM bug in item 7 — strip one leading
U+FEFF at the document-parser boundary. No change to the quirks lists.

---

## Item 5 — Foreign content (SVG/MathML) + `<template>`: **PARTIAL**

**Evidence (probes).** Pass: `audit_f1` div inside SVG `foreignObject` is
HTML content, `audit_f2` `<p>` inside SVG `desc` is HTML content,
`audit_f3` `<p>` inside MathML `annotation-xml encoding="text/html"`,
`audit_f5` template with `<tr>` rows, `audit_f6` nested templates,
`audit_f7` template inside a table. Corpus `template.dat` 127/127,
`svg.dat` 8/8, `math.dat` pass.

**Fail (1 probe — the live-DOM template gap):**

- `audit_f8_template_live_dom_gap` — input
  `<template><p>x</p></template>` via production `parse()`. The
  `<template>` element has **no children** in the returned `Dom`; its
  contents are unreachable. Control: `parse_detailed_with_opts` on the
  same input reports `template_contents.len() == 1`.

**Root cause (exact).** Template contents live in the side map
`ParseOutput.template_contents: HashMap<NodeId, NodeId>` (`builder.rs:108`)
— a separate bare Document node, NOT children of the `<template>` element
in the Dom. `parse()` (`lib.rs:1688`) returns only the Dom and drops the
side maps ("the `Dom` shape itself cannot hold" them — `lib.rs:1692-1695`).
**No production caller uses `parse_detailed` or `template_contents`**
(grep across `pluto-browser` + `pluto-js`: zero hits); the live load path
`parse_document_with_base` (`page.rs:1906`) uses `pluto_html::parse`. So in
the live browser, template contents are orphaned unreachable nodes, and
no `template.content` JS API exists (no `content` in `host.rs`/bindings).
Consequence: `template.innerHTML` serializes empty in the live browser.
The corpus passes only because the harness serializes from
`ParseOutput.template_contents` (`tests/html5lib.rs` `serialize_node`
emits a `content` line + children).

**Corrections to my first probes (Pluto right):** `audit_f5` — a
`<template>` before body content sits in **head**, not body, and a `<tr>`
inside template contents stays bare (in-template mode pops to "in table
body" — no `<table>`/`<tbody>` is implied). `audit_f6` — same head
placement. `audit_f7` — an in-table `<template>` inserts directly under
`<table>` with no `<tbody>` between them. All three are spec-correct as
Pluto produces them.

**SVG `<script>` — verified against the live spec, Pluto is right.** My
first probe expected SVG `<script>` content to be raw text. It is not:
WHATWG §13.2.6.5 "foreign content" has **no tokenizer switch** for
`<script>` — the "any other start tag" arm just inserts a foreign
element. The only script rules there are self-closing `<script/>` and the
`</script>` end tag (execute per SVG rules). So
`<svg><script>a<b</script></svg>` tokenizes `a` as text plus a `<b>`
start tag (attribute `script=""`), which is what Pluto produces. No fix.

**Fix sketch (small-to-medium, one builder round).** Two candidate
shapes; the builder should pick one:
  (a) Plumb `ParseOutput` through the load path (`page.rs:1906`) so
  `js_host` can serve `template.content` from the side map, and keep the
  Dom shape unchanged. More plumbing, most spec-faithful.
  (b) Attach template contents as children of the `<template>` element
  in the Dom at parse time (deviates from the DOM's content-fragment
  model, but keeps contents reachable and makes `template.innerHTML`
  work); add a `template.content` getter returning a DocumentFragment
  view over those children. Smaller; needs care that layout/style treat
  template children as inert (they are not rendered).
Either way, add a `template.content` JS binding and a regression test
driving `parse()` (not `parse_detailed`) — the current corpus test cannot
catch this class of bug.

---

## Item 6 — Fragment parsing (§13.4) + serialization (§13.3): **PARTIAL**

### Fragment parsing: DONE

**Evidence (probes, all pass).** `audit_g1` fragment in a `<tr>` context,
`audit_g2` fragment in a `<title>` context keeps RCDATA text,
`audit_g3` fragment in an `<option>` context, `audit_g5` fragment in a
`<colgroup>` context, `audit_g6` fragment in a `<td>` context keeps plain
text, `audit_g4` fragment in a `<table>` context. Fragment support:
`new_fragment`, `parse_fragment_with` (`builder.rs:4846`),
`fragment_mode`, `fragment_detached`.

**Correction to my first probe (Pluto right):** `audit_g4` — a `<tr>`
fragment in a table context is wrapped in an implied `<tbody>`; my
expected tree wrongly omitted it.

### Serialization: PARTIAL — three gaps, code-verified

The serializer is `serialise_node` in
`crates/pluto-browser/src/js_host.rs:801` (no serializer exists in
`pluto-html` itself). All three gaps are in that one function + its
helpers:

1. **NBSP not escaped.** `escape_text` (`js_host.rs:956`) escapes `&` →
   `&amp;`, `<` → `&lt;`, `>` → `&gt;` but NOT U+00A0 → `&nbsp;`.
   §13.3 requires non-breaking spaces to serialize as `&nbsp;`.
   Effect: `innerHTML` round-trips NBSP as a literal U+00A0 byte, which
   re-parses identically in practice but violates the serialization
   algorithm and diverges from every other engine's `innerHTML` output.
2. **Raw-text elements escaped.** Text nodes are escaped unconditionally
   (`js_host.rs:806`), including inside raw-text elements (`script`,
   `style`, `xmp`, `iframe`, `noembed`, `noframes`, `noscript`,
   `plaintext`) where §13.3 requires raw text. Effect: a live
   `<script>a<b</script>` serializes as `<script>a&lt;b</script>`, which
   re-parses as the literal text `a&lt;b` in script-data state — the
   round-trip corrupts script content.
3. **Doctype identifiers dropped.** `NodeKind::Doctype { name, .. }`
   (`js_host.rs:840`) serializes as `<!DOCTYPE name>` only; public and
   system identifiers are dropped although the Dom stores them
   (`create_doctype(name, public_id, system_id)` — see `clone_from`,
   `js_host.rs:861`). §13.3 requires them when present.

**Fix sketch (small, one builder round, all in `js_host.rs`).**
In `escape_text`, append `.replace('\u{a0}', "&nbsp;")` (text only, not
attributes — `escape_attr` calls `escape_text`, so gate it: NBSP escaping
belongs in the text path; check whether `escape_attr` must also emit it —
per §13.3, attribute values serialize NBSP literally, so add the NBSP
replacement in the `NodeKind::Text` arm, not inside `escape_text`).
In `serialise_node`, when recursing into a raw-text element's children,
emit child text unescaped (pass a flag or match the parent tag against
the raw-text set). In the Doctype arm, emit ` PUBLIC "…"` and
` SYSTEM "…"` when the stored ids are non-empty. Add regression tests in
`js_host.rs` `mod tests` (line 3808) — currently no serialization tests
exist there.

---

## Item 7 — Encoding sniffing/prescan + `document.write` reentrancy: **PARTIAL**

### `document.write`: DONE

**Evidence (probes, all pass).** `audit_e2` basic write,
`audit_e3` write with an unclosed tag, `audit_e4` write inside a block.
Wired in `js_host.rs:1418` (active parser → `parser.document_write(text)`;
else the `write_after_parse` fragment path; `js_host.rs:2428` notes a
second write appends another fragment instead of streaming).
`streaming.rs` `Parser::document_write` (line 358) + `DocumentWriter` +
nesting-level guard + `throw-on-dynamic-markup-insertion` exist with tests
(`streaming.rs:1414+`). The streaming `Parser` IS used in the live load
path (`page.rs:890` creates it; feed loop with pause/resume,
`ScriptPaused`, `parser_restarted` hook).

### Encoding: PARTIAL — UTF-8-only by documented design, plus the BOM bug

**Evidence (probes).**

- `audit_e1_bom_at_start` — **FAIL**. Input `"\u{FEFF}<!DOCTYPE html><p>x"`
  via `parse()`. Expected: doctype + `<p>x</p>`. Actual: the U+FEFF
  becomes a text node as the first child of `<body>`, and the doctype is
  dropped (see item 4).
- `audit_e5_streaming_bom_bytes` — **FAIL**. Same input fed as raw
  EF BB BF bytes through `streaming::Parser::feed`. Same stray text node.
- `audit_q9` — **FAIL** (item 4): the BOM also flips the document to
  quirks mode.

**Code (verified by reading).** Live path decodes UTF-8 lossy only —
`String::from_utf8_lossy` on response bodies (`page.rs:1549`, `page.rs:1693`);
streaming `Parser::feed` (`streaming.rs:719`) decodes UTF-8 lossy per
chunk, holding incomplete tails. `meta_charset` detection exists
(`streaming.rs:868`) and surfaces `DomEvent::EncodingIndicator`
(`streaming.rs:84`, `streaming.rs:577-593`); the page load loop handles
the event (`page.rs:1351`): `maybe_restart` (`page.rs:1708`) restarts the
parse once from the buffered prefix **for UTF-8 labels only**
(`utf-8`/`utf8`, `restarted` flag); non-UTF-8 labels are logged once and
parsing continues lossy — documented in `page.rs:56` as "honouring it
needs a real decoder (an encoding crate), which is a documented
follow-up, not done here". **No Content-Type charset handling found**
(no charset passed from headers to `Parser`; `page.rs` charset hits are
only the doc comment and test fixtures). **No BOM stripping found
anywhere** (zero `U+FEFF`/`FEFF` hits in `pluto-html`).

**Real-world weight of the BOM bug:** any UTF-8 page saved with a BOM
(common from Windows editors) currently parses in **quirks mode** with a
stray U+FEFF text node as the first body child. The text node is
zero-width (invisible), but it breaks `:empty`, `firstChild`, and —
through quirks mode — the whole layout mode. This is the most
load-bearing single fix in this audit.

**Fix sketch (small, one builder round).** Strip exactly one leading
U+FEFF at the document-parser boundary: in `parse` /
`parse_detailed_with_opts` (`lib.rs`) before tokenizing, and in
`streaming::Parser::feed` (`streaming.rs:719`) when feeding the first
chunk (track a `first_chunk` flag; the existing incomplete-tail logic
already reassembles a BOM split across chunks, so a split BOM arrives
whole). Do **not** strip in the fragment parser — a BOM mid-document
(via `document.write`) is an ordinary character. Expected effect: `e1`,
`e5`, `q9` pass; BOM'd pages stop landing in quirks mode.
Non-UTF-8 decoding stays a documented follow-up: needs a real decoder
crate (`encoding_rs`), Content-Type charset wired into the `Parser`, and
`maybe_restart` extended past UTF-8 labels — medium, separate round.

---

## Verdict summary

| # | Priority | Verdict | What is missing |
|---|---|---|---|
| 1 | Tokenizer states + char refs | **DONE** | Nothing in the parser. No tokenizer corpus harness (testing gap, below). |
| 2 | In-body + implied ends + AFE | **PARTIAL** | `<search>` missing from the p-closing list and the block end-tag list (2 corpus cases). |
| 3 | AAA + foster parenting | **DONE** | Nothing. Noah's Ark implemented. |
| 4 | Initial mode / quirks flag | **PARTIAL** | Only via the BOM: leading U+FEFF forces quirks + drops the doctype. Quirks lists themselves correct. |
| 5 | Foreign content + template | **PARTIAL** | Template contents unreachable from production `parse()` (orphaned side map); no `template.content` API. Foreign content itself correct. |
| 6 | Fragment + serialization | **PARTIAL** | Fragment parsing done. Serializer: NBSP not escaped, raw-text elements escaped, doctype ids dropped. |
| 7 | Encoding + document.write | **PARTIAL** | `document.write` done. BOM not stripped (parse + streaming). Non-UTF-8 decoding + Content-Type charset are documented follow-ups. |

**Fix priority for the follow-up builder round (load-bearing order):**
1. BOM strip (items 4 + 7) — one bug, three failing probes, flips BOM'd pages out of quirks mode.
2. `<search>` in the two lists (item 2) — two one-word edits, corpus to 1967/1973.
3. Template contents reachable from `parse()` + `template.content` (item 5).
4. Serializer gaps (item 6) — NBSP, raw-text, doctype ids.
5. Tokenizer corpus harness (extra finding A) — run the tokenizer suite, don't guess at conformance.
6. Non-UTF-8 decoding (item 7 remainder) — needs `encoding_rs` + header wiring; separate round.

---

## Extra findings (not in the report's §2 list)

**A. No tokenizer corpus harness.** `tests-data/` has 62 tree-construction
`.dat` files and zero tokenizer files; `tests/` has only `html5lib.rs`.
The 99.6% figure is tree-construction only. The tokenizer states were
verified here by 13 hand-written probes, but the html5lib tokenizer suite
was never run against `tokenizer.rs`. Fix sketch: vendor the tokenizer
`.dat` files the same way the tree files were (2026-11-24, from WPT
`html/syntax/parsing/resources/`) and add a harness test mirroring
`tests/html5lib.rs`. Small-to-medium.

**B. The 6 scripted corpus misses are harness limits, not parser bugs.**
`scripted_adoption01`, `scripted_ark`, `scripted_foster01`,
`scripted_webkit01` (6 cases) need a JS engine (`document.write`,
`getElementById` mutation, `setAttribute`). They can never pass in the
harness. Recorded so a future round doesn't chase them in the parser.

**C. Serialization lives in the wrong crate for testing.** There is no
serializer in `pluto-html`; `innerHTML` serialization is
`pluto-browser`'s `serialise_node` (`js_host.rs:801`). That is why the
three §13.3 gaps have no tests and no corpus coverage. Consider moving
serialization into `pluto-html` (or at least adding the regression tests
in `js_host.rs` `mod tests`, line 3808).

**D. `search` is a second-class element only in those two lists.**
It is already in the special-element set (`builder.rs:1549`), and the
corpus `search-element.dat` is otherwise fully handled (6/8). The fix is
narrowly the two list entries — no broader `<search>` work is needed.

---

## Tree integrity

- Scratch probe file `crates/pluto-html/tests/audit_probe.rs` created,
  run, corrected, re-run, then **deleted**. `tests/` now contains only
  `html5lib.rs` (mtime Nov 24, untouched).
- `find . -path ./target -prune -o -type f -newermt "2026-12-01 09:00:00 UTC" -print`
  returns nothing: no production file was modified. (`~/workspace/pluto`
  is a snapshot copy, not a git checkout, so there is no `git status` to
  show; the mtime check is the verification.)
- Full workspace gate run at the end; log:
  `~/workspace/pluto-archives/run-logs/gate-whatwg-audit-20261130.log`.
  First run stopped at `pluto-browser` lib on one failure,
  `js_host::permissions::tests::persistent_storage_grant_and_round_trip`
  (`Prompt` vs `Denied`, `permissions.rs:632`) — a flake: it passes alone
  (1 passed, 0 failed) and is untouched by this audit (no production code
  was changed). Re-run with `--no-fail-fast`: **1376 passed, 0 failed,
  `GATE_EXIT:0`** — matches the current head's suite count exactly. The
  `html5lib_tree_construction_corpus` test passes in the gate run.
  (The known `pluto-media` clock flake did not appear in either run.)

## Files referenced

- Report audited against: `~/workspace/research_notes/whatwg-html-spec-pluto-20261201-0906/report.md`
- Live spec (verified 2026-12-01): https://html.spec.whatwg.org/multipage/parsing.html
  (§13.2.6.2, §13.2.6.4.1, §13.2.6.4.7, §13.2.6.5)
- Corpus: `~/workspace/pluto/crates/pluto-html/tests-data/` (62 files),
  harness `~/workspace/pluto/crates/pluto-html/tests/html5lib.rs`
- Gate log: `~/workspace/pluto-archives/run-logs/gate-whatwg-audit-20261130.log`
