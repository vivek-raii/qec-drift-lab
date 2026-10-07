# QEC Drift Lab — frozen experiment protocol

Date: 2026-10-08. Simulation-only research engineering study. No novelty,
hardware-readiness, quantum-advantage, or universal decoder-superiority claim.

## Question
Can a causal syndrome-only model selector maintain matching-decoder performance
when the relative strengths of circuit faults drift? Does a change-sensitive
window beat ordinary fixed-window and exponentially weighted alternatives?

## Model
Stim rotated surface-code memory circuits, distances 3 and 5, X and Z memory,
rounds = distance. Each shot is a fresh encoded-memory experiment. Drift occurs
between batches of 256 shots, not within a memory circuit. One failed logical
observable per shot is the target. Measurements, resets, gates, and data are noisy.
No leakage, coherent errors, spatial crosstalk, hardware calibration, or hardware run.

Four pre-characterized profiles define (gate depolarization, round-start data
depolarization, measurement flip, reset flip):
- balanced: (0.003, 0.003, 0.003, 0.003)
- readout: (0.003, 0.003, 0.04, 0.003)
- data: (0.003, 0.03, 0.003, 0.003)
- gates: (0.015, 0.003, 0.003, 0.003)

Each candidate has an offline MWPM graph and detector marginal probabilities
estimated from 50,000 separate calibration shots. A composite Bernoulli
log-likelihood scores batch detection frequencies: correlations are deliberately
not modeled in this selector. Scores are not calibrated posterior probabilities.
All candidates receive identical calibration information.

## Decoders
- fixed: balanced-profile MWPM throughout.
- window: rolling composite-likelihood selection, W in {2, 8, 16} batches.
- ewma: exponentially weighted score selection, alpha in {0.1, 0.3, 0.7}.
- change_window: W=16, short W=2, reset long history when short and long winners
  disagree and short-window log-score margin per shot exceeds delta in {0.005,
  0.02, 0.05}. This is a simple heuristic, not a new proven estimator.
- oracle: MWPM built from the actual test circuit. Privileged reference, not a
  deployable method or an optimal decoder.

The selector chooses a candidate using only completed previous batches; the
first batch uses balanced. Every decoder sees identical test shots. The decoder
never receives physical error labels, the true profile, or the future schedule.

## Selection and test
Validation seeds 101, 202; test seeds 1001, 2002, 3003, 4004, 5005.
128 batches per scenario and code/basis. Scenarios: stationary balanced; abrupt
four-stage change; slow triangular balanced/readout interpolation; rapid changes
every 8 batches; off-bank mixed gate/data/readout noise. Validation uses distinct
drift schedules from test. Each adaptive family gets its best global validation
setting, pooled over all scenarios, distances and bases. Test data never chooses
parameters. All tuning candidates and scores are retained.

Primary contrast: change_window versus validation-selected window in abrupt
drift, pooled over distances/bases/seeds; other contrasts descriptive. Report
per-seed and pooled failures, paired disagreement counts, seed-cluster bootstrap
95% intervals for error-rate differences (5,000 resamples; limited precision with
five seeds), and block bootstrap sensitivity intervals using paired per-batch
differences. Bootstrap is descriptive, not a proof of generalization. Wilson
intervals on pooled failures are descriptive under nonstationarity. No arbitrary
percentage target will be substituted for evidence. Do not tune after test.

## Cost
Record one-time graph/calibration cost, selection update latency, MWPM batch
decode cost, and full online processing wall time separately. CPU batch timings
are not superconducting real-time feasibility evidence. Retain package versions,
source hashes, protocol hash, circuit definitions, metrics, and selection traces.

## Significance gate
Engineering significance: reproducible, validated noisy-ancilla benchmark with
causal adaptation, honest controls, and working results explorer. Research
significance: not established by beating a deliberately mismatched fixed decoder;
requires robust gains over strong adaptive baselines, broader tests, and a
literature-verified new contribution. If the proposed heuristic does not improve
on adaptive baselines, explicitly report the negative result. Do not publish it
as a research breakthrough. Publication on the portfolio is conditional on the
user's significance requirement; keep a deployable local release regardless.

## Prior art
- Wang et al., DGR: https://arxiv.org/abs/2311.16214 (matching-edge reweighting).
- Bhardwaj et al., Adaptive Estimation of Drifting Noise:
  https://arxiv.org/abs/2511.09491 (syndrome-based sliding-window estimation).
- Stim: https://github.com/quantumlib/stim
- PyMatching: https://pymatching.readthedocs.io/en/stable/

These methods motivate this study. The finite-bank selector is not a reproduction
of DGR or the analytical drifting-noise estimator; no direct superiority over
those papers is claimed.
