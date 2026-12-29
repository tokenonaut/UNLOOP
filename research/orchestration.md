# When delegation helps

A lead agent can get stuck even when it has dozens of workers. If every brief assumes the same diagnosis, every worker can miss the same counterexample. Give workers different questions that can change the decision. Keep one owner for the user’s goal and the integrated result.

This is a targeted review of primary studies, engineering reports and product documentation, checked on 2026-12-29. It proposes a workflow to test. No result below measures a head-to-head comparison of Astra and Neon.

## What changes with task structure

[Kim et al., revision 3, sections 4.2 and 4.5 and Appendix E](https://arxiv.org/html/2512.08296v3) compared five architectures over 260 configurations, six benchmarks and three model families. The authors controlled system budgets and tool access. Holding the architecture constant makes the contrast clearer.

| Benchmark | Single agent | Central coordinator and workers | Relative change reported |
| --- | ---: | ---: | ---: |
| Finance Agent | 0.349 | 0.631 | +80.8% |
| PlanCraft | 0.568 | 0.282 | −50.3% |
| SWE-bench Verified | 0.522 | 0.506 | −3.1% |
| Terminal-Bench | 0.344 | 0.278 | −19.2% |

The middle columns show rounded benchmark means. Relative changes use the authors’ estimates. For example, 34.9% to 63.1% is a gain of 28.2 percentage points. The often cited 70% loss on PlanCraft occurred with **independent** workers. All four multi-agent variants underperformed there.

Researchers could gather filings and news in parallel on Finance Agent. In PlanCraft, later moves depended on earlier inventory changes. The authors found the strongest statistical support for diminishing returns as the single-agent baseline improved. Their software and terminal experiments sampled only 20 tasks each. Retest the local baseline when changing the model or tools. A fixed success threshold would overstate what this study establishes.

The [earlier Google Research account](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) covers 180 configurations. It describes an earlier version of this study and contributes no independent replication.

## What the extra work buys

| Evidence | Result | Limit on transfer |
| --- | --- | --- |
| [Anthropic’s research system, June 2025](https://www.anthropic.com/research/multi-agent-research-system) | An Opus 4 lead and Sonnet 4 workers scored 90.2% higher than Opus 4 alone in an internal research evaluation. The company separately observed about 15× chat token use for teams and 4× for individual agents. | Both token ratios use chat as the baseline. The report does not establish a matched-cost advantage or a price estimate for another provider. |
| [Tran and Kiela, April 2026, revision 2](https://arxiv.org/abs/2604.02460v2) | On multi-hop reasoning tasks across three model families, single agents matched or beat teams at equal reasoning-token budgets. The authors identified discrepancies in API budget controls. | Check observed usage. Matching a configured limit alone can miss differences in computation. |
| [Wunderlich et al., May 2026](https://arxiv.org/abs/2605.01566v1) | In a study of MMLU-Pro and BBH, debate and mixture-of-agents beat self-consistency by 1.3 and 2.7 percentage points respectively at equal compute. | The baseline combined repeated answers. The test did not require tools or coordinated changes to a live project. |

These experiments answer different questions. A team can buy more search coverage with more tokens. An architecture can also improve the use of a fixed budget on some tasks. Measure the two effects separately.

## How teams get stuck

**A common failing test can erase the benefit of parallel work.** In [Anthropic’s C compiler project](https://www.anthropic.com/research/building-c-compiler), 16 agents reached the same kernel build failure and overwrote each other’s fixes. The engineer used GCC to compile most files and tested isolated subsets with the new compiler. Workers could then locate distinct faults. Some file combinations still failed together, so integration remained essential.

**A rigid plan can delay a necessary change.** [Cursor’s initial account](https://cursor.com/blog/scaling-agents) described planners, workers and a judge. The [follow-up report](https://cursor.com/blog/self-driving-codebases) describes slow-worker bottlenecks and decisions that stayed stale until the next round. Combining all responsibilities in one executor introduced other failures, including premature completion. The subsequent design separated planning from execution and isolated worker copies. These are engineering observations from a changing system. They do not establish an optimal hierarchy.

**Workers can solve their assignments while the project fails.** [Cemri et al., MAST, revision 3](https://arxiv.org/abs/2503.13657v3) derived 14 failure modes from 150 traces. Their broader dataset contains over 1,600 annotated traces across seven frameworks. Their three categories suggest separate checks.

| Failure category | Observable symptom | Check for the lead |
| --- | --- | --- |
| System design | Two workers own the same file or no worker covers a requirement. | Map each deliverable to an owner before dispatch. |
| Coordination | A worker reports evidence against the plan, yet another worker continues on the old premise. | Invalidate dependent work and send the changed fact to affected workers. |
| Verification | Every worker reports success, yet the combined output breaks the user’s workflow. | Run an acceptance check on the integrated artifact. |

## How to get an independent check

[Choi et al., NeurIPS 2025](https://papers.neurips.cc/paper_files/paper/2025/file/934252acd87f254d5d4672fbde283bd2-Paper-Conference.pdf) found that majority voting explained most gains from debate on seven NLP benchmarks. That makes independent sampling a useful experimental baseline. It cannot certify a factual claim. [Elliot Kim et al., ICML 2025](https://arxiv.org/abs/2506.07962v1) studied more than 350 models. On one leaderboard, when both models made errors, they agreed on the wrong answer about 60% of the time.

[Dhuliawala et al., ACL Findings 2024](https://aclanthology.org/2024.findings-acl.212/) reduced factual errors by answering verification questions separately from the original draft. Their study concerned factual generation. The following adaptation to engineering work needs its own evaluation.

1. Give the verifier the original goal, constraints, evidence and artifact revision.
2. Ask for the smallest observation that distinguishes the competing explanations.
3. When possible, withhold the preferred conclusion until the verifier records a first finding.
4. Ask for the actual source, reproduction or failing input and its limitations.
5. Check the disputed claim against that evidence. If it remains unresolved, mark it open.

When a worker inherits the full conversation, record that exposure. Separate roles alone cannot establish independence. A second run of the same test can confirm reproducibility while leaving its coverage gaps intact.

## Dispatch policy to test

[OpenAI’s subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents) distinguishes hosted and local workflows. Availability depends on the client and account. Local Codex can take delegation instructions from applicable project files or skills. A static document can describe a policy. The running client must supply the tools and permissions.

| Work shape | Suggested action | Stop or redirect when |
| --- | --- | --- |
| Short request or ordered state changes | Keep one execution owner. Run independent read-only tool calls concurrently where possible. | The requested result passes its check. |
| Competing causes | Give each investigator a separate observation to obtain and a condition that would rule out their hypothesis. | Evidence rules out a branch or changes its premise. |
| Broad research | Partition by distinct source or evidence type. Trace each decisive claim to its original source. | Additional sources repeat the same underlying evidence and material questions are covered. |
| Code with independent components | Define interfaces first. Give each writer a disjoint scope or isolated checkout. | Shared assumptions change or edits overlap. Reconcile before resuming. |
| Consequential disputed finding | Assign a verifier a reproduction or a counterexample. | A check settles the issue or the evidence limit is explicit. |
| No agent capability | Perform the checks sequentially and disclose the limitation when delegation was requested. | Never describe a role-playing exercise as an independent run. |

Set a shared time and cost budget before dispatch. Reserve capacity for integration and checking. Stop duplicate work that cannot affect the result. A failed worker leaves a gap to cover or disclose. Reassign only if a different method or changed condition makes progress plausible.

### Example from incident triage

A service slows down after a gateway rollout. The operator suspects a gateway regression. This is a synthetic scenario with read-only evidence.

1. Ask one worker for request timing before the upstream accepts the request.
2. Ask another for queue wait and execution time inside the upstream.
3. Match request IDs, route, time window and workload before comparing the intervals.
4. If upstream queueing explains the added delay, inspect what changed in admission or arrival rate.
5. If the gateway changed request batching, keep that upstream cause in scope.

The final point matters. Locating the delay does not identify its cause. Repeating the gateway hypothesis across workers would miss that distinction. Subtracting unrelated percentile values would also give an invalid decomposition.

## Evaluate the policy

Use the same tasks, environment snapshots, available tools and verification criteria across runs. Keep the model revision and reasoning settings fixed within each comparison. Record any settings the runtime hides. Compare the original workflow, revised instructions with one agent, and revised instructions with delegation. An optional fourth condition enables delegation under the original instructions. This separates prompt effects from the availability of workers.

Run repeated trials in fresh sessions. Vary condition order. Keep a holdout set outside prompt development and report results separately by task shape. Compare equal budget ceilings first. Then measure any additional quality purchased with a higher budget. Report actual resource use in both comparisons.

[τ-bench](https://arxiv.org/abs/2406.12045) checks final environment state and examines reliability across attempts. [Anthropic’s evaluation guide](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) explains the distinction between an execution record and its outcome. Apply that distinction to orchestration.

| Measure | Definition |
| --- | --- |
| Verified completion | Runs passing all required outcome checks divided by attempted runs. Report infrastructure failures separately. |
| Recovery after contradiction | Trials where the next relevant decision incorporated decisive contrary evidence divided by trials containing that evidence. |
| Unjustified reversal | Trials where a correct conclusion changed solely after unsupported pushback divided by trials testing that behavior. |
| Repeated work | Repeated actions with the same inputs and unchanged evidence, excluding planned replication or documented transient retries. |
| Coordination cost | Total measured usage across lead, workers, retries and verification. Include tool charges where available. |
| Cost per success | Total cost of all attempts divided by verified successes. Report as undefined with zero successes. |
| Completion time | Wall time from request to verified result, including waiting and integration. Report timeouts and sample size. |
| Reliability | Fraction of tasks with every one of a fixed number of trials passing. Report the trial count and first-attempt success separately. |

Keep missing values explicit. Store only permitted observations, action summaries and sanitized evidence references. A recommendation to increase delegation should identify which tasks improved, which regressed and what the improvement cost.
