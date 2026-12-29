# CRI ADX and Sofdec for GameCube

[![Check](https://github.com/doldecomp/cri/actions/workflows/check.yml/badge.svg)](https://github.com/doldecomp/cri/actions/workflows/check.yml)

A matching decompilation of CRI's ADX audio and Sofdec video libraries.
Game projects can share the C sources and headers. Each executable has its
own [decomp-toolkit](https://github.com/encounter/decomp-toolkit) (DTK)
configuration, so a function can be compared across games and regions.

| Game | Disc ID | ADX | Sofdec | Verification |
| --- | --- | ---: | ---: | --- |
| Star Fox Assault (USA) | [GF7E01](config/GF7E01) | 45 | 82 | Built and compared |
| Star Fox Assault (Japan) | [GF7J01](config/GF7J01) | 45 | 82 | Built and compared |
| Star Fox Assault (Europe) | [GF7P01](config/GF7P01) | 45 | 82 | Built and compared |
| Mortal Kombat: Deception (USA) | [GQNE5D](config/GQNE5D) | 49 | 86 | Config checked, DOL build unverified |

Counts are translation units. The initial Assault builds match 1,109 of
1,123 functions in objdiff across all three regions. **This includes assembly
generated locally from the selected DOL.** Sixteen source files still use
these sequences. Data symbols and boundaries also need work.

## Build

Install Python 3.10+ and [Ninja](https://ninja-build.org/). Extract
`sys/main.dol` from your copy of the game and put it at
`orig/<disc ID>/sys/main.dol` in this checkout. DTK checks the SHA-1 in
the corresponding `config.yml`. No disc image, RELs or game assets are needed.

```sh
python3 configure.py -v GF7E01
ninja
```

Use `python` on Windows. The first configure downloads DTK, objdiff-cli,
the GameCube compiler bundle and, on macOS or Linux, wibo. For a reference
split alone, use `python3 configure.py -v GF7E01 --split-only`. This only
requires Python and DTK.

DTK analyzes the DOL in a temporary directory. The build retains just
`libadxgca` and `libmwsfdg` under `build/<disc ID>/`. Look in `asm/` for
disassembly, `obj/` for reference objects, `src/` for compiled objects and
`report.json` for the comparison. The build stops at object comparison
without linking a game executable.

Open the repository root in [objdiff](https://github.com/encounter/objdiff)
to compare individual functions. To change targets, rerun configure with
a different disc ID and run Ninja again. Each version keeps its own build
directory.

## Share code between projects

```sh
git submodule add https://github.com/doldecomp/cri.git extern/cri
```

Use the paths from your game's `splits.txt` relative to `extern/cri/src`.
Add `extern/cri/include` and the generated `build/<disc ID>/include`
directory to your compiler search path. Define `VERSION_<disc ID>`.
See [configure.py](configure.py) for the GC/2.7 flags and
[config/flags.json](config/flags.json) for per-file overrides.
The generated `runtime/asm_sequences.inc` must come from the same version.

## Contribute

- Keep shared code in [src/libadxgca](src/libadxgca) or [src/libmwsfdg](src/libmwsfdg).
  Keep game-specific addresses in `config/<disc ID>/`.
- To add a version, supply a DOL hash, CRI splits, symbols and a sequence
  manifest. Verify function boundaries against the new DOL. A shared build
  date alone does not establish that the linker retained the same functions.
- Run `python3 -m tools.check` to check all configurations without game files.
  Run Ninja for each available target before submitting changes.
- Keep original files, generated assembly, binary objects and compiler
  downloads out of commits, issues and pull requests.

## Credits

The shared C sources, headers, per-file flags, sequence generator and
Deception configuration come from
[ShulkMaster and the MK Deception contributors](https://github.com/ShulkMaster/mk-deception/tree/abc7a51469149e66b386f5b8455d9f0bbf7dd2fb).
The US splits, regional symbol information and tool downloader are based on
[doldecomp/assault](https://github.com/doldecomp/assault/tree/d9f3245226e1f2275741995372738263191bf858)
and [dtk-template](https://github.com/encounter/dtk-template).
The Japanese and European splits were mapped from the US layout and
checked against the regional executables.

Both source projects use [CC0 1.0](LICENSE). See individual files for
additional notices.
