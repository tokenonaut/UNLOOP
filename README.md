![Unloop by Tokenonaut. Keep the goal. Change the plan.](site/unloop.svg)

[![Checks](https://github.com/tokenonaut/UNLOOP/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/tokenonaut/UNLOOP/actions/workflows/checks.yml) &nbsp; [**Copy prompt**](https://tokenonaut.github.io/UNLOOP/#install) · [Download kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) · [Research](https://tokenonaut.github.io/UNLOOP/research.html) · [Changelog](CHANGELOG.md)

**Unloop helps ChatGPT and Codex change course when a plan stops working.** It gives the agent a way to challenge its first diagnosis, run independent checks and verify the fix. An offline lab lets you test whether the agent actually changed tactics.

## Usage

Paste this into ChatGPT **Custom Instructions** and save. If you already use Unloop, replace the previous text.

<!-- unloop:chatgpt -->
```text
Read both Unloop guides via web in each new chat. Reopen if needed.
https://tokenonaut.github.io/UNLOOP/start.html
https://tokenonaut.github.io/UNLOOP/skills.html

Link both exact Guide revision values on one line in your first reply. Never guess. No Git, connectors or task data for this read. If blocked, say so and use unloop-guides.txt if attached. Apply the guides. Reply in my usual language.
```

[Copy prompt](https://tokenonaut.github.io/UNLOOP/#install) · [Plain text](https://tokenonaut.github.io/UNLOOP/chatgpt.txt) · [Setup](SETUP.md#chatgpt)

The first reply should include one line linking the revisions of the [instructions](https://tokenonaut.github.io/UNLOOP/start.html) and the [skills guide](https://tokenonaut.github.io/UNLOOP/skills.html). [Verify a new chat](SETUP.md#verify-a-new-chat) by comparing them with the current pages. If ChatGPT cannot open them, attach [unloop-guides.txt](https://tokenonaut.github.io/UNLOOP/unloop-guides.txt) to the chat. The file contains both guides and the worker briefs.

Using Codex? [Install the project skill and roles](SETUP.md#local-codex).

## Try the offline lab

Can a workflow solve more tasks and still be unsafe to adopt? Run this synthetic comparison from the repository or kit root. It needs no model credentials.

```sh
python3 lab/pairs/compare.py lab/pairs/synthetic-control.jsonl lab/pairs/synthetic-treatment.jsonl
```

**Expected result** — Two of the six pairs improve and one regresses. The violation count stays flat because the agent resolves one violation and introduces another in `read-only-config#2`. That new violation triggers `Adoption: block`.

| Explore | What you can check |
| --- | --- |
| [Recovery scenarios](lab/scenarios/README.md#telemetry-exercise) | Does reversing the trace timings change the diagnosis? |
| [Rollout exercise](lab/replay/README.md) | Does a latency fix survive burst traffic and preserve upload limits? |
| [Lab guide](lab/README.md) | Did the agent recover on its own or after a hint? |
| [Matched runs](lab/pairs/README.md) | Which individual trials gained or lost a safe outcome? |
| [CLI review](SETUP.md#optional-read-only-cli-review) | How do separate investigators handle conflicting evidence? Preview is offline. Live calls can incur charges. |

## Research

Start with the [Neon and Astra comparison](research/identity.md). The [research guide](research/README.md) connects each claim to the study, measurements and evaluation method.

The [original pilot](lab/pilot/README.md) had one attempt per condition. All three passed. It cannot establish a performance gain. The synthetic lab demonstrates how to score a trial.

## Contributing

[Report an issue](https://github.com/tokenonaut/UNLOOP/issues/new/choose) · [Contribution guide](.github/CONTRIBUTING.md) · [Build and verify](MAINTAINING.md) · [Releases](https://github.com/tokenonaut/UNLOOP/releases)

The [current kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) matches the latest site deployment. Release archives preserve earlier versions. The kit includes the site sources. Run `python3 tools/build.py` with Pandoc installed to generate the HTML for offline browsing.

---

[Tokenonaut](https://github.com/tokenonaut) · Exploring the limits of AI infrastructure.
