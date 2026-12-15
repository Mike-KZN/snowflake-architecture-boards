"""Pull new posts from the feeds in snippets/sources.yaml and write a review list to inbox/.

Nothing is published: the output is a Markdown checklist with a suggested use case and a YAML stub per
post. A person reads the post, writes their own example, checks it against docs.snowflake.com, and moves
the finished YAML into snippets/entries/.

Usage:  python tools/fetch_candidates.py [--days 14]
Needs:  PyYAML. Network access to the feed hosts.
"""
import datetime
import email.utils
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNIP = ROOT / "snippets"
INBOX = ROOT / "inbox"
SEEN = INBOX / "seen.txt"

# Keyword hints only. A person makes the final call on use_case.
HINTS = {
    "ingest": ["snowpipe", "copy into", "stage", "ingest", "openflow", "kafka", "iceberg", "load"],
    "transform": ["dynamic table", "stream", "task", "merge", "dbt", "snowpark", "pipeline", "transform"],
    "model": ["data vault", "star schema", "dimensional", "scd", "semantic view", "modeling", "modelling"],
    "govern": ["grant", "role", "masking", "row access", "tag", "governance", "horizon", "policy", "trust center"],
    "performance": ["warehouse", "cost", "clustering", "credit", "performance", "query profile", "finops"],
    "serve": ["streamlit", "native app", "share", "sharing", "marketplace", "dashboard", "driver"],
    "ai_ml": ["cortex", "ai_", "llm", "agent", "ml ", "machine learning", "rag", "search", "intelligence", "coco"],
    "devops": ["git", "cli", "ci/cd", "terraform", "devops", "deploy"],
}


def suggest(text: str) -> str:
    t = text.lower()
    scores = {uc: sum(t.count(k) for k in kws) for uc, kws in HINTS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "?"


def clean_url(u: str) -> str:
    return re.sub(r"\?source=rss[^#]*$", "", u.strip())


def parse(xml: bytes):
    root = ET.fromstring(xml)
    ns = {"a": "http://www.w3.org/2005/Atom", "dc": "http://purl.org/dc/elements/1.1/"}
    for it in root.iter("item"):  # RSS 2.0
        yield {
            "title": (it.findtext("title") or "").strip(),
            "url": clean_url(it.findtext("link") or ""),
            "author": (it.findtext("dc:creator", namespaces=ns) or "").strip(),
            "date": email.utils.parsedate_to_datetime(it.findtext("pubDate")).date() if it.findtext("pubDate") else None,
            "text": " ".join(c.text or "" for c in it.findall("category")) + " " + (it.findtext("title") or ""),
        }
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):  # Atom
        link = it.find("a:link", ns)
        upd = it.findtext("a:updated", namespaces=ns) or it.findtext("a:published", namespaces=ns)
        yield {
            "title": (it.findtext("a:title", namespaces=ns) or "").strip(),
            "url": clean_url(link.get("href") if link is not None else ""),
            "author": (it.findtext("a:author/a:name", namespaces=ns) or "").strip(),
            "date": datetime.date.fromisoformat(upd[:10]) if upd else None,
            "text": it.findtext("a:title", namespaces=ns) or "",
        }


def known_urls() -> set[str]:
    urls = set()
    for p in (SNIP / "entries").glob("*.yaml"):
        e = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if e.get("source", {}).get("url"):
            urls.add(clean_url(e["source"]["url"]))
    if SEEN.exists():
        urls |= {l.strip() for l in SEEN.read_text(encoding="utf-8").splitlines() if l.strip()}
    return urls


def main() -> int:
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 14
    since = datetime.date.today() - datetime.timedelta(days=days)
    feeds = yaml.safe_load((SNIP / "sources.yaml").read_text(encoding="utf-8"))["feeds"]
    seen, new, failed = known_urls(), [], []
    for f in feeds:
        try:
            req = urllib.request.Request(f["url"], headers={"User-Agent": "snowflake-brain-candidates/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                items = list(parse(r.read()))
        except Exception as ex:  # noqa: BLE001
            failed.append(f"{f['name']}: {ex}")
            continue
        for it in items:
            if it["url"] and it["url"] not in seen and (it["date"] is None or it["date"] >= since):
                it["platform"], it["feed"] = f["platform"], f["name"]
                new.append(it)
                seen.add(it["url"])
    INBOX.mkdir(exist_ok=True)
    today = datetime.date.today().isoformat()
    out = INBOX / f"candidates-{today}.md"
    lines = [f"# Snippet candidates, {today}", "",
             f"{len(new)} new post(s) from the last {days} days. Tick the ones worth an entry; delete the rest.",
             "For each keeper: read the post, write your own minimal example, check it against docs.snowflake.com,",
             "then save the YAML as snippets/entries/<id>.yaml and run python tools/build.py.", ""]
    if failed:
        lines += ["**Feeds that failed:**", *[f"- {x}" for x in failed], ""]
    for it in sorted(new, key=lambda x: str(x["date"]), reverse=True):
        uc = suggest(it["text"])
        slug = re.sub(r"[^a-z0-9]+", "-", it["title"].lower()).strip("-")[:60]
        lines += [f"## [ ] {it['title']}", f"{it['date']} · {it['author'] or 'unknown author'} · {it['feed']} · suggested use case: **{uc}**",
                  f"<{it['url']}>", "", "```yaml",
                  f"id: {slug}", f"title: \"{it['title'].replace(chr(34), chr(39))}\"", f"use_case: {uc if uc != '?' else 'TODO'}",
                  "features: [TODO]", "tooling: [sql]", "level: TODO", "status: verify", "status_note: \"TODO: check release notes\"",
                  "docs:\n  - https://docs.snowflake.com/en/TODO", f"checked_against_docs: {today}", "tested_in_account: null",
                  "source:", f"  url: {it['url']}", f"  title: \"{it['title'].replace(chr(34), chr(39))}\"",
                  f"  author: {it['author'] or 'TODO'}", f"  platform: {it['platform']}", f"  date: {it['date']}",
                  "summary: >\n  TODO: two lines in your own words.", "snippet: |\n  -- TODO: your own tested example, not copied from the post",
                  "notes: []", "```", ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    with SEEN.open("a", encoding="utf-8") as fh:
        fh.writelines(it["url"] + "\n" for it in new)
    print(f"Wrote {out.relative_to(ROOT)} with {len(new)} candidate(s)." + (f" {len(failed)} feed(s) failed." if failed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
