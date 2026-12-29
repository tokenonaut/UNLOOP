# Gemini 4 Neon and GPT-6.3 Astra in agent workflows

Public evidence reviewed on 2026-12-29. Product documentation and live leaderboards can change. Dated studies and release notes anchor the comparisons below.

**The most useful behavior to transfer is the handoff back to planning when execution stops producing evidence.**
An agent can accept corrections readily yet fail to change its own strategy until somebody intervenes.
Measure both behaviors separately.

## Identify the system under test

| Name | Public meaning | What to record |
| --- | --- | --- |
| Gemini 4 Neon | Google's model, announced [2026-11-18](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/). Google describes both standalone work and coordination in Antigravity. | Resolved model, thinking level, client version and selected mode |
| Antigravity Orchestrator | A [planner and executor](https://antigravity.google/docs/models/) can work in the same conversation. Neon is one planner choice. | Both models and efforts, actual handoffs, background workers and workspace isolation |
| GPT-6.3 Astra | OpenAI's [2026-12-11 release](https://learn.chatgpt.com/docs/whats-new/gpt-63-astra) in ChatGPT, Codex and the API. The API identifier is `gpt-6.3-astra`. | Actual surface, resolved model, fixed effort or persistent reasoning, active tools, instructions and budgets |
| DeepSeek Harness | A host with [configurable providers](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md) and its own [subagent subsystem](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/subagent.md). | Harness release, provider, protocol, model identifier, worker implementation and active session settings |

OpenAI's [model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra) lists fixed efforts `low`, `medium`, `high`, `xhigh` and `max`. Persistent reasoning omits fixed effort.
An interface label such as “Ultra” alone cannot establish the API setting. Preserve the label and mark unresolved settings as unknown.
DeepSeek Harness can retain the model of an existing conversation after the default changes. Start a fresh session per run.

## What Antigravity actually does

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

## What Astra can do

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

## Evidence for and against the diagnosis

### Persistence can help or hurt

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

### Steering and autonomous recovery measure different things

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

### Field reports suggest test cases

A [Codex user report](https://www.reddit.com/r/codex/comments/1ypuf3u/a_limitation_of_ai_coding_agents_tunnel_vision/) describes repeated repairs to generated records before a human suggested checking the generator.
An [Antigravity workflow report](https://www.reddit.com/r/AntigravityGoogle/comments/1yu0scc/neon_mogs_astra_63_hard_its_not_even_a_joke/) favors Neon with Helium after an Astra implementation.
Another [engineering report](https://www.reddit.com/r/google_antigravity/comments/1ylx9ld/astra_vs_neon_neon_lacks_attention_to_detail/) reports missed edge cases with Neon and better results with Astra.

These anecdotes lack matching starting states, effort levels and verification procedures.
Use them to design fixtures. Do not estimate model failure rates from them.

## Transfer the behavior and test it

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

## Search scope and limits

The review searched vendor release notes, model cards, product guides, harness documentation, public benchmarks and opposing practitioner reports.
Search terms combined model names with orchestration, steerability, repeated attempts, tunnel vision, persistence, agent handoffs and hypothesis revision.
The cited sources do not isolate an inherent model-specific tendency to persist with a disproven hypothesis under identical conditions.
They support testing that behavior directly. No model conversion or performance gain follows from installing instructions.
