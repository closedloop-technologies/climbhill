# Jev versus classic classifiers: supplementary notes

Source: [MindStudio article](https://www.mindstudio.ai/blog/jev-vs-classic-classifiers-benchmark), dated September 20, 2026; read September 22, 2026.

Companion to the [original reference](2026-09-22-jev-local-decision-models.md) and [JevTuner notes](2026-09-22-jevtuner.md).

Useful additions from the article, recorded as unverified secondary-source claims:

| Reported comparison | Result |
| --- | --- |
| Banking77 accuracy | Trained encoder plus logistic regression: 93.2%; Jev zero-shot: 80.1%; NLI baselines: 48.8% and 66.7% |
| Yelp accuracy | Jev: 67.2%; trained classifier: 51.9% |
| Banking77 calibration | Jev averaged 88% confidence at about 80% accuracy; temperature scaling reportedly reduced calibration error by roughly two-thirds |
| Phishing decomposition | Eight extracted indicators plus a downstream classifier reportedly improved accuracy from about 60% to 94% |

Evidence limits: the article does not link the underlying benchmark, identify exact baseline checkpoints, or provide reproducible splits and measurement protocols. Its latency figures lack sufficient context for comparison. Trained-versus-zero-shot results also involve different access to task labels. These figures are leads, not validated benchmark results.

Our follow-up: include a frozen encoder plus logistic regression baseline; test changing routing instructions separately from fixed-label accuracy; compare direct decisions with evidence extraction followed by classification. Measure calibration and end-to-end latency locally before adopting the reported conclusions.
