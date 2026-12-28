# Official Tiny Tapeout layout run 52336323412 (28 Dec 2026, branch ptv32-v1, commit 1653e60)

GitHub deletes the originals on 28 March 2027. `.xz` files: `xz -d FILE`.

| File | Content |
|---|---|
| `summary.txt` | the numbers that matter, worst timing path, warnings |
| `gds_render/gds_render.png` | picture of the chip |
| `tt_submission/tt_submission/*.gds.xz`, `.oas` | **the layout** |
| `tt_submission/` | the whole submission package: layout, LEF, final netlist (`.v`), wire data (`.spef`), settings, sources, data sheet |
| `precheck_reports/` | Tiny Tapeout precheck |
| `gatelevel_test_results/results.xml` | 16 chip tests on the final netlist |
| `final/` | final views of LibreLane: netlists, DEF, OpenROAD database, delays (SDF), timing models, SPICE |
| `flow_logs_and_reports.tar.xz` | 647 logs, reports and settings of all steps (timing, slew, hold, power, routing, antenna, LVS) |
| `job_logs/` | complete logs of all GitHub jobs (temporary download addresses removed) |
| `all_outputs_list.txt`, `all_outputs.sha256` | size and checksum of all 948 files of the run |
| `how_it_was_saved.yaml.txt` | the one-time GitHub job that copied these files here |

Not copied: 182 files, nearly all snapshots between the steps (about 1.1 GB: databases, DEF and netlists of each step), and a second GDS that Magic writes for its own check. They are listed in `all_outputs_list.txt` and can be made again by a new run.
