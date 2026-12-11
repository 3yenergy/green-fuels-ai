#!/usr/bin/env python3
"""Predict blend properties and check them against the base fuel's specification.

Calls the read-only 3Y Energy Green Fuels Database API (no key needed). Standard library only.

Examples:
  python blend_check.py --base diesel --green hvo --pct 30
  python blend_check.py --base mgo --green fame --max
  python blend_check.py --base jet --green saf --pct 40 --json
  python blend_check.py --base diesel --green hvo --max --base-cetane 48 --green-cetane 75
  python blend_check.py --base diesel --green fame --pct 10 --base-density 0.835 --green-cetane 52
  python blend_check.py --list

Own pure-fuel values (optional, for either fuel): density g/mL at 15 °C; viscosity mm²/s at 40 °C
(at -20 °C for jet fuel and SAF); flash point °C; cetane number; lower heating value MJ/kg; water
mg/kg; acid value mg KOH/g. Values not given are the database's typical values.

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
UA = "green-fuels-ai-skill/1.2 (+https://github.com/3yenergy/green-fuels-ai)"
OWN = ("density", "viscosity", "flash", "cetane", "lhv", "water", "acid")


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
        pv = p.get("perVolume")
        if pv:
            print(f"{'':<14}{fmt(pv.get('value')):>10}  {pv.get('unit', '')}")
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
    show_inputs(data)
    print(f"\n{data.get('disclaimer', '')}\nSource: {data.get('page', '')}")


def show_inputs(data):
    """Pure-fuel values the prediction used: supplied by the caller or typical values from the database."""
    inp = data.get("inputs") or {}
    for side in ("baseFuel", "greenFuel"):
        vals = inp.get(side) or {}
        supplied = [f"{k} {fmt(v.get('value'))}" for k, v in vals.items() if isinstance(v, dict) and v.get("origin") == "supplied"]
        missing = [k for k, v in vals.items() if isinstance(v, dict) and v.get("origin") == "not available"]
        if supplied:
            print(f"{side}: supplied {', '.join(supplied)}; other values typical")
        if missing:
            print(f"{side}: no value in the database for {', '.join(missing)}")


def show_max(data):
    print(data.get("summary", ""))
    lo_per = data.get("perPropertyMinVolPct") or {}
    for k, v in (data.get("perPropertyMaxVolPct") or {}).items():
        lo = lo_per.get(k)
        print(f"  {k:<10} " + (f"min {fmt(lo)} vol%, " if lo else "") + f"max {fmt(v)} vol%")
    if "minCompliantVolPct" in data:
        print(f"Compliant range: {fmt(data.get('minCompliantVolPct'))} to {fmt(data.get('maxCompliantVolPct'))} vol%")
    print(data.get("note", ""))
    show_inputs(data)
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
    for side in ("base", "green"):
        for k in OWN:
            ap.add_argument(f"--{side}-{k}", type=float, metavar="X", help=f"own {k} value of the {side} fuel")
    a = ap.parse_args()
    own = {f"{side}_{k}": getattr(a, f"{side}_{k}") for side in ("base", "green") for k in OWN}

    if a.list:
        res = get("fuels")
    elif a.max:
        if not (a.base and a.green):
            ap.error("--max needs --base and --green")
        res = get("max-blend", base=a.base, green=a.green, **own)
    else:
        if not (a.base and a.green and a.pct is not None):
            ap.error("give --base, --green and --pct, or --max, or --list")
        res = get("predict", base=a.base, green=a.green, pct=a.pct, months=a.months, **own)

    if a.json or a.list:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    data = res.get("data", res)
    (show_max if a.max else show_predict)(data)


if __name__ == "__main__":
    main()
