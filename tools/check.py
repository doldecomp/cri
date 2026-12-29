"""Check library boundaries and sequence metadata without a game dump."""
import json
import re
import subprocess
from pathlib import Path

from tools.split import units


def check(version):
    root = Path("config", version)
    names = units(version)
    config = (root / "config.yml").read_text()
    assert re.search(r"^hash: [0-9a-f]{40}$", config, re.M)
    for key, value in {"object": "sys/main.dol", "object_base": f"orig/{version}",
                       "symbols": f"{root.as_posix()}/symbols.txt",
                       "splits": f"{root.as_posix()}/splits.txt"}.items():
        assert f"{key}: {value}" in config.splitlines(), (version, key)

    # Check every macro against both its parent function and its split.
    ranges = {}
    last = {}
    for block in (root / "splits.txt").read_text().strip().split("\n\n")[1:]:
        name = Path(block.split(":", 1)[0]).with_suffix(".s").as_posix()
        for section, start, end in re.findall(r"(\S+)\s+start:(\w+) end:(\w+)", block):
            start, end = int(start, 16), int(end, 16)
            assert last.get(section, 0) <= start < end, (version, name, section)
            last[section] = end
            if section == ".text":
                ranges[name] = (start, end)
    symbols = (root / "symbols.txt").read_text()
    functions = {name: (int(addr, 16), int(size, 16)) for name, addr, size in
                 re.findall(r"^(\S+) = \.text:(\w+); // type:function size:(\w+)", symbols, re.M)}
    seq = json.loads((root / "asm_sequences.json").read_text())
    assert seq["version"] == version
    for entry in seq["functions"]:
        func = entry.get("function", entry["name"])
        start, end = ranges[entry["assembly"]]
        addr, size = functions[func]
        offset = int(entry["address"], 16)
        assert start <= addr <= offset < offset + int(entry["size"], 16) <= addr + size <= end, func
    for path in names:
        assert (Path("src") / path).is_file(), path
    print(f"{version}: {len(names)} units, {len(seq['functions'])} assembly sequences")


def main():
    for config in sorted(Path("config").glob("*/config.yml")):
        check(config.parent.name)
    for path in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
        if path:
            file = Path(path)
            assert file.parts[0] not in {"orig", "build"}, file
            assert not file.is_symlink(), file
            assert file.suffix.lower() not in {
                ".dol", ".elf", ".iso", ".rvz", ".gcm", ".rel", ".o", ".s", ".asm", ".inc"
            }, file
            file.read_text(encoding="utf-8")


if __name__ == "__main__":
    main()
