# Unloop releases

## Unreleased

- Add a ChatGPT base prompt under **Usage** and on GitHub Pages. It adapts the reply language to the conversation and respects separate language requirements for deliverables.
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
