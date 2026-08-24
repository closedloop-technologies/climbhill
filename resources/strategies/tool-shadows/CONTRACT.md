# Tool Shadow Contract

A Tool Shadow must expose an agent-readable profile and return a Functional
Observation Packet. The contract is intentionally independent of any model,
solver, tool protocol, or application domain.

## Tool Shadow profile

```yaml
schema: climbhill.tool-shadow-profile/v1
id: bracket-static-stress
version: 0.1.0
target:
  authoritative_tool: calculix-static-v1
  hidden_property:
    - peak_von_mises_stress
    - maximum_displacement
implementation:
  kind: learned_surrogate
  model_artifact: sha256:...
inputs:
  artifact_schema: cadloop.design-manifest/v1
  conditions_schema: cadloop.static-load-case/v1
outputs:
  packet_schema: climbhill.functional-observation/v1
fidelity:
  level: F1
  authority: advisory
economics:
  expected_latency_ms: 150
  expected_cost_usd: 0.001
validity_envelope:
  design_family: parametric_brackets
  materials: [PLA, PETG, PA12, aluminum-6061]
  analysis: linear_static
  load_n: {min: 1, max: 1000}
uncertainty:
  method: ensemble_and_ood
  escalation_threshold: 0.20
provenance:
  dataset_hash: sha256:...
  authoritative_tool_version: calculix-static-v1
  calibration_suite_hash: sha256:...
known_failure_modes:
  - contact
  - buckling
  - fatigue
  - anisotropic_print_behavior
```

A profile must make clear what the shadow approximates, what it does not model,
how fast and costly it is, how uncertainty is estimated, and when the result
must be escalated.

## Functional Observation Packet

```json
{
  "schema": "climbhill.functional-observation/v1",
  "evaluation_id": "eval_01...",
  "run_id": "run_01...",
  "attempt_id": "attempt_01...",
  "artifact_hash": "sha256:...",
  "conditions_hash": "sha256:...",
  "evaluator": {
    "id": "bracket-static-stress",
    "version": "0.1.0",
    "fidelity": "F1",
    "authority": "advisory"
  },
  "status": "predicted",
  "validity": {
    "inside_envelope": true,
    "out_of_domain_score": 0.08,
    "violations": []
  },
  "predictions": {
    "peak_von_mises_mpa": 31.4,
    "maximum_displacement_mm": 0.82,
    "safety_factor": 1.91
  },
  "intervals": {
    "peak_von_mises_mpa": [27.1, 38.7],
    "maximum_displacement_mm": [0.63, 1.11]
  },
  "uncertainty": {
    "score": 0.14,
    "method": "ensemble_and_ood"
  },
  "critical_regions": [
    {
      "feature_id": "inside_fillet_2",
      "failure_mode": "stress_concentration",
      "view_ref": "stress-preview.glb"
    }
  ],
  "recommendation": {
    "action": "verify_authoritatively",
    "reason": "predicted safety factor is near the policy threshold"
  },
  "cost": {
    "estimated_usd": 0.001,
    "actual_usd": 0.0008,
    "latency_ms": 137,
    "cache": "miss"
  },
  "created_at": "2026-08-23T00:00:00Z"
}
```

## Required invariants

- `artifact_hash` identifies the exact candidate.
- `conditions_hash` covers units, material, environment, fixtures, loads,
  configuration, and any other variables material to the result.
- Evaluator identity and version are immutable.
- Cached packets are reusable only when artifact, conditions, evaluator,
  validity contract, and required freshness all match.
- A shadow packet uses `status: predicted` and `authority: advisory`.
- Authoritative software uses `status: verified`.
- Physical or production evidence uses `status: observed`.
- A later result is appended; it does not rewrite an earlier Evaluation.
- A recommendation is not authorization.

## ClimbHill domain mapping

- **Run:** one bounded optimization or investigation objective.
- **Attempt:** one candidate asset, action, configuration, or hypothesis.
- **Evaluation:** one packet from one evaluator at one fidelity.
- **Continuation analysis:** hypotheses, alternatives, and one recommended next
  action over a frozen evidence snapshot.
- **Decision:** policy- or human-authorized continuation, promotion, rollback,
  or stop action.

This mapping allows a shadow to improve reasoning speed without becoming a new
source of authority.
