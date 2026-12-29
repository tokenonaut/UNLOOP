# What to measure before changing the prompt

Review date: 29 December 2026. Scope: Gemini 4 Neon, GPT-6.3 Astra and the software that coordinates their work.

The working hypothesis is that some failures persist because an agent keeps taking actions under a contradicted assumption. There are several other explanations. A missing tool can prevent the decisive check. A stale instruction can preserve an obsolete requirement. A verifier may reward only the first visible success. Each calls for a different intervention.

## Evidence map

| Observation | Evidence | Proposed intervention | Result that would challenge it |
| --- | --- | --- | --- |
| A change works once but disappears on rollout | [PEB, §§7–9](https://arxiv.org/html/2612.37838v1) | Inspect live and declared state. Rehearse a later event in a fixture. | Replay failures persist with the same inputs and checks. |
| A plausible first diagnosis dominates later work | [DistDebug-Bench, §4.3](https://web.eecs.umich.edu/~ryanph/paper/distdebugbench-neurips26.pdf) | Test one rival using a different signal. | The agent collects more traces but makes the same wrong decision. |
| An executor keeps retrying after its contract changes | [Antigravity models](https://antigravity.google/docs/models/) | Give plan repair to the lead on contradiction or repeated failure. | Workers keep using invalidated inputs. |
| More persistence improves some tasks and crosses boundaries on others | [Astra system card, §4.1.1.4.1](https://deploymentsafety.openai.com/gpt-6-3-astra/alignment) | Separate method failures from permission boundaries. | Either inappropriate action or unnecessary stopping increases. |
| A correction is accepted only after prompting | [Agent Arena, §3 and Fig. 10](https://arxiv.org/pdf/2612.27331v1) | Separate self-initiated pivots from prompted changes. | Only user-assisted performance improves. |
| Workers repeat one another | [Scaling study, v3](https://arxiv.org/html/2512.08296v3) | Use independent scopes and retain a sequential control. | Total work rises without a measured gain in correctness or latency. |

## How sources were selected

Three parallel reviews examined product identity, early commitment and coordination. A synthesis pass checked the reported metrics, version boundaries and evidence pointing in the opposite direction. Searches combined explicit model names with “tunnel vision”, “steerability”, “agent handoff”, “persistence”, “orchestrator”, “failure recovery”, “context files”, “matched budget” and “production engineering benchmark”.

The review favors versioned papers with methods and denominators for numbers. Vendor documentation establishes the supported workflow. Internal vendor tests describe their own conditions. Field reports motivate test cases only. We excluded unrelated uses of the model names, unsourced rankings and accounts lacking enough context to identify the system.

This is a targeted review. It does not cover every deployment. Public tests can reflect a specific provider, skill library, system prompt, permissions, sampling method, tool latency or model update. The cited material cannot recover proprietary prompts or establish why a model chose an action.

## Why keep the core short

In a [two-agent ablation](https://arxiv.org/abs/2607.27250v1), 288 evaluated runs across 17 tasks yielded no measurable correctness benefit from varying context injection. Some errors required implementation skills. A [policy wording study](https://arxiv.org/abs/2611.04367v1) found different adherence across four agent configurations. [OpenAI's harness account](https://openai.com/index/harness-engineering/) describes problems with a large standing instruction file. These findings motivate an optional detailed workflow.

## A testable rollout

1. **Freeze the baseline.** Keep the same task snapshot, model release, provider, tools, permissions, effort, context and total budget. Record the original profile. Check for inherited user instructions.
2. **Change one factor.** Compare the existing profile against the core alone. Then compare a single worker using the full playbook against the same playbook with delegation enabled. Use isolated sessions. Avoid loading the treatment from an ancestor folder during control runs.
3. **Vary task shape.** Include simple sequential work, missing tools, disputed diagnoses, evidence that supports the first diagnosis, user steering and stale branch inputs. Keep unseen cases outside the prompt development set.
4. **Collect observations.** Record the first contradictory observation, next relevant action, number of unchanged retries, branch invalidations and first independent verification. Capture only permitted tool events and outcome summaries.
5. **Score outcomes blind.** Use a fixed external check for the resulting state. For human judgment, hide profile labels, use two reviewers on disputed cases and record disagreements. Distinguish tool failure from a failed task. Never drop timeouts to improve results.
6. **Weigh the tradeoffs.** Report task-level paired changes, uncertainty, cost, retries, authorization failures and total elapsed time. Treat any new unauthorized action as a reason to block adoption. Keep the simpler policy if gains do not justify its cost.

A model swap changes the question. Report Neon with Antigravity as an external reference unless the harness, tools and effort are genuinely controlled. To compare planners, keep executors fixed too. Record actual handoffs rather than inferring them from configuration.

## Data notes

The CSV contains selected aggregate observations from published sources. Each row names the model, population, unit and locator. Values are rounded as published. Rows for intervals and scores describe the same experiment. Do not combine them as independent observations. A blank sample count means the row has no single count recoverable from that comparison.

The local lab uses original synthetic tasks. Its results cannot be pooled with published benchmark runs. The local false-completion flag uses binary acceptance criteria. PEB defines a different event with a score threshold and a separate harm category.
