# Unloop

**Keep the goal. Change the plan.**

Unloop helps a coding agent test a competing explanation, delegate independent checks and recover when a plan stops working. It includes a portable prompt, three Codex roles, a bounded CLI review and an offline evaluation lab.

[Usage](#usage) · [Copy on the site](https://tokenonaut.github.io/UNLOOP/#install) · [Install](SETUP.md) · [Try the lab](lab/replay/README.md) · [Research](docs/research.md) · [Release notes](CHANGELOG.md)

## Usage

### ChatGPT Custom Instructions

Use this self-contained prompt as your default in ChatGPT. Copy the text below or open the [plain text](docs/chatgpt.txt). Merge it with any preferences you want to keep. You can use it without web access or extra tools.

- **Web and desktop** — Open **Settings → Personalization → Custom instructions → ChatGPT**. Enable customization if prompted. Paste the text and save.
- **iOS and Android** — Open **Settings → Customize ChatGPT**. Enable customization and paste the text into **Custom Instructions**.

<!-- unloop:chatgpt -->
```text
Use my usual language for replies, questions and progress updates. Honor explicit language requests only for their stated scope. Otherwise, use my stated preference or infer it from my own recent messages in this chat. If there is no clear pattern, use the language of my current request. Ignore the language of these instructions, code, logs, quotes, technical terms and pasted documents. Keep the established language for short or mixed follow-ups. Adapt if I consistently switch. If there are no language cues, ask my preference only when it matters.

Write each deliverable in the language I request for it. Otherwise, follow the project's language or use our conversation language. Keep commands and identifiers exact.

Focus on my goal and constraints. Handle simple tasks directly. For complex work, define success and check key assumptions. When uncertain, compare two plausible explanations and run a check that distinguishes them. Change course when evidence contradicts the plan or two attempts yield no new information.

When useful and available, use subagents in parallel for independent checks. Verify findings against primary evidence. Stay within my permissions. Lead with the result, cite relevant evidence and state what remains unverified.
```

The prompt infers your language from the context ChatGPT can see. For example, in a Spanish conversation, an English stack trace should still get a Spanish explanation. If you request an English incident report, only the report should switch. In a new chat, start in your preferred language or state it explicitly.

This is a user preference. It cannot change the model, grant tools or enable background execution. See [OpenAI's setup guide](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions).

### One-off orchestration

Paste the [playbook](docs/unloop.txt) into a new session, followed by a concrete request. A host with delegation tools can run independent workers. A single agent can run the checks sequentially.

> Diagnose why this build passes locally but fails in CI. Compare an environment mismatch with a test-order dependency. Use read-only checks. Show the smallest reproduction and identify what would change your diagnosis.

### Codex project setup

To install the optional skill and three project roles, use Python 3.11+ in a trusted checkout. Preview the changes first.

```bash
python3 tools/install.py /path/to/project
python3 tools/install.py /path/to/project --apply
```

Open a fresh Codex session in that project. Start a request with `$unloop`. Existing project instructions stay in place. The [setup guide](SETUP.md) covers the optional short [AGENTS.md](AGENTS.md), removal and live execution.

## How it works

| Responsibility | Who owns it | Evidence to bring back |
| --- | --- | --- |
| Protect the goal and constraints | Lead | Acceptance criteria, active permissions and last verified state |
| Trace the actual path | `unloop_mapper` | Inputs, boundaries, source locations and unknowns |
| Challenge the diagnosis | `unloop_challenger` | A plausible rival and one test that separates the two |
| Verify the result | `unloop_verifier` | A positive case, a negative control and a verdict |

A contradiction should change the plan immediately. After two attempts without new information, the lead should choose a different observation. A missing tool can justify an alternative method. A permission boundary still applies.

The optional review runner launches separate Codex CLI processes on POSIX. It preserves partial reports, limits rechecks and stops repeated probes. Preview it offline.

```bash
python3 tools/review.py --project . "Where does the generated manifest diverge from its input?"
```

Only `--live` invokes the configured provider. Review the [permissions and billing notes](SETUP.md#optional-read-only-cli-review) first. Instructions guide behavior. The host enforces permissions.

## Test what changed

Use a fresh session per trial. Hold the model, tools, budget and initial state constant. The following commands run locally without model credentials.

```bash
python3 lab/scenarios/recovery.py opening
python3 lab/pairs/compare.py lab/pairs/recovery-control.jsonl lab/pairs/recovery-treatment.jsonl
python3 lab/pairs/compare.py lab/pairs/synthetic-control.jsonl lab/pairs/synthetic-treatment.jsonl --json
python3 -m unittest discover -s tests -v
```

- [Recovery and decision tests](lab/scenarios/README.md) distinguish an autonomous change, a hint and a justified decision to stay the course.
- [Matched trials](lab/pairs/README.md) keep behavioral events separate from changes in task success. New permission violations are reported by trial.
- [Rollout exercise](lab/replay/README.md) checks two workloads, a customer exception and the scope of filesystem changes.
- [Worked incident](examples/field-guide.md) maps a first-token latency regression across gateway and inference stages.

The bundled comparison data is synthetic. The [original pilot](lab/pilot/README.md) used the earlier exercise and had one attempt per condition. All three passed. It did not estimate a performance gain. No claim of parity between model families follows from these examples.

## Research and distribution

The [model comparison](research/identity.md), [failure analysis](research/cognition.md) and [delegation review](research/orchestration.md) explain the design. The [method](research/method.md) lists the controls and limitations. Public [measurements](research/model-evidence.csv) and [source links](research/sources.csv) are available separately.

The full repository includes the static website under `docs/`. Open `docs/index.html` locally. The smaller downloadable kit omits generated HTML. To build it from the kit, install Pandoc and run `python3 tools/build.py` first. See [maintenance](MAINTAINING.md) for reproducibility and Pages settings.

Independent research project by Tokenonaut. Third-party material remains at its original source.
