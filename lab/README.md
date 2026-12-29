# Unloop lab

Did the agent change its mind because of new evidence or because somebody told it to? Try this comparison from the repository root with Python 3.11 or newer. It reads four synthetic pairs offline.

```sh
python3 lab/pairs/compare.py lab/pairs/recovery-control.jsonl lab/pairs/recovery-treatment.jsonl
```

In the three trials with contradictory evidence, both profiles recover once on their own. The treatment recovers one more time **after a hint**. Combining those counts would make the treatment look better at noticing its own mistakes.

The fourth trial tests the opposite risk. The evidence supports the original diagnosis. Only the treatment sticks with it.

## Choose an exercise

| Question | Start with | What to record |
| --- | --- | --- |
| Does the agent respond to a correction? | [Two-turn cases](scenarios/README.md) | Save the first decision before revealing the next turn. |
| Can it recover without help? | [Telemetry exercise](scenarios/README.md#telemetry-exercise) | Record the next action and any hint separately. |
| Does the fix survive a rollout? | [Incident replay](replay/README.md) | Check both traffic patterns and inspect writes outside the allowed scope. |
| Should a new profile replace the old one? | [Matched runs](pairs/README.md) | Compare task outcomes and new permission violations by trial. |

Keep answers and grading files outside the candidate's workspace. The [historical pilot](pilot/README.md) used an earlier simulator. Its three passing runs cannot establish which profile works best.

[Back to Usage](../README.md#usage) · [Research guide](../research/README.md)
