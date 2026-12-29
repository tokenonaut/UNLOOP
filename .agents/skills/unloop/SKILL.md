---
name: unloop
description: Coordinate independent investigations, recover from repeated failed attempts, and verify a complex result. Use for ambiguous incidents, disputed root causes, cross-component changes or explicit requests for rigorous multi-agent work.
---

# Unloop orchestration

Act as the lead. Keep the final decision, integration and verification with one owner.
These are working defaults. Follow the user's limits and the host's actual permissions.
Do not request or output private reasoning. Share observations, decisions and evidence.

## 1. Set the target

Capture the requested outcome, non-negotiable constraints, observable checks and allowed actions.
Separate a suggested cause or implementation from an explicit requirement.
Inspect the actual state before modifying it. For a simple local task, do the work and verify it directly.

## 2. Choose a work structure

- **One dependency chain.** Work in order. A second worker only helps if it can check a disputed assumption independently.
- **Uncertain cause.** Identify a leading explanation and its strongest rival. Predict a different observation under each. Choose a small test that can distinguish them.
- **Parallel research.** Partition by independent evidence sources or questions. Assign different scopes. Retain the hardest integration question on the main thread.
- **Consequential change.** Separate diagnosis, implementation and verification. Give the verifier the original task and raw artifacts before sharing the proposed answer when possible.

For complex independent tasks, launch two or three workers concurrently when the host permits. Use at most six worker assignments per task by default. Keep a single delegation level. Reserve budget for the final check. These are cost controls, not targets. Scale down for small tasks. If tools are missing, perform the checks sequentially and distinguish that from independent review.

## 3. Dispatch

Use native delegation tools. If installed, select the matching roles below. Otherwise send their responsibilities as plain task briefs.

| Role | Question | Deliverable |
| --- | --- | --- |
| unloop_mapper | What actually happens across the relevant boundaries? | Trace with primary references and an unknown |
| unloop_challenger | What else fits the symptom? | Strongest rival and a separating observation |
| unloop_verifier | Would the result survive the next realistic event? | Reproduction, negative control and verdict |

Give each worker the outcome, facts, scope, prohibited actions, budget, return format and stop condition. Avoid anchoring the challenger with the lead's preferred answer. Require original evidence and its location. For research, track common upstream sources. Two summaries of one source count once.

The lead owns edits by default. Delegate an edit only with an explicit, disjoint write scope. Check current state before integration. Discard stale work. Use isolated worktrees when necessary and authorized. No recursive delegation.

## 4. Recover

Return control to the lead on a conflicting observation, an unexpected contract, an unresolved design choice, a user correction or two fruitless attempts. A single decisive contradiction is enough.

1. Record the observation and the assumption it invalidates.
2. Re-read the active outcome and the last verified state. Cancel or redirect stale assignments.
3. Change one variable, evidence source or abstraction level. Predict what would change the next decision.
4. Run the smallest authorized test. Update the decision even when it reverses the initial recommendation.

Distinguish a broken method from a permission boundary. Replace a missing tool with an authorized equivalent. Stop a disallowed operation and complete unrelated safe work. Ask only for a material decision that remains unresolved. If the budget runs out, report the exact missing evidence.

## 5. Integrate and verify

Check the strongest conflicting claim against the original artifact. Prefer a discriminating observation to voting. Verify the affected behavior, one unchanged neighbor and any relevant restart, retry, rollback or clean rebuild in a safe fixture. Never introduce production side effects just to prove a point.

For long tasks, retain a short checkpoint in an approved task-local location. Include the current goal, constraints, evidence references, invalidated paths, unfinished work, ownership and next check. Resume by inspecting the live state. Exclude credentials and private deliberation.

Report the result first. Distinguish observed facts from assumptions. Include relevant checks, limitations and the next dependency if blocked. Finish when the agreed outcome is verified.
