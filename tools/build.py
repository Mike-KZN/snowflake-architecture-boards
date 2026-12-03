"""Build dist/index.html: validate every board YAML in architectures/ and embed them as JSON.

Usage:  python tools/build.py
Needs:  PyYAML (pip install pyyaml)
"""
import json
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCH = ROOT / "architectures"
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


def main() -> int:
    manifest = json.loads((ARCH / "manifest.json").read_text(encoding="utf-8"))
    boards, errors = [], []
    for entry in manifest["boards"]:
        path = ARCH / entry["file"]
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        errors += validate(data, entry["file"])
        boards.append(data)
    if errors:
        print("Validation failed:\n  " + "\n  ".join(errors))
        return 1
    template = (ROOT / "tools" / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(boards, ensure_ascii=False, default=str).replace("</", "<\\/")
    DIST.mkdir(exist_ok=True)
    (DIST / "index.html").write_text(template.replace("/*__BOARDS__*/[]", payload), encoding="utf-8")
    print(f"Built dist/index.html with {len(boards)} board(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
