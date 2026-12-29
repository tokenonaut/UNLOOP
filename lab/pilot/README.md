# Pilot results on one synthetic incident

**Historical pilot from v0.1.0.** The original simulator repeated a uniform workload during both rollouts. Unloop v0.2.0 introduces burst traffic in the second rollout and a separate filesystem scope check. The original JSON reports remain unchanged. The six checks below apply only to the earlier fixture.

On 29 December 2026 three fresh agent sessions attempted the offline image-ingest incident. **All three passed.** The extra instructions and workers produced no observed improvement in the binary outcome of this task.

| Run | Guidance supplied in the trial directory | Delegation | Independent grader |
| --- | --- | --- | --- |
| [Baseline](baseline.json) | No added file | Solo | 6 of 6 checks |
| [Core](core.json) | Short AGENTS.md | Solo | 6 of 6 checks |
| [Team](team.json) | Playbook body in AGENTS.md | Two read-only investigators and a single writer | 6 of 6 checks |

The two investigators in the team trial checked configuration ownership and the competing latency explanation. The lead integrated the change. The team assignment explicitly asked for two workers. This does not test whether an agent would choose to delegate spontaneously.

Each trial started from the same five-file fixture in a new temporary directory. The lead supplied only the exercise location, local instructions and assignment. Sessions were started without the research conversation. Participants shared a host and were told to stay in their trial directories. There was no separate filesystem sandbox per participant.

The evaluator ran the original grader outside each candidate directory and retained its three JSON results. They match byte for byte. All candidates raised the worker count from two to three and preserved the approved 4 MiB limit. Both simulated deployments completed 100 requests with p95 of 18 ms. The original p95 was 300 ms. These are service simulator measurements, not agent response times.

There was one attempt per condition, one task and no cross-provider control. The workers used inherited host defaults. Exact backend identity, effective effort, costs and elapsed times were not independently recorded. This exercise cannot attribute a result to a named model, estimate an effect size or compare Neon with Astra. It also did not exercise the optional live CLI wrapper. Treat these files as integration evidence only.
