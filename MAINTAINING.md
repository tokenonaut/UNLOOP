# Build and review the static site

The website is a static export under `docs/`. It requires no API key or browser-side model access. The checked-in export works without a build step on the hosting provider.

## Source of truth

The single ChatGPT prompt lives under **Usage** in `README.md`, immediately after `<!-- unloop:chatgpt -->`. The builder reads it without modifying the README. Keep it within 400 characters. Put the permanent index URL first and both direct fallback URLs on separate lines, without query strings. The website, kit and all download aliases serve that same text.

The builder combines `site/start.md` and `AGENTS.md` for the first page. It renders `.agents/skills/unloop/SKILL.md` without its metadata on the second page. Keep all required working instructions on these two static pages. A reader should never need to fetch repository files or run scripts to see them.

Edit `Worker rules` and `Worker briefs` in the bundled skill. Keep them as the final two level-two sections. Each role heading contains a code-formatted role name, followed by a one-line description, a blank line and its steps. The build writes three self-contained TOML files under `.codex/agents/`. A shared rule change affects every role. Changing one brief should affect only that role and the combined guide. Review generated diffs and commit them with the source. Never paste the lead's dispatch instructions into a worker role.

The [specialist example](examples/upload-limits/SKILL.md) exercises the separate command-line export format. Only that public example is in the kit. An explicit local binding used during review must never enter the site build.

The builder hashes each assembled Markdown guide before rendering. The first 12 hexadecimal characters of its SHA-256 digest identify the content in both HTML and the portable attachment. Layout changes alone leave that revision unchanged. For exact file integrity, use the full hashes in `SHA256SUMS`.

The builder hashes the two assembled guides in order, separated by a null byte. The first 12 hexadecimal characters identify the **Guide set**. Both pages and the index show this value. Only the links inside `live.html` carry the shared `?v=` key. The index omits individual revision values so a reader has to open each guide to find them. A key helps separate cached responses and does not pin a historical release. The browser check reads the index and both linked pages with caching disabled and reports a mismatch. A fully cached older set may still agree.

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
