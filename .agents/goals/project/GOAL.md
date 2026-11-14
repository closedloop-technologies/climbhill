---
name: climbhill-research-execution
description: Govern ClimbHill research execution and the user-authorized Toolshed OKF producer integration; read before changing research persistence.
---

# Research execution with durable bundle receipts

ClimbHill owns research execution, provider attempts, synthesis and evaluation.
Toolshed owns durable bundle versions. User selected GAP-102/104 on 2026-09-06,
under the frozen toolshed-okf-import/0.1 contract in closedloop-projects.

Submit provider and aggregate bundle bytes without rewriting reports. Preserve
raw dependencies, provenance, failed attempts, experiment/evaluation references,
and immutable receipts. Preserve existing callers when Toolshed is unconfigured;
mark their outputs explicitly as local staging. Failed transfers keep retryable
requests and local evidence. No live provider spending or publication is implied.

Done means local integration tests prove the service produces both bundle kinds,
records receipts, and retrieves verified bytes after staging is removed. Simulated
providers prove mechanics only; GAP-105 retains the live evaluation obligation.

The continued landscape goal includes GAP-103. Provider capability now belongs
to Toolshed; ClimbHill delegates through its compatibility import and service
subclass. Retain normalization, experiment/evaluation context and bundle receipts
here. Research requires the sibling Toolshed package in Python 3.11+.
