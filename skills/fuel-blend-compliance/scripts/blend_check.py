#!/usr/bin/env python3
"""Predict blend properties and check them against the base fuel's specification.

Calls the read-only 3Y Energy Green Fuels Database API (no key needed). Standard library only.

Examples:
  python blend_check.py --base diesel --green hvo --pct 30
  python blend_check.py --base mgo --green fame --max
  python blend_check.py --base jet --green saf --pct 40 --json
  python blend_check.py --list

Fuel keys: base fuels diesel, mgo, jet; green fuels hvo, fame, butanol, pode, saf.
Supported pairs: diesel or mgo with hvo, fame, butanol or pode; jet with saf.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("GREEN_FUELS_API", "https://3yenergy.com/api/v1").rstrip("/")
UA = "green-fuels-ai-skill/1.0 (+https://github.com/3yenergy/green-fuels-ai)"


def get(path, **params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    url = f"{API}/{path}" + (f"?{q}" if q else "")
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            body = json.load(e)
            msg = body.get("error", {}).get("message") or body
        except Exception:
            msg = e.reason
        sys.exit(f"API error {e.code}: {msg}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach {API}: {e.reason}")


def fmt(v):
    return "n/a" if v is None else (f"{v:g}" if isinstance(v, (int, float)) else str(v))


def show_predict(data):
    b = data["blend"]
    print(f"Blend: {b['greenVolPct']:g} vol% {b['greenFuelName']} in {b['baseFuelName']}"
          + (f", after {b['storageMonths']:g} months of storage" if b.get("storageMonths") else ""))
    print(f"{'Property':<14}{'Value':>10}  {'Unit':<18}{'Limit':<20}{'Status':<16}Method")
    for p in data["properties"]:
        spec = p.get("specification") or {}
        lim = ""
        if spec:
            lo, hi = spec.get("min"), spec.get("max")
            if lo is not None and hi is not None:
                lim = f"{fmt(lo)} to {fmt(hi)}"
            elif lo is not None:
                lim = f"min {fmt(lo)}"
            elif hi is not None:
                lim = f"max {fmt(hi)}"
        print(f"{p['label']:<14}{fmt(p['value']):>10}  {p['unit']:<18}{lim:<20}{spec.get('status', '-'):<16}"
              f"{p.get('method') or ''}")
        if p.get("typicalError"):
            print(f"    typical error: {p['typicalError']}")
        for w in p.get("warnings") or []:
            print(f"    note: {w.get('text', w) if isinstance(w, dict) else w}")
    sc = data.get("specificationCheck") or {}
    if sc:
        out = list(sc.get("outOfLimits") or [])
        if (sc.get("blendLimit") or {}).get("exceeded"):
            out.append("blend limit")
        verdict = "all checked properties within limits" if sc.get("allWithinLimits") else \
            "outside limits: " + (", ".join(out) or "see the notes below")
        print(f"\n{sc.get('standard')}: {verdict}")
        bl = sc.get("blendLimit")
        if bl:
            state = "exceeded" if bl.get("exceeded") else "met"
            print(f"Blend limit: max {fmt(bl.get('maxVolPct'))} vol% ({bl.get('text', '')}): {state}")
        print(sc.get("note", ""))
    for w in data.get("warnings") or []:
        print(f"note: {w.get('text', w) if isinstance(w, dict) else w}")
    print(f"\n{data.get('disclaimer', '')}\nSource: {data.get('page', '')}")


def show_max(data):
    print(data.get("summary", ""))
    per = data.get("perPropertyMaxVolPct") or {}
    for k, v in per.items():
        print(f"  {k:<10} max {fmt(v)} vol%")
    print(data.get("note", ""))
    print(f"\n{data.get('disclaimer', '')}\nSource: {data.get('page', '')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", help="base fuel: diesel, mgo or jet")
    ap.add_argument("--green", help="green fuel: hvo, fame, butanol, pode or saf")
    ap.add_argument("--pct", type=float, help="green fuel share, vol%% (0 to 100)")
    ap.add_argument("--months", type=float, help="storage time in months (affects water and acid value only)")
    ap.add_argument("--max", action="store_true", help="find the largest blend share within the limits")
    ap.add_argument("--list", action="store_true", help="list fuels and supported pairs")
    ap.add_argument("--json", action="store_true", help="print the raw API response")
    a = ap.parse_args()

    if a.list:
        res = get("fuels")
    elif a.max:
        if not (a.base and a.green):
            ap.error("--max needs --base and --green")
        res = get("max-blend", base=a.base, green=a.green)
    else:
        if not (a.base and a.green and a.pct is not None):
            ap.error("give --base, --green and --pct, or --max, or --list")
        res = get("predict", base=a.base, green=a.green, pct=a.pct, months=a.months)

    if a.json or a.list:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    data = res.get("data", res)
    (show_max if a.max else show_predict)(data)


if __name__ == "__main__":
    main()
