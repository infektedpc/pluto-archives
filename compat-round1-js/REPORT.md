# Pluto Record 72 — Round Report

**Date:** 2026-11-30 (MST)
**Pushed head (unchanged):** `de4d4a05` (record 71, suite 1333)
**This round:** uncommitted, **not pushed**. Tree state: `~/workspace/pluto/`, no local git repo.
**Scope:** shell-UI round only. The JS round is **paused** — no changes to `page.rs` / `renderer.rs`
JS-gap work, the scratch `compat_js_probe` test in `renderer.rs` is untouched, and the
duplicate Google stylesheet fetch, grid/flex, and Google search results were not touched.
**Verification basis:** sandbox only — **never on-box proof** (see §8: the live render
check is blocked in this sandbox by a proven environment limitation, not by a Pluto bug).

---

## 0. The constant list (Joel asked for exact hex — this is the lock-in)

One place names the palette entries Pluto uses:
`crates/pluto-browser/src/shell_theme.rs` (new, 72 lines). No hardcoded hex lives
there — every colour is read from the theme at the point of use, so a user accent
override or a light theme flows through. The exact dark-default hex values below are
**records from the pinned libcosmic palette** (`cosmic-theme/src/model/dark.ron`,
rev `ecc5fe4`), documentation, not values in code.

| Constant / source | Value (dark default) | Drives |
|---|---|---|
| `shell_theme::white` = palette `neutral_10` | `#FFFFFF` | "+" plus glyph (idle), bookmarks-bar delete/edit/add controls (idle), tab favicon fallback letter |
| `shell_theme::accent` = theme accent, `accent_blue` by default | `#63D0DF` | Hover colour of **every** shell icon: nav icons, plus glyph, bookmarks-bar controls, folder chip, flyout "×", DevTools "×" |
| Theme `component.base` (dark grey base) | `#2E2E2E` (= palette `neutral_3`) | Shell/background surfaces (unchanged — already the theme value) |
| Theme `component.hover` | `#434343` | Hover surfaces (unchanged — theme shade doing its proper job) |
| Theme `component.divider` / `on` | `#C0C0C0` | Dividers, inherited theme text (unchanged) |
| `address_glow::GLOW_BLUE` (`address_glow.rs:85`) | `#2F7BFF` | **Address-bar glow only.** NOT the icon hover colour. See the conflict below. |
| `address_glow::GLOW_BRIGHT` / `GLOW_HEAD` | `#8FC6FF` / `#E3F1FF` | Glow gradient companions only (glow-internal, unchanged) |
| Glow track | `rgba(120,165,255,0.16)` | Glow-internal (unchanged) |

### ⚠️ UNRESOLVED CONFLICT — for Joel to decide (do not resolve in code)

**The glow blue `#2F7BFF` is NOT the libcosmic accent `#63D0DF`.** Icons now hover
`#63D0DF` while the address-bar glow traces `#2F7BFF`. This is pinned by the test
`glow_blue_differs_from_theme_accent_known_conflict` (`lib.rs:8052`), which asserts
the two differ — it will fail loudly if either side is changed silently, so the
decision cannot drift unnoticed. Joel's choice:

- **(a)** the glow moves to the theme accent `#63D0DF`, or
- **(b)** the accent is overridden to `#2F7BFF`.

Until Joel picks one, the glow stays `#2F7BFF` exactly as before and the icons stay on
the theme accent. The conditional glow test (§8) used the libcosmic accent `#63D0DF`
as its trial hover blue, per the correction.

---

## 1. Favicon — nothing existed, nothing removed

Coordinator-verified before this round and re-confirmed here: zero `"favicon"` mentions
in the pushed record 70 (`ac0f4595`) and record 71 (`de4d4a05`) diffs; record 71's only
black-square text is `ARCHITECTURE.md` documentation saying no code defect was found.
The only favicon code in the tree is legitimate and untouched:

- the bookmark-dialog picker (the favicon icon left of the Name field opens the picker),
- tab favicon / initial-letter rendering (`favicon_element`, `lib.rs:3518`).

No favicon fix existed, so none was removed. (The favicon fallback letter is now
explicit white per the scheme — §6 — but that is a colour, not a favicon change.)

---

## 2. Three fixes verified passing — do not regress

Re-verified in the current tree (4 targeted tests, all pass; also covered by the full
suite in §9):

