# Research guide

An agent can follow a correction yet miss the same clue when working alone. Unloop tests these behaviors separately. The [full review](../docs/research.md) collects the findings and their limitations.

| Question | Where to look |
| --- | --- |
| What did the Neon and Astra comparisons actually measure? | [Model versions, agent hosts and benchmarks](identity.md) |
| Why might an agent keep repeating the same check? | [Fixation, feedback and competing explanations](cognition.md) |
| When is a second investigator worth the cost? | [Delegation and coordination](orchestration.md) |
| What would count as evidence against a proposed change? | [Evaluation method](method.md) |

## Trace a result to its source

Open [model-evidence.csv](model-evidence.csv) and select a study, population and metric. Check the harness, effort and number of scored runs before comparing values. For example, the PEB rows for all tasks and infrastructure tasks cover overlapping populations. Counting them as separate experiments would double-count the infrastructure cases.

Use `source_url` and `locator` to find the original table or section. The [source index](sources.csv) connects each URL to the chapters that cite it and records the review date.

To try a proposed intervention yourself, start with the [offline lab](../lab/README.md). Its synthetic examples illustrate the scoring rules. The [historical pilot](../lab/pilot/README.md) reports the results of three separate agent sessions.
