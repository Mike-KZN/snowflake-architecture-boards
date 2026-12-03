# Board YAML schema (v0.2)

Two board types, set with `board.type`:

- `industry` (default): one file per industry × cloud. Required layer ids: `sources`, `ingest`, `store`, `transform`, `ai_ml`, `serve`.
- `capability`: one file per cross-industry capability (e.g. `ai_governance.yaml`). Required layer/band ids:
  `signals`, `govern_data`, `ground`, `decide`, `act` (columns) and `govern_ai` (band). Every Snowflake component
  marked `ga` or `preview` must carry a dated `status_note`. Use `cloud: any` when the board isn't cloud-specific.

Top-level keys:

| Key | Type | Notes |
|---|---|---|
| `board` | map | `id`, `type` (`industry`/`capability`), `title`, `sector`, `industry`, `cloud` (`aws`/`azure`/`gcp`/`any`), `version`, `last_reviewed`, `summary`, `disclaimer` |
| `layers` | list | Left-to-right columns: `id`, `name`, `order`. Required ids depend on `type` (above) |
| `bands` | list | Full-width rows under the columns, e.g. `govern`, `operate` |
| `domains` | list | Business domains (industry) or themes (capability) used for highlighting: `id`, `name` |
| `components` | list | The boxes (see below) |
| `use_cases` | list | Numbered paths across the board (see below) |

## Component

```yaml
- id: dynamic_tables            # unique, snake_case
  name: Dynamic Tables
  layer: transform              # a layer or band id
  kind: snowflake               # snowflake | cloud | partner | external | pattern
  status: ga                    # ga | preview | verify | n/a (non-Snowflake) | build (only with kind: pattern)
  status_note: GA 29 Apr 2024.  # optional: date + source of the status
  docs: https://docs.snowflake.com/...   # required when kind=snowflake and status=ga
  why: One line on what it does in THIS industry.
  domains: [policy, claims]     # ids from `domains`
```

## Use case

```yaml
- id: uc_claims_fraud
  name: Claims assessment & fraud signals
  domain: claims
  path: [src_claims, openflow, tables, dynamic_tables, snowflake_ml, streamlit]   # ordered component ids
  outcome: One line on the business result.
```

## YAML gotcha

In inline maps `{ ... }`, quote any value containing a comma, e.g.
`{ id: distribution, name: "Distribution (agents, brokers)" }`. Otherwise YAML splits it.
