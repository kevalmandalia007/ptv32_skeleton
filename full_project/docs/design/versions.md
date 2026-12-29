# Versions of the chip (started 29 Dec 2026)

**Rule (Keval, 29 Dec): every design version gets its own branch, nothing is mixed, and the best version is used for the submission.** Repository: github.com/kevalmandalia007/ptv32_skeleton (public).

| Version | Branch | What changed | Cells (guideline ~32K) | Setup, slow corner | Hold, worst corner | Slow edges (at SRAM inputs) | Precheck, 16 chip tests | State |
|---|---|---|---|---|---|---|---|---|
| **v1** | `ptv32-v1` (1653e60) | first layout of the frozen chip | 31,782 | +1.67 ns (66.7 MHz) | +0.060 ns | 51 (46) | pass, pass | passed, safe to submit, the fallback |
| **v2** | `ptv32-v2` (bc41f54) | same Verilog; two layout settings: stricter slope limit for faster SRAM inputs, setup repair target 4.5 instead of 5 ns | **31,689** | +1.12 ns (64.3 MHz) | +0.056 ns | **0 (0)** | pass, pass | **best so far by the rules below (29 Dec, run 52397687348)** |

v2 against v1: overloaded nets 1 instead of 3, routing / LVS / antenna errors 0 in both. The price is 0.55 ns of setup slack. It is worth it: v1's timing at the SRAM inputs was extrapolated beyond the SRAM's timing table, v2's is not.

Hold numbers are what is left after 0.25 ns of clock uncertainty that the flow already subtracts, so v1 really has about 0.31 ns.

## Where the files of each version are
| | Version 1 | Version 2 |
|---|---|---|
| What was built | branch `ptv32-v1` | branch `ptv32-v2` |
| Complete archive with GDS | branch `ptv32-v1-complete` | branch `ptv32-v2-complete` |
| Guide to the archive | hardening/github_archive.md | hardening/github_archive_v2.md |
| Excerpts of the official run | hardening/official_run_28dec.txt | hardening/official_run_v2_29dec.txt |
| Short official reports | hardening/official_reports_28dec_bundle.txt | hardening/official_reports_v2_bundle.txt |
| Checksums of the archive | hardening/github_manifest.txt | hardening/github_manifest_v2.txt |
| How the settings were found | hardening/02_routing_study.md | hardening/03_v2_trials.md |

Valid for both: all Verilog, ISA, programs, tests and proofs (identical), hardening/01_run_log.md (history of all runs).

| Other branch | Purpose |
|---|---|
| `ptv32-lab` | 20-minute trials of layout settings, no GDS; not a version (results: hardening/03_v2_trials.md) |
| `main` | still the stand-in of 25 Dec; at the end the chosen version goes here |
| `routing-gate`, `routing-lab`, `signoff-lab`, `hold-margin` | experiments with the stand-in, before version 1 |

## Rules
1. A version branch starts from an earlier version branch and is not changed after its build has passed. The next idea gets the next number.
2. Trials go to `ptv32-lab`, never to a version branch.
3. A version replaces the best one only if everything passes and it is better: no errors, cells below 32,000, setup at least +1.0 ns, hold not worse than about +0.05 ns, fewer or smaller slow edges.
4. Frozen files (Verilog, ISA) change only with a DECISIONS entry and the full test run. v2 changes no Verilog.
5. GitHub deletes the outputs of a run after 90 days: save the GDS of every passing version in its own branch `ptv32-vN-complete` (way: `how_it_was_saved.yaml.txt` in the archives), with Keval's yes.
