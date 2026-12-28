# Where the successful build is saved (29 Dec 2026)

**GitHub: github.com/kevalmandalia007/ptv32_skeleton, branch `ptv32-v1-complete`.** It holds the exact tree that passed the official layout (branch `ptv32-v1`, commit 1653e60) plus the folder `full_project/` with everything around it. `main` (0690178) and `ptv32-v1` were not touched. A copy cloned back from GitHub matched every checksum.

| In `full_project/` | Content |
|---|---|
| `code/` | all sources: engine, host, chip, ISA simulator, programs, tests, formal proofs, area and layout scripts (same files as the three bundles of this project) |
| `docs/` | the documents of this project, at the same paths |
| `results/official_layout/` | **GDS** (`tt_submission/tt_submission/*.gds.xz`, `.oas`), final netlists, DEF, database, SDF, SPEF, 647 logs and reports, precheck, test results, picture of the chip, complete job logs |
| `results/gowin/`, `results/layout_study/` | Gowin netlist simulation, Yosys counts, synthesis and placement studies |
| `MANIFEST.sha256` | checksum of every file: `cd full_project && sha256sum -c MANIFEST.sha256` (copy: hardening/github_manifest.txt) |

**Only in this project, not on GitHub (the repo is public):** strategy/workflow-and-competition.md, claude/HANDOFF.md, design/build-chats.md, design/verdict-and-risks.md.

**Not saved:** 182 of the 948 files of the layout run, nearly all snapshots between the steps (about 1.1 GB). They can be made again. GitHub keeps the originals until 28 March 2027 (run 52336323412, artifact GDS_logs).

## Rules
- Pushes to `ptv32-v1-complete` start no build: its workflows ignore that branch. To build the layout again, make a new branch from it and push that.
- After an important change: copy the changed files into `full_project/`, write MANIFEST.sha256 again, push with Keval's yes.

## Also in this project
- hardening/official_reports_28dec_bundle.txt: the short official reports (metrics, timing checks, power, precheck, gate-level tests, settings). Longer excerpts: hardening/official_run_28dec.txt.
- chip/side_results_bundle.txt: scripts and results of the Gowin netlist check and of the layout study.

## Found in the full reports (29 Dec)
46 of the 51 slow-edge warnings are at **input pins of the SRAM macros**: up to 1.31 ns in the slow corner, limit 0.595 ns (worst: sram_e2_hi/A_DIN[9]). The timing tool still finds no violation, but beyond the limit it extrapolates the SRAM's timing table. If a second build is made for more hold margin, stronger buffers at these pins belong in it. Hold: the worst path is flop to flop in the fast corner (+0.060 ns); typical power estimate 7.6 mW.
