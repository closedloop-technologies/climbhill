# Progressive-Fidelity Routing Strategy

The routing problem is not “shadow or real tool?” It is deciding which evidence
level is sufficient for the current decision and which next evaluation has the
highest expected value per unit cost.

## Fidelity levels

| Level | Typical evaluators | Primary use | Authority |
|---|---|---|---|
| F0 | exact rules, static checks, cache, analytic formulas | reject invalid work cheaply | bounded by the rule |
| F1 | Tool Shadow or learned surrogate | perception, ranking, broad search | advisory |
| F2 | reduced solver, coarse run, sample, dry run | narrow uncertainty | intermediate |
| F3 | authoritative solver, compiler, service, evaluator | software verification | authoritative for declared scope |
| F4 | physical test, user observation, production outcome | real-world evidence | observed |

Do not infer authority from the numerical fidelity label. Record it explicitly.

## Routing inputs

A deterministic router should receive:

- candidate and conditions hashes
- evaluator profiles and freshness
- decision type and reversibility
- objective and hard constraints
- uncertainty and out-of-domain score
- distance to each relevant constraint
- disagreement among evaluators
- expected cost and latency
- remaining budget
- downside of false-positive and false-negative decisions
- policy-required evidence gates

## Default policy

1. Reuse a valid cache hit.
2. Run F0 checks and reject impossible candidates.
3. Use F1 for high-volume exploration inside the validity envelope.
4. Run F2 or F3 on:
   - predicted best candidates
   - near-boundary candidates
   - uncertain or out-of-domain candidates
   - diverse representatives
   - evaluator disagreements
5. Require F3 before promotion when the authoritative tool exists and the
   result is material.
6. Require F4 when real-world fit, behavior, or outcomes cannot be established
   by software.
7. Recompute continuation analysis whenever new evidence changes the frozen
   snapshot hash.

## Expected value of information

A simple first router can rank candidate evaluations using:

```text
priority =
    expected_decision_impact
  * probability_the_result_changes_the_decision
  * uncertainty_reduction
  / (monetary_cost + latency_cost + operational_cost)
```

This is a heuristic, not an authority rule. Hard policy gates always win.

## Cache policy

Cache keys must include:

```text
artifact hash
conditions hash
evaluator id and version
validity-contract version
output schema version
```

Invalidate or mark stale when any material element changes. Preserve stale
packets as historical evidence.

## Failure handling

- A timed-out or failed authoritative call is an Evaluation, not an absence of
  evidence.
- A shadow may rank candidates while the oracle is unavailable, but the
  resulting decision must retain the missing-verification gate.
- If the agent repeatedly selects candidates that fail in the same way, route
  the pattern to Tool Shadow calibration and add it to the challenge suite.
