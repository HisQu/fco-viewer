#!/usr/bin/env python3
"""Parse annotated CQ catalogue copies (Markdown) into normalized feedback records.

Usage:
    parse_feedback.py MASTER.md OUT_DIR FILE.md=REVIEWER [FILE.md=REVIEWER ...]

Writes OUT_DIR/feedback.jsonl (one record per question/"Was fehlt?" block that
carries reviewer input) and OUT_DIR/report.md (coverage and anomalies).
"""
import difflib
import json
import re
import sys
from pathlib import Path

QID = r"(\d+\.\d+|CQ-[A-Z]\d+|[A-Z]\d+)"
RE_QUESTION = re.compile(r"^\*\*" + QID + r"\s*(⭐)?\*\*\s*(.*)$")
RE_AREA = re.compile(r"^###\s+Bereich\s+(\d+)\s+—\s+(.*)$")
RE_PART = re.compile(r"^#\s+(Teil\s+[IV]+|Anhang)")
RE_MISSING = re.compile(r"^>?\s*\*\*Was fehlt in Bereich (\d+)\?\*\*")
RE_SEPARATOR = re.compile(r"^-{3,}\s*$")
RE_UUID = re.compile(r"UUID:\s*([0-9a-f]{8})")
RE_OLD_ID = re.compile(r"alte ID:\s*([^·<]+)")
RE_SOURCE = re.compile(r"Herkunft:\s*([^·<]+)")
OPTIONS = ["ja", "nein", "umformulieren", "verstehe ich nicht"]
TICKED = "☒☑✓✔✗xX"
# Reviewers who skipped the boxes often open their comment with the option instead.
RE_PROSE_VOTE = re.compile(r"^(ja|nein|umformulieren|verstehe ich nicht)\b", re.IGNORECASE)


def unescape(line: str) -> str:
    """Undo the backslash-escaping some editors add on Markdown export."""
    return re.sub(r"\\([*\[\]_\-#>`.])", r"\1", line)


def parse_votes(box_line: str):
    """Return the ticked options of a `☐ ja ☐ nein ...` line."""
    votes = []
    for opt in OPTIONS:
        m = re.search(r"(\S)\]?\s*" + re.escape(opt) + r"\b", box_line)
        if m and (m.group(1) in TICKED or re.search(r"\[[xX]\]\s*" + re.escape(opt), box_line)):
            votes.append(opt)
    return votes


def is_box_line(line: str) -> bool:
    return "umformulieren" in line and "verstehe ich nicht" in line


def clean_comment(lines):
    text = "\n".join(l.rstrip() for l in lines).strip()
    if re.fullmatch(r"[.\s]*", text):  # a lone "." is a placeholder, not a comment
        return ""
    return re.sub(r"\n{3,}", "\n\n", text)


def parse(path: Path):
    """Yield dicts for every question and every 'Was fehlt?' block in a file."""
    lines = [unescape(l.rstrip("\n")) for l in path.read_text(encoding="utf-8").splitlines()]
    part, area = "Teil I", None
    cur = None

    def flush():
        if cur is not None:
            # Notes written above the tick-box line (or where there is none) belong to the comment too.
            cur["comment"] = clean_comment(cur.pop("_pre") + cur.pop("_comment"))
            if cur["kind"] == "question":
                cur["vote_inferred"] = False
                if not cur["votes"] and (m := RE_PROSE_VOTE.match(cur["comment"])):
                    cur["votes"], cur["vote_inferred"] = [m.group(1).lower()], True
            return cur
        return None

    for line in lines:
        s = line.strip()
        if m := RE_PART.match(s):
            if (r := flush()): yield r
            cur, part, area = None, m.group(1), None
            continue
        if m := RE_AREA.match(s):
            if (r := flush()): yield r
            cur, area = None, int(m.group(1))
            continue
        if m := RE_QUESTION.match(s):
            if (r := flush()): yield r
            cur = {"kind": "question", "cq_id": m.group(1), "core": bool(m.group(2)),
                   "question": m.group(3).strip(), "part": part, "area": area,
                   "uuid": None, "old_id": None, "source": None, "sub_notes": [], "votes": [],
                   "box_found": False, "_comment": [], "_pre": []}
            continue
        if m := RE_MISSING.match(s):
            if (r := flush()): yield r
            cur = {"kind": "missing", "cq_id": f"missing-{m.group(1)}", "area": int(m.group(1)),
                   "part": part, "_comment": [], "_pre": []}
            continue
        if cur is None:
            continue
        if RE_SEPARATOR.match(s) or s.startswith("#"):
            if (r := flush()): yield r
            cur = None
            continue
        if cur["kind"] == "missing":
            body = re.sub(r"^>\s?", "", s)
            if body.startswith("Bitte hier eintragen"):
                continue
            cur["_comment"].append(body)
            continue
        if s.startswith("<sub>"):
            cur["sub_notes"].append(re.sub(r"</?(sub|code)>", "", s).strip())
            if m := RE_UUID.search(s): cur["uuid"] = m.group(1)
            if m := RE_OLD_ID.search(s): cur["old_id"] = m.group(1).strip()
            if m := RE_SOURCE.search(s): cur["source"] = m.group(1).strip()
            continue
        if is_box_line(s):
            cur["box_found"] = True
            cur["votes"] = parse_votes(s)
            after = s.split("→", 1)[1] if "→" in s else ""
            cur["_comment"].append(after.strip())
            continue
        (cur["_comment"] if cur["box_found"] else cur["_pre"]).append(s)
    if (r := flush()):
        yield r


