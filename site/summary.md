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
