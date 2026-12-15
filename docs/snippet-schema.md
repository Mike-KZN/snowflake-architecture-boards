# Snippet schema

One file per snippet: `snippets/entries/<id>.yaml`. `python tools/build.py` validates every file and fails
the build on any error, so a broken entry never reaches the site. Navigation (use cases, tooling, levels,
source platforms) lives in `snippets/taxonomy.yaml`; add a value there before using it in an entry.

| Field | Required | Rule |
|---|---|---|
| `id` | yes | kebab-case, and the same as the file name |
| `title` | yes | What the reader can do, in a few words |
| `use_case` | yes | One id from `taxonomy.yaml` (ingest, transform, model, govern, performance, serve, ai_ml, devops). This is the left-hand menu |
| `features` | yes | Free tags (e.g. `dynamic-tables`, `copy-into`). They show as filter chips |
| `tooling` | yes | From `taxonomy.yaml`: sql, dbt, snowpark-python, cli, terraform |
| `level` | yes | beginner, intermediate or advanced |
| `status` | yes | `ga`, `preview`, or `verify` (not yet checked) |
| `status_note` | if ga/preview | Where and when the status was confirmed, e.g. "GA 4 Nov 2025 (release notes)" |
| `docs` | yes | List; at least one `https://docs.snowflake.com/` link |
| `checked_against_docs` | yes | YYYY-MM-DD you compared the snippet with the docs |
| `tested_in_account` | no | YYYY-MM-DD it was run in a Snowflake account; `null` shows "Not yet run" |
| `source` | no | `url`, `title`, `platform` required; `author`, `date` optional. Use when a post inspired the entry |
| `summary` | yes | Two lines in your own words |
| `snippet` | yes | Your own minimal example |
| `notes` | no | List of gotchas |

## Rules for content from other sites

- **Link and credit, don't copy.** Write your own example and summary; the source link sends readers to the
  original. Blog posts and forum answers belong to their authors even when they're free to read.
- **Code under an open licence** (e.g. Apache-2.0 in a Snowflake-Labs repo) can be adapted if you keep its
  licence notice. Check the licence of that specific repo first.
- **Reddit:** add threads by hand. Don't scrape it; new API access is closed.
- **Status:** mark `ga` only after checking Snowflake's release notes, and record the date in `status_note`.
