#!/usr/bin/env python3
"""Build the CQ Manager import plan for the 09/2026 expert feedback (no server writes).

Usage:
    build_import_plan.py MASTER.md FEEDBACK.jsonl LIVE_SNAPSHOT.json OUT.json

The plan lists, per acting account, the questions to create and the comments to
post. Comments on questions that are only being created in this run reference
them by plan key ("new:<catalogue id>"), resolved at execution time.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from parse_feedback import RE_AREA, parse

# Who wrote the catalogue questions that never made it into the CQ Manager
# (source: GitHub issue #40, see src/cq/rg/secondary_literature.md).
ISSUE_40 = "GitHub-Issue #40"
SOURCE_RULES = [  # (source prefix, author, group, where the question was collected)
    ("Umfrage (Tobias)", "Tobias Eckardt", "Umfrage Forschungsinteressen am RG", ISSUE_40),
    ("Umfrage (Silas)", "Silas Barkowski", "Umfrage Forschungsinteressen am RG", ISSUE_40),
    ("Schwarz 1991", "Silas Barkowski", "Brigide Schwarz 1991", ISSUE_40),
    ("Gramsch-Stehfest 2023", "Silas Barkowski", "Gramsch-Stehfest 2023", ISSUE_40),
    ("Gramsch 2014", "Tobias Eckardt", "Gramsch 2014", ISSUE_40),
    ("aus der Ontologie abgeleitet", "Daniel Motz", "Factoid", "src/cq/rg/rg_instutions_de.md, Teil A"),
]
# Catalogue entries without UUID that do exist live (matched by wording, incl. older versions).
KNOWN_LIVE = {"6.06": "48ae20d7", "1.06": "8fbb23d5"}
# Reviewer-proposed questions and "Was fehlt?" blocks go to the reviewer's group.
PROPOSAL_GROUP = {"Bärbel Kröger": "Germania Sacra", "Nico Faltin": "Besprechungen",
                  "Jörg Hörnschemeyer": "Besprechungen", "Robert Gramsch-Stehfest": "Besprechungen"}
CATALOGUE = "CQ-Katalog v1.0"


def area_names(master_path):
    names = {}
    for line in Path(master_path).read_text(encoding="utf-8").splitlines():
        if m := RE_AREA.match(line.strip()):
            names[int(m.group(1))] = m.group(2).strip()
    return names


def sub_field(notes, key):
    for n in notes:
        if n.startswith(key + ":"):
            return n.split(":", 1)[1].strip()
    return None


def page_ref(source):
    m = re.search(r"S\.\s*[\d–\-f. ]+", source or "")
    return m.group(0).strip() if m else None


def main():
    master_path, feedback_path, snapshot_path, out_path = sys.argv[1:5]
    areas = area_names(master_path)
    master = {r["cq_id"]: r for r in parse(Path(master_path)) if r["kind"] == "question"}
    feedback = [json.loads(l) for l in open(feedback_path, encoding="utf-8")]
    snap = json.load(open(snapshot_path, encoding="utf-8"))
    groups = {g["name"]: g["id"] for g in snap["groups"]}
    by_prefix = defaultdict(list)
    for q in snap["questions"]:
        by_prefix[q["id"].replace("-", "")[:8]].append(q["id"])

    def live_id(prefix):
        hits = by_prefix.get(prefix, [])
        return hits[0] if len(hits) == 1 else None

    plan = {"project_id": snap["project"]["id"], "create_questions": [], "comments": [], "problems": []}

    def area_line(area):
        return f"Bereich: Bereich {area} — {areas[area]}" if area in areas else None

    # 1. Catalogue questions missing from the CQ Manager.
    target = {}  # catalogue id -> live id or plan key
    for cid, r in master.items():
        if r["uuid"]:
            target[cid] = live_id(r["uuid"])
            if not target[cid]:
                plan["problems"].append(f"{cid}: UUID {r['uuid']} not unique/absent live")
            continue
        if cid in KNOWN_LIVE:
            target[cid] = live_id(KNOWN_LIVE[cid])
            continue
        rule = next((x for x in SOURCE_RULES if (r["source"] or "").startswith(x[0])), None)
        if rule is None:
            plan["problems"].append(f"{cid}: no author rule for source {r['source']!r}")
            continue
        _, author, group, collected_in = rule
        key = f"new:{cid}"
        target[cid] = key
        comment = "\n\n".join(x for x in [f"Katalog-ID: {cid} ({CATALOGUE})", area_line(r["area"]),
                                          f"Herkunft: {r['source']}; {collected_in}"] if x)
        plan["create_questions"].append({
            "key": key, "as": author, "group": group, "group_id": groups[group],
            "body": {"question": r["question"], "reference": page_ref(r["source"]) or r["source"],
                     "anchor": sub_field(r["sub_notes"], "Textstelle"),
                     "exampleAnswer": sub_field(r["sub_notes"], "Beispielantwort"),
                     "comment": comment, "type": None, "annotations": []}})

    # 2. Questions proposed by reviewers (IDs not in the master catalogue).
    for r in feedback:
        if r["kind"] != "new_question":
            continue
        group = PROPOSAL_GROUP.get(r["reviewer"])
        if group is None:
            plan["problems"].append(f"{r['cq_id']}: no group for proposals by {r['reviewer']}")
            continue
        question, count = r["question"], None
        if m := re.search(r"\s*\(([\d  ]+)\)\s*$", question):  # trailing corpus count, e.g. "(58)"
            question, count = question[: m.start()].rstrip(), m.group(1)
        evidence = [n.lstrip("— ").strip() for n in r["sub_notes"]]
        if count:
            evidence.append(f"Belegzahl in RG 10: {count}")
        comment = "\n\n".join(x for x in [
            f"Vorschlag {r['cq_id']} aus der Rückmeldung zum {CATALOGUE} ({r['source_file']})",
            area_line(r["area"]), *evidence] if x)
        plan["create_questions"].append({
            "key": f"new:{r['reviewer']}:{r['cq_id']}", "as": r["reviewer"], "group": group,
            "group_id": groups[group],
            "body": {"question": question, "reference": f"Rückmeldung {r['reviewer']}, {CATALOGUE}",
                     "anchor": None, "exampleAnswer": None, "comment": comment, "type": None,
                     "annotations": []}})

    # 3. Reviewer comments (vote as tag prefix).
    for r in feedback:
        if r["kind"] == "missing":
            # Imported verbatim as a draft question for later editing in the CQ Manager.
            group = PROPOSAL_GROUP[r["reviewer"]]
            plan["create_questions"].append({
                "key": f"new:{r['reviewer']}:{r['cq_id']}", "as": r["reviewer"], "group": group,
                "group_id": groups[group],
                "body": {"question": re.sub(r"\*+", "", r["comment"]),
                         "reference": f"Rückmeldung {r['reviewer']}, {CATALOGUE}",
                         "anchor": None, "exampleAnswer": None, "type": None, "annotations": [],
                         "comment": "\n\n".join(x for x in [
                             f"„Was fehlt?“-Feld zu Bereich {r['area']} aus der Rückmeldung zum {CATALOGUE} "
                             f"({r['source_file']}), unverändert übernommen — noch zu bearbeiten",
                             area_line(r["area"])] if x)}})
            continue
        if r["kind"] != "question":
            continue
        dest = target.get(r["cq_id"])
        if not dest:
            plan["problems"].append(f"{r['cq_id']} ({r['reviewer']}): no target question")
            continue
        tag = f"[{r['votes'][0]}] " if r["votes"] else ""
        # A reviewer who edited the question in place proposes that wording.
        proposal = f"Formulierungsvorschlag: {r['question']}" if "master_question" in r else ""
        text = (tag + "\n\n".join(x for x in [r["comment"], proposal] if x)).strip() or None
        if not text:
            continue
        plan["comments"].append({"as": r["reviewer"], "question": dest, "cq_id": r["cq_id"],
                                 "vote_inferred": r.get("vote_inferred", False),
                                 "body": f"{text}\n\n({CATALOGUE}, Frage {r['cq_id']})"})

    Path(out_path).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"questions to create: {len(plan['create_questions'])}",
          dict(Counter((q['as'], q['group']) for q in plan["create_questions"])))
    print(f"comments to post: {len(plan['comments'])}", dict(Counter(c["as"] for c in plan["comments"])),
          f"(on new questions: {sum(c['question'].startswith('new:') for c in plan['comments'])})")
    print("problems:", plan["problems"] or "none")


if __name__ == "__main__":
    main()
