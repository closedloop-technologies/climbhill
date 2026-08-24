# Tool Shadow Calibration and Active-Learning Strategy

Calibrate a Tool Shadow as a decision aid, not merely as a regressor.

## Evaluation suites

Maintain immutable suites covering:

- representative in-distribution cases
- hard-constraint boundaries
- withheld combinations and geometry corners
- unit and scale transformations
- evaluator-version changes
- optimizer-generated adversarial candidates
- known historical failures
- physical cases where verified and observed behavior diverged

Split cases by underlying asset family or scenario when random splitting would
leak near-duplicates.

## Decision-aware metrics

At minimum, report:

| Metric | Question |
|---|---|
| false-safe rate | How often does the shadow call a failing case acceptable? |
| top-k feasible recall | Does its shortlist contain the genuinely useful candidates? |
| constraint-boundary accuracy | Is it reliable where pass/fail decisions change? |
| ranking regret | How much value is lost by selecting the shadow-ranked candidate? |
| interval calibration | Do prediction intervals contain the oracle result as often as claimed? |
| abstention quality | Does the shadow recognize unfamiliar or unreliable cases? |
| oracle-call reduction | How much authoritative work is avoided per successful decision? |
| first-finalist pass rate | How often does the first selected finalist verify? |
| physical agreement | How closely do verified results predict observed behavior? |

Always show failure counts and worst cases in addition to averages.

## Active-learning acquisition

Choose new authoritative evaluations from a mixture of:

```text
predicted optimum
near hard constraints
high uncertainty
high out-of-domain score
shadow/rule disagreement
shadow/shadow disagreement
diverse unexplored regions
known failure neighborhoods
random audit sample
```

A pure “highest uncertainty” policy can ignore important optima. A pure
“predicted best” policy can exploit systematic errors. Use a balanced batch.

## Promotion criteria

A new Tool Shadow version should not replace the current version unless:

- it passes the frozen regression and challenge suites
- false-safe behavior satisfies policy limits
- calibration is acceptable in the intended envelope
- decision quality improves or cost decreases without unacceptable loss
- known failure modes and validity limits are documented
- rollback is possible
- a policy or human authority approves promotion

## Learning from discrepancies

When `predicted`, `verified`, and `observed` disagree, preserve alternative
hypotheses:

- shadow/model error
- authoritative-tool or setup error
- incorrect boundary conditions
- unit or scale error
- manufacturing variation
- measurement error
- unmodeled physics
- data drift

Do not automatically train on a discrepancy until the target label and
conditions are understood.
