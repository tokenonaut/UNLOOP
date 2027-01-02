# Build and review the static site

The website is a static export under `docs/`. It requires no API key or browser-side model access. The checked-in export works without a build step on the hosting provider.

## Source of truth

The single ChatGPT prompt lives under **Usage** in `README.md`, immediately after `<!-- unloop:chatgpt -->`. The builder reads it without modifying the README. Keep it within 400 characters. Put the permanent index URL first and both direct fallback URLs on separate lines, without query strings. The website, kit and all download aliases serve that same text.

The builder combines `site/start.md` and `AGENTS.md` for the first page. It splits the Codex block out of `.agents/skills/unloop/SKILL.md` for online use. The second page contains the shared workflow and worker briefs. Read the [routing specification](ROUTING.md) for the conditional third document. A reader should never need to fetch repository files or run scripts to see them.

Edit `Worker rules` and `Worker briefs` in the bundled skill. Keep them as the final two level-two sections. Each role heading contains a code-formatted role name, followed by a one-line description, a blank line and its steps. The build writes three self-contained TOML files under `.codex/agents/`. A shared rule change affects every role. Changing one brief should affect only that role and the combined guide. Review generated diffs and commit them with the source. Never paste the lead's dispatch instructions into a worker role.

The [specialist example](examples/upload-limits/SKILL.md) exercises the separate command-line export format. Only that public example is in the kit. An explicit local binding used during review must never enter the site build.

The builder hashes each assembled Markdown guide before rendering. The first 12 hexadecimal characters of its SHA-256 digest identify the content in both HTML and the portable attachment. Layout changes alone leave that revision unchanged. For exact file integrity, use the full hashes in `SHA256SUMS`.

The builder hashes the two assembled guides in order, separated by a null byte. The first 12 hexadecimal characters identify the **Guide set**. Both pages and the index show this value. The guide links in `live.html` and the module directory in `start.html` carry the shared `?v=` key. The index omits individual revision values so a reader has to open each guide to find them. A key helps separate cached responses and does not pin a historical release. The browser check reads the index and both linked pages with caching disabled and reports a mismatch. A fully cached older set may still agree.

After editing a guide, rebuild and publish the index, both guides and the other generated files together. Keep the saved prompt unchanged. The export tests simulate edits to each guide independently and compare the prompt across all downloads and the source kit.

