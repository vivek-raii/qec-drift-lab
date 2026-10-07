# QEC Drift Lab

Complete local simulation study of causal adaptation under changing surface-code
circuit noise, with Qiskit ancilla verification, reproducible experiments, a
streaming decoder CLI, statistical comparisons, and a deployable static explorer.

**Research verdict:** the proposed change-sensitive heuristic does not establish
an improvement over the selected sliding-window baseline in the primary test.
It is worse under rapid switching and does not generalize well to the off-bank
mixed-noise scenario. Useful engineering benchmark; no established novel method.
See [REPORT.md](REPORT.md), [PROTOCOL.md](PROTOCOL.md), and [ASSESSMENT.json](ASSESSMENT.json).
The user's conditional publication criterion was not met; the live portfolio was
not modified. Existing neural-decoder work is preserved in its original folder.

## Environment

Tested on Windows with Python 3.12.14. The `requirements.txt` file pins tested
direct dependencies. No GPU, quantum hardware account, API key, or paid service
is needed. An existing research environment was reused for the recorded run;
the source has no dependency on that environment's absolute path.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest test_drift -v
.\.venv\Scripts\python.exe qiskit_ancilla.py
.\.venv\Scripts\python.exe run_study.py --output results
.\.venv\Scripts\python.exe validate_results.py
.\.venv\Scripts\python.exe benchmark_latency.py
.\.venv\Scripts\python.exe build_report.py
```

The recorded `results/` already exists. To reproduce without overwriting it,
run with `--output reproduction`, then compare metrics. Validation/report tools
read `results/`; in a fresh extracted source directory, move the bundled compact
results to a backup name before reproducing a full run. The runner refuses to
overwrite an existing metadata file. `--quick --output smoke-new` is a separate
smoke test, not research evidence. Full results: 3,276,800 test trials, 1,310,720
validation trials, and 800,000 profile-calibration trials. All decoders share
the same test trials; do not multiply the sample size by the number of decoders.

## What runs where

- `qiskit_ancilla.py`: Qiskit/Aer three-data, two-ancilla repetition circuit,
  conditional physical X recovery, reset, decoding and state-fidelity checks.
  This educational code cannot correct phase errors.
- `drift.py`: Stim rotated surface-code circuits, candidate MWPM decoders,
  syndrome-only scores, causal selectors and drift schedules.
- `run_study.py`: fixed validation/test seeds and validation-only selection.
- `decode.py`: actual streaming logical-frame inference; labels are not required.
- `validate_results.py`: independently recomputes counts, paired comparisons,
  selection and provenance from saved arrays; checks regeneration determinism.
- `benchmark_latency.py`: one selected graph per batch, CPU timing without
  circuit sampling or oracle information inside the timed online path.
- `build_report.py`: report, static scientific chart, explorer data and source ZIP.
- `web/`: dependency-free static explorer and educational parity-check sandbox.

## Streaming inference

Supply an NPZ containing `detectors` with shape `[batch, shot, detector]`, binary
values, from the matching circuit family, distance, basis and rounds. Output
is a binary logical-observable frame prediction and the profile selected for
each batch. It does not physically apply a gate on hardware.

```powershell
.\.venv\Scripts\python.exe decode.py example-stream.npz --distance 3 --basis z --method window --output predictions.npz
```

`validate_results.py` creates `verification/example-stream.npz` for this command.
The CLI's built-in profile calibration is deterministic. It uses the selected
settings in `results/selection.json`. This is a finite-bank model selector, not
an unrestricted estimator of arbitrary device noise.

## Open the web explorer

```powershell
.\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 --directory web
```

Open http://127.0.0.1:8765/. The site reads saved experimental data. Changing
filters or inspecting a batch does not rerun quantum simulation. The small
three-bit ancilla illustration is a separate educational classical parity demo.

## Deployment readiness

`web/` is directly hostable on Cloudflare Pages with no server or build command.
Deploy its contents to a new project, or under `qec-drift/` within a staged copy
of the existing portfolio. Relative asset paths support either. Do not upload
this folder as the root of the existing portfolio: that would replace it.
No deployment has been performed because the significance gate was not met.
`DEPLOYMENT.md` documents the withheld publication and a reversible staging path.

## Evidence and limits

The frozen protocol predates the full test run; its hash and source hashes are
recorded. Parameters are selected globally using independent validation seeds.
Per-shot paired failures are stored locally in `results/streams/`; compact
distributable outputs retain per-seed failures, paired counts, sampled traces,
and bootstrap intervals. Reproduction regenerates the full arrays.

Drift is between batches of newly prepared memories. No continuously running
logical memory, leakage, coherent noise, hardware experiment or quantum
advantage is modeled. The pre-characterized bank contains four profiles. Oracle
MWPM uses the true noise graph but is not an optimal decoder. No direct claim of
superiority over DGR or other published adaptive decoders is supported.

Prior art and exact parameters are in PROTOCOL.md. Source code is supplied for
the user's project; no third-party papers or existing project assets are bundled.
