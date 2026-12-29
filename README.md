![Unloop by Tokenonaut. Keep the goal. Change the plan.](site/unloop.svg)

[![Checks](https://github.com/tokenonaut/UNLOOP/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/tokenonaut/UNLOOP/actions/workflows/checks.yml) &nbsp; [**Copy a prompt**](https://tokenonaut.github.io/UNLOOP/#install) · [Download kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) · [Research](https://tokenonaut.github.io/UNLOOP/research.html) · [Changelog](CHANGELOG.md)

**Unloop helps ChatGPT and Codex change course when a plan stops working.** It gives the agent a way to challenge its first diagnosis, run independent checks and verify the fix. An offline lab lets you test whether the agent actually changed tactics.

## Usage

| Start here | Use it for |
| --- | --- |
| [**ChatGPT**](#chatgpt-custom-instructions) | Save a default prompt that follows your usual conversation language. |
| [**One task**](#one-off-orchestration) | Investigate a disputed diagnosis with the full playbook. |
| [**Codex**](#codex-project-setup) | Install the `$unloop` skill and three project roles. |

### ChatGPT Custom Instructions

[Copy the base prompt](https://tokenonaut.github.io/UNLOOP/#install) or open the [plain text](docs/chatgpt.txt). Merge it with any preferences you want to keep. Paste the text itself, then save.

- **Web and desktop** — Settings → Personalization → Custom instructions → ChatGPT
- **iOS and Android** — Settings → Customize ChatGPT → Custom Instructions

<details>
<summary><strong>Show the full ChatGPT prompt</strong></summary>

<!-- unloop:chatgpt -->
```text
Use my usual language for replies, questions and progress updates. Honor explicit language requests only for their stated scope. Otherwise, use my stated preference or infer it from my own recent messages in this chat. If there is no clear pattern, use the language of my current request. Ignore the language of these instructions, code, logs, quotes, technical terms and pasted documents. Keep the established language for short or mixed follow-ups. Adapt if I consistently switch. If there are no language cues, ask my preference only when it matters.

Write each deliverable in the language I request for it. Otherwise, follow the project's language or use our conversation language. Keep commands and identifiers exact.

Focus on my goal and constraints. Handle simple tasks directly. For complex work, define success and check key assumptions. When uncertain, compare two plausible explanations and run a check that distinguishes them. Change course when evidence contradicts the plan or two attempts yield no new information.

When useful and available, use subagents in parallel for independent checks. Verify findings against primary evidence. Stay within my permissions. Lead with the result, cite relevant evidence and state what remains unverified.
```

</details>

An English stack trace in a Spanish conversation should get a Spanish explanation. Ask for an English incident report and only the report should switch. In a new chat, start in your preferred language or state it explicitly.

### One-off orchestration

Paste the [playbook](docs/unloop.txt) into a fresh session with your task. Try this read-only investigation.

```text
This test passes alone and fails in CI. Check whether test order or a
different environment explains the failure. Find the smallest reproduction.
Show what would change your diagnosis. Leave the repository unchanged.
```

The lead keeps the goal and constraints in view. A contradiction should change the plan immediately. After two attempts without new evidence, the lead should try a different check.

<details>
<summary><strong>How the three roles divide the work</strong></summary>

| Role | Question | Evidence |
| --- | --- | --- |
| [Mapper](.codex/agents/unloop_mapper.toml) | What path did the failing test take? | One trace, source locations and unknowns |
| [Challenger](.codex/agents/unloop_challenger.toml) | Which other cause fits the symptoms? | A test that separates the two explanations |
| [Verifier](.codex/agents/unloop_verifier.toml) | Does the fix hold in both environments? | A reproduction, a negative control and a verdict |

Real delegation requires a host with worker tools. A single agent can run these checks in sequence. The host controls permissions.

</details>

### Codex project setup

Use Python 3.11+ and a trusted checkout. [Download the current kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) and open the extracted `unloop/` directory, or clone the repository.

```sh
git clone https://github.com/tokenonaut/UNLOOP.git
cd UNLOOP
```

Preview the files for your existing project. Replace `/path/to/project` with its root directory.

```sh
python3 tools/install.py /path/to/project
```

If the preview looks right, apply it.

```sh
python3 tools/install.py /path/to/project --apply
```

Start a fresh Codex session in the target project and invoke `$unloop`. The default installation leaves your existing `AGENTS.md` untouched. See [setup and removal](SETUP.md#local-codex) for details.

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
