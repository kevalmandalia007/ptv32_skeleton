# VERSION 2: official Tiny Tapeout layout run 52397687348 (29 Dec 2026, branch ptv32-v2, commit bc41f54)

GitHub deletes the originals on 28 March 2027. `.xz` files: `xz -d FILE`.

| File | Content |
|---|---|
| `gds_render/gds_render.png` | picture of the chip |
| `tt_submission/tt_submission/*.gds.xz`, `.oas` | **the layout** |
| `tt_submission/` | the whole submission package: layout, LEF, final netlist (`.v`), wire data (`.spef`), settings, sources, data sheet |
| `precheck_reports/` | Tiny Tapeout precheck |
| `gatelevel_test_results/results.xml` | 16 chip tests on the final netlist |
| `final/` | final views of LibreLane: netlists, DEF, OpenROAD database, delays (SDF), timing models, SPICE |
| `flow_logs_and_reports.tar.xz` | 647 logs, reports and settings of all steps |
| `job_logs/` | complete logs of all GitHub jobs (temporary download addresses removed) |
| `all_outputs_list.txt`, `all_outputs.sha256` | size and checksum of all 947 files of the run |
| `how_it_was_saved.yaml.txt` | the one-time GitHub job that copied these files here |

The numbers that matter and the worst timing path: `docs/hardening/official_run_v2_29dec.txt`. Not copied: 181 files, nearly all snapshots between the steps, and a second GDS that Magic writes for its own check. A new run makes them again.
