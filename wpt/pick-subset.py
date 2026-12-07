#!/usr/bin/env python3
"""Flatten MANIFEST.json testharness entries and pick the record-126 subset.

Manifest shape: items.testharness is a nested dict; a leaf is
[sha1, [[url_or_None, metadata], ...]] where url None means the file
itself is the test URL. We keep only plain-file, no-testdriver,
normal-timeout, same-origin .html tests.
"""
import json
from collections import Counter

m = json.load(open("/home/hatch/workspace/wpt/MANIFEST.json"))
th = m["items"]["testharness"]

def walk(node, prefix, out):
    for key, val in node.items():
        path = f"{prefix}/{key}" if prefix else key
        if isinstance(val, list):
            out.append((path, val))
        else:
            walk(val, path, out)

flat = []
walk(th, "", flat)
print("total testharness files:", len(flat))

def variants(entry):
    return entry[1:]  # entry is [sha1, variant, variant, ...]

def keep(path, entry):
    if not path.endswith(".html"):
        return False
    if ".any." in path:
        return False  # needs wptserve variant generation
    if "manual" in path or "crashtests" in path:
        return False
    if "/support/" in path or path.startswith("support/"):
        return False
    if "-ref." in path:
        return False
    vs = variants(entry)
    # only the plain file itself, no query-string variants
    if len(vs) != 1 or vs[0][0] is not None:
        return False
    meta = vs[0][1] or {}
    if meta.get("testdriver"):
        return False  # needs testdriver automation Pluto lacks
    if meta.get("timeout") == "long":
        return False  # keep the first run bounded
    if "https" in path.split("/"):
        return False
    return True

kept = [(p, e) for (p, e) in flat if keep(p, e)]
print("kept after filters:", len(kept))
c = Counter(p.split("/")[0] for p, _ in kept)
for d, n in sorted(c.items(), key=lambda x: -x[1]):
    print(f"  {d}: {n}")

# Subset: dom/ + html/ + css/ (DOM basics, HTML parsing, CSS per the brief).
# Cap per directory so one area can't dominate the run.
subset = []
per_dir_cap = {"dom": 100, "html": 100, "css": 100}
counts = Counter()
for p, _ in sorted(kept):
    top = p.split("/")[0]
    if top in per_dir_cap and counts[top] < per_dir_cap[top]:
        subset.append(p)
        counts[top] += 1
print("subset size:", len(subset), dict(counts))
with open("/home/hatch/workspace/pluto-archives/wpt/subset-record126.txt", "w") as f:
    f.write("\n".join(subset) + "\n")
print("wrote subset-record126.txt")
