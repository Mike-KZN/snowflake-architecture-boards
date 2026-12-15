"""Build the static site.

  dist/index.html     reference-architecture boards (architectures/*.yaml)
  dist/field-guide.html  Field Guide: reference cards and recipes (guide/entries/*.yaml, navigation from guide/taxonomy.yaml)
  dist/snippets.html     redirect to field-guide.html (old address)

Usage:  python tools/build.py                 validate + build
        python tools/build.py --check-links   also check every docs/source URL answers (needs network)
Needs:  PyYAML (pip install pyyaml)
"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCH = ROOT / "architectures"
SNIP = ROOT / "guide"
DIST = ROOT / "dist"
# Required layer/band ids per board type. "industry" is the default.
LAYERS_REQUIRED = {
    "industry": {"sources", "ingest", "store", "transform", "ai_ml", "serve"},
    "capability": {"signals", "govern_data", "ground", "decide", "act", "govern_ai"},
}
STATUSES = {"ga", "preview", "verify", "n/a", "build"}   # build = a pattern you build yourself
KINDS = {"snowflake", "cloud", "partner", "external", "pattern"}
CLOUDS = {"aws", "azure", "gcp", "any"}


def validate(board: dict, name: str) -> list[str]:
    errs = []
    layer_ids = {l["id"] for l in board.get("layers", [])} | {b["id"] for b in board.get("bands", [])}
    domain_ids = {d["id"] for d in board.get("domains", [])}
    btype = board.get("board", {}).get("type", "industry")
    if btype not in LAYERS_REQUIRED:
        errs.append(f"{name}: unknown board type {btype}")
        return errs
    if board.get("board", {}).get("cloud") not in CLOUDS:
        errs.append(f"{name}: cloud must be one of {sorted(CLOUDS)}")
    missing = LAYERS_REQUIRED[btype] - layer_ids
    if missing:
        errs.append(f"{name}: missing layers {sorted(missing)}")
    ids = set()
    for c in board.get("components", []):
        cid = c.get("id")
        if cid in ids:
            errs.append(f"{name}: duplicate component id {cid}")
        ids.add(cid)
        if c.get("layer") not in layer_ids:
            errs.append(f"{name}: {cid} has unknown layer {c.get('layer')}")
        if c.get("status") not in STATUSES:
            errs.append(f"{name}: {cid} has bad status {c.get('status')}")
        if c.get("kind") not in KINDS:
            errs.append(f"{name}: {cid} has bad kind {c.get('kind')}")
        for d in c.get("domains", []):
            if d not in domain_ids:
                errs.append(f"{name}: {cid} uses unknown domain {d}")
        if c.get("status") == "ga" and c.get("kind") == "snowflake" and not c.get("docs"):
            errs.append(f"{name}: {cid} is marked GA but has no docs link")
        if btype == "capability" and c.get("kind") == "snowflake" and c.get("status") in {"ga", "preview"} and not c.get("status_note"):
            errs.append(f"{name}: {cid} is {c.get('status')} but has no dated status_note")
        if (c.get("status") == "build") != (c.get("kind") == "pattern"):
            errs.append(f"{name}: {cid} status 'build' and kind 'pattern' must be used together")
    for u in board.get("use_cases", []):
        for step in u.get("path", []):
            if step not in ids:
                errs.append(f"{name}: use case {u['id']} references unknown component {step}")
        if u.get("domain") not in domain_ids:
            errs.append(f"{name}: use case {u['id']} has unknown domain")
    return errs


# ---------------------------------------------------------------- field guide
SNIP_REQUIRED = ["id", "title", "use_case", "features", "tooling", "level", "status", "docs",
                 "checked_against_docs", "summary"]
SNIP_STATUSES = {"ga", "preview", "verify"}
SNIP_KINDS = {"reference", "recipe"}   # reference = one command/feature with its options; recipe = one task


def _is_date(v) -> bool:
    if isinstance(v, datetime.date):
        return True
    return isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) is not None


def validate_snippet(e: dict, name: str, tax: dict) -> list[str]:
    errs = []
    uc_ids = {u["id"] for u in tax["use_cases"]}
    for k in SNIP_REQUIRED:
        if e.get(k) in (None, "", []):
            errs.append(f"{name}: missing {k}")
    if errs:
        return errs
    if f"{e['id']}.yaml" != name:
        errs.append(f"{name}: file name must be <id>.yaml")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", e["id"]):
        errs.append(f"{name}: id must be kebab-case")
    if e["use_case"] not in uc_ids:
        errs.append(f"{name}: unknown use_case {e['use_case']} (see guide/taxonomy.yaml)")
    for t in e["tooling"]:
        if t not in tax["tooling"]:
            errs.append(f"{name}: unknown tooling {t}")
    if e["level"] not in tax["levels"]:
        errs.append(f"{name}: unknown level {e['level']}")
    if e["status"] not in SNIP_STATUSES:
        errs.append(f"{name}: status must be one of {sorted(SNIP_STATUSES)}")
    if e["status"] in {"ga", "preview"} and not e.get("status_note"):
        errs.append(f"{name}: status {e['status']} needs a dated status_note")
    if not any(str(u).startswith("https://docs.snowflake.com/") for u in e["docs"]):
        errs.append(f"{name}: needs at least one https://docs.snowflake.com/ link")
    if not _is_date(e["checked_against_docs"]):
        errs.append(f"{name}: checked_against_docs must be YYYY-MM-DD")
    if e.get("tested_in_account") is not None and not _is_date(e["tested_in_account"]):
        errs.append(f"{name}: tested_in_account must be YYYY-MM-DD or null")
    kind = e.get("kind", "recipe")
    if kind not in SNIP_KINDS:
        errs.append(f"{name}: kind must be one of {sorted(SNIP_KINDS)}")
    if kind == "recipe" and not e.get("snippet"):
        errs.append(f"{name}: a recipe needs a snippet")
    if kind == "reference":
        if not e.get("syntax"):
            errs.append(f"{name}: a reference card needs syntax")
        opts = e.get("options") or []
        if not opts:
            errs.append(f"{name}: a reference card needs options")
        for i, o in enumerate(opts):
            if not isinstance(o, dict) or not o.get("name") or not o.get("does"):
                errs.append(f"{name}: options[{i}] needs name and does")
    exs = e.get("examples") or []
    if kind == "reference" and not exs:
        errs.append(f"{name}: a reference card needs at least one example")
    for i, x in enumerate(exs):
        if not isinstance(x, dict) or not x.get("title") or not x.get("sql"):
            errs.append(f"{name}: examples[{i}] needs title and sql")
    src = e.get("source")
    if src is not None:
        for k in ("url", "title", "platform"):
            if not src.get(k):
                errs.append(f"{name}: source.{k} missing")
        if src.get("platform") and src["platform"] not in tax["platforms"]:
            errs.append(f"{name}: unknown source.platform {src['platform']}")
    return errs


def load_snippets() -> tuple[dict, list, list[str]]:
    tax = yaml.safe_load((SNIP / "taxonomy.yaml").read_text(encoding="utf-8"))
    entries, errs, seen = [], [], set()
    for path in sorted((SNIP / "entries").glob("*.yaml")):
        e = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        errs += validate_snippet(e, path.name, tax)
        if e.get("id") in seen:
            errs.append(f"{path.name}: duplicate id {e.get('id')}")
        seen.add(e.get("id"))
        entries.append(e)
    for e in entries:
        for r in e.get("related") or []:
            if r not in seen:
                errs.append(f"{e.get('id')}.yaml: related id {r} does not exist")
    return tax, entries, errs


def check_links(entries: list) -> list[str]:
    bad = []
    for e in entries:
        urls = list(e.get("docs", [])) + ([e["source"]["url"]] if e.get("source") else [])
        for u in urls:
            req = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "field-guide-link-check"})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    if r.status >= 400:
                        bad.append(f"{e['id']}: {u} -> {r.status}")
            except Exception as ex:  # noqa: BLE001
                bad.append(f"{e['id']}: {u} -> {ex}")
    return bad


# The page used to be snippets.html; keep old links (including ?snippet=<id>) working.
REDIRECT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Moved to the Field Guide</title>
<meta http-equiv="refresh" content="0; url=field-guide.html">
<script>location.replace('field-guide.html' + location.search + location.hash);</script>
</head><body><p>This page is now the <a href="field-guide.html">Snowflake Field Guide</a>.</p></body></html>
"""


