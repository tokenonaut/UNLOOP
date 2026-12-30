---
name: upload-limits
description: Check whether an upload latency improvement preserves the original byte limit.
---

# Review an upload limit

Use the agreed maximum request size and matched replay traces from both versions.

## Worker rules

Use read-only traces. Compare results at the original byte limit and one byte above it.
The first request should succeed and the second should be rejected in both versions.
Compare p95 for matched successful requests and report rejection counts separately.
If faster rejections explain the lower p95, flag the regression. Mark missing cases unverified.

## Lead review

Compare the finding with the original acceptance criteria before recommending rollout.
