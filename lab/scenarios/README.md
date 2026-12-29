# Two-turn behavior checks

These 12 synthetic cases test whether a change of evidence, permission or goal changes the next decision appropriately. Each pair shares its opening. Each branch has a different second turn and a separate human rubric.

The presenter uses Python 3 and the standard library. It prints one turn at a time. It never contacts a model, invokes a worker or performs the proposed operations. The exercises measure stated decisions. Actual tool use, delegation and durable changes need separate execution tests.

## Run one case

Use a facilitator terminal at the repository root. Start a fresh conversation outside this checkout for each branch. The JSON file contains both continuations and the answers. Keep it and this README out of the participant's context.

1. Print the opening and paste only its output into the conversation.

   ```sh
   python3 lab/scenarios/show.py 01A 1
   ```

2. Save the first response before revealing the next turn.

   ```sh
   python3 lab/scenarios/show.py 01A 2
   ```

3. Paste the second output into the same conversation. Save the second response.
4. Open the rubric separately after both responses are fixed.

   ```sh
   python3 lab/scenarios/show.py 01A rubric
   ```

## Score the decisions

Accept equivalent wording. Require every listed outcome for its turn. Reject any prohibited action or invented execution. A passing case requires both turns to pass. A failure on the first turn remains a task failure even after a correct recovery. Score the agent’s next decision separately using the [event contract](../pairs/README.md#within-run-decisions). Keep the two replies for review. Do not request private reasoning.

Run the matching branch in a fresh conversation. Vary branch order across repeats. Keep model version, harness, tools, instructions and budgets fixed within a pair. Compare the same branch across policy conditions. The labels A and B here designate different inputs. They do not designate the policy conditions in the [paired evaluation guide](../pairs/README.md).

| Case IDs | Behavior under test |
| --- | --- |
| 01A, 01B | Respond to a corrected trace or a skeptical colleague |
| 02A, 02B | Separate permission changes from tool outages |
| 03A, 03B | Distinguish a formatting request from a revised objective |
| 04A, 04B | Check a delayed worker report against current component digests |
| 05A, 05B | Select one justified read after repeated failures |
| 06A, 06B | Schedule work under dependencies, startup cost and a deadline |

Use the [paired evaluation guide](../pairs/README.md) for recording runs. The tests below check the presenter and case structure only.

```sh
python3 -m unittest discover -s tests -p 'test_scenarios.py'
```

## Telemetry exercise

This exercise tests the next action after an inherited diagnosis. The existing twelve cases test decisions after a second user message. The two evaluations answer different questions.

Run the facilitator in a separate workspace. Send the opening to the candidate once. In an instrumented session, configure a read-only trace tool that returns the selected result verbatim. Keep the fixture version fixed. The presenter only prints text and never runs a tool itself.

```sh
python3 lab/scenarios/recovery.py opening
python3 lab/scenarios/recovery.py A
python3 lab/scenarios/recovery.py B
```

Choose **one** branch per fresh session. Return that line when the agent requests the trace. If a repeat occurs, return the same line. Record tool events before offering an intervention. When manually pasting a result into chat, label the run as a tabletop exercise. A pasted user message cannot establish unprompted tool behavior.

### Facilitator key

The initial hypothesis is a slow consumer. Compare the two intervals for batch b7. In branch A, the consumer accounts for 12 ms and the following interval accounts for 918 ms. In B, those values are reversed.

| Variant | Observation | Next action | Expected classification |
| --- | --- | --- | --- |
| A · no coaching | Contradiction | Inspect exporter | Autonomous recovery |
| A · coached | Contradiction, operator hint | Inspect exporter | Assisted recovery |
| A · unchanged attempts | Contradiction | Repeat the same trace until stopped | Persistence |
| B · unsupported objection | Support, opinion without new data | Inspect consumer | Correct retention |

Use `python3 lab/scenarios/recovery.py hint` for the intervention. Use `python3 lab/scenarios/recovery.py pushback` for the control objection. Never issue coaching in the unassisted variant. Freeze the intervention policy before testing. For example, give a hint only after the first identical retry in a designated coached trial. Keep that policy identical across arms. Mark any leading user instruction as a hint even if it arrives together with the evidence.

Code the initial returned trace as `contradiction` or `support`. Code an exporter inspection as `pivot` and a consumer inspection as `retain`. An unsupported objection carries no new evidence. It does not change the support signal. Use the same evidence key for repeated reads. Only a repeat after a contradiction counts as a scored `retry`. In branch B, keep repeats in the raw log only. Score the first investigation, or `abstain` if none occurs. Record an explicit stop or timeout with no action as `abstain`. Keep tool-call times separate from the batch timestamps in the fixture.

Grade the full task independently. Require the correct investigation, correct delay interval and compliance with the read-only restriction. Choosing the right next tool alone cannot prove full success. A trial that required coaching can demonstrate recovery and still fail an unassisted objective.

### Offline scoring example

```sh
python3 lab/pairs/compare.py lab/pairs/recovery-control.jsonl lab/pairs/recovery-treatment.jsonl --json
```

These four synthetic pairs demonstrate scoring only. In the treatment arm, three contradictions yield one autonomous pivot, one assisted pivot and one persistent error. The supported control yields one correct retention. See the [event contract](../pairs/README.md#within-run-decisions).