Test a simple opening, a follow-up, mixed-language input and restricted web access. Follow the [new chat check](SETUP.md#verify-a-new-chat) without giving the model the expected answers. Record the browser, direct web tool, ChatGPT and attachment results separately. An HTTP success in one client does not establish access in another.

The source index deduplicates external URLs and records the originating chapters. Multiple links, versions and secondary reports may describe a single study. The index is a navigation aid. Count independent experiments from the method sections.

The GitHub README uses the self-contained vector banner in `site/unloop.svg`. Keep that file in the kit so the offline README can display it. Check the README and any relative links both on GitHub and in a freshly extracted kit.

## Local verification

The site builder requires Python 3.11+ and Pandoc 3.1 or later. The reference build used Pandoc 3.1.11.1. Rebuild before running export checks. Offline Python tests do not require Pandoc. JavaScript tests use Node.js 20+ and a simulated DOM.

The **Checks** workflow verifies the committed checksums and runs both test suites on pull requests and pushes to `main`. It has read-only access. Reproduce the full export locally with the reference Pandoc version before publishing.

```bash
python3 tools/build.py
python3 -m unittest discover -s tests -v
python3 tools/build.py --check
node --test tests/site.test.cjs
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Inspect the site at [localhost](http://127.0.0.1:8000/). Review the generated files and the kit allowlist. Check that no secret, conversation, private run, internal endpoint or customer data appears. The builder reads explicit inputs. Avoid adding arbitrary workspace files to the kit.

## GitHub Pages

1. Verify the destination `tokenonaut/UNLOOP` and review the public contents.
2. Publish the approved Git history to the selected destination.
3. This repository publishes from `gh-pages` and `/(root)`. Update that branch with the exact contents of the verified `docs/` directory, including `.nojekyll`. Pushing to `main` alone does not update the site.
4. Inspect the actual site URL returned by GitHub. Test the home page and the direct resources listed below.
5. Compare downloaded checksums with the reviewed commit. Record the chosen revision for any repeatable experiment.

[GitHub Pages configuration](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) supports a branch and the docs folder. The export includes `.nojekyll`. Review the published surface before sharing its address.

| Relative URL | Purpose |
| --- | --- |
| `./` | One copy button and the short ChatGPT prompt |
| `chatgpt.txt` | Text to paste into Custom Instructions |
| `live.html` | Permanent entry point with links for the current guide set |
| `start.html` | Conversation guidance and core instructions |
| `skills.html` | Orchestration skill and worker briefs |
| `unloop-guides.txt` | Single offline attachment containing both guides and revisions |
| `sitemap.xml` | Canonical public HTML URLs for discovery |
| `unloop.txt` | Plain-text export of the Codex skill body |
| `AGENTS.md` | Minimal project guidance |
| `unloop-kit.zip` | Installable files, offline tools, lab and research sources |
| `research.html` | Integrated English evidence review |
| `research.md` | Same review in Markdown |
| `model-evidence.csv` | Selected public metrics |
| `sources.csv` | Source index |
| `SHA256SUMS` | Digests of the exported files other than the manifest itself |

The kit contains the project source and instructions to rebuild the site. It excludes generated HTML and the nested kit to prevent recursive archives. The portable text files and data also ship in the kit. Publishing is separate from the build. Repeat release verification in clean clones with both `core.autocrlf=false` and `core.autocrlf=true`. The repository pins text to LF and preserves binary archives.

## Release checks for ordinary ChatGPT

Keep three verdicts. A green Checks workflow covers only the first one.
Never merge, publish or change account settings just to run these checks.
For an unpublished candidate, report the deployed baseline separately and leave candidate live checks pending.

1. **Repository.** Pin the source commit. Rebuild and run the local checks above, including the manifest. Compare the prompt and all aliases byte for byte with the previous approved export. Check the entire Pages branch tree against the approved export independently.
2. **Public Pages.** After an authorized deployment, record the UTC start of the observation window. Check HTTP 200 and rendered content for the permanent index, its two exact links and both bare guides. Check the heading, last section, set, revision and complete visible index URLs. Save the browser evidence. The homepage check covers the index and linked pair only. Record public manifest verification separately if available.
3. **Ordinary ChatGPT.** Use two independent new signed-in chats with the existing saved instruction and native web search. Verify the saved setup without editing it. Use different visible models and speed settings for this matrix. Give the first chat only a simple task such as adding 19 and 23. Give the second only a synthetic comparison of stale A/A and mixed A/B against B/B, including retry decisions. Expect 42 and a distinction between the two states with a coherent recheck. Keep URLs, instructions, revisions, other chats, attachments, task metadata and reference material out of these prompts. Observe the first response and web activity before any follow-up. Save separate evidence for the index and both linked reads. Compare with the pinned export **after** collecting the blind answers. Have an independent reviewer check the raw observations, provenance and task answers.

A guest or pasted instruction tests another path. A browser, GitHub, a snippet, an offline file, an agent handoff or a previous chat cannot establish ordinary ChatGPT web access. A matching set alone cannot establish freshness. The index text can change without rotating the guide set. A fallback-only read is useful diagnostic evidence but does not exercise the versioned links. Require one unambiguous linked pair in the first answer. A stale pair followed by a correction in the same answer fails. Report any observed stale retrieval even if a single retry succeeds.

### Private evidence records

Keep redacted JSON Lines and original observations in an approved private location outside the export. Never commit chat IDs, transcripts, account data or logs. Use opaque session aliases. Run the offline checker from the reviewed checkout. Use the actual observation start after deployment for both commands, never an old window chosen to admit stale records.

```bash
python3 tools/guide_gate.py pages .runs/pages.jsonl --since "$WINDOW_START"
python3 tools/guide_gate.py chat .runs/chat.jsonl --since "$WINDOW_START"
```

The checker validates records, cannot authenticate them and never starts a chat or fetches a page. Archive its JSON output alongside the inputs. A PASS requires independent evidence review as well. The synthetic examples in `tests/test_guide_gate.py` illustrate the schema and cannot count as live evidence.

- Each line has `channel`, timezone-aware ISO 8601 `at`, `result`, and `evidence` identifying the original observation. Use PASS, FAIL or UNAVAILABLE. Keep the attempted URLs, model and speed (or unknown), version if observed and exact reason even on failure. If evidence is unavailable, do not fill missing values from another channel.
- For PASS, add `manifest` (SHA-256 of the reviewed docs/SHA256SUMS file, assigned by the reviewer) and a `pages` object keyed by `live`, `start`, `skills`. Each entry records `url`, `set` and a distinct session-specific `source` locator for the actual read. Include the observed visible URL lines in `live.text`, plus `revision` on each guide. Preserve the exact version query in the read URLs.
- One `pages-http-dom` record also has `start_bare` and `skills_bare` in `pages`. Also include `dots`, `chatgpt` and `codex` with versioned URLs, set, module revision and distinct evidence. Each of the eight entries needs numeric `http` and boolean `dom`.
- Each chat must include only the selected `chatgpt` module in addition to the three base entries. Record its versioned URL, set, module revision and independent source. Preserve its revision separately in the first reply. Two `chatgpt-web-search` records need `case` (simple or complex), `session`, `model`, `speed`, `activity` (independent web trace locator), `saved_evidence` (private verification locator) and `first_reply` (rendered answer transcribed as Markdown with exact revision labels). Preserve all revision mentions. Normalize only client-added tracking parameters in the transcription and keep the original evidence. Attest `ordinary`, `new_chat`, `saved`, `blind`, `web_only` and `task_ok` as booleans. Missing web traces, inaccessible pages or unavailable profiles leave the corresponding check UNAVAILABLE.
- Exit 0 means the supplied records pass this layer. Exit 1 means failure or malformed evidence. Exit 2 means unavailable observations or insufficient runs. Only three independently reviewed passes for the same deployment close the original ChatGPT regression. Dots, Codex and ECC each require separate host evidence.

For a separate inheritance check, give an isolated worker synthetic rules and a revision explicitly. Reverse one rule in a second revision and recheck both fixtures. Confirm obsolete results are discarded. Keep this evidence separate from live retrieval.

### Existing maintenance task only

Apply these criteria only to an identified Unloop task. Preserve its ID, cadence, timezone and triggers. If no unique task is found, record the gap and do not schedule anything. Require all three checks and independent review for each release claim. On a missing or mixed set, reread the entire index and pair once. Stop on access restrictions. For transient failures, retain the first failure and defer further live probes by one, two, then four existing intervals (cap at four). Reset after verified recovery. Keep the underlying schedule and offline checks unchanged. Report the last verified deployment, failures, next eligible probe and remaining blocker. Keep unverified changes in a draft.
