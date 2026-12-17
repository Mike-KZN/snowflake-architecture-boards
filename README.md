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
  retail_aws.yaml            industry board: Retail on AWS (built with the Cape Town region in mind)
  ai_governance.yaml         capability board: AI-Native Data Engineering & Governance
  agentic_ai_economics.yaml  capability board: Agentic AI Economics
  customer_science.yaml      capability board: Customer Science & Segmentation
guide/
  taxonomy.yaml              use cases, tooling, levels (the navigation)
  sources.yaml               feeds for new candidates
  entries/*.yaml             one reference card or recipe per file
inbox/                       candidates waiting for review (not published)
docs/
  board-schema.md            the YAML contract for boards
  field-guide-schema.md      the YAML contract for Field Guide entries
tools/
  build.py                   validate + build
  template.html              board viewer (no dependencies, no network calls)
  field_guide_template.html  Field Guide viewer
  fetch_candidates.py        feeds -> inbox/
dist/
  index.html, field-guide.html  generated; publish these (snippets.html redirects)
```

## Build

```bash
pip install pyyaml
python tools/build.py        # writes dist/index.html and dist/field-guide.html, fails on schema errors
```

Open `dist/index.html`, or deep-link a board with `?board=life_insurance_aws&theme=dark` `?board=ai_governance`, `?board=agentic_ai_economics` or `?board=customer_science`.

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

## The Agentic AI economics board

`agentic_ai_economics.yaml` shows how to keep agent workloads affordable without losing trust. The goal is the
lowest **cost per trusted business outcome**, not the lowest cost per query. It uses the same five columns, with
the decide column holding a four-tier router: no model (cache, rules, precomputed), verified SQL and semantic
metrics, a small model, and a frontier model. Two bands cover governing the AI and AI FinOps.

Key points checked on 4 Dec 2026:

- Cortex AI Gateway (GA 3 Nov 2026) provides governed inference, traces, budgets and per-user quotas. It does
  not decide whether a question needs a model at all, so the tier router is a pattern you build.
- Agent identity is native: `SERVICE_AGENT` users (GA 23 Jul 2026) and the `agent_type` column in query history.
- `QUERY_ATTRIBUTION_HISTORY` excludes warehouse idle time and queries of about 100 ms or less. Agents send many
  short queries, so reconcile against `WAREHOUSE_METERING_HISTORY`.
- Prompt caching is a major lever: in Omni's Sept 2026 benchmark it cut the Sonnet 5 bill by about 75%.

Cost figures in its use cases are illustrative scenarios, not benchmarks.

## The Customer Science & Segmentation board

`customer_science.yaml` shows how to move from rule-based CRM segments to customer science without losing
explainability. It uses the same five columns plus two bands: governing the models, and measuring outcomes with
holdout groups. The pattern keeps rule-based lifecycle and value segments as a governed, versioned layer, adds
likelihood scores where they beat the rules, fixes conflicting records at the source, and writes only changed rows
back to the CRM.

Key points checked on 10 Dec 2026:

- Online Feature Store went GA on 20 Oct 2026 on AWS and Azure only; the offline Feature Store has been GA since Sep 2024.
- The Cortex Analyst docs recommend moving to Cortex Agents for new work.
- Zero-copy CRM sharing is documented for one CRM vendor; check edition, region and licence before planning on it.

Themes are informed by Davenport & Sterne, *The New Science of Customer Relationships* (Wiley, 2025). No wording or
figures are taken from the book.

## Field Guide by use case

`dist/field-guide.html` (live at `/field-guide.html`; the old `/snippets.html` redirects) is a searchable guide to Snowflake: **reference cards** (one command, its everyday options, short examples) and **recipes** (one task), grouped by use case
(Ingest, Transform, Model, Govern & secure, Performance & cost, Share & serve, AI & ML, DevOps) with filters for tooling,
level, status and feature. Deep-link with `?uc=govern`, `?feature=dynamic-tables` or `?card=<id>`.

- Each entry is one YAML file in `guide/entries/`; the contract is in [docs/field-guide-schema.md](docs/field-guide-schema.md).
- Entries are our own examples, checked against docs.snowflake.com. A post that inspired one is linked and credited, not copied.
- An entry shows "Not yet run" until someone runs it in a Snowflake account and sets `tested_in_account`.
- `python tools/build.py --check-links` also checks that every docs and source link answers.

**Finding new examples.** `tools/fetch_candidates.py` reads the feeds in `guide/sources.yaml` (today the Medium
Snowflake Builders Blog) and writes a review list to `inbox/`. `.github/workflows/field-guide-candidates.yml` runs it every
Monday and opens a pull request (needs Settings → Actions → General → "Allow GitHub Actions to create and approve pull
requests"). Reddit threads are added by hand: new Reddit API access is closed.

## Keeping it honest

- `status: ga` only after checking Snowflake release notes; otherwise `verify`.
- Record the date and source in `status_note` (e.g. "GA 6 Nov 2025").
- Update `last_reviewed` whenever a board is checked. Snowflake renames and ships features often
  (e.g. Snowflake Intelligence became Snowflake CoWork in June 2026).
- Use generic names for customer systems; check Snowflake's trademark and brand guidelines before
  adding logos.

## Candidate next boards

Capability: Data products & sharing · Capability: FinOps for data platforms (warehouses, storage) ·
Retail banking · Short-term (P&C) insurance · Consumer goods (CPG) · Healthcare · Manufacturing · Telecom ·
a vendor-neutral "Standard" board.

## Licence

- **Content** (board YAML in `architectures/`, Field Guide YAML in `guide/`, `docs/`, README text): [CC BY 4.0](LICENSE-CONTENT.md)
- **Code** (`tools/`, generated `dist/index.html`, workflow): [MIT](LICENSE)

Snowflake is a trademark of Snowflake Inc. This project is independent and not affiliated with or endorsed by Snowflake.