| Fix | Test | Location |
|---|---|---|
| Double logo (background shorthand kept position/repeat) | `background_shorthand_keeps_position_and_repeat` | `pluto-layout` |
| Whitespace (inline whitespace = one space, not nothing) | `inter_inline_whitespace_is_one_space_not_nothing` | `pluto-layout` |
| Glow frame (bounds expand past the ring) | `glow_frame_bounds_expands_past_the_ring` | `pluto-browser` / `address_glow.rs` |
| Broker per-chunk progress | `broker_handle_fetch_with_progress_reports_per_chunk` | `pluto-browser` / `broker.rs` |

---

## 3. White "+" on the add-tab button

**The chip:** pinned at the bottom of the left tab rail, 32 px (`TAB_CHIP`), intentional
and correct — it is not a bug. What was wrong was only the glyph: a solid black square
with no visible plus.

**Root cause (verified in the pinned libcosmic source, rev `ecc5fe4`):**
`plus_chip` rendered `widget::text("+")` with no explicit colour inside
`widget::button::custom(...).class(cosmic::theme::Button::Transparent)`.
`TRANSPARENT_COMPONENT` (`libcosmic/src/theme/mod.rs:32`) is all
`CosmicColor::new(0,0,0,0)`, and `Button::Transparent` sets the button's text colour
from it — so the "+" inherited a transparent/black text colour and vanished against
the dark chip background (`tab_chip_style`, `component.base`).

**Fix (`crates/pluto-browser/src/lib.rs`):**
- `plus_chip` (`lib.rs:2300`) now gives the glyph an explicit colour via
  `.class(cosmic::theme::Text::Color(...))` — note: `.color()` does **not** compile on
  this pin (`Text::Custom` is a fn pointer, so `From<StyleFn>` is unimplemented for
  `cosmic::theme::Text`; `Text::Color` is the working equivalent). Explicit text colour
  wins over the button style (iced_core `text.rs:883`:
  `appearance.color.unwrap_or(style.text_color)`), so the glyph colour is resolved in
  the app, not in the button style.
- Hover state is tracked in the app: `plus_hovered: bool` field (`lib.rs:786`),
  `Message::PlusHovered(bool)` (`lib.rs:1070`), update arm (`lib.rs:7004`), wrapped in
  `mouse_area` with `on_enter` / `on_exit` (`lib.rs:2315-2316`).
- Colour resolved by `shell_theme::plus_glyph_color` (`shell_theme.rs`): white idle
  (`neutral_10` `#FFFFFF`), theme accent (`#63D0DF`) on hover.
- Chip size, position, and rail layout unchanged.

**Test:** `plus_glyph_color_is_white_idle_and_accent_hovered` (`lib.rs:8066`) —
pins white idle / accent hovered against the dark theme. Passes.

**Render evidence:** blocked — see §8. The glyph colour is pinned by the unit test
and by the mechanism note above (explicit colour beats the transparent button style);
no screenshot could be produced in this sandbox.

---

## 4. All shell icons go accent on hover

**The blue:** the theme accent, `accent_blue` `#63D0DF` by default (via
`theme.cosmic().accent_color()`), **not** `#2F7BFF`. Per Joel's correction
("adhere to libcosmic colours"), no `#2f7bff`, `#ffffff`, or any new hex is hardcoded
as a Pluto constant for shell chrome. The glow keeps its own `#2F7BFF` (§0 conflict).

**Mechanism:** bundled icons are `.symbolic(true)` SVGs, so their colour follows the
button style's icon/text colour. New style `icon_button_style()` (`lib.rs:4153`)
delegates to `Button::Icon` and returns the theme accent for icon/text colour when
the button status is Hovered, preserving idle colours exactly. Two sibling styles
were added for text buttons (§5): `accent_hover_button_style(base, selected)`
(`lib.rs:4203`, small-button look, accent hover) and `bookmarks_bar_control_style(base,
selected)` (`lib.rs:4269`, white idle, accent hovered/pressed). The shared
`small_button_style` helper (`lib.rs:4092`) is **untouched**. No icon changed size,
position, spacing, or layout.

**Icons changed (all in `crates/pluto-browser/src/lib.rs`, `.class(icon_button_style())`):**

| Icon | File / SVG | `.class(...)` line |
|---|---|---|
| Bookmark star, filled (bookmarked state) | `assets/icons/star-filled-symbolic.svg` | 7603 |
| Bookmark star (unbookmarked) | `assets/icons/star-symbolic.svg` | 7608 |
| Go (trailing icon inside the address bar) | `assets/icons/go-symbolic.svg` | 7621 |
| Back | `assets/icons/go-previous-symbolic.svg` | 7627 |
| Forward | `assets/icons/go-next-symbolic.svg` | 7633 |
| Reload | `assets/icons/view-refresh-symbolic.svg` | 7639 |
| Home | `assets/icons/go-home-symbolic.svg` | 7645 |
| Hamburger menu | `assets/icons/open-menu-symbolic.svg` | 7701 |

