# Record 117 — CI workflow diff (`.github/workflows/ci.yml`)

**This diff does NOT land via the snapshot push route.** Snapshot pushes
exclude `.github/workflows/` (the API 403s on them), so the record-117
push carries only the test-side changes. Land this diff by a direct
commit to `.github/workflows/ci.yml` on GitHub (web edit or a local
clone + push from Joel's box). Until it lands, CI still runs the old
skipping gate — do not claim CI is covered.

## What it does

- Installs `libvulkan1` + `mesa-vulkan-drivers` (lavapipe, the CPU
  Vulkan driver) + `vulkan-tools` (optional; `vulkaninfo` sanity check)
  in the test job.
- Runs the test job with `VK_ICD_FILENAMES` pinned at lavapipe and
  `PLUTO_REQUIRE_GPU=1`, so the pixel tests render for real and a
  missing adapter fails the job instead of silently skipping.
- Corrects the stale header comment ("Tests are headless (no GPU
  needed); the sandbox has no Vulkan ICDs") that documented the skip.

**Filename check:** Mesa's lavapipe ICD is `lvp_icd.x86_64.json`, NOT
`lavapipe_icd.x86_64.json` — verified against docs.vulkan.org and
multiple Mesa setup guides (2026-12-04). First CI run after landing
is the proof the path is right on the `ubuntu-24.04` runner.

## Diff

```diff
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -1,9 +1,12 @@
 # Pluto CI — test, lint, and docs on every push and pull request.
 #
 # The test job is the same gate used locally: `cargo test --workspace`.
-# Tests are headless (no GPU needed); the sandbox has no Vulkan ICDs
-# and the suite passes there, so it passes on a stock runner too.
+# The pixel tests render for real under a software Vulkan ICD
+# (lavapipe, installed below) with PLUTO_REQUIRE_GPU=1 — a missing
+# adapter fails the tests instead of silently skipping them. That
+# skip hid the record-113 clip-uniform bug until it broke painting
+# on a real machine; the gate must never be green without rendering.
 #
 # System libraries mirror the -dev set the workspace is known to
 # build against (Ubuntu 24.04): if a build error names a missing
 # library, add its -dev package to the apt list below.
@@ -36,10 +39,19 @@ jobs:
             libudev-dev \
             libasound2-dev \
-            libegl1-mesa-dev
+            libegl1-mesa-dev \
+            libvulkan1 \
+            mesa-vulkan-drivers \
+            vulkan-tools
       - name: Cache cargo
         uses: Swatinem/rust-cache@v2
       - name: Run the full test suite
+        env:
+          # Mesa's software Vulkan driver (lavapipe); the filename is
+          # lvp_icd, not lavapipe_icd. Pinning it makes the runner
+          # deterministic — without it the loader would still pick
+          # lavapipe on a headless runner, but only by accident.
+          VK_ICD_FILENAMES: /usr/share/vulkan/icd.d/lvp_icd.x86_64.json
+          PLUTO_REQUIRE_GPU: "1"
         run: cargo test --workspace
```

## Notes

- Only the **test** job changes. The clippy and docs jobs run no
  tests and need no ICD.
- The local gate equivalent is `scripts/run-gate.sh` (record 117,
  shipped in the snapshot push): same two variables, SwiftShader
  instead of lavapipe, auto-detected.
- If the first CI run after landing fails on adapter discovery, the
  first thing to check is the `lvp_icd.x86_64.json` path
  (`vulkaninfo --summary` in a debug step will show what loaded).
