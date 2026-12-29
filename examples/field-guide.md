# A worked incident and reusable briefs

## Incident: first token latency after a gateway release

**Request.** “The new gateway broke inference. Bring time to first token back under a second without losing any successful requests. Investigate offline.”

A release and a latency spike line up. That is a clue. Test whether the extra time appears before admission, inside the scheduler or in prefill. Keep the offline boundary.

Use the same trace clock. Each row describes one matched synthetic request. All durations are in milliseconds. “Other” includes downstream response transport.

| Trace | Gateway before admission | Queue | Prefill | Other | First token |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier | 24 | 40 | 315 | 21 | 400 |
| Later | 27 | 1190 | 318 | 25 | 1560 |

In this pair, queueing accounts for 1,150 of the extra 1,160 ms. This locates the wait. It leaves the trigger open. A change to gateway batching could still affect the queue. Never decompose unrelated p95 values by subtraction.

## Dispatch

Run the following assignments concurrently if the traces exist. Use the same time window, workload and request identifiers.

**Mapper**

> Reconstruct the admission path. Inspect the raw timestamps, label clock boundaries, identify retries and account for missing spans. Return trace IDs and the smallest unaccounted interval. Read-only.

**Challenger**

> Look for a mechanism that could explain a queue spike with unchanged per-request service time. Compare arrival bursts, active slots, scheduled tokens and cache locality across matched routes. Identify one observation that would distinguish batching from lost serving capacity. Read-only.

**Verifier**

> Recompute the latency decomposition independently. Check a request on an unaffected route and a cancellation before first token. Flag censoring from timed-out requests. State which part of the target the data cannot verify. Read-only.

## A decision that can change

Suppose the second worker finds constant available slots and a new 500 ms batching window. Test both configurations on an offline request replay. Match arrival times, prompt lengths and cache state. If only the new configuration creates bursts and queueing, propose a bounded configuration change. If the delay persists with batching disabled, inspect scheduler admission limits next.

A supported response for the two-row input is “The queue accounts for nearly all added latency in this pair. No intervention was tested. The fleet SLO and the root cause remain open.” A claim of restored service would be false.

## Assignment template

- Goal and acceptance check
- Scope and permitted operations
- Evidence already verified, with revision or time window
- One independent question and its decision consequence
- Inputs, owner and limit
- Required result, source location, uncertainty and next observation
- Condition for returning control

## Checkpoint example

```json
{
  "goal": "Explain the first-token regression using offline traces",
  "constraints": ["read only", "no external calls"],
  "verified": ["matched pair: queue +1150 ms, total +1160 ms"],
  "rejected": ["gateway transit alone explains the whole increase"],
  "open": ["burst shape vs available slots", "fleet coverage"],
  "owners": {"lead": "integration", "challenger": "arrival distribution"},
  "next_check": "compare matched arrivals under the two batching windows"
}
```

Record only authorized summaries. A stale snapshot cannot settle a new incident. On resume, check whether the input revision or scope changed.
