# Unloop releases

## Unreleased

- Add [skill inheritance](SETUP.md#skill-inheritance). Build all three native roles from the shared worker rules and individual briefs in one skill. Give workers the steps they need even when they cannot access the web.
- Keep one review snapshot across initial calls and rechecks. Use `--skill ROLE=PATH` for scoped specialist guidance and `--brief ROLE` to inspect an assignment offline. Reject conflicting skill definitions and stale role files before dispatch.
- Keep Custom Instructions unchanged across guide updates. The permanent [guide index](https://tokenonaut.github.io/UNLOOP/live.html) links to a matched pair on each deployment. Check both guide sets in the browser and ask for linked revisions in the first reply.
- Give each guide a revision, publish a sitemap and add a browser check for both pages. Provide [one attachment](https://tokenonaut.github.io/UNLOOP/unloop-guides.txt) for chats that cannot read the URLs. See [how to verify a new chat](SETUP.md#verify-a-new-chat).
- Replace the prompt picker with one short [ChatGPT prompt](https://tokenonaut.github.io/UNLOOP/chatgpt.txt).
- Ask for a direct web read of [the instructions](https://tokenonaut.github.io/UNLOOP/start.html) and [the skills guide](https://tokenonaut.github.io/UNLOOP/skills.html) before the first reply in each chat. Keep the skill and worker briefs on the site.
- Serve the same prompt at older download URLs. The original files remain available in the [v0.3.0 release](https://github.com/tokenonaut/UNLOOP/releases/tag/v0.3.0).

## v0.3.0 · 30 December 2026

This release offered three ChatGPT prompts. Choose one from the [archived release](https://github.com/tokenonaut/UNLOOP/releases/tag/v0.3.0) and paste it into Custom Instructions. All three follow your usual conversation language and respect the language you request for a deliverable.

- **[Full](https://github.com/tokenonaut/UNLOOP/releases/download/v0.3.0/chatgpt-full.txt)** is the default for a 5,000-character field. It embeds the complete playbook and asks for updates.
- **[Lite](https://github.com/tokenonaut/UNLOOP/releases/download/v0.3.0/chatgpt-lite.txt)** keeps the original short prompt. It needs no web access. The old `chatgpt.txt` URL stays compatible.
- **[Dynamic](https://github.com/tokenonaut/UNLOOP/releases/download/v0.3.0/chatgpt-dynamic.txt)** fits a 1,500-character field and requests the playbook. It includes a compact fallback.

Full and Dynamic request the [current playbook](https://tokenonaut.github.io/UNLOOP/unloop.txt) once per chat on the first complex task, when allowed. Retrieval depends on the client and leaves saved settings unchanged. The attached files preserve this release. The Pages links track the latest deployment.

### Distribution and verification

- Add a profile picker, character counts, shareable links and plain-text downloads that work without JavaScript.
- Verify the three prompts across the README, website and offline kit. Check the fallback copy against the Codex playbook during the build.
- Add a quick start, a reproducible offline example and direct links to each instruction profile. Separate the installation preview from the write step.
- Run read-only checks on pushes to `main` and pull requests. Add forms for behavior reports, tool bugs and feature requests.
- Add guides to the offline lab and research data. Retire the one-time publishing workflow for v0.2.0.

## v0.2.0 · 29 December 2026

Second Look is now Unloop. Start with `docs/unloop.txt` or install `$unloop` and the three `unloop_*` roles. See the [migration guide](SETUP.md#remove-or-update) before removing an older installation.

### Evaluation

- **R1** — Link observations, actions, hints and retries inside a trial. Separate autonomous and assisted recovery, persistence and justified retention from changes in task success between runs.
- **R2** — Show new and resolved permission violations by case and replicate. A new violation blocks adoption even when the aggregate rate stays flat. The comparator exits successfully when the analysis succeeds.
- **R3** — Freeze the trial manifest outside the candidate directory. Grade task outcome and persistent out-of-scope writes separately. The second rollout now sends bursts at the original mean request rate.

### Execution

- **R4** — Preserve valid reports after a failed role. Include attempted and completed calls, the stage and a sanitized error code. Rechecks have an explicit budget and a repeated-probe stop condition.
- **R5** — Require exact option names for live execution and installation.
- **R6** — Stage installation, preserve existing content and roll back unchanged additions after a handled failure. Report paths that require inspection.
- **R7** — Stop local POSIX process groups on timeout, interruption or CLI exit. Detached sessions and remote work may continue.

### Distribution

- **R8** — Link explicitly to the homepage and installation section from offline and hosted pages.
- **R9** — Preserve LF text and binary ZIP files under both Git checkout modes.
- **R10** — Check local Markdown links in the unbuilt kit and document how to generate the omitted HTML.

The [original pilot](lab/pilot/README.md) remains a record of the earlier exercise. The new comparison fixtures are synthetic. They do not measure a model improvement.