**Also recolored via the sibling styles (accent on hover):**
folder icon in bookmark chips (`lib.rs:1972`, `accent_hover_button_style` on the chip
button — idle as-is per the general rule, **not** white-based), flyout "×"
(`lib.rs:2347`), DevTools "×" (`lib.rs:3456`).

**Left alone, deliberately:**
- Bookmark-dialog title star (`lib.rs:~2495`) — standalone `widget::icon`, decorative,
  no hover target.
- Dialog favicon button — an image/initial, not an icon.
- Tab favicon images — site images, not recolorable icons.
- Tags chevron "▾" and the non-folder bookmark-chip button — no hover target / not
  in the brief.

**The `#232323` SVG fills — tested, inert, removed anyway:**
The bundled icon SVGs hardcoded `fill="#232323"` (folder, pencil, star in `lib.rs`;
all 8 files in `crates/pluto-browser/assets/icons/`). Verified in iced_core
(`svg.rs`): `Svg.color` repaints "the whole Svg … ignoring any intrinsic colors",
and the `Svg` widget always supplies a colour for symbolic icons (button `icon_color`
or renderer fallback, `iced/widget/src/svg.rs:333`). So the `#232323` fills were
**inert** — they did not block recolouring — but per the lock-in no per-icon hex may
remain in the source: all fills are now `currentColor` (the clip-path `<rect
fill="white"/>` mask in the icons was left untouched — it is a mask, not a colour).
Test `bundled_nav_icons_are_valid_single_color_svgs` (`lib.rs:7932`) now asserts
`currentColor`, covers the inline SVG consts, and asserts no `#` remains. **Zero
`#232323` remains in the crate** (the only mention is a comment in the test itself).

**Style tests (all pass):**
- `icon_button_style_hover_is_theme_accent_idle_is_icon` (`lib.rs:8093`) — hovered
  yields theme accent, idle yields the previous icon colour.
- `accent_hover_button_style_hover_is_accent_idle_matches_small_button_style`
  (`lib.rs:8130`) — hovered is accent, idle matches the untouched `small_button_style`.

---

## 5. Bookmarks-bar delete / edit / add — white base, accent hover

The three controls use their **own** style, `bookmarks_bar_control_style`
(`lib.rs:4269`): white idle (`neutral_10` `#FFFFFF`), theme accent hovered/pressed,
disabled delegates to the base. The shared `small_button_style` was **not** changed
globally — that would have recoloured every small text button in the app.

| Control | What it is | Line |
|---|---|---|
| DELETE | Edit-mode "×" on every bookmark/folder chip (`bookmarks_edit_mode` branch) | `lib.rs:1964` |
| EDIT | Pencil toggle at the bar's far right | `lib.rs:1897` |
| ADD | "Add bookmark" (context menu, `Message::BarAddBookmark`) | `lib.rs:2009` |
| ADD | "Add bookmark here" (context menu, `Message::BarAddBookmarkHere`) | `lib.rs:2055` |

Note: there is **no add icon on the bar** — the add control is a text menu item, so
the same white-base / accent-hover treatment was applied to it as rendered.
Function and position of all three are unchanged. The folder icon (§4) follows the
general icon-hover rule, not this white-base rule.

**Test:** `bookmarks_bar_control_style_is_white_idle_accent_hovered` (`lib.rs:8166`)
— white idle, accent hovered. Passes.

---

## 6. Theme trio codified + whole-shell colour audit

**Codified** in `shell_theme.rs` (§0): dark grey base (`component.base` `#2E2E2E`),
white (`neutral_10` `#FFFFFF`), light blue accent (theme accent `#63D0DF`). The only
colours that changed are the ones in the confirmed items above, now expressed through
those named theme entries. No page content was recoloured; no general palette
redesign.

**Audit method:** grepped `crates/pluto-browser/src` (especially `lib.rs` and the
panel/dialog/settings/DevTools code) for hard-coded `Color` / `rgb` / hex values and
for style functions that set their own colours; classified each as (a) already
on-palette, (b) replaced with a named theme default, or (c) deliberately kept.

