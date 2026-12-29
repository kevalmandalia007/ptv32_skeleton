# Where VERSION 2 is saved (29 Dec 2026)

**GitHub: github.com/kevalmandalia007/ptv32_skeleton, branch `ptv32-v2-complete`.** It holds the exact tree that passed (branch `ptv32-v2`, commit bc41f54, run 52397687348) plus the folder `full_project/`. Version 1 has its own archive (hardening/github_archive.md); its layout results are not in here, and no version 1 branch was changed.

| In `full_project/` | Content |
|---|---|
| `code/` | all sources, the same Verilog as version 1 |
| `docs/` | the documents of this project, without those only about version 1's layout |
| `results/official_layout/` | **GDS of version 2**, final netlists, DEF, database, SDF, SPEF, 647 logs and reports, precheck, test results, picture, job logs |
| `results/v2_trials/` | complete logs of the 58 trial jobs, summary, scripts |
| `results/gowin/` | Gowin netlist check (same Verilog, valid for both versions) |
| `MANIFEST.sha256` | checksum of every file: `cd full_project && sha256sum -c MANIFEST.sha256` (copy: hardening/github_manifest_v2.txt) |

**The only difference between the versions:** two values in `src/config.json`: `DESIGN_REPAIR_MAX_SLEW_PCT` 50 -> 75, `PL_RESIZER_SETUP_SLACK_MARGIN` 5.0 -> 4.5.

**Only in this project, not on GitHub (the repo is public):** strategy/workflow-and-competition.md, claude/HANDOFF.md, design/build-chats.md, design/verdict-and-risks.md.

**Not saved:** 181 of the 947 files of the layout run, nearly all snapshots between the steps. GitHub keeps the originals until 28 March 2027.

Pushes to `ptv32-v2-complete` start no build. To build the layout again, make a new branch from `ptv32-v2`.
