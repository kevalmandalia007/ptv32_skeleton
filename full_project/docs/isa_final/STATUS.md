# STATUS: final ISA design (isa_final/)

**Superseded where it differs (26 Dec 2026):** the ISA is **v1.3** (05_FINAL_ISA_SPEC.md, table at the top; DECISIONS.md D54-D66). Simulator, RTL and all programs are in engine/engine_v13_bundle.txt; the bundles named below are history. Next steps: claude/HANDOFF.md and design/build-chats.md.

Phase: DONE. PTV-32 **v1.2** is the frozen ISA (24 Dec 2026) = v1.1 (20 Dec) + engine-to-engine PUSH (D49) + 2-word FIFOs (D50); see design/engine-router.md, code v12_bundle.txt (unpack last). The tier-1 gate is closed: all 16 tier-1 protocols run on the bit-exact ISS in both roles.

| Phase | Artifact | State |
|---|---|---|
| 0 | STATUS.md, DECISIONS.md, 00_research_notes.md | done |
| 1 | 01_primitives_and_patterns.md + checks/traceability.py | done (PASS: 80/80 primitives) |
| 2 | 02_architecture_candidates.md + checks/candidates.py | done (C3 PTV wins 13/13) |
| 3 | 03_bottom_up_decisions.md + checks/decisions.py | done |
| 4 | 04_validation_and_ablation.md: ISS, 20 programs, audits, ablation | done |
| 5 | 05_FINAL_ISA_SPEC.md (+ design/hld-amendments-from-isa.md) | v1.1 FINAL |
| 6 | 06_tier1_and_v11.md: 16 tier-1 protocols x both roles, sanity check, D44-D48 | done: 40 programs PASS, audit PASS (1,266 instructions), full regression PASS |

Code, newest first (unpack each from isa_final/, later bundles overwrite earlier files): v12_bundle.txt, v11_tests_bundle.txt, v11_programs_bundle.txt (programs, ISS v1.1, audit, helper synthesis), can_bundle.txt, eth10_bundle.txt, isa_final_code_bundle.txt. Regression: programs/run_all.sh (outputs in programs/out/).
Decisions: DECISIONS.md D00-D52, FREEZE v1.2 row (D51: programs > 64 words keep the pair neighbour idle; D52: physical baseline). Team explainer (v1.0 content still valid; helpers section outdated): ptv32_explained.html. tier1_progress.md is superseded by 06.
Blockers: none. Area (updated 20 Dec): the real 8x4 IHP die is 1724.16 x 710.64 um = 1.225 mm2 (not ~1.0), so usable ~652k um2 and logic 368-408k = 56-63%, under the 75% gate; FIFO depth 2 is no longer needed for area. Do NOT take "one CRC" (D46). SRAM A_DLY = tied high (confirmed).
Routing (25 Dec): SOLVED. Full-size skeleton with engine link routes to 0 violations with GRT_ADJUSTMENT 0.1; LVS, antenna, SRAM power and hold pass; the same floorplan with little logic passes the official precheck. Slow-corner setup: -4.1 -> -0.9..-1.9 ns with config changes only; with RTL fixes (prefix adder, registered timer flag) +1.3..+2.0 ns (65-68 MHz). Two full-size builds passed the whole LibreLane flow (25 Dec 10:50). **Skeleton gate CLOSED 25 Dec 14:00: main 0690178 passes the official gds + precheck at full size (66.5 MHz slow corner). Known-good baseline.** See hardening/02_routing_study.md "RESULT". Branches: routing-gate = 10-min plan check, signoff-lab = 17-min full signoff on a tiny chip.
Next Action on Resume: the agreed order is in design/engine-rtl-plan.md (one real engine FIRST, then the register map). Older list: (1) done; (2) host register map spec, including FIFO bandwidth for SD and 1553; (3) RTL of the engine following checks/synth/ptv_v2.v, co-simulated cycle by cycle against isa/ptv.py (D44 start rule included); (4) apply design/hld-amendments-from-isa.md (A1-A17) to the HLD and pin docs. The full current state and next steps are in claude/HANDOFF.md, "CURRENT STATE".
