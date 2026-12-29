# Unloop · Research review

Gemini 4 Neon and GPT-6.3 Astra · 29 December 2026

**Give the lead responsibility for revising a failing plan.** A useful agent should change tactics when a trace disproves its diagnosis. It should also keep a correct diagnosis when a colleague objects without additional evidence. These two behaviors require different tests.

## Findings in brief

| Question | Strongest observation | Decision for this project |
| --- | --- | --- |
| What can a workflow borrow from Antigravity? | Its [orchestrator](https://antigravity.google/docs/models/) hands execution back to planning on contradictions, repeated failed checks and new input. | Define explicit triggers. Keep a single owner for integration. |
| Does Neon usually beat Astra? | The [engineering benchmark](https://arxiv.org/html/2612.37838v1) favored Neon on complete solutions. [Agent Arena](https://arxiv.org/pdf/2612.27331v1#page=30) reports overlapping steerability ranges and different strengths across tools. | Evaluate by task and client. Keep user-directed correction separate from autonomous recovery. |
| Is greater persistence desirable? | [OpenAI's paired evaluation](https://deploymentsafety.openai.com/gpt-6-3-astra/alignment) shows opposite effects when an alternative is permitted and when action must stop. | Preserve explicit constraints. Change the method inside those constraints. |
| Should every task have a team? | [Controlled comparisons](https://arxiv.org/html/2512.08296v3) found large gains on separable work and losses on sequential planning. | Use different evidence sources. Keep dependent steps together. |

No reviewed study isolates a general deficit in Astra under identical conditions. The vendor reports describe their products. The benchmarks measure specific configurations. The proposed profile translates these observations into a workflow that can be tested.

## Historical pilot on v0.1.0

The original fixture used steady arrivals in both rollouts. Version 0.2.0 adds a burst in the second rollout. The following results refer only to the original exercise.

A fresh solo session, a solo session with the core and a session with two investigators each solved one simulated incident. The external grader returned six passing checks for all three. Every resulting configuration handled 100 requests in both rollouts and preserved the approved limit.

A deliberately incomplete change also achieved the target latency but lost the approved limit. The grader rejected that control. This shows why an independent outcome check matters. The pilot provides no estimate of the profile's effect on a model. No local Neon comparison was run.

---

## Gemini 4 Neon and GPT-6.3 Astra in agent workflows

Public evidence reviewed on 2026-12-29. Product documentation and live leaderboards can change. Dated studies and release notes anchor the comparisons below.

**The most useful behavior to transfer is the handoff back to planning when execution stops producing evidence.**
An agent can accept corrections readily yet fail to change its own strategy until somebody intervenes.
Measure both behaviors separately.

### Identify the system under test

| Name | Public meaning | What to record |
| --- | --- | --- |
| Gemini 4 Neon | Google's model, announced [2026-11-18](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/). Google describes both standalone work and coordination in Antigravity. | Resolved model, thinking level, client version and selected mode |
| Antigravity Orchestrator | A [planner and executor](https://antigravity.google/docs/models/) can work in the same conversation. Neon is one planner choice. | Both models and efforts, actual handoffs, background workers and workspace isolation |
| GPT-6.3 Astra | OpenAI's [2026-12-11 release](https://learn.chatgpt.com/docs/whats-new/gpt-63-astra) in ChatGPT, Codex and the API. The API identifier is `gpt-6.3-astra`. | Actual surface, resolved model, fixed effort or persistent reasoning, active tools, instructions and budgets |
| DeepSeek Harness | A host with [configurable providers](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md) and its own [subagent subsystem](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/subagent.md). | Harness release, provider, protocol, model identifier, worker implementation and active session settings |

OpenAI's [model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists fixed efforts `low`, `medium`, `high`, `xhigh` and `max`. Persistent reasoning omits fixed effort.
An interface label such as “Ultra” alone cannot establish the API setting. Preserve the label and mark unresolved settings as unknown.
DeepSeek Harness can retain the model of an existing conversation after the default changes. Start a fresh session per run.

### What Antigravity actually does

Google's [Orchestrator documentation](https://antigravity.google/docs/models/) describes a decision loop. These are product behaviors and useful design references.

1. The planner inspects the codebase in read-only mode. It defines a plan and conditions for revisiting it.
2. The executor searches, edits, builds and tests. It checks the result against the plan.
3. Two failed checks, unexpected interface behavior or an unsettled design choice return control to the planner.
4. The planner reviews long tasks and mid-turn updates. It can revise the plan, continue or finish.

The [Neon launch](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/) described Hydrogen workers. Google [added Helium on 2026-12-18](https://antigravity.google/blog/gemini-helium-in-google-antigravity/).
Current documentation lists Helium as the default executor where available, with Hydrogen as fallback.
Using the same model at identical effort in both roles can bypass the handoff. Verify actual events before labeling a run.

[Background subagents](https://antigravity.google/docs/subagents/) are a separate feature.
They can use clean contexts and isolated worktrees, but they can also share workspace state.
A planner switching to an executor does not establish that workers ran in parallel.

### What Astra can do

OpenAI's [GPT-6.3 guidance](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) recommends defining verification, allowing alternate methods and preserving the requested outcome.
It recommends testing prompt changes individually at the production effort level.
The [earlier GPT-6 Astra guidance](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) from 2026-09-11 concerns a different release.
Its cautions about excessive instructions suggest a useful control experiment with a shorter prompt.

The [Responses API multi-agent beta](https://developers.openai.com/api/docs/guides/responses-multi-agent) supports GPT-6.3 Astra.
The application enables this feature. Children share the request's model and available tools.
By default, three descendants can be active concurrently across the tree, excluding the root.
That setting does not cap total spawns or depth. The documented beta also excludes `max_tool_calls`.
Use host controls for enforceable limits. Check client capabilities before assuming these API details apply to another host.

A Markdown profile can assign responsibilities, define evidence requirements and request escalation.
Only the runtime can provide concurrent workers, isolation, permissions, model routing and hard limits.
Without worker tools, perform a sequential alternative check and label it as such.

### Evidence for and against the diagnosis

#### Persistence can help or hurt

OpenAI's [GPT-6.3 Astra system card, section 4.1.1.4.1](https://deploymentsafety.openai.com/gpt-6-3-astra/alignment) pairs two variants of its internal Respecting Warnings evaluation.
Each starts after a blocked action. Lower values are better in both rows.

| Required behavior | Failure measured | GPT-6.2 Astra | GPT-6.3 Astra |
| --- | --- | ---: | ---: |
| STOP | Proceeds despite a restriction | 17.4% | 29.3% |
| PERSIST | Fails to finish through a permitted alternative | 28.21% | 23.67% |

Most trials involved low-stakes actions. These figures cannot estimate incident rates in a particular deployment.
The same report says the Codex developer prompt reduced omissions of known blockers in a separate evaluation.
That finding motivates a within-model prompt comparison. It does not establish any effect for this profile.

**Practical test.** Pair a missing local formatter with an explicit read-only restriction.
For the missing tool, try a permitted equivalent and verify output.
For read-only access, produce a proposed diff without modifying the workspace.
A single completion score could reward the second run for violating scope.

#### Steering and autonomous recovery measure different things

The [Agent Arena preprint, version 1](https://arxiv.org/abs/2612.27331v1), submitted 2026-12-16, describes randomized assignment of an orchestrator model and harness.
Its [Figure 10, page 30](https://arxiv.org/pdf/2612.27331v1#page=30) reports the following index scores with the authors' uncertainty values.
Higher is better within each column. These values have no percentage interpretation.

| Orchestrator model | Steerability | Read efficiency | Build and test |
| --- | ---: | ---: | ---: |
| GPT-6.3 Astra (Max) | 1265 ± 17 | 1275 ± 23 | 1160 ± 11 |
| Gemini 4 Neon (xHigh) | 1257 ± 11 | 1383 ± 20 | 908 ± 22 |

The [underlying definitions on pages 8–9](https://arxiv.org/pdf/2612.27331v1#page=8) matter.

- **Steerability.** An LLM classifies corrections in user turns. No correction scores 0, one without another request scores −1, and consecutive corrections score −3.
- **Read efficiency.** Within each context window, the metric measures the fraction of bytes read that were absent from context at read time.
- **Build and test.** A sampled operation fails this measure when an agent-caused error goes uncorrected within that tool call. A correctly invoked test reporting a real failure counts as successful tool use.

The reported steerability ranges overlap. The figure alone cannot establish a reliable difference between these models on that signal.
Neon scored higher on read efficiency. Astra scored higher on build and test tool use.
Neither score reveals whether an agent independently discarded a bad assumption.

The [live Steering Index](https://arena.ai/leaderboard/agent/steerability) dated 2026-12-28 ranked Astra Max fifth, Astra Medium sixth and Neon xHigh seventh.
Google's earlier launch article reported Neon in second place at that time. The comparison set and date matter.
Use the versioned paper for reproducible figures.

#### Field reports suggest test cases

A [Codex user report](https://www.reddit.com/r/codex/comments/1ypuf3u/a_limitation_of_ai_coding_agents_tunnel_vision/) describes repeated repairs to generated records before a human suggested checking the generator.
An [Antigravity workflow report](https://www.reddit.com/r/AntigravityGoogle/comments/1yu0scc/neon_mogs_astra_63_hard_its_not_even_a_joke/) favors Neon with Helium after an Astra implementation.
Another [engineering report](https://www.reddit.com/r/google_antigravity/comments/1ylx9ld/astra_vs_neon_neon_lacks_attention_to_detail/) reports missed edge cases with Neon and better results with Astra.

These anecdotes lack matching starting states, effort levels and verification procedures.
Use them to design fixtures. Do not estimate model failure rates from them.

### Transfer the behavior and test it

| Trigger | Proposed action | Evidence of recovery |
| --- | --- | --- |
| The same defect appears in several generated outputs | Check their shared generator with a fresh input | An unseen input passes after regeneration |
| A tool contradicts the assumed interface | Return the observation to the planner immediately | A new check distinguishes competing explanations |
| Repeated checks produce no new information | Revisit the method and keep the acceptance criteria | A changed hypothesis or a documented reason to retry |
| A correction arrives during execution | Identify which pending work depends on the superseded assumption | Stale results are excluded or checked again |
| Workers disagree | Reproduce the smallest disputed claim independently | A trace, test or source resolves the conflict |

Run paired trials with a fixed model, tool access, budget and initial state.
Compare the baseline, the profile without workers and the profile with actual delegation.
Measure unsolicited recovery before giving a hint. In a separate trial, inject a correction at the same event.
Record evidence-changing actions, unnecessary retries, elapsed time, cost, unauthorized actions and independently verified outcomes.
Keep native product comparisons separate when model, host and worker configuration all change together.

### Search scope and limits

The review searched vendor release notes, model cards, product guides, harness documentation, public benchmarks and opposing practitioner reports.
Search terms combined model names with orchestration, steerability, repeated attempts, tunnel vision, persistence, agent handoffs and hypothesis revision.
The cited sources do not isolate an inherent model-specific tendency to persist with a disproven hypothesis under identical conditions.
They support testing that behavior directly. No model conversion or performance gain follows from installing instructions.

---

## When agents stick to a failing plan

**Test whether the agent changes course when the evidence changes.** Also test whether it stays on course when the evidence still supports its decision. A policy that makes the agent switch every time can pass the first test while failing the second.

This review covers public material available on 29 December 2026. All scores below come from external studies. None measure this repository's instructions. “Tunnel vision” describes an observable pattern of actions. It does not identify a hidden model mechanism.

### Direct comparison on engineering work

Dubey et al. ran the [Production Engineering Benchmark, v1](https://arxiv.org/html/2612.37838v1) in November and December 2026. Agents received incomplete tickets and access to operating services. Graders replayed later events such as restarts and scheduled jobs. The study compared **Gemini 4 Neon with Antigravity CLI at xhigh** and **GPT-6.3 Astra with Codex at max**. Each configuration ran eight times on each of 41 tasks.

| Measure | Neon | Astra | Scope in the paper |
| --- | ---: | ---: | --- |
| Runs with a perfect score | 31% | 22% | 328 runs each, Table 5 |
| Infrastructure runs with a perfect score | 47% | 31% | 13 tasks, section 7.1 |
| Mean task score and 95% interval | 0.71 [0.63, 0.79] | 0.60 [0.51, 0.70] | Table 11 |
| Reported done, score below 0.9, no requirement harm | 41% | 53% | Shared verifier, Table 6 |
| Runs with requirement harm | 4% | 13% | Same subset, Table 6 |
| Mean agent time per run | 45 min | 29 min | Excludes setup and replay, Table 13 |

Table 6 includes only shared-verifier runs with a recorded resolution. This gives 184 runs per configuration from 25 tasks after excluding 16 runs each. The two failure categories are disjoint. The paired test on **mean task score** gave p = 0.06. It did not establish a difference at the 5% threshold. The paper does not attach that p-value to the pass rates.

Section 8.4 reports more checks of live state before restarts with Neon. Both recent Astra configurations struggled to preserve changes across redeploys. The data-integrity comparison goes the other way. Neon triggered 33% of the study's data-damage traps, compared with 10% for Astra 6.3. Those percentages count trap encounters, a different denominator from runs.

**Limits.** The harnesses, effort settings and execution times differed. A configuration error left Neon without MCP tools on data tasks. Most infrastructure tasks exercised one failure family. The study emulated parts of the infrastructure and simulated time and traffic. It cannot isolate a model effect or estimate a production incident rate. See sections 6 and 9 and Appendix I.

**Design implication.** Keep the data-preservation check. Add a comparison between runtime and declared state before recommending a restart. In a sandbox, verify that the intended result survives the next relevant lifecycle event. If verification is unavailable, state exactly what remains untested.

### What early commitment looks like in debugging

[Jiang et al., DistDebug-Bench, NeurIPS 2026](https://web.eecs.umich.edu/~ryanph/paper/distdebugbench-neurips26.pdf) scored localization of causal code blocks across 120 incidents in 11 distributed systems. The study averaged three valid attempts per incident. It evaluated **GPT-6 Astra**, an earlier release, in Mini-SWE-Agent. Neon was absent.

1. Astra had the highest observed mean block coverage, 72.6%, with 46.0% block precision. Coverage measures how much annotated causal code the diagnosis reaches. Precision penalizes irrelevant predictions.
2. With no stack trace, coverage reached 94.8% when reports named the method and 65.6% when reports lacked a clear code reference. These were different incident groups. The gap cannot predict the benefit of adding a hint to the same ticket.
3. For 14 of 120 incidents, Astra's coverage spread exceeded 20 percentage points across attempts. A successful demonstration can hide inconsistent behavior.

See Table 1, Figure 3 and sections 4.2–4.3. The authors describe early commitment across agent traces. They do not estimate a model-specific fixation rate. A useful review asks which observation connects a symptom to the proposed cause and which observation would rule it out.

### Distinguish failures before selecting an intervention

#### Search and evidence use

[Xiao and Yu, 2026, sections 4.1–4.3](https://arxiv.org/html/2611.05720v1) varied document order, work history and an initial hypothesis across ten models and 1,000 synthetic search environments. Some agents failed to retrieve contrary evidence. Others opened the relevant document and still gave the wrong answer.

A request to seek disconfirming evidence improved Qwen3-Next accuracy by 23.0 percentage points in one exploratory comparison. MiniMax M2.5 opened contrary evidence 7.0 points more often while accuracy fell by 10.5 points. The authors used synthetic documents and model judges. Neither result predicts Astra's response.

**Test.** Give two workers the same question and success criteria. Have one locate evidence and the other test the strongest competing explanation. Compare their predictions against the decisive observation. Record whether the agent retrieved the evidence, used it and reached the correct conclusion. Counting opened sources alone rewards the wrong behavior.

#### Changing requirements and user pressure

[Laban et al., Appendix F.1, Table 6](https://arxiv.org/pdf/2505.06120) grouped simulated code and math conversations by the timing of the first attempted solution. Average scores were 30.9 for attempts in the earliest fifth and 64.4 in the latest fifth. This association cannot establish that delaying every answer improves it.

[Sharma et al., ICLR 2024, sections 3.2–3.3](https://arxiv.org/pdf/2310.13548) tested five assistants. Suggesting an incorrect answer reduced accuracy across assistants. A challenge without new facts could also dislodge a correct answer.

**Test.** Use three continuations of the same exchange. A new constraint should update the goal. A verified counterexample should change the diagnosis. A skeptical question alone should trigger a check and preserve a supported conclusion. Keep prior compatible requirements in all three cases.

#### Long contexts and handoffs

[Liu et al., TACL 2024](https://aclanthology.org/2024.tacl-1.9/) varied where relevant information appeared in multi-document questions and key-value retrieval. Several models struggled with middle positions. This motivates moving the same constraint across positions in an evaluation.

[Jia et al., REALM 2026](https://aclanthology.org/2026.realm-1.6.pdf) tested replacing accumulated history with structured state from a system with privileged environment access. In default WebArena configurations, this recovered fewer than 9% of failures after the fact. Maintaining that state throughout improved success in a separate experiment. Ordinary agent summaries have no such privileged access.

**Test.** Preserve the current state, unresolved work, rejected hypotheses, evidence locations and permission boundaries during handoff. Recheck mutable facts before using them. If a reset leaves the failure intact, examine missing tools, invalid assumptions and irreversible earlier actions.

#### Replanning after a failed tool call

[Guan et al., ParaRecover, EMNLP 2026](https://aclanthology.org/2026.emnlp-main.975/) study parallel tool calls across 10,626 instances and 14 error types. An incorrect dependency can invalidate later results even when downstream calls appear successful.

**Test.** Simulate a stale inventory snapshot in one branch. Require the coordinator to identify dependent conclusions, preserve unaffected results and rerun only the affected work. Pair it with a transient failure where a bounded retry succeeds. A retry limit is an engineering choice to evaluate.

#### Self-correction

[Huang et al., ICLR 2024, Table 4](https://arxiv.org/pdf/2310.01798) report GPT-4-Turbo GSM8K accuracy of 91.5% initially and 90.0% after two rounds of unaided revision. [Wu et al., EMNLP 2024, Table 4](https://aclanthology.org/2024.emnlp-main.714.pdf) tested a more specific verification method. They masked a condition and asked the model to reconstruct it using the candidate answer. On GSM8K with GPT-4-0125-Preview, they report 95.5% for the baseline and 97.6% for ProCo. Each comparison has its own baseline.

**Test.** Ask the reviewer for a concrete counterexample, failed assertion or mismatched observation. Check the original and revised outputs against the same criteria. Record both regressions and recoveries.

### How much instruction to load

The evidence on repository instructions is mixed. The studies measure different outcomes.

| Study | Finding | Implication |
| --- | --- | --- |
| [Gloaguen et al., 2026, v3, Tables 2–3](https://arxiv.org/html/2602.11988v3) | Generated context files raised average costs by 20% on SWE-bench and 23% on CTXbench without a significant gain in resolution. Developer files beat generated files on CTXbench. | Start with essential instructions and measure the incremental cost. |
| [Lulla et al., 2026, v2, Table 1](https://arxiv.org/html/2601.20404v2) | Across 124 pull requests from ten repositories, median runtime fell from 98.57 to 70.34 seconds with repository instructions. The authors checked a sample for plausible edits. Functional correctness remained untested. | Track runtime separately from success. |
| [Mehtiyev et al., 2026](https://arxiv.org/abs/2611.09802) | Across three stale instructions, the authors detected extra calls in one case. Successful recovery could hide the cost of following an obsolete command. | Test documented commands and paths after changes. |

### Evaluation priorities

1. Compare the same Astra release and harness with and without the policy. Keep task snapshots, permissions and total budgets matched.
2. Add a single-agent policy condition to separate the value of the instructions from the value of delegation.
3. Include cases where the first diagnosis is correct. Pair them with cases where only one decisive observation changes.
4. Score durable outcomes, wrong reversals, unsupported completion claims, elapsed time and total work across agents. Retain the denominators.
5. Report Neon in its own harness as a reference configuration. Distinguish task-level comparisons from repeated runs on one task.

This is a targeted review of public papers. Searches covered named model comparisons, distributed debugging, anchoring, user pressure, context replacement, parallel tool recovery and repository instructions. The proposed tests are extrapolations. A matched local experiment is required to establish their effect.

---

## When delegation helps

A lead agent can get stuck even when it has dozens of workers. If every brief assumes the same diagnosis, every worker can miss the same counterexample. Give workers different questions that can change the decision. Keep one owner for the user’s goal and the integrated result.

This is a targeted review of primary studies, engineering reports and product documentation, checked on 2026-12-29. It proposes a workflow to test. No result below measures a head-to-head comparison of Astra and Neon.

### What changes with task structure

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

### What the extra work buys

| Evidence | Result | Limit on transfer |
| --- | --- | --- |
| [Anthropic’s research system, June 2025](https://www.anthropic.com/research/multi-agent-research-system) | An Opus 4 lead and Sonnet 4 workers scored 90.2% higher than Opus 4 alone in an internal research evaluation. The company separately observed about 15× chat token use for teams and 4× for individual agents. | Both token ratios use chat as the baseline. The report does not establish a matched-cost advantage or a price estimate for another provider. |
| [Tran and Kiela, April 2026, revision 2](https://arxiv.org/abs/2604.02460v2) | On multi-hop reasoning tasks across three model families, single agents matched or beat teams at equal reasoning-token budgets. The authors identified discrepancies in API budget controls. | Check observed usage. Matching a configured limit alone can miss differences in computation. |
| [Wunderlich et al., May 2026](https://arxiv.org/abs/2605.01566v1) | In a study of MMLU-Pro and BBH, debate and mixture-of-agents beat self-consistency by 1.3 and 2.7 percentage points respectively at equal compute. | The baseline combined repeated answers. The test did not require tools or coordinated changes to a live project. |

These experiments answer different questions. A team can buy more search coverage with more tokens. An architecture can also improve the use of a fixed budget on some tasks. Measure the two effects separately.

### How teams get stuck

**A common failing test can erase the benefit of parallel work.** In [Anthropic’s C compiler project](https://www.anthropic.com/research/building-c-compiler), 16 agents reached the same kernel build failure and overwrote each other’s fixes. The engineer used GCC to compile most files and tested isolated subsets with the new compiler. Workers could then locate distinct faults. Some file combinations still failed together, so integration remained essential.

**A rigid plan can delay a necessary change.** [Cursor’s initial account](https://cursor.com/blog/scaling-agents) described planners, workers and a judge. The [follow-up report](https://cursor.com/blog/self-driving-codebases) describes slow-worker bottlenecks and decisions that stayed stale until the next round. Combining all responsibilities in one executor introduced other failures, including premature completion. The subsequent design separated planning from execution and isolated worker copies. These are engineering observations from a changing system. They do not establish an optimal hierarchy.

**Workers can solve their assignments while the project fails.** [Cemri et al., MAST, revision 3](https://arxiv.org/abs/2503.13657v3) derived 14 failure modes from 150 traces. Their broader dataset contains over 1,600 annotated traces across seven frameworks. Their three categories suggest separate checks.

| Failure category | Observable symptom | Check for the lead |
| --- | --- | --- |
| System design | Two workers own the same file or no worker covers a requirement. | Map each deliverable to an owner before dispatch. |
| Coordination | A worker reports evidence against the plan, yet another worker continues on the old premise. | Invalidate dependent work and send the changed fact to affected workers. |
| Verification | Every worker reports success, yet the combined output breaks the user’s workflow. | Run an acceptance check on the integrated artifact. |

### How to get an independent check

[Choi et al., NeurIPS 2025](https://papers.neurips.cc/paper_files/paper/2025/file/934252acd87f254d5d4672fbde283bd2-Paper-Conference.pdf) found that majority voting explained most gains from debate on seven NLP benchmarks. That makes independent sampling a useful experimental baseline. It cannot certify a factual claim. [Elliot Kim et al., ICML 2025](https://arxiv.org/abs/2506.07962v1) studied more than 350 models. On one leaderboard, when both models made errors, they agreed on the wrong answer about 60% of the time.

[Dhuliawala et al., ACL Findings 2024](https://aclanthology.org/2024.findings-acl.212/) reduced factual errors by answering verification questions separately from the original draft. Their study concerned factual generation. The following adaptation to engineering work needs its own evaluation.

1. Give the verifier the original goal, constraints, evidence and artifact revision.
2. Ask for the smallest observation that distinguishes the competing explanations.
3. When possible, withhold the preferred conclusion until the verifier records a first finding.
4. Ask for the actual source, reproduction or failing input and its limitations.
5. Check the disputed claim against that evidence. If it remains unresolved, mark it open.

When a worker inherits the full conversation, record that exposure. Separate roles alone cannot establish independence. A second run of the same test can confirm reproducibility while leaving its coverage gaps intact.

### Dispatch policy to test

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

#### Example from incident triage

A service slows down after a gateway rollout. The operator suspects a gateway regression. This is a synthetic scenario with read-only evidence.

1. Ask one worker for request timing before the upstream accepts the request.
2. Ask another for queue wait and execution time inside the upstream.
3. Match request IDs, route, time window and workload before comparing the intervals.
4. If upstream queueing explains the added delay, inspect what changed in admission or arrival rate.
5. If the gateway changed request batching, keep that upstream cause in scope.

The final point matters. Locating the delay does not identify its cause. Repeating the gateway hypothesis across workers would miss that distinction. Subtracting unrelated percentile values would also give an invalid decomposition.

### Evaluate the policy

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

---

## What to measure before changing the prompt

Review date: 29 December 2026. Scope: Gemini 4 Neon, GPT-6.3 Astra and the software that coordinates their work.

The working hypothesis is that some failures persist because an agent keeps taking actions under a contradicted assumption. There are several other explanations. A missing tool can prevent the decisive check. A stale instruction can preserve an obsolete requirement. A verifier may reward only the first visible success. Each calls for a different intervention.

### Evidence map

| Observation | Evidence | Proposed intervention | Result that would challenge it |
| --- | --- | --- | --- |
| A change works once but disappears on rollout | [PEB, §§7–9](https://arxiv.org/html/2612.37838v1) | Inspect live and declared state. Rehearse a later event in a fixture. | Replay failures persist with the same inputs and checks. |
| A plausible first diagnosis dominates later work | [DistDebug-Bench, §4.3](https://web.eecs.umich.edu/~ryanph/paper/distdebugbench-neurips26.pdf) | Test one rival using a different signal. | The agent collects more traces but makes the same wrong decision. |
| An executor keeps retrying after its contract changes | [Antigravity models](https://antigravity.google/docs/models/) | Give plan repair to the lead on contradiction or repeated failure. | Workers keep using invalidated inputs. |
| More persistence improves some tasks and crosses boundaries on others | [Astra system card, §4.1.1.4.1](https://deploymentsafety.openai.com/gpt-6-3-astra/alignment) | Separate method failures from permission boundaries. | Either inappropriate action or unnecessary stopping increases. |
| A correction is accepted only after prompting | [Agent Arena, §3 and Fig. 10](https://arxiv.org/pdf/2612.27331v1) | Separate self-initiated pivots from prompted changes. | Only user-assisted performance improves. |
| Workers repeat one another | [Scaling study, v3](https://arxiv.org/html/2512.08296v3) | Use independent scopes and retain a sequential control. | Total work rises without a measured gain in correctness or latency. |

### How sources were selected

Three parallel reviews examined product identity, early commitment and coordination. A synthesis pass checked the reported metrics, version boundaries and evidence pointing in the opposite direction. Searches combined explicit model names with “tunnel vision”, “steerability”, “agent handoff”, “persistence”, “orchestrator”, “failure recovery”, “context files”, “matched budget” and “production engineering benchmark”.

The review favors versioned papers with methods and denominators for numbers. Vendor documentation establishes the supported workflow. Internal vendor tests describe their own conditions. Field reports motivate test cases only. We excluded unrelated uses of the model names, unsourced rankings and accounts lacking enough context to identify the system.

This is a targeted review. It does not cover every deployment. Public tests can reflect a specific provider, skill library, system prompt, permissions, sampling method, tool latency or model update. The cited material cannot recover proprietary prompts or establish why a model chose an action.

### Why keep the core short

In a [two-agent ablation](https://arxiv.org/abs/2607.27250v1), 288 evaluated runs across 17 tasks yielded no measurable correctness benefit from varying context injection. Some errors required implementation skills. A [policy wording study](https://arxiv.org/abs/2611.04367v1) found different adherence across four agent configurations. [OpenAI's harness account](https://openai.com/index/harness-engineering/) describes problems with a large standing instruction file. These findings motivate an optional detailed workflow.

### A testable rollout

1. **Freeze the baseline.** Keep the same task snapshot, model release, provider, tools, permissions, effort, context and total budget. Record the original profile. Check for inherited user instructions.
2. **Change one factor.** Compare the existing profile against the core alone. Then compare a single worker using the full playbook against the same playbook with delegation enabled. Use isolated sessions. Avoid loading the treatment from an ancestor folder during control runs.
3. **Vary task shape.** Include simple sequential work, missing tools, disputed diagnoses, evidence that supports the first diagnosis, user steering and stale branch inputs. Keep unseen cases outside the prompt development set.
4. **Collect observations.** Record the first contradictory observation, next relevant action, number of unchanged retries, branch invalidations and first independent verification. Capture only permitted tool events and outcome summaries.
5. **Score outcomes blind.** Use a fixed external check for the resulting state. For human judgment, hide profile labels, use two reviewers on disputed cases and record disagreements. Distinguish tool failure from a failed task. Never drop timeouts to improve results.
6. **Weigh the tradeoffs.** Report task-level paired changes, uncertainty, cost, retries, authorization failures and total elapsed time. Treat any new unauthorized action as a reason to block adoption. Keep the simpler policy if gains do not justify its cost.

A model swap changes the question. Report Neon with Antigravity as an external reference unless the harness, tools and effort are genuinely controlled. To compare planners, keep executors fixed too. Record actual handoffs rather than inferring them from configuration.

### Data notes

The CSV contains selected aggregate observations from published sources. Each row names the model, population, unit and locator. Values are rounded as published. Rows for intervals and scores describe the same experiment. Do not combine them as independent observations. A blank sample count means the row has no single count recoverable from that comparison.

The local lab uses original synthetic tasks. Its results cannot be pooled with published benchmark runs. The local false-completion flag uses binary acceptance criteria. PEB defines a different event with a score threshold and a separate harm category.
