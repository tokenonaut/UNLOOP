# Use Unloop

## ChatGPT

[Copy the prompt](https://tokenonaut.github.io/UNLOOP/#install) or open [chatgpt.txt](docs/chatgpt.txt). Replace any older Unloop text and keep your other preferences. On web or desktop, open **Settings → Personalization → Custom instructions → ChatGPT**. On mobile, open **Settings → Customize ChatGPT**. Enable customization, paste the text and save. See the [official instructions](https://help.openai.com/en/articles/8096356-chatgpt-custom-instructions) if the settings differ.

Start a new chat. The prompt asks ChatGPT to open the [instructions](https://tokenonaut.github.io/UNLOOP/start.html) and [skills guide](https://tokenonaut.github.io/UNLOOP/skills.html) before its first reply, even for a greeting. Both pages contain the guidance directly. The second page includes the orchestration skill and role briefs. No repository checkout, GitHub sign-in or background polling is needed.

This depends on the client being able to read both pages. If web access is unavailable or you have disabled it, the assistant should mention the limitation briefly and continue. Native delegation also depends on the tools available in that chat. A single assistant can perform the checks in sequence.

### Verify a new chat

1. Save the prompt. Start a new chat with customization and web access enabled. Leave out attachments, URLs and expected revisions. Ask a simple question such as *What is 23 plus 19?*
2. Compare the two linked revisions in the first answer with the ends of the published pages. Open [Check guide access](https://tokenonaut.github.io/UNLOOP/#install) in your browser to see the current values. Check the source links and web activity if available.
3. Test recall separately. Without allowing another lookup, ask for the role names and the rule for repeated attempts. If the chat loses the details, allow a follow-up read and check the result again.

Both matching revisions and sources in the first response are evidence of retrieval. A later lookup checks access only. Correct arithmetic alone tells you nothing about retrieval. Test with saved Custom Instructions separately from pasting the prompt into a message. The latter can verify a direct read without testing personalization. Neither test establishes that every future response will use the guidance.

The two addresses include a public cache key. Previously saved URLs still point to the live pages, but a client can return a cached copy after a deployment. If the revisions differ, copy the current prompt again and start a fresh chat. Updates to the website cannot rewrite your saved settings.

If either page is unavailable, download [unloop-guides.txt](docs/unloop-guides.txt) and attach it in the same chat. The file contains both guides in full. Download it again to refresh the snapshot. No GitHub account or change to the saved prompt is needed.

## Local Codex

The [instruction guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md) explains how Codex loads project guidance. A nearby override can change what applies. The [skill guide](https://learn.chatgpt.com/docs/build-skills) describes discovery from `.agents/skills`. The [subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents) specifies the role file fields and host limits.

Download the [current kit](https://tokenonaut.github.io/UNLOOP/unloop-kit.zip) and open its extracted `unloop/` directory, or use a local clone. The kit follows the current website.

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