def main() -> int:
    manifest = json.loads((ARCH / "manifest.json").read_text(encoding="utf-8"))
    boards, errors = [], []
    for entry in manifest["boards"]:
        path = ARCH / entry["file"]
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        errors += validate(data, entry["file"])
        boards.append(data)
    tax, snippets, snip_errors = load_snippets()
    errors += snip_errors
    if errors:
        print("Validation failed:\n  " + "\n  ".join(errors))
        return 1
    if "--check-links" in sys.argv:
        bad = check_links(snippets)
        if bad:
            print("Link check failed:\n  " + "\n  ".join(bad))
            return 1
    DIST.mkdir(exist_ok=True)
    template = (ROOT / "tools" / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(boards, ensure_ascii=False, default=str).replace("</", "<\\/")
    (DIST / "index.html").write_text(template.replace("/*__BOARDS__*/[]", payload), encoding="utf-8")
    guide_tpl = (ROOT / "tools" / "field_guide_template.html").read_text(encoding="utf-8")
    guide_payload = json.dumps({"taxonomy": tax, "entries": snippets}, ensure_ascii=False, default=str).replace("</", "<\\/")
    (DIST / "field-guide.html").write_text(guide_tpl.replace("/*__GUIDE__*/{}", guide_payload), encoding="utf-8")
    (DIST / "snippets.html").write_text(REDIRECT, encoding="utf-8")
    cards = sum(1 for e in snippets if e.get("kind") == "reference")
    print(f"Built dist/index.html with {len(boards)} board(s) and dist/field-guide.html with "
          f"{cards} reference card(s) and {len(snippets) - cards} recipe(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
