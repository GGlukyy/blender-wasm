#!/usr/bin/env python3
"""L7: exact source of a linked build -> <out>/source.json {"blender": {sha256, fork, port, libs}}.
source_stamp.py <cmake build dir> <out dir>   (called at the end of .link53.sh; .deploy_public.sh copies the entry to demo/public)
fork = commit of ./blender, port = commit of this repo ("-dirty" = uncommitted files that go into the wasm), libs = external static libraries in the
link command (scripts/package_licenses.py needs a licence text for every one of them)."""
import hashlib, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WASM_SRC = ["demo/localdir_backend.cpp", "demo/provider_backend.cpp", "demo/web_stubs.cpp", "demo/localdir_lib.js", "demo/provider-fs.js",
            "scripts/.link53.sh", "cmake"] + [f"scripts/{f}" for f in sorted(os.listdir(f"{ROOT}/scripts")) if re.match(r"build_.*\.sh$|dep_common\.sh$", f)]


def git(repo, *a): return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout.strip()


def commit(repo, paths=()):
    return git(repo, "rev-parse", "HEAD") + ("-dirty" if git(repo, "status", "--porcelain", "--untracked-files=no", "--", *paths) else "")


def libs(build):
    cmds = subprocess.run(["ninja", "-C", build, "-t", "commands", "blender"], capture_output=True, text=True, check=True).stdout.splitlines()
    link = [c for c in cmds if "-o bin/blender.js" in c][-1]
    names = {re.sub(r"^(libtint)_.*|^(libabsl)_.*", lambda m: (m[1] or m[2]) + "_*.a", os.path.basename(w)) for w in link.split() if w.endswith(".a") and not w.startswith("lib/")}
    # added to the command by .link53.sh, not in Blender's own link line
    extra = [l for l in ("libtiff.a", "libsqlite3.a", "libbz2.a", "libnumpy_static.a") if os.path.exists(f"{ROOT}/wasm-sysroot/lib/{l}")]
    # CMake targets of Blender with their own licence (extern/, Cycles, Mantaflow)
    own = {os.path.basename(w) for w in link.split() if re.match(r"lib/lib(extern_\w+|cycles_\w+)\.a$", w)}
    return sorted(names | set(extra) | {re.sub(r"^libcycles_.*", "libcycles_*.a", n) for n in own})


if __name__ == "__main__":
    build, out = sys.argv[1:3]
    sha = hashlib.sha256(open(f"{out}/blender.wasm.zst", "rb").read()).hexdigest()
    e = {"sha256": sha, "fork": commit(f"{ROOT}/blender"), "port": commit(ROOT, WASM_SRC), "libs": libs(build)}
    json.dump({"blender": e}, open(f"{out}/source.json", "w"), indent=1)
    print("source.json:", e["fork"], e["port"], len(e["libs"]), "libs")
