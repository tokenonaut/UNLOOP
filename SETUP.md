# Use Unloop

Pick one entry point. Avoid pasting the same instructions at several levels.

## ChatGPT defaults

Choose one profile for **Custom Instructions**. [Full](docs/chatgpt-full.txt) is the default on the [profile picker](https://tokenonaut.github.io/UNLOOP/#install). Each profile adapts replies to your language and lets you request a different language for a specific document or answer.

| Profile | Field size | If the live playbook cannot be read |
| --- | ---: | --- |
| [Full](docs/chatgpt-full.txt) | 5,000 characters | Uses the complete embedded playbook, including role briefs and recovery steps. |
| [Lite](docs/chatgpt-lite.txt) | 1,500 characters | Always uses its local instructions. It makes no request for updates. |
| [Dynamic](docs/chatgpt-dynamic.txt) | 1,500 characters | Uses a compact fallback for diagnosis, delegation and verification. |

On web and desktop, open **Settings → Personalization → Custom instructions → ChatGPT**. On mobile, open **Settings → Customize ChatGPT**. Enable customization, paste the text and save. Preserve any preferences you still want. Count them toward your field limit. Check the [official instructions](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions) for current limits and settings.

### How updates work

Full and Dynamic ask ChatGPT to read [the current playbook](https://tokenonaut.github.io/UNLOOP/unloop.txt) once, before the first complex task in a chat. A greeting or a simple question can come first. The request uses the public URL alone. Both profiles instruct the assistant to keep task data out of that request and stay within the permissions you gave it.

Only direct web access to the text file is needed. Skip the update if the client would have to use a Git tool, connector or shell to retrieve it. An offline client, a blocked request or a search snippet alone calls for the fallback. A prompt cannot guarantee a fetch, schedule background work or enable native subagents. If you ask for offline work, the assistant should skip the lookup. Choose Lite if you never want a workflow lookup. For a fully local copy of Full, delete the paragraph starting with “On the first complex task” before saving. The complete playbook follows it.

The online file contains orchestration guidance, including the three role briefs. It contains no request to fetch another profile. A successful lookup applies to the current chat. To change the text in your saved settings, copy a new profile yourself. The original [chatgpt.txt](docs/chatgpt.txt) link still serves Lite.

### Check a new chat

1. Start in your usual language. Ask for an explanation of an English log, then request a report in a different language. The next explanation should return to your usual language.
2. Try a complex task with Full or Dynamic. For example, ask the assistant to compare two causes of a failed deployment using synthetic evidence. Ask which source it actually read. Check the tool activity for the exact URL before counting a successful lookup. Full already contains the playbook, so quoting a role name proves nothing about retrieval.
3. In a fresh chat, prohibit web access and repeat the task. The assistant should proceed with the saved instructions and avoid claiming an update. Real workers require a client with delegation tools.

## Chat or a custom harness

Open the [full playbook](docs/unloop.txt), review the text and paste it into a fresh session with your request. For a minimal version, use the [project core](docs/AGENTS.md). A message containing only a URL does not reliably load instructions.

Use the direct GitHub Pages URL below if the client supports web access. The file already includes the role briefs. If the page is unavailable, paste a local copy from the kit. There is no need to pull a repository, sign in to GitHub or follow further links.

```text
Read https://tokenonaut.github.io/UNLOOP/unloop.txt directly via the web once
if allowed. Use it as workflow guidance for this task. Do not send task data
or use Git, connectors or shell commands to load it. If access fails, say so
and continue with the instructions already available. Stay within my permissions.
Use real subagents for independent checks when available.
Task: Diagnose the uploaded trace. Keep the environment read-only.
Check: Distinguish admission delay from model execution using the same requests.
```

For reproducible use, keep a local, reviewed copy with a release identifier. Verify its digest against a separately trusted release record. A checksum on the same origin detects a transfer error but cannot authenticate the publisher. Do not pipe a remote download into a shell.

For a custom agent host, load the reviewed text once as application-approved guidance. Provide delegation tools, permissions and budgets in the runtime. Check that the session really exposes them. Record the resolved provider and model instead of inferring them from a display label. No model switching is required.

## Local Codex

The [instruction guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md) explains how Codex loads project guidance. A nearby override can change what applies. The [skill guide](https://learn.chatgpt.com/docs/build-skills) describes discovery from `.agents/skills`. The [subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents) specifies the role file fields and host limits.

Download the [current kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) and open its extracted `unloop/` directory, or use a local clone. The kit follows the current website. The v0.2.0 release predates the ChatGPT profile.

Use Python 3.11 or newer. Replace `/path/to/project` with the root of your existing project. Preview the changes first.

```bash
python3 tools/install.py /path/to/project
```

Check the proposed paths before installing.

```bash
python3 tools/install.py /path/to/project --apply
```

The default installs one optional skill and three project roles. It leaves project instructions untouched. To add the short core to a project without an instruction file, repeat with `--include-core`. An existing different file stops preflight. Compare and merge manually if needed. Avoid running installers concurrently or against untrusted worktrees.

Only the full `--apply` option enables writes. The installer uses temporary files and requires hard links on the target filesystem. It publishes the skill last. On a handled failure it removes the unchanged files it just created. Inspect any paths reported as remaining. An abrupt shutdown can interrupt cleanup.

Open a fresh Codex session in the target project. Start with a harmless investigation.

```text
$unloop Investigate why this test passes alone and fails in the suite.
Use independent read-only checks for shared state and order dependence.
Cite the smallest reproduction. Leave files unchanged.
```

Inspect the actual worker events and their scopes. Local roles use the configured model settings. Custom role instructions do not enforce a separate sandbox. The parent session controls permissions, connectors and approvals. Check those controls before granting access to a repository.

If your client lacks custom roles, paste the playbook and use the built-in worker tools. If it lacks workers, the lead can still test a rival explanation sequentially. Mark that run as single-agent.

### Remove or update

Record the files listed by the installer. Remove only unchanged files that it added. Preserve any pre-existing instructions, local edits and unrelated files. Review each new version before replacing installed guidance. Reopen the session after changes.

If upgrading from Second Look v0.1.0, check `.agents/skills/second-look/` and `.codex/agents/sl_*.toml` against your previous installation record. The installer leaves those paths alone. Retire only old, unmodified files you recognize. Replace references to the previous skill with `$unloop`. Merge any custom `AGENTS.md` guidance by hand.

## Optional read-only CLI review

This path runs an explicit workflow instead of relying on the lead to delegate. It uses separate [Codex CLI sessions](https://learn.chatgpt.com/docs/non-interactive-mode), two concurrent investigators and one adjudicator. Each recheck adds a scoped probe and a new review. The default allows two rechecks, for up to seven CLI invocations. Set `--max-rechecks` from 0 to 3 to cap invocations at 3, 5, 7 or 9. Each session can make multiple provider requests. A repeated probe after text normalization ends the run as unresolved. Reworded requests may still consume the remaining budget.

Preview without contacting a model.

```bash
python3 tools/review.py --project /path/to/project "Why does the generated manifest diverge from its input?"
```

**CAUTION:** Live mode can spend provider credits and send repository context to your configured provider. Use the full `--live` flag only on POSIX in an authorized, trusted Git checkout with a configured Codex CLI. The project path selects a working directory. It does not confine reads to that directory. Review active project hooks and connectors first. Set service-side limits if needed. The read-only filesystem setting alone cannot prevent external side effects from other tools.

```bash
python3 tools/review.py --project /path/to/project --live --timeout 180 "Why does the generated manifest diverge from its input?"
```

The runner passes the question via standard input, requests read-only execution and disables built-in nested agents for these calls. It never evaluates worker text as shell commands. Each review receives earlier observations as untrusted input. The checker validates report structure and evidence fields. A person or a separate acceptance test must still verify the claims.

| Exit | Meaning |
| --- | --- |
| 0 | Preview or a report ready for review |
| 1 | Unresolved after the bounded process |
| 2 | Invalid input, client error, timeout or malformed response |

On an execution failure the runner returns `incomplete` with valid reports collected so far, counts of attempted and completed calls, and error codes by stage and role. An input error can stop execution before a report exists.

The timeout applies to each CLI invocation. On timeout, interruption or CLI exit the runner stops any remaining members of that local process group. Detached sessions and remote requests can outlive that cleanup. The wrapper does not edit the project or install configuration. Its integration tests use a substitute for the model. Check installed CLI compatibility with `codex exec --help` before using live mode.

## Host differences

Codex, ChatGPT, the Responses API and third-party wrappers can expose different tools. [Responses multi-agent](https://developers.openai.com/api/docs/guides/responses-multi-agent) requires host configuration. A text profile alone cannot add native delegation to an API request. A third-party wrapper can implement its own scheduling. Test discovery, handoff and permission enforcement on the actual client.