def match_master(r, master):
    """Find the master entry for a reviewer's question: UUID, then wording, then number."""
    if r["uuid"]:
        hit = next((m for m in master.values() if m["uuid"] == r["uuid"]), None)
        if hit:
            return hit
    best = max(master.values(), key=lambda m: difflib.SequenceMatcher(None, m["question"], r["question"]).ratio())
    if difflib.SequenceMatcher(None, best["question"], r["question"]).ratio() >= 0.85:
        return best
    return master.get(r["cq_id"])


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    master_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    master = {r["cq_id"]: r for r in parse(master_path) if r["kind"] == "question"}

    records, report = [], ["# Feedback parse report", ""]
    for arg in sys.argv[3:]:
        file_name, reviewer = arg.rsplit("=", 1)
        path = Path(file_name)
        parsed = list(parse(path))
        questions = [r for r in parsed if r["kind"] == "question"]
        kept, multi, no_box, changed, unknown = 0, [], [], [], []
        renumbered = []
        for r in parsed:
            r["reviewer"], r["source_file"] = reviewer, path.name
            if r["kind"] == "question":
                ref = match_master(r, master)
                if ref is not None and ref["cq_id"] != r["cq_id"]:
                    renumbered.append(f"{r['cq_id']}→{ref['cq_id']}")
                    r["file_cq_id"], r["cq_id"] = r["cq_id"], ref["cq_id"]
                if ref is None:
                    # Not in the master catalogue: a question the reviewer proposed.
                    r["kind"] = "new_question"
                    unknown.append(r["cq_id"])
                elif ref["question"] != r["question"]:
                    r["master_question"] = ref["question"]
                    changed.append(r["cq_id"])
                if len(r["votes"]) > 1: multi.append(r["cq_id"])
                if not r["box_found"]: no_box.append(r["cq_id"])
                has_input = (r["kind"] == "new_question" or r["votes"] or r["comment"]
                             or "master_question" in r)
            else:
                has_input = bool(r["comment"])
            if has_input:
                records.append(r)
                kept += 1
        voted = sum(1 for r in questions if r["votes"])
        inferred = [r["cq_id"] for r in questions if r["vote_inferred"]]
        commented = sum(1 for r in questions if r["comment"])
        missing = [r for r in parsed if r["kind"] == "missing" and r["comment"]]
        report += [f"## {path.name} — {reviewer}", "",
                   f"- questions parsed: {len(questions)}; with vote: {voted}; with comment: {commented}",
                   f"- non-empty 'Was fehlt?' blocks: {len(missing)} (areas {[r['area'] for r in missing]})",
                   f"- records kept: {kept}",
                   f"- vote inferred from prose: {inferred or '—'}",
                   f"- renumbered to master IDs (older catalogue version): {renumbered or '—'}",
                   f"- question text differs from master: {changed or '—'}",
                   f"- new questions (IDs not in master): {unknown or '—'}",
                   f"- several boxes ticked: {multi or '—'}",
                   f"- no tick-box line found: {no_box or '—'}", ""]
        for cid in changed:
            r = next(x for x in parsed if x.get("cq_id") == cid)
            diff = difflib.ndiff([r["master_question"]], [r["question"]])
            report += [f"  - **{cid}**:", "    ```", *("    " + d for d in diff), "    ```"]
        report.append("")

    with open(out_dir / "feedback.jsonl", "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out_dir / "report.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print(f"{len(records)} records → {out_dir / 'feedback.jsonl'}")


if __name__ == "__main__":
    main()
