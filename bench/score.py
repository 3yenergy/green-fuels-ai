#!/usr/bin/env python3
"""Score model responses on the Green Fuels Bench.

Standard library only. Grading is programmatic: no model is used as a judge.

Usage:
  python score.py --items data/dev.jsonl --predictions predictions.jsonl [--json report.json]
  python score.py --items data/dev.jsonl --self-check

Predictions file: one JSON object per line with
  id          item id (required)
  response    the full model response, ending with an "Answer: ..." line, or
  answer      the bare answer string (used when "response" is absent)
  model       optional label, default "model"
  condition   optional label such as "no_tools" or "with_tools", default "default"
  run         optional run index for repeated sampling, default 0

Each (model, condition) group is scored separately. An item with several runs scores the
mean of its runs. Items with no prediction score zero and are reported as missing.
"""
import argparse
import json
import math
import re
import sys
from collections import defaultdict

ANSWER_RE = re.compile(r"^[ \t>*_`#-]*answer[ \t*_`]*[:\uff1a][ \t]*(.*)$", re.IGNORECASE | re.MULTILINE)
SOURCE_RE = re.compile(r"^[ \t>*_`#-]*sources?[ \t*_`]*[:\uff1a][ \t]*(\S.*)$", re.IGNORECASE | re.MULTILINE)
DASHES = {"\u2212": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\ufe63": "-", "\uff0d": "-"}
SPACES = {"\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2007": " "}
# Spaces and apostrophes group digits only in threes (2 730), so that "10 20" is read as 10 and not as 1020.
NUM_RE = re.compile(r"[-+]?\s?(?:\d{1,3}(?:[ ']\d{3}(?!\d))+|\d+)(?:[.,]\d+)*(?:[eE][-+]?\d+)?")
# A choice letter must stand alone: "B", "B.", "(B)", "B (EN 590)". A letter followed by a word ("A blend of ..."),
# joined to one ("A-grade") or in a list ("A or B", "A, B and C") is not read as a choice. After "Option" or "Choice"
# a sentence may follow ("Option B is correct").
CHOICE_RE = re.compile(r"^\W*(?P<label>(?:option|choice)\s*)?\(?(?P<letter>[A-E])(?P<rest>(?:[^\w].*)?)$",
                       re.IGNORECASE | re.DOTALL)
CHOICE_LIST_RE = re.compile(r"^\)?\s*(?:,|/|&|\+|(?i:or|and)\b)\s*(?i:(?:or|and)\s+)?\(?[A-Eb-e]\)?(?!\w)")
# 1,375 or 1,375e-2: thousands or decimal comma. Not ambiguous: a leading zero (0,190 is 0.190) or three
# zeros after the comma (1,000 is read as one thousand only).
AMBIGUOUS_COMMA_RE = re.compile(r"^[-+]?[1-9]\d{0,2},(?!000)\d{3}(?:[eE][-+]?\d+)?$")


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{n}: invalid JSON ({e})")
    return rows


def extract_answer(text):
    """Return the text after the last 'Answer:' line, or the whole text if there is none."""
    if text is None:
        return ""
    matches = ANSWER_RE.findall(text)
    ans = matches[-1] if matches else text.strip().splitlines()[-1] if text.strip() else ""
    return ans.strip().strip("*_`").strip()


def has_source(text):
    if not text:
        return False
    return any(s.strip().strip("*_`").strip() for s in SOURCE_RE.findall(text))


def normalise(s):
    for k, v in {**DASHES, **SPACES}.items():
        s = s.replace(k, v)
    return s


def is_abstention(ans):
    a = normalise(ans).strip().strip(".*_`'\"").upper()
    return a.startswith("UNKNOWN")


def first_number_token(ans):
    m = NUM_RE.search(normalise(ans))
    return m.group(0).strip().rstrip(".,' ").replace(" ", "").replace("'", "") if m else None


def parse_number(ans):
    """Parse the first number in an answer string. Returns float or None.

    Handles unicode minus signs, thin-space and apostrophe digit grouping, comma thousands
    separators (1,557) and decimal commas (91,16; 0,190). One case is ambiguous: a single comma after
    a non-zero leading digit and followed by exactly three digits (1,375) is read here as a thousands
    separator; grade() also tries the decimal-comma reading (see number_readings). The prompt asks for
    a point as the decimal separator.
    """
    s = normalise(ans)
    m = NUM_RE.search(s)
    if not m:
        return None
    tok = m.group(0).strip().rstrip(".,' ")
    tok = tok.replace(" ", "").replace("'", "")
    sign = ""
    if tok[:1] in "+-":
        sign, tok = tok[0], tok[1:]
    mant, exp = tok, ""
    em = re.search(r"[eE][-+]?\d+$", tok)
    if em:
        mant, exp = tok[: em.start()], tok[em.start():]
    if "," in mant and "." in mant:
        if mant.rfind(",") > mant.rfind("."):
            mant = mant.replace(".", "").replace(",", ".")
        else:
            mant = mant.replace(",", "")
    elif "," in mant:
        if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+", mant):
            mant = mant.replace(",", "")
        else:
            mant = mant.replace(",", ".")
    if mant.count(".") > 1:
        return None
    try:
        v = float(sign + mant + exp)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def number_readings(ans):
    """All plausible readings of the first number: [thousands reading, decimal-comma reading] for an
    ambiguous token such as 1,375 (as printed in EU Official Journal tables), otherwise [parse_number]."""
    x = parse_number(ans)
    if x is None:
        return []
    tok = first_number_token(ans)
    if tok and AMBIGUOUS_COMMA_RE.match(tok):
        alt = float(tok.replace(",", "."))
        return [x, alt]
    return [x]


def parse_choice(ans):
    m = CHOICE_RE.match(normalise(ans))
    if not m:
        return None
    rest = m.group("rest")
    if CHOICE_LIST_RE.match(rest) or re.match(r"[-/&'\u2019]\w", rest):
        return None
    if not m.group("label") and rest.strip() and re.match(r"\s*\w", rest):
        return None
    return m.group("letter").upper()


def grade(item, ans):
    """Grade one answer string against one item. Returns (correct, parsed, reason)."""
    gold = item["answer"]
    kind = gold["type"]
    abstained = is_abstention(ans)
    if kind == "abstain":
        return abstained, "UNKNOWN" if abstained else ans[:40], "ok" if abstained else "did_not_abstain"
    if abstained:
        return False, "UNKNOWN", "abstained"
    if kind == "choice":
        c = parse_choice(ans)
        if c is None:
            return False, None, "unparsable"
        return c == gold["value"], c, "ok"
    if kind not in ("range", "number"):
        raise ValueError(f"unknown answer type {kind!r} in {item['id']}")
    readings = number_readings(ans)
    if not readings:
        return False, None, "unparsable"
    # An ambiguous token such as 1,375 is graded correct if either reading matches; the reason says
    # when only the decimal-comma reading did.
    for n, x in enumerate(readings):
        if number_matches(gold, x):
            return True, x, "ok" if n == 0 else "ok_decimal_comma"
    return False, readings[0], "ok"


def number_matches(gold, x):
    if gold["type"] == "range":
        return gold["min"] - 1e-9 <= x <= gold["max"] + 1e-9
    v = gold["value"]
    tol = gold.get("tolerance", {})
    if "abs" in tol and abs(x - v) <= tol["abs"] + 1e-9:
        return True
    if "rel" in tol and abs(x - v) <= tol["rel"] * abs(v) + 1e-12:
        return True
    return False


def gold_answer(item):
    g = item["answer"]
    if g["type"] == "number":
        return f"Answer: {g['value']}"
    if g["type"] == "range":
        return f"Answer: {(g['min'] + g['max']) / 2}"
    return f"Answer: {g['value']}"


def score(items, preds):
    by_id = {i["id"]: i for i in items}
    groups = defaultdict(lambda: defaultdict(list))
    unknown_ids = set()
    for p in preds:
        pid = p.get("id")
        if pid not in by_id:
            unknown_ids.add(pid)
            continue
        key = (str(p.get("model", "model")), str(p.get("condition", "default")))
        text = p.get("response")
        ans = extract_answer(text) if text is not None else str(p.get("answer", ""))
        ok, parsed, reason = grade(by_id[pid], ans)
        groups[key][pid].append({
            "run": p.get("run", 0), "correct": ok, "parsed": parsed, "reason": reason,
            "cited": has_source(text) if text is not None else None,
        })

    reports = []
    for (model, cond), per_item in sorted(groups.items()):
        cat_tot, cat_sum = defaultdict(int), defaultdict(float)
        total, missing, unparsable, false_abst, answerable_preds = 0.0, [], 0, 0, 0
        cited, cited_n = 0, 0
        runs = defaultdict(lambda: [0, 0])
        details = []
        for it in items:
            cat = it["category"]
            cat_tot[cat] += 1
            res = per_item.get(it["id"])
            if not res:
                missing.append(it["id"])
                continue
            s = sum(r["correct"] for r in res) / len(res)
            total += s
            cat_sum[cat] += s
            for r in res:
                runs[r["run"]][0] += r["correct"]
                runs[r["run"]][1] += 1
                unparsable += r["reason"] == "unparsable"
                if it["answer"]["type"] != "abstain":
                    answerable_preds += 1
                    false_abst += r["reason"] == "abstained"
                if r["cited"] is not None:
                    cited_n += 1
                    cited += r["cited"]
            details.append({"id": it["id"], "category": cat, "score": s, "runs": res})
        n = len(items)
        run_acc = {str(k): v[0] / v[1] for k, v in sorted(runs.items()) if v[1]}
        ra = list(run_acc.values())
        sd = (sum((a - sum(ra) / len(ra)) ** 2 for a in ra) / (len(ra) - 1)) ** 0.5 if len(ra) > 1 else None
        reports.append({
            "model": model,
            "condition": cond,
            "items": n,
            "accuracy": total / n if n else 0.0,
            "accuracy_by_category": {c: cat_sum[c] / cat_tot[c] for c in sorted(cat_tot)},
            "runs": len(run_acc),
            "accuracy_by_run": run_acc,
            "accuracy_sd_across_runs": sd,
            "missing": missing,
            "unparsable_responses": unparsable,
            "false_abstention_rate": false_abst / answerable_preds if answerable_preds else 0.0,
            "source_line_rate": cited / cited_n if cited_n else None,
            "details": details,
        })
    return reports, sorted(x for x in unknown_ids if x is not None)


def print_report(reports, unknown):
    for r in reports:
        print(f"\n== {r['model']} / {r['condition']} ==")
        print(f"accuracy        {r['accuracy']:.3f}  ({r['items']} items, {r['runs']} run(s))")
        if r["accuracy_sd_across_runs"] is not None:
            print(f"sd across runs  {r['accuracy_sd_across_runs']:.3f}")
        for c, a in r["accuracy_by_category"].items():
            print(f"  {c:<16} {a:.3f}")
        print(f"false abstention rate  {r['false_abstention_rate']:.3f}")
        if r["source_line_rate"] is not None:
            print(f"source line rate       {r['source_line_rate']:.3f}")
        if r["unparsable_responses"]:
            print(f"unparsable responses   {r['unparsable_responses']}")
        if r["missing"]:
            print(f"missing items          {len(r['missing'])}")
    if unknown:
        print(f"\nwarning: {len(unknown)} prediction id(s) not in the items file, ignored", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", required=True, help="items JSONL, e.g. data/dev.jsonl")
    ap.add_argument("--predictions", help="predictions JSONL")
    ap.add_argument("--json", help="write the full report, with per-item details, to this file")
    ap.add_argument("--self-check", action="store_true", help="score the gold answers; expects accuracy 1.0")
    args = ap.parse_args(argv)
    items = load_jsonl(args.items)
    if args.self_check:
        preds = [{"id": i["id"], "response": "Source: gold\n" + gold_answer(i), "model": "gold"} for i in items]
    elif args.predictions:
        preds = load_jsonl(args.predictions)
    else:
        ap.error("give --predictions or --self-check")
    reports, unknown = score(items, preds)
    print_report(reports, unknown)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"reports": reports, "unknown_ids": unknown}, f, ensure_ascii=False, indent=2)
    if args.self_check:
        return 0 if reports and reports[0]["accuracy"] == 1.0 else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
