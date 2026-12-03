# Snowflake Reference Architectures (interactive)

Interactive boards showing how Snowflake fits a business: **industry boards** (one per industry × cloud)
and **capability boards** (cross-industry, e.g. AI-Native Data Engineering & Governance). Each board is one
YAML file. A build script validates the YAML and produces a single static `dist/index.html` that works
on GitHub Pages, any static host, or opened straight from disk.

> **Clean-room build.** This project is inspired by the *idea* of Databricks' interactive reference
> architectures. No code, YAML, wording or assets from that repository are used: its licence restricts
> use of those materials to Databricks Services.

## Layout

```
architectures/
  manifest.json              list of boards to build
  life_insurance_aws.yaml    industry board
  ai_governance.yaml         capability board: AI-Native Data Engineering & Governance
docs/
  board-schema.md            the YAML contract
tools/
  build.py                   validate + build
  template.html              viewer (no dependencies, no network calls)
dist/
  index.html                 generated; publish this
```

## Build

```bash
pip install pyyaml
python tools/build.py        # writes dist/index.html, fails on schema errors
```

Open `dist/index.html`, or deep-link a board with `?board=life_insurance_aws&theme=dark` or `?board=ai_governance`.

## Publish on GitHub Pages

Live site: https://mike-kzn.github.io/snowflake-architecture-boards/

`.github/workflows/pages.yml` runs `tools/build.py` on every push to `main` and deploys `dist/` to GitHub
Pages. A YAML error fails the build, so a broken board never goes live. (Settings → Pages → Source must be
"GitHub Actions".) `dist/index.html` is also committed so the page can be opened straight from a clone.

## Add a board

1. Copy `life_insurance_aws.yaml` to e.g. `retail_banking_azure.yaml` and edit it.
2. Add it to `manifest.json`.
3. Run the build. The validator blocks unknown layers/domains, broken use-case paths, and any
   Snowflake component marked `ga` without a `docs` link.

## The AI & governance board

`ai_governance.yaml` has five columns (Signals, Govern the data, Ground the AI, Decide in the pipeline, Act)
and a "Govern the AI" band. Dashed orange cards are patterns you build yourself (decision framework tables,
confidence routing, steward review app, audit and gold-label set). The first demonstrator is data quality
incident triage with Snowflake Decision on **synthetic** ticket data. Snowflake Decision is in public preview
and currently needs cross-region inference to AWS US or global, so check data-residency rules first.

## Keeping it honest

- `status: ga` only after checking Snowflake release notes; otherwise `verify`.
- Record the date and source in `status_note` (e.g. "GA 6 Nov 2025").
- Update `last_reviewed` whenever a board is checked. Snowflake renames and ships features often
  (e.g. Snowflake Intelligence became Snowflake CoWork in June 2026).
- Use generic names for customer systems; check Snowflake's trademark and brand guidelines before
  adding logos.

## Candidate next boards

Capability: Data products & sharing · Capability: FinOps & cost governance ·
Retail banking · Short-term (P&C) insurance · Retail & CPG · Healthcare · Manufacturing · Telecom ·
a vendor-neutral "Standard" board.

## Licence

- **Content** (board YAML in `architectures/`, `docs/`, README text): [CC BY 4.0](LICENSE-CONTENT.md)
- **Code** (`tools/`, generated `dist/index.html`, workflow): [MIT](LICENSE)

Snowflake is a trademark of Snowflake Inc. This project is independent and not affiliated with or endorsed by Snowflake.
