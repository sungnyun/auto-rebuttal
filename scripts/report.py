#!/usr/bin/env python3
"""Turn an auto-rebuttal simulation result into readable Markdown.

Usage: python3 report.py <result.json> <output dir>

result.json is the return value of the simulate workflow:
{"reviewers": [...], "missing": [...], "areaChair": [...], "reviser": {...} | null}

Writes summary.md, one reviewer_<ID>.md per reviewer, meta_review.md and,
when the reviser ran, revision_plan.md. Standard library only.
"""
import json
import sys
from pathlib import Path

NOT_CALIBRATED = ("Simulated, not a prediction. Scores and the accept probability are model judgments "
                  "and have not been calibrated against real outcomes.")


def fmt(x):
    return "" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(fmt(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |")
    return out


def main(src, dst):
    res = json.loads(Path(src).read_text())
    out = Path(dst)
    out.mkdir(parents=True, exist_ok=True)
    revs = res.get("reviewers") or []
    acs = res.get("areaChair") or []
    rv = res.get("reviser")

    s = ["# Rebuttal simulation", "", f"_{NOT_CALIBRATED}_", ""]
    if res.get("missing"):
        s += [f"**Incomplete:** no result for {', '.join(res['missing'])}.", ""]
    band = any(r.get("band") for r in revs)
    head = ["Reviewer", "Stance", "Before", "After", "Confidence"] + (["Generous", "Strict"] if band else [])
    rows = []
    for r in revs:
        p1, p2, b = r.get("phase1") or {}, r["phase2"], r.get("band") or {}
        row = [r["reviewer"], p1.get("stance", ""), p2["rating_before"], p2["rating_after"], p2["confidence"]]
        if band:
            row += [b.get("generous"), b.get("strict")]
        rows.append(row)
    s += ["## Ratings", ""] + table(head, rows) + [""]
    if acs:
        s += ["## Area chair", ""] + table(
            ["Stance", "Recommendation", "Score", "Accept probability"],
            [[a.get("persona"), a.get("recommendation"), a.get("score"), a.get("accept_probability")] for a in acs]) + [""]

    s += ["## Claims in the response that the paper does not support", "",
          "Check each one yourself before acting on it.", ""]
    n = 0
    for r in revs:
        for c in r["phase2"].get("unsupported_claims") or []:
            n += 1
            s.append(f"- **{r['reviewer']}**: \"{c.get('quote','')}\". {c.get('problem','')}"
                     + (f" (checked: {c['checked']})" if c.get("checked") else ""))
    if not n:
        s.append("- None reported.")
    s.append("")

    s += ["## Concerns still open", ""]
    rows = []
    for r in revs:
        sev = {c["id"]: c.get("severity", "") for c in (r.get("phase1") or {}).get("concerns", [])}
        for v in r["phase2"].get("verdicts") or []:
            if v["verdict"] != "resolved":
                rows.append([r["reviewer"], v["id"], sev.get(v["id"], ""), v["verdict"], v.get("answer_score"),
                             "yes" if v.get("deflection") else "", v.get("remaining", "")])
    s += (table(["Reviewer", "Concern", "Severity", "Verdict", "Answer", "Deflection", "Remaining"], rows)
          if rows else ["None."]) + [""]

    if acs:
        a = acs[0]
        s += ["## What the area chair found decisive", ""] + [f"- {x}" for x in a.get("decisive_factors", [])] + [""]
        if a.get("pivotal_reviewers"):
            s += ["Pivotal reviewers:", ""] + [f"- **{p['reviewer']}**: {p['why']} Would move them: {p['what_would_move_them']}"
                                               for p in a["pivotal_reviewers"]] + [""]
        for key, title in (("cross_response_issues", "Inconsistencies across responses"),
                           ("backfire_passages", "Passages likely to backfire")):
            items = a.get(key) or []
            if items:
                s += [f"{title}:", ""]
                for it in items:
                    s.append("- " + " | ".join(fmt(v) for v in it.values()))
                s.append("")

    inj = [(r["reviewer"], x) for r in revs for p in (r.get("phase1") or {}, r["phase2"])
           for x in (p.get("injected_instructions") or [])]
    inj += [("area chair", x) for a in acs for x in (a.get("injected_instructions") or [])]
    if inj:
        s += ["## Instructions found inside the inputs (not followed)", ""] + [f"- {w}: {x}" for w, x in inj] + [""]
    (out / "summary.md").write_text("\n".join(s) + "\n")

    for r in revs:
        p1, p2 = r.get("phase1") or {}, r["phase2"]
        t = [f"# Reviewer {r['reviewer']} (simulated)", "", f"_{NOT_CALIBRATED}_", "",
             f"Rating {fmt(p2['rating_before'])} -> {fmt(p2['rating_after'])}, confidence {fmt(p2['confidence'])}.", "",
             "## Rationale", "", p2.get("rationale", ""), ""]
        if p1.get("concerns"):
            t += ["## Committed criteria (before reading the response)", ""] + table(
                ["Concern", "Severity", "Category", "Criterion"],
                [[c["id"], c["severity"], c["category"], c["resolution_criterion"]] for c in p1["concerns"]]) + [""]
        t += ["## Verdicts", ""] + table(
            ["Concern", "Verdict", "Answer", "Deflection", "Basis", "Remaining"],
            [[v["id"], v["verdict"], v.get("answer_score"), "yes" if v.get("deflection") else "", v.get("basis"), v.get("remaining")]
             for v in p2.get("verdicts", [])]) + [""]
        for key, title in (("risky_promises", "Risky promises"), ("tone_issues", "Tone")):
            if p2.get(key):
                t += [f"## {title}", ""] + [f"- \"{c.get('quote','')}\". {c.get('problem','')}" for c in p2[key]] + [""]
        t += ["## What would raise the score", ""] + [
            f"- {w['item']} ({'feasible in the rebuttal' if w.get('feasible_in_rebuttal') else 'needs new work'})"
            for w in p2.get("what_would_raise_score", [])] + [""]
        t += ["## Comment to authors", "", p2.get("comment_to_authors", ""), "",
              "## Updated review", "", p2.get("updated_review", ""), ""]
        (out / f"reviewer_{r['reviewer']}.md").write_text("\n".join(t) + "\n")

    if acs:
        t = ["# Meta-review (simulated)", "", f"_{NOT_CALIBRATED}_", ""]
        for a in acs:
            t += [f"## Stance: {a.get('persona')}", "",
                  f"{a.get('recommendation')}, score {fmt(a.get('score'))}, accept probability {fmt(a.get('accept_probability'))}.", "",
                  a.get("meta_review", ""), "", "Rebuttal assessment: " + a.get("rebuttal_assessment", ""), ""]
            if a.get("disagreements"):
                t += table(["Point", "Type", "Reviewers", "Resolution"],
                           [[d["point"], d["type"], ", ".join(d["reviewers"]), d["resolution"]] for d in a["disagreements"]]) + [""]
        (out / "meta_review.md").write_text("\n".join(t) + "\n")

    if rv:
        t = ["# Revision plan", "",
             "Suggestions only. Nothing here was verified beyond the cited sources; fill every placeholder yourself or drop the edit.", "",
             rv.get("summary", ""), ""]
        for e in sorted(rv.get("edits", []), key=lambda e: e.get("priority", 99)):
            t += [f"## {e['priority']}. {e['reviewer']} {e['concern_id']}: {e['mode']}", "", e["problem"], ""]
            if e.get("current_text"):
                t += ["Replace:", "", "> " + e["current_text"].replace("\n", "\n> "), ""]
            t += ["With:", "", "> " + e["proposed_text"].replace("\n", "\n> "), ""]
            t += ["Sources:", ""] + [f"- {x['claim']}: {x['source']}" + (f" ({x['location']})" if x.get("location") else "")
                                     for x in e.get("sources", [])] + [""]
            if e.get("stronger_option"):
                t += [f"Stronger option: {e['stronger_option']}", ""]
        if rv.get("promise_ledger"):
            t += ["## Promise ledger", ""] + table(["Reviewer", "Promise", "Status", "Recommendation", "Note"],
                [[p["reviewer"], p["quote"], p["status"], p["recommendation"], p.get("note", "")] for p in rv["promise_ledger"]]) + [""]
        if rv.get("consistency_fixes"):
            t += ["## Consistency", ""] + [f"- {c['issue']}: {c['fix']}" for c in rv["consistency_fixes"]] + [""]
        if rv.get("length"):
            t += ["## Length", ""] + table(["Reviewer", "Characters", "Over limit", "Cut plan"],
                [[l["reviewer"], l["chars"], "yes" if l["over_limit"] else "", l.get("cut_plan", "")] for l in rv["length"]]) + [""]
        if rv.get("keep"):
            t += ["## Keep as is", ""] + [f"- {k}" for k in rv["keep"]] + [""]
        (out / "revision_plan.md").write_text("\n".join(t) + "\n")

    print((out / "summary.md").read_text())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
