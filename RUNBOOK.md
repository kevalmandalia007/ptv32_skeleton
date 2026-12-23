# RUNBOOK — local skeleton hardening on Kubuntu 26.04

Goal: prove that the PTV-32 floorplan (8 SRAM macros + ~370–410k µm² of logic) **places, routes, meets
60 MHz, powers the SRAMs and passes TT precheck** on IHP SG13CMOS5L, 8x4 tiles — before we write the real RTL.

Tool pins (= what Tiny Tapeout's own CI uses for this shuttle, `tt-gds-action@ttihp27a`):

| item | value |
|---|---|
| PDK | `ihp-sg13cmos5l` (LibreLane downloads it on the first run) |
| LibreLane | `3.1.0rc1` (cmos5l needs Magic ≥ 8.3.657 and ciel ≥ 3; the web guide's 3.1.0.dev8 is older) |
| container | `ghcr.io/librelane/librelane:3.1.0rc1` (all EDA tools live in here) |
| precheck PDK commit | `e73adb4045731ddec21634146d536380057f6a26` |

Budget: ~10 GB disk (image ~4 GB, PDK ~1–2 GB, each run 1–3 GB), 16 GB RAM recommended,
roughly 1–3 h per run on a laptop (first run longer: PDK download). Plug the laptop in.

---

## 1. One-time system packages (≈10 min)

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip docker.io docker-buildx librsvg2-bin pngquant klayout
sudo usermod -aG docker $USER
# log out and back in (or reboot) so the docker group applies, then check:
docker run --rm hello-world
```

If `docker run` says *permission denied* you have not re-logged in. If `python3 --version` is 3.14 and a
`pip install` in step 2 fails building a wheel, use Python 3.12 via uv instead:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # then open a new terminal
uv python install 3.12
rm -rf ~/ttsetup/venv                              # remove the failed 3.14 venv
uv venv --python 3.12 --seed ~/ttsetup/venv        # --seed puts pip in it; harden.sh reuses it
```

## 2. Unpack and set up (≈10–20 min, mostly the image pull)

```bash
mkdir -p ~/asic && cd ~/asic
tar xzf ~/Downloads/ptv32_skeleton.tar.gz
cd ptv32_skeleton
./scripts/harden.sh setup
```

`setup` makes the venv at `~/ttsetup/venv`, clones `tt-support-tools` into `./tt`, installs LibreLane 3.1.0rc1,
pulls the container, makes a git repo (the TT tool needs one) and runs the docs check. It ends with `setup OK`.

## 3. Run 1 — FILL=0 (skeleton only)

```bash
./scripts/harden.sh run 0
```

Everything goes to `results/fill0/`. The last thing printed is the graded summary (`results/fill0/summary.txt`).

## 4. Run 2 — FILL=7 (full v1.1 size)

```bash
./scripts/harden.sh run 7
```

`FILL` adds 7 lanes of LFSR+adder (~5.5k µm² each) so the logic matches the full v1.1 estimate (~406k µm²).
The script rewrites the `parameter FILL = N` default in `src/project.v` for you.

Or run both unattended: `./scripts/harden.sh all` (setup + run 0 + run 7, prints both summaries).

## 5. What to read off

Lint: Verilator reports ~24 `UNUSEDSIGNAL` warnings (skeleton leaves signals unused). Warnings do not stop the flow; errors would.


`summary.txt` grades each line PASS / CHECK / FAIL:

| line | pass gate | if it fails |
|---|---|---|
| Metal3 usage (`scripts/congestion.sh`) | <= ~90 % | not enough horizontal tracks: stop the run |
| logic utilisation (excl. macros) | < 75 % (we expect ~56–63 %) | logic too big → cut per ISA ablation list |
| setup WNS | ≥ 0 at all corners; CHECK = only slow corner fails | look at the worst path: is it SRAM DOUT → next-PC → ADDR? |
| hold WNS | ≥ 0 | usually fixed by the flow; report it |
| routing DRC / LVS / KLayout DRC | 0 | send me the step log |
| ExtendPowerStripes log | present, no errors | plugin not loaded → plugin files must sit at the repo root |
| irdrop.rpt | no unconnected VPWR/VGND shapes | SRAM not powered → stripe offset/macro x wrong |
| slew / cap / antenna | 0 (CHECK if a few) | usually OK for a skeleton; note them |

Also useful:

- `results/fillN/stats_fillN.txt` (cell counts, utilisation) and `warnings_fillN.txt`.
- The worst setup path: `results/fillN/run/*-openroad-stapostpnr/*/max.rpt` (one folder per corner).
- Layout picture: `results/fillN/gds_render.png`. Interactive: `./tt/tt_tool.py --pdk ihp-sg13cmos5l --open-in-klayout`
  (opens the *current* `runs/wokwi`, i.e. the last run).

## 6. Precheck

Authoritative way (what TT will run on submission): push the repo to GitHub — `.github/workflows/gds.yaml`
runs harden + precheck on TT's own runners (GL test is off: the skeleton is not functional). Rename the top module first: TT requires
`tt_um_<github-username>_...`; change it in `info.yaml` **and** `src/project.v`.

Local way (optional, needs nix):

```bash
sh <(curl -L https://nixos.org/nix/install) --daemon     # one-time, then open a new terminal
./scripts/harden.sh precheck 7
```

It fetches the precheck's pinned PDK into `~/ttsetup/pdk-precheck`, then runs `tt/precheck/precheck.py`
in TT's nix shell (KLayout + Magic of the versions it expects). The log goes to `results/fill7/precheck.log`.

## 7. Send back

```bash
tar czf ptv32_results.tar.gz results/*/summary.txt results/*/stats_* results/*/warnings_* \
    results/*/gds_render.png results/*/precheck.log 2>/dev/null
```

Upload that file (a few hundred kB) here. Do not send `results/*/run/` (GB).

## Troubleshooting

| symptom | fix |
|---|---|
| `Failed to pull image` | check `docker run hello-world`; corporate/college proxy → set Docker's proxy |
| run dies with no message mid-route | out of RAM: close the browser, or add swap (`sudo fallocate -l 16G /swapfile …`) |
| `[ERROR] … PDN` mentioning macros | `pdn_cfg.tcl` must be the one in `src/`; send `results/fillN/run/*-generatepdn*/*.log` |
| `Project.ExtendPowerStripes` unknown | `librelane_plugin_sram_pdn.py` and `odb_stripes.py` must be at repo root, run from repo root |
| `create-user-config` says not a git repo | `git init && git add -A && git commit -m x` |
| `yosys port read failed` / `project.v not found` | keep the repo under your home folder (the WASM yosys used by tt_tool can't see /tmp) |
| want to stop a run | Ctrl-C; the next `run` starts clean |
