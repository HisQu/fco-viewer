#!/usr/bin/env python3
"""Execute a CQ Manager import plan (see build_import_plan.py).

Usage:
    run_import.py PLAN.json ACCOUNTS.json STATE.json [--apply] [--only NAME ...]

ACCOUNTS.json maps each acting name to {"email": ..., "password": ..., "new": bool}
and is private (never commit it). Without --apply nothing is written: the script
prints what it would do. STATE.json records every created object, so re-running
after an interruption skips what already exists.

Order: register/verify new accounts → add actors to their groups → create
questions → post comments (comments on new questions need them created first).
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from cqm_client import CQM, load_env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"), ap.add_argument("accounts"), ap.add_argument("state")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", nargs="*", help="restrict to these acting names")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    accounts = json.loads(Path(args.accounts).read_text(encoding="utf-8"))
    state_path = Path(args.state)
    state = json.loads(state_path.read_text()) if state_path.exists() else {"accounts": [], "members": [], "questions": {}, "comments": {}}
    save = lambda: state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    wanted = lambda name: not args.only or name in args.only
    mode = "APPLY" if args.apply else "DRY RUN"

    actors = {x["as"] for x in plan["create_questions"] + plan["comments"] if wanted(x["as"])}
    missing = actors - accounts.keys()
    if missing:
        raise SystemExit(f"no account data for: {sorted(missing)}")

    env = load_env()
    admin = CQM.as_admin() if args.apply else None
    pid = plan.get("project_id")

    # 1. New accounts — also for contributors without content in this plan.
    for name in sorted(n for n in accounts if wanted(n)):
        acc = accounts[name]
        if not acc.get("new") or acc["email"] in state["accounts"]:
            continue
        print(f"[{mode}] register + verify {name} <{acc['email']}>")
        if args.apply:
            admin.post("/users/register", {"email": acc["email"], "name": name, "password": acc["password"]})
            admin.put(f"/users/verify/{acc['email']}")
            state["accounts"].append(acc["email"]); save()

    # 2. Group membership for everyone who creates questions there.
    members = defaultdict(set)
    for q in plan["create_questions"]:
        if wanted(q["as"]):
            members[(q["group_id"], q["group"])].add(accounts[q["as"]]["email"])
    for (gid, gname), emails in members.items():
        todo = sorted(e for e in emails if f"{gid}:{e}" not in state["members"])
        if not todo:
            continue
        print(f"[{mode}] add to group '{gname}': {todo}")
        if args.apply:
            admin.put(f"/groups/{pid}/{gid}/members/add", {"emails": todo})
            state["members"] += [f"{gid}:{e}" for e in todo]; save()

    # 3./4. Questions, then comments, logged in as each actor.
    sessions = {}

    def session(name):
        if name not in sessions:
            sessions[name] = CQM(env["CQM_URL"])
            sessions[name].login(accounts[name]["email"], accounts[name]["password"])
        return sessions[name]

    for q in plan["create_questions"]:
        if not wanted(q["as"]) or q["key"] in state["questions"]:
            continue
        print(f"[{mode}] {q['as']:20} create in '{q['group']}': {q['body']['question'][:70]}")
        if args.apply:
            created = session(q["as"]).post(f"/questions/by_group/{q['group_id']}", q["body"])
            state["questions"][q["key"]] = created["id"]; save()

    for c in plan["comments"]:
        key = f"{c['as']}:{c['cq_id']}"  # one comment per reviewer and question
        if not wanted(c["as"]) or key in state["comments"]:
            continue
        qid = state["questions"].get(c["question"], c["question"]) if c["question"].startswith("new:") else c["question"]
        if qid.startswith("new:") and args.apply:
            print(f"  skip {key}: question {qid} not created yet"); continue
        print(f"[{mode}] {c['as']:20} comment on {c['cq_id']:6} ({qid[:12]}): {c['body'][:60]!r}")
        if args.apply:
            try:
                created = session(c["as"]).post("/comments", {"comment": c["body"], "questionId": qid})
            except RuntimeError as e:  # e.g. not a member of the question's group: fix and re-run
                print(f"  FAILED {key}: {e}"); continue
            state["comments"][key] = created["id"]; save()


if __name__ == "__main__":
    main()
