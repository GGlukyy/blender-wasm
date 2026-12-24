#!/usr/bin/env python3
"""Drops the entries of the shader seed that nothing uses any more (old versions of changed shaders).
The dev server writes every used key to out/wgsl_hits.txt (demo/vite.config.js). Delete that file after the last build, run the seed scripts and the
full regress in both modes, then: scripts/wgsl_prune.py [--write]. A dropped shader that somebody needs is translated live (0.1-0.6 s)."""
import json, os, shutil, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); P = os.path.join(R, "demo/public/wgsl-cache.json")
hits = set(open(os.path.join(R, "out/wgsl_hits.txt")).read().split()); old = json.load(open(P))
new = [e for e in old if e[0] in hits]; size = lambda l: len(json.dumps(l)) / 1e6
print("%d of %d shaders used, %.1f of %.1f MB" % (len(new), len(old), size(new), size(old)))
if "--write" in sys.argv:
    if len(new) < 250: sys.exit("too few, is out/wgsl_hits.txt complete?")
    shutil.copy(P, os.path.join(R, "out/wgsl-cache-before-prune.json")); json.dump(new, open(P + ".tmp", "w")); os.replace(P + ".tmp", P); shutil.copy(P, os.path.join(R, "web/wgsl-cache.json")); print("written")
