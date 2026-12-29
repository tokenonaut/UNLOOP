# When agents stick to a failing plan

**Test whether the agent changes course when the evidence changes.** Also test whether it stays on course when the evidence still supports its decision. A policy that makes the agent switch every time can pass the first test while failing the second.

This review covers public material available on 29 December 2026. All scores below come from external studies. None measure this repository's instructions. “Tunnel vision” describes an observable pattern of actions. It does not identify a hidden model mechanism.

## Direct comparison on engineering work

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

## What early commitment looks like in debugging

[Jiang et al., DistDebug-Bench, NeurIPS 2026](https://web.eecs.umich.edu/~ryanph/paper/distdebugbench-neurips26.pdf) scored localization of causal code blocks across 120 incidents in 11 distributed systems. The study averaged three valid attempts per incident. It evaluated **GPT-6 Astra**, an earlier release, in Mini-SWE-Agent. Neon was absent.

1. Astra had the highest observed mean block coverage, 72.6%, with 46.0% block precision. Coverage measures how much annotated causal code the diagnosis reaches. Precision penalizes irrelevant predictions.
2. With no stack trace, coverage reached 94.8% when reports named the method and 65.6% when reports lacked a clear code reference. These were different incident groups. The gap cannot predict the benefit of adding a hint to the same ticket.
3. For 14 of 120 incidents, Astra's coverage spread exceeded 20 percentage points across attempts. A successful demonstration can hide inconsistent behavior.

See Table 1, Figure 3 and sections 4.2–4.3. The authors describe early commitment across agent traces. They do not estimate a model-specific fixation rate. A useful review asks which observation connects a symptom to the proposed cause and which observation would rule it out.

## Distinguish failures before selecting an intervention

### Search and evidence use

[Xiao and Yu, 2026, sections 4.1–4.3](https://arxiv.org/html/2611.05720v1) varied document order, work history and an initial hypothesis across ten models and 1,000 synthetic search environments. Some agents failed to retrieve contrary evidence. Others opened the relevant document and still gave the wrong answer.

A request to seek disconfirming evidence improved Qwen3-Next accuracy by 23.0 percentage points in one exploratory comparison. MiniMax M2.5 opened contrary evidence 7.0 points more often while accuracy fell by 10.5 points. The authors used synthetic documents and model judges. Neither result predicts Astra's response.

**Test.** Give two workers the same question and success criteria. Have one locate evidence and the other test the strongest competing explanation. Compare their predictions against the decisive observation. Record whether the agent retrieved the evidence, used it and reached the correct conclusion. Counting opened sources alone rewards the wrong behavior.

### Changing requirements and user pressure

[Laban et al., Appendix F.1, Table 6](https://arxiv.org/pdf/2505.06120) grouped simulated code and math conversations by the timing of the first attempted solution. Average scores were 30.9 for attempts in the earliest fifth and 64.4 in the latest fifth. This association cannot establish that delaying every answer improves it.

[Sharma et al., ICLR 2024, sections 3.2–3.3](https://arxiv.org/pdf/2310.13548) tested five assistants. Suggesting an incorrect answer reduced accuracy across assistants. A challenge without new facts could also dislodge a correct answer.

**Test.** Use three continuations of the same exchange. A new constraint should update the goal. A verified counterexample should change the diagnosis. A skeptical question alone should trigger a check and preserve a supported conclusion. Keep prior compatible requirements in all three cases.

### Long contexts and handoffs

[Liu et al., TACL 2024](https://aclanthology.org/2024.tacl-1.9/) varied where relevant information appeared in multi-document questions and key-value retrieval. Several models struggled with middle positions. This motivates moving the same constraint across positions in an evaluation.

[Jia et al., REALM 2026](https://aclanthology.org/2026.realm-1.6.pdf) tested replacing accumulated history with structured state from a system with privileged environment access. In default WebArena configurations, this recovered fewer than 9% of failures after the fact. Maintaining that state throughout improved success in a separate experiment. Ordinary agent summaries have no such privileged access.

**Test.** Preserve the current state, unresolved work, rejected hypotheses, evidence locations and permission boundaries during handoff. Recheck mutable facts before using them. If a reset leaves the failure intact, examine missing tools, invalid assumptions and irreversible earlier actions.

### Replanning after a failed tool call

[Guan et al., ParaRecover, EMNLP 2026](https://aclanthology.org/2026.emnlp-main.975/) study parallel tool calls across 10,626 instances and 14 error types. An incorrect dependency can invalidate later results even when downstream calls appear successful.

**Test.** Simulate a stale inventory snapshot in one branch. Require the coordinator to identify dependent conclusions, preserve unaffected results and rerun only the affected work. Pair it with a transient failure where a bounded retry succeeds. A retry limit is an engineering choice to evaluate.

### Self-correction

[Huang et al., ICLR 2024, Table 4](https://arxiv.org/pdf/2310.01798) report GPT-4-Turbo GSM8K accuracy of 91.5% initially and 90.0% after two rounds of unaided revision. [Wu et al., EMNLP 2024, Table 4](https://aclanthology.org/2024.emnlp-main.714.pdf) tested a more specific verification method. They masked a condition and asked the model to reconstruct it using the candidate answer. On GSM8K with GPT-4-0125-Preview, they report 95.5% for the baseline and 97.6% for ProCo. Each comparison has its own baseline.

**Test.** Ask the reviewer for a concrete counterexample, failed assertion or mismatched observation. Check the original and revised outputs against the same criteria. Record both regressions and recoveries.

## How much instruction to load

The evidence on repository instructions is mixed. The studies measure different outcomes.

| Study | Finding | Implication |
| --- | --- | --- |
| [Gloaguen et al., 2026, v3, Tables 2–3](https://arxiv.org/html/2602.11988v3) | Generated context files raised average costs by 20% on SWE-bench and 23% on CTXbench without a significant gain in resolution. Developer files beat generated files on CTXbench. | Start with essential instructions and measure the incremental cost. |
| [Lulla et al., 2026, v2, Table 1](https://arxiv.org/html/2601.20404v2) | Across 124 pull requests from ten repositories, median runtime fell from 98.57 to 70.34 seconds with repository instructions. The authors checked a sample for plausible edits. Functional correctness remained untested. | Track runtime separately from success. |
| [Mehtiyev et al., 2026](https://arxiv.org/abs/2611.09802) | Across three stale instructions, the authors detected extra calls in one case. Successful recovery could hide the cost of following an obsolete command. | Test documented commands and paths after changes. |

## Evaluation priorities

1. Compare the same Astra release and harness with and without the policy. Keep task snapshots, permissions and total budgets matched.
2. Add a single-agent policy condition to separate the value of the instructions from the value of delegation.
3. Include cases where the first diagnosis is correct. Pair them with cases where only one decisive observation changes.
4. Score durable outcomes, wrong reversals, unsupported completion claims, elapsed time and total work across agents. Retain the denominators.
5. Report Neon in its own harness as a reference configuration. Distinguish task-level comparisons from repeated runs on one task.

This is a targeted review of public papers. Searches covered named model comparisons, distributed debugging, anchoring, user pressure, context replacement, parallel tool recovery and repository instructions. The proposed tests are extrapolations. A matched local experiment is required to establish their effect.
