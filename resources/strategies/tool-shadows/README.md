# Tool Shadow Strategies

Tool Shadows give agents a fast, lossy view into properties that are otherwise
available only through expensive, long-running, licensed, remote, or physical
tools.

Examples include approximating:

- finite-element, CFD, thermal, electromagnetic, or robot simulations
- compilers, test suites, browser runs, and large-scale evaluations
- database, search, or research calls with expensive latency or usage cost
- slicers, CAM systems, manufacturing quotes, and process-specific DFM tools
- hardware test rigs, physical prototypes, and human review procedures

The reusable ClimbHill pattern is:

```text
candidate Attempt
    -> exact cheap checks
    -> Tool Shadow Evaluation
    -> progressive-fidelity routing
    -> authoritative Evaluation
    -> physical or production Evaluation
    -> continuation analysis
    -> policy-authorized next action
```

## Core principles

1. **Approximation is perception, not authority.** A shadow helps the agent see
   likely consequences and compare options. It does not certify an outcome.
2. **Exact cheap rules come first.** Do not approximate what can be calculated
   deterministically at negligible cost.
3. **Conditions are part of the artifact.** A prediction without the load case,
   environment, units, configuration, and tool versions is not reusable
   evidence.
4. **Uncertainty must change behavior.** High uncertainty, out-of-domain input,
   constraint proximity, and evaluator disagreement must trigger escalation.
5. **The optimizer is adversarial by default.** An agent searching aggressively
   for improvements will eventually find systematic shadow errors.
6. **Evidence remains append-only.** Preserve predicted, verified, and observed
   outcomes and compare them explicitly.
7. **Policy authorizes.** Reasoning can recommend a tool call or promotion;
   deterministic policy or a human authority grants it.

## Skill suite

- `.agents/skills/tool-shadow/`
- `.agents/skills/progressive-fidelity-tool-routing/`
- `.agents/skills/tool-shadow-calibration/`

## Strategy documents

- [Contract](CONTRACT.md)
- [Routing](ROUTING.md)
- [Calibration](CALIBRATION.md)
