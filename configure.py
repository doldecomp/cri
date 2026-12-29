#!/usr/bin/env python3
"""Generate a single-version Ninja build and objdiff project for CRI."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.split import LIBRARIES, units

VERSIONS = sorted(p.parent.name for p in Path("config").glob("*/config.yml"))
FLAGS = (
    '-nodefaults -proc gekko -align powerpc -enum int -fp hardware '
    '-Cpp_exceptions off -O4,p -inline auto -pragma "cats off" '
    '-pragma "warn_notinlined off" -maxerrors 1 -nosyspath -RTTI off '
    '-fp_contract on -str reuse -sym on -multibyte -i include -DNDEBUG=1 '
    '-sdata 0 -sdata2 0 -str readonly -use_lmw_stmw on'
)


def tool(name, tag):
    suffix = ".exe" if os.name == "nt" else ""
    path = Path("build/tools", name + suffix)
    if name == "compilers":
        path = Path("build/compilers")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as tmp:
            dest = Path(tmp, path.name)
            subprocess.run([sys.executable, "tools/download_tool.py", name, dest,
                            "--tag", tag], check=True)
            if not dest.exists():
                sys.exit(f"Missing {path}")
            dest.replace(path)
    return path.as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--version", choices=VERSIONS, default="GF7E01")
    parser.add_argument("--split-only", action="store_true", help="Skip compiler setup")
    args = parser.parse_args()
    v = args.version
    names = units(v)
    dol = f"orig/{v}/sys/main.dol"
    if not Path(dol).is_file():
        sys.exit(f"Place your extracted {v} DOL at {dol}")
    out = f"build/{v}"
    dtk = tool("dtk", "v1.9.0")
    if args.split_only:
        from tools.split import split
        split(v, dtk)
        return
    objdiff = tool("objdiff-cli", "v3.8.3")
    wrapper = "" if os.name == "nt" else tool("wibo", "1.0.3") + " "
    mwcc = wrapper + tool("compilers", "20251118") + "/GC/2.7/mwcceppc.exe"
    extra = json.loads(Path("config/flags.json").read_text())
    inputs = " ".join(p.as_posix() for p in sorted(Path("config", v).iterdir()) if p.is_file())
    headers = " ".join(p.as_posix() for p in sorted(Path("include").rglob("*.h")))
    inc = f"{out}/include/runtime/asm_sequences.inc"
    flags = f"{FLAGS} -DVERSION_{v} -i {out}/include"
    ninja = [
        f'python = "{sys.executable}"',
        'rule configure',
        f'  command = $python configure.py -v {v}',
        '  generator = 1',
        f'build build.ninja objdiff.json: configure configure.py tools/split.py config/flags.json config/{v}/splits.txt',
        'rule split',
        f'  command = $python -m tools.split {v} {dtk}',
        f'  description = DTK {v}',
        'rule cc',
        f'  command = {mwcc} {flags} $extra -c $in -o $out',
        '  description = MWCC $in',
        'rule report',
        f'  command = {objdiff} report generate -o $out',
        '  description = OBJDIFF $out',
        f'build headers: phony {headers}',
    ]
    projects = []
    targets = []
    objects = []
    for path in names:
        name = path.with_suffix("").as_posix()
        src = f"src/{path.as_posix()}"
        target = f"{out}/obj/{name}.o"
        obj = f"{out}/src/{name}.o"
        Path(obj).parent.mkdir(parents=True, exist_ok=True)
        objects.append(obj)
        targets.append(target)
        ninja += [f"build {obj}: cc {src} | headers {inc}", f"  extra = {extra.get(path.name, '')}"]
        projects.append({
            "name": name, "target_path": target, "base_path": obj,
            "metadata": {"source_path": src, "progress_categories": [path.parts[0]]},
        })
    report = f"{out}/report.json"
    ninja += [
        f"build {inc} {' '.join(targets)}: split {dol} {inputs} tools/split.py tools/generate_asm_sequences.py",
        f"build {report}: report objdiff.json {' '.join(objects + targets)}",
        f"build split: phony {inc}",
        f"build report: phony {report}",
        "default report",
    ]
    project = {
        "custom_make": "ninja", "build_target": True,
        "watch_patterns": ["*.c", "*.h", "*.json", "*.txt", "*.yml"],
        "units": projects,
        "progress_categories": [{"id": k, "name": n} for k, n in LIBRARIES.items()],
    }
    Path("objdiff.json").write_text(json.dumps(project, indent=2) + "\n")
    Path("build.ninja").write_text("\n".join(ninja) + "\n")
    print(f"{v}: configured {len(names)} units. Run ninja to build {report}.")


if __name__ == "__main__":
    main()