**Changed (b):**
- `shell_theme.rs` (new) — the single naming place.
- Plus glyph, nav icons, bookmarks-bar trio, folder chip, flyout/DevTools "×" (§§3–5).
- Tab favicon fallback letter (`favicon_element`, `lib.rs:3518`) — was bare
  `widget::text(letter)` inheriting theme text (`#C0C0C0`); now explicit scheme white.
- SVG fills `#232323` → `currentColor` (§4).

**Checked and left alone (a) — theme shades doing their proper job:**
- `component.base` / `component.hover` / `component.divider` everywhere — the theme's
  own neutral-grey family for surfaces, hover surfaces, borders/dividers.
- `theme.cosmic().accent_color()` uses, all kept (they already *are* the theme accent):
  DevTools waterfall wait style (`lib.rs:4050`), waterfall body style (`lib.rs:4059`,
  accent at 45% alpha), active tab border (`tab_chip_style`, `lib.rs:4423`, 2 px).
- The two `SmallButtonBase::Suggested` Save buttons (folder dialog `lib.rs:2154`,
  bookmark dialog `lib.rs:2640`) already render in the theme accent — no restyle needed.
- Settings page, menus, dialogs, DevTools panels, status bar — all use theme-derived
  styles only; no hard-coded colours found in them.
- No `.color(` calls existed in `lib.rs` before this round; no hard-coded
  `Color::from_rgb` / `from_rgba` / `WHITE` / `BLACK` remains in `lib.rs` now.

**Deliberately kept (c) — semantic or out-of-scope colours:**
- `#ff0000` occurrences are page-CSS data / test fixtures only (`js_host.rs:4157`,
  `lib.rs:9180` matched-decl test, `renderer.rs` tests) — page content, not chrome.
- Black shadow colours — shadows, not accents.
- Error/crash page `#ffffff` backgrounds (`page.rs:2231`, `page.rs:2260`) — page content
  rendered through the page pipeline, out of scope.
- Glow colours in `address_glow.rs` — glow-internal, unchanged by design (§0).
- `small_text_input_style` (`lib.rs:4334`, address bar) — grey hover kept pending the
  conditional test verdict (§8); the bar goes from its darker idle grey to a light
  grey on hover, blue glow only while loading.

**Test pinning the scheme:** `shell_scheme_values` (`lib.rs:7992`) pins the dark
values (base `#2E2E2E`, hover `#434343`, divider `#C0C0C0`, on `#C0C0C0`, accent
`#63D0DF`, white `#FFFFFF`, accent_text `#63D0DF`) and prints them with `--nocapture`.
Note: inherited theme text (`on`) is `#C0C0C0`, not white — explicit white is a real
change from it, which is why the white items are called out individually above.

---

## 7. Files changed (uncommitted)

- `crates/pluto-browser/src/shell_theme.rs` — **new** (72 lines).
- `crates/pluto-browser/src/lib.rs` — plus state + styles + applications + 7 new/updated
  tests (see §9). `address_glow.rs`, `page.rs`, `renderer.rs` untouched.
- `crates/pluto-browser/assets/icons/*.svg` (8 files) + `assets/icons/README.md` —
  fills → `currentColor`, wording updated.
- No other crate touched. No `pluto-html` change (the one `clippy::collapsible_match`
  warning at `crates/pluto-html/src/lib.rs:992` is pre-existing — see §9).

---

## 8. Conditional address-bar glow test — INCONCLUSIVE, grey-hover kept

**The question (Joel):** does an accent-blue address-bar hover interfere with the
`#2F7BFF` glow animation? If yes → keep dark-grey → light-grey hover, blue glow only
while loading. If no → the address bar goes blue on hover too.

**What was attempted (sandbox, Xvfb):**
Xvfb is up on `:99` (1024×768). `python-xlib 0.33` is installed (via pip to
`~/.local/lib/python3.12/site-packages`; scripts must add that path to `sys.path`).
`xdpyinfo` is not installed; the display was probed with python-xlib.
Isolated run HOME: `/tmp/pluto-xvfb-home`, seeded with
`~/.config/pluto/bookmarks.json` (one bookmark + one test folder, so edit mode and the
context menu have something to show). Driver scripts in `/tmp/pluto-xvfb/`
(`xvfb_driver.py`, `xlib_util.py`) — warp/click/rclick via python-xlib xtest,
screenshots to `shots/`.
The sandbox lacked `libxkbcommon-x11.so` (the app panicked in `xkbcommon-dl`):
Ubuntu mantic `libxkbcommon-x11-0_1.6.0-1build1_amd64.deb` was fetched from
`archive.ubuntu.com` and extracted to `/tmp/pluto-xvfb/libs/`, plus a
`libxkbcommon-x11.so` symlink (dlopen wants the unversioned name) and
`libxcb-xkb1_1.15-1ubuntu2_amd64.deb` (its `libxcb-xkb.so.1` dep).
`apt-get update` hung (killed); do not retry apt.

