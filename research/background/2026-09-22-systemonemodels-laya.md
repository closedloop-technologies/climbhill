# Laya: supplementary directory notes

Source: [System One Models: Laya](https://systemonemodels.org/models/laya/), updated and read September 22, 2026. This independent directory is a secondary source; the following claims have not been independently tested here.

Companion to the [original decision-model reference](2026-09-22-jev-local-decision-models.md).

Useful additions:

- The English checkpoint has 421M parameters; the multilingual checkpoint uses mmBERT-base and has 322M. A router selects by detected language/script. The page reports confident failures when using the English model on other scripts.
- English defaults reserve 192 of 512 tokens for questions/options, leaving about 320 for state. Multilingual and typed-decisions checkpoints default to 1,024 tokens with a 256-token option budget.
- Large choice sets can exhaust that budget. The page points to `head_max_len` and `predict_shortlist` as mitigations.
- Reported calibration error drops from 0.466 to 0.081 after fitting temperatures by question type. Reported base accuracy is 0.362 against a 0.318 random baseline on typed decisions, reinforcing the need for specialization.
- Deployment leads include Laya-CoreML, `@receptron/laya` for ONNX in JavaScript/TypeScript, and `laya.cpp` for C++ inference with a Jev-compatible HTTP endpoint.

Follow-up: verify runtime compatibility upstream; benchmark realistic language, state length, and option counts. Directory latency and cross-provider comparisons should not be treated as measurements on our hardware or matched evaluations.
