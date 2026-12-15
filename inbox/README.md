# Inbox

`tools/fetch_candidates.py` writes `candidates-YYYY-MM-DD.md` here: new posts from the feeds in
`snippets/sources.yaml`, each with a suggested use case and a YAML stub. Nothing here is published.

Review a candidate by reading the post, writing your own minimal example, checking it against
docs.snowflake.com, and saving it as `snippets/entries/<id>.yaml`. `seen.txt` stops a post from coming back.
Delete a candidates file once you've worked through it.