**The blocker — proven in code, not guessed:**
With the libs fixed, the app fails at softbuffer surface creation:
`Visual 0x40 does not use softbuffer's pixel format and is unsupported` (Xvfb depth 24).
Root-cause chain, each link verified in source:

1. libcosmic's `Settings::default()` sets `transparent: true`
   (`libcosmic/src/app/settings.rs:112`), and `app/mod.rs:88` passes it to the window
   settings. Every libcosmic app requests a transparent window. There is no env-var
   override for it (only `COSMIC_SCALE` / `COSMIC_SINGLE_INSTANCE` /
   `DESKTOP_STARTUP_ID` are read), and the field is `pub(crate)` with no public
   setter — it cannot be flipped without changing shipped code, which is not done
   for a test.
2. winit-x11 (`winit-x11/src/window.rs:544-548`) picks, for a transparent window,
   "a suitable visual, true color with 32 bits of depth". The window got visual
   `0x40` — verified via python-xlib to be a **depth-32** TrueColor visual.
3. softbuffer 0.4.1 (cosmic fork, `c2b2c19`) only accepts depth-24 visuals
   (`src/x11.rs:267`, `supported_visuals` at `src/x11.rs:881+` requires depth 24,
   32 bpp, standard RGB masks) — so surface creation panics.
4. Xvfb always offers 32-bit visuals: tried depth 24 (`-pixdepths 24` — no effect),
   depth 32 (server won't start: "Couldn't add screen 0"), and depth 16 (depth-24
   visuals vanished, depth-32 visuals persist — 20 of them). No Xvfb flag removes them.
5. No other display server exists in the sandbox: no Xorg, Xephyr, Weston, cage,
   labwc, sway, or Xwayland. The wayland-compositor keeper project is source only,
   not a runnable headless compositor.

**This is a sandbox limitation, not a Pluto bug:** on Joel's machine Pluto runs under
Wayland (Plasma 6), where softbuffer uses its Wayland backend and the transparent
window works fine. The same failure would hit any libcosmic app under Xvfb.

