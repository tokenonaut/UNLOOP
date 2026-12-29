# Build and review the static site

The website is a static export under `docs/`. It requires no API key or browser-side model access. The checked-in export works without a build step on the hosting provider.

## Source of truth

Edit the three marked text blocks under **Usage** in `README.md`. Each marker names its profile, for example `<!-- unloop:full -->`. The builder exports each block to the matching plain-text download, page and kit. Keep Full within 5,000 characters and Lite and Dynamic within 1,500, including the final newline. Update the character counts in the Usage table after edits.

Edit the core in `AGENTS.md`, the playbook in `.agents/skills/unloop/SKILL.md` and roles under `.codex/agents/`. When the playbook changes, replace the body starting at `# Unloop orchestration` inside the Full block with the exact skill body, omitting the front matter. The builder checks that the two copies match. Update English copy in `site/` and evidence in `research/`.

Full and Dynamic must each reference only the stable URL `https://tokenonaut.github.io/UNLOOP/unloop.txt`. Keep that file free of further update requests. Lite must remain independent of the web. Test mixed-language requests, restricted web access and a simple opening followed by a complex task. Record any live check separately from the offline export tests.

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
| `./` | Profile selection and copy controls |
| `chatgpt-full.txt` | Default ChatGPT profile with an embedded playbook and an update request |
| `chatgpt-lite.txt` | Short ChatGPT profile with no update request |
| `chatgpt-dynamic.txt` | Short ChatGPT profile with an update request and local fallback |
| `chatgpt.txt` | Backward-compatible copy of Lite |
| `unloop.txt` | Full plain-text playbook for chat |
| `AGENTS.md` | Minimal project guidance |
| `unloop-kit.zip` | Installable files, offline tools, lab and research sources |
| `research.html` | Integrated English evidence review |
| `research.md` | Same review in Markdown |
| `model-evidence.csv` | Selected public metrics |
| `sources.csv` | Source index |
| `SHA256SUMS` | Digests of the exported files other than the manifest itself |

The kit contains the project source and instructions to rebuild the site. It excludes generated HTML and the nested kit to prevent recursive archives. The portable text files and data also ship in the kit. Publishing is separate from the build. Repeat release verification in clean clones with both `core.autocrlf=false` and `core.autocrlf=true`. The repository pins text to LF and preserves binary archives.
