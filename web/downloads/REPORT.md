# QEC Drift Lab — final experiment report

The proposed change-sensitive heuristic did not establish a robust improvement over the selected sliding-window baseline in the primary abrupt-drift experiment. This is a reproducible engineering benchmark, not an established novel QEC method.

## Scope

3,276,800 independent test memory experiments and 1,310,720 validation experiments. Five test seeds; distances 3 and 5; logical X and Z memory; five scenarios. Each experiment has rounds equal to distance. The same test samples are shared by all decoders.

Circuit noise includes gates, round-start data faults, measurement flips and reset flips. Drift occurs between batches of 256 fresh memory experiments. This is not a continuous logical qubit exposed to within-circuit drift. Logical X and Z memories are separate experiments, not simultaneous joint-logical decoding.

## Primary comparison

Change-sensitive versus selected window under abrupt drift: -0.00031 percentage-point reduction (positive favors change-sensitive). Seed-cluster bootstrap 95% interval: [-0.00183, 0.00153] percentage points. Eight-batch moving-block bootstrap interval: [-0.00214, 0.00122].

## Held-out logical failure probability

| Scenario | Fixed | Window | EWMA | Change-sensitive | Oracle |
|---|---:|---:|---:|---:|---:|
| stationary | 0.5234% | 0.5234% | 0.5234% | 0.5234% | 0.5234% |
| abrupt | 4.5988% | 4.3262% | 4.3204% | 4.3265% | 4.2982% |
| gradual | 2.0038% | 1.8332% | 1.8359% | 1.8306% | 1.7667% |
| rapid | 4.5306% | 4.4569% | 4.3645% | 4.5099% | 4.2366% |
| off_bank | 8.2176% | 8.6053% | 8.6035% | 8.6066% | 8.2292% |

## Validation-selected settings

```json
{
  "selected": {
    "window": "window:2",
    "ewma": "ewma:0.7",
    "change_window": "change_window:0.005"
  },
  "validation_failures": {
    "window": {
      "window:2": 51934,
      "window:8": 53130,
      "window:16": 54523
    },
    "ewma": {
      "ewma:0.1": 53486,
      "ewma:0.3": 52260,
      "ewma:0.7": 51791
    },
    "change_window": {
      "change_window:0.005": 51930,
      "change_window:0.02": 51935,
      "change_window:0.05": 51981
    }
  }
}
```

## What this contributes

Reproducible causal decoding benchmark, noisy-ancilla circuits, independent validation/test streams, uncertainty analysis, CLI, and results explorer.

The study provides an auditable implementation and comparison. It does not establish a new algorithm, beat DGR, reproduce the analytical window estimator, demonstrate a threshold, or validate deployment on quantum hardware. A pre-characterized four-model bank is deliberately restrictive. Calibration uses 50,000 shots per profile per code/basis (800,000 shots total). Unknown noise is tested by interpolated and off-bank scenarios, not by unrestricted real-device drift.

## Limitations and uncertainty

- Composite Bernoulli scoring ignores correlations between detection events. Scores are not calibrated posterior probabilities.
- MWPM graphs decompose graphlike components and are conventional matching references; the oracle knows the true noise model but is not an optimal decoder.
- Five seed clusters limit bootstrap precision. Block bootstrap assumes local dependence is captured sufficiently by eight batches; neither interval proves broad generalization.
- Pooled Wilson intervals in the explorer are descriptive for heterogeneous, adaptive streams. Use paired bootstrap contrasts for the primary comparison.
- All scenarios use synthetic independent Pauli faults. No leakage, coherent noise, crosstalk, or hardware data.
- Research-run timing includes evaluating all candidates for paired comparison; use latency.json for single-selected-decoder timing.
- Settings are selected once on validation streams; test results were not used to retune the method.
- Repetition-code Qiskit validation is an educational ancilla/feedforward check; the research benchmark uses Stim surface-code circuits.

## Deployment decision

Hold public portfolio update pending user decision: the requested novel research significance has not been established.

## Reproduction

See README.md and PROTOCOL.md. Source hashes, versions, circuits, per-seed metrics, paired failures, and traces are retained. The downloadable bundle includes source and compact results; full paired per-shot arrays remain locally in results/streams and can be regenerated.

## Related work

- Wang et al., DGR: https://arxiv.org/abs/2311.16214
- Bhardwaj et al., Adaptive Estimation of Drifting Noise: https://arxiv.org/abs/2511.09491
- Stim: https://github.com/quantumlib/stim
- PyMatching: https://pymatching.readthedocs.io/en/stable/
