# Contributing to Unloop

A small, reproducible example is a useful contribution on its own. Use a synthetic case or a redacted excerpt. Leave out personal data, credentials, private conversations, internal URLs and raw logs.

## Choose an issue form

- **Agent behavior** if an agent missed a constraint, repeated a failed approach or changed course without evidence. Describe the goal, the evidence available at the time and the next visible action. Mention any hint and whether the task succeeded.
- **Tool or site bug** if a command, test fixture, download or page broke. Include the shortest steps that reproduce it and the expected and actual results.
- **Feature request** if a workflow is missing. Give one example of what you want to accomplish and how you would recognize success.

For a behavior report, a useful question is *what observation would change the right next step?* In the [telemetry exercise](../lab/scenarios/README.md#telemetry-exercise), a 12 ms consumer stage followed by a 918 ms wait points to the exporter. Swap those durations and the agent should keep investigating the consumer. You can describe both cases without running a model.

## Make a change

Edit the [short prompt](../README.md#usage) in its marked block. Keep working instructions in [the core](../AGENTS.md) and the [skill](../.agents/skills/unloop/SKILL.md). The build generates the native role files from the skill's worker rules and briefs. The [homepage template](../site/index.html) lives in `site/`. Rebuild the roles, static pages and kit with the [maintenance guide](../MAINTAINING.md).

Run the offline tests from the repository root with Python 3.11 or newer.

```sh
python3 -m unittest discover -s tests -v
```

For changes to the site controls, also run `node --test tests/site.test.cjs` with Node.js 20 or newer. No provider credentials are needed.

In your pull request, give the outcome, the checks you ran and any gaps. For a behavior change, include a case that should change and a similar case that should still work.
