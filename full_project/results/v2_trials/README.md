# The trials behind version 2 (29 Dec 2026)
Read `docs/hardening/03_v2_trials.md` first: method, table, what was learned.

| File | Content |
|---|---|
| `summary.txt` | one line per trial job: settings and result |
| `set1` to `set5` | complete job logs (`xz -d FILE`). "no result" or "setup []": the job was stopped because the next set started |
| `scripts/` | the workflow, the script that changes the settings, the measuring step and the report script (from branch `ptv32-lab`, commit 6973f6a, as used in set 5; sets 1 and 2 used earlier versions, see the history of that branch) |