**Verdict — INCONCLUSIVE, per the brief's fallback rule:**
No mid-load glow frame could be captured, with or without a hover, in either the
grey-hover or the accent-trial build — so no interference evidence exists either way.
The trial accent edit to `small_text_input_style` was **never applied** (there was no
render to test it against, and applying it unproven would violate the rule).
**Kept: the grey-hover spec** — address bar hover stays dark grey → light grey, blue
glow only while loading. The glow animation itself is unchanged and keeps working
exactly as before (its unit tests pass; on-box proof is Joel's).
The black `shots/A_idle.png` left by the failed runs was deleted — it was a blank
failed-run artifact, not evidence. **No screenshots exist for this round; none are
claimed.** The hover/plus verification rests on the style-function unit tests (§§3–5)
plus the code-level mechanism proofs cited there (iced `Svg.color` repaint, explicit
text colour beating the transparent button style).

**Geometry that was ready to verify (for the on-box / future run):** window 1024×768;
nav icons 32 px; address bar x≈168–936, star ≈944–976, hamburger ≈984–1016, nav
centre y≈24; bookmarks bar y≈48–78, pencil x≈1000, y≈63; plus chip centre (20, 748).
Hover checks: idle icons near-white, hovered icon pixels accent `#63D0DF`; plus white
idle / accent hovered; edit-mode "×" + pencil white (click pencil first — needs the
seeded bookmark/folder); context-menu "Add bookmark" white text (right-click the bar);
folder icon accent on hover (hover **before** entering edit mode — in edit mode chips
are not buttons).

---

## 9. Full suite + clippy

`cargo test --workspace --no-fail-fast`, 2026-11-30/12-01 (log saved alongside this
report as `full-suite-record72.log`). **Total: 1349 passed, 1 failed, 8 ignored** (exit 101, solely from the one
failure below). Record 71's suite was 1333; the browser lib reconciles exactly as
312 (record-71 baseline) + 7 new tests in this round − 2 scratch probes gone
(see below) = 317.

| Crate / target | Result |
|---|---|
| `pluto-browser` lib | **317 passed, 0 failed** (158.39 s) |
| `pluto-browser` main | 0 passed |
| `renderer_process_spawn` (integration) | 7 passed |
| `pluto` main | 0 passed |
| `pluto-cli-core` | 8 passed |
| `pluto-css` | 53 passed |
| `pluto-html` lib | 90 passed |
| `html5lib` (integration) | 1 passed |
| `pluto-ipc` | 31 passed |
| `pluto-js` | 229 passed |
| `pluto-layout` | 196 passed, 8 ignored |
| `pluto-media` | 34 passed, **1 failed** (see below) |
| `pluto-net` | 254 passed |
| `pluto-paint` | 129 passed |
| Doc-tests (10 sections) | 0 passed each |

**The one failure — pre-existing timing flake, NOT this round:**
`pluto-media` `sink::tests::clock_is_anchored_not_tick_counted`
(`crates/pluto-media/src/sink.rs:662`, "clock follows wall time, got 62.837301 ms").
It failed in **both** full-workspace runs this session and **passes alone**
(`cargo test -p pluto-media --lib sink::tests::clock_is_anchored_not_tick_counted`,
0.05 s, ok). It is a wall-clock-tolerance test run under a loaded 1.5-CPU sandbox;
`pluto-media` was never touched in this round (only `pluto-browser` was).

**⚠️ Scratch-probe discrepancy — read this before trusting the old summary:**
The brief/summary said two paused-JS-round scratch probes lived in `renderer.rs`
(`yahoo_rc_dom_probe`, `compat_js_probe`) and that the full run failed on the Yahoo
one via a HOME-env race. **As of this writing neither test exists anywhere in the
tree** (`grep -rn` over `crates/` finds nothing; no `SCRATCH PROBE` / `DELETE BEFORE
THE GATE` marker remains). `renderer.rs` was last modified Dec 1 03:11 UTC
(Nov 30 20:11 MST) — after the lib-only run that reported the Yahoo failure
(~19:20 MST). No `renderer.rs` edit was made in this round after compaction (this
round's only file writes were `REPORT.md` and deleting the black `A_idle.png`), so
this round did not delete them; who/what removed them at ~20:11 MST is not
established from the evidence available here. Consequence: there is **no probe
failure to report** in this run — `pluto-browser` lib is 317/0 — and the old
"HOME race" story is superseded. If the JS round resumes and expects those probes,
they need to be re-created (they belonged to the paused round, not this one).

**Clippy:** `cargo clippy --workspace --all-targets` — **exit 0, zero errors, zero new
warnings.** The only warning in the whole workspace is the pre-existing
`pluto-html` `clippy::collapsible_match` at `crates/pluto-html/src/lib.rs:992`
(shown once for lib and once duplicated for lib test) — not mine, not fixed, since
the JS-round tree is paused. Log: `clippy-record72.log` alongside this report.

**New/updated tests in this round (7):** `bundled_nav_icons_are_valid_single_color_svgs`
(7932), `shell_scheme_values` (7992), `glow_blue_differs_from_theme_accent_known_conflict`
(8052), `plus_glyph_color_is_white_idle_and_accent_hovered` (8066),
`icon_button_style_hover_is_theme_accent_idle_is_icon` (8093),
`accent_hover_button_style_hover_is_accent_idle_matches_small_button_style` (8130),
`bookmarks_bar_control_style_is_white_idle_accent_hovered` (8166). All 7 pass in
the full run.

---

## 10. Push-readiness

**Push-ready (with one noted exception):** both gates are now closed — suite
1349 passed / 1 failed (the pre-existing `pluto-media` clock flake, unrelated to
this round, passes alone) and clippy exit 0 with zero new warnings. The tree
contains only this round's shell-UI work (plus the pre-existing unpushed JS-gap
tests from the paused round, which were already in-tree), no commit/push was made,
and the pushed head remains `de4d4a05`. The two caveats for the push note are:
(1) the glow-vs-accent conflict (§0) is unresolved by design — Joel decides;
(2) the two JS-round scratch probes are gone from the tree (§9) — if the JS round
expects them back, they need re-creating.

**What the push would contain when Joel approves:** record 72 — `shell_theme.rs`
(new), `lib.rs` (plus white/accent, icon accent-hover, bookmarks-bar trio, theme
trio, 7 tests), 8 icon SVGs + README (fills → `currentColor`). No favicon removal
(none existed), no theme-base change, no glow change, no JS-round work.
