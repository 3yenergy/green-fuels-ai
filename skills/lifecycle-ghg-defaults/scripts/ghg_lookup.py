#!/usr/bin/env python3
"""Look up framework default life-cycle GHG values, and compute FuelEU well-to-wake intensity.

Lookups call the read-only 3Y Energy Green Fuels Database API (no key needed). The FuelEU
calculation runs locally. Standard library only.

Examples:
  python ghg_lookup.py lookup --framework fueleu --fuel methanol
  python ghg_lookup.py lookup --framework corsia --q "used cooking oil"
  python ghg_lookup.py lookup                       # fuels covered by each framework
  python ghg_lookup.py entries --framework corsia --fuel "used cooking oil" --quantity core
  python ghg_lookup.py entries --framework cn-electricity
  python ghg_lookup.py entries --id ghg-0060
  python ghg_lookup.py fueleu-wtw --wtt 14.4 --lcv 0.0427 --cf-co2 3.206 --cf-ch4 0.00005 --cf-n2o 0.00018
  python ghg_lookup.py fueleu-wtw --wtt 18.5 --lcv 0.0491 --cf-co2 2.750 --cf-ch4 0 --cf-n2o 0.00011 --cslip 3.1
  python ghg_lookup.py saving --e 14.9 --comparator 94

Frameworks: imo (IMO LCA Guidelines), fueleu (FuelEU Maritime), red (EU RED II), corsia (ICAO CORSIA),
eu-rfnbo (EU methods for RFNBOs and recycled carbon fuels, (EU) 2023/1185, and for low-carbon fuels, (EU) 2025/2359),
cn-electricity (China's 2024 electricity carbon footprint factors), greet (R&D GREET 2024, US model results).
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

FRAMEWORKS = ["imo", "fueleu", "red", "corsia", "eu-rfnbo", "cn-electricity", "greet"]

# FuelEU Maritime Annex I refers to Directive (EU) 2018/2001, Annex V Part C point 4.
FUELEU_GWP_CH4 = 25
FUELEU_GWP_N2O = 298


def get(path, **params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v})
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


def show_lookup(data):
    for f in data.get("frameworks", []):
        print(f"\n== {f.get('name')} ({f.get('framework')}) ==")
        for key, label in (("document", "Document"), ("version", "Version"), ("gwp", "GWP"), ("baseline", "Baseline")):
            if f.get(key):
                print(f"{label:<9} {f[key]}")
        rows = f.get("rows")
        if rows is None:
            fuels = f.get("fuels") or []
            if fuels:
                print("Fuels:    " + "; ".join(x if isinstance(x, str) else x.get("fuel", str(x)) for x in fuels))
            continue
        if not rows:
            print("No matching rows.")
        for r in rows:
            lo, hi = r.get("min"), r.get("max")
            unit = r.get("unit") or ""
            if r.get("text"):
                val, unit = r["text"], f"(unit: {unit})" if unit else ""
            elif lo is None:
                val = "no number published"
            elif lo == hi:
                val = f"{lo}"
            else:
                val = f"{lo} to {hi} (range of {r.get('publishedValues')} published values)"
            print(f"- {r.get('fuel')} | {r.get('pathways') or ''} | {r.get('quantity')}: {val} {unit}".rstrip())
            if r.get("note"):
                print(f"    note: {r['note']}")
    if data.get("comparability"):
        print("\nComparability:")
        for c in data["comparability"]:
            print(f"- [{c.get('level')}] {c.get('text')}")
    if data.get("notes"):
        print("\nNotes on specific values:")
        for n, text in enumerate(data["notes"], start=1):
            print(f"{n}. {text.get('text', text) if isinstance(text, dict) else text}")
    if data.get("caveat"):
        print(f"\n{data['caveat']}")
    for s in data.get("sources") or []:
        print(f"Source {s.get('id')}: {s.get('citation')} {s.get('url') or ''}")
    if data.get("page"):
        print(f"Page: {data['page']}")


def fueleu_wtw(wtt, lcv, cf_co2, cf_ch4, cf_n2o, cslip=0.0):
    """Well-to-wake GHG intensity of a single fuel under FuelEU Maritime Annex I (gCO2e/MJ).

    TtW per gram of fuel = (1 - Cslip/100) x (Cf_CO2 + Cf_CH4 x GWP_CH4 + Cf_N2O x GWP_N2O)
                           + (Cslip/100) x GWP_CH4   (slipped fuel counted as methane, Csf_CH4 = 1)
    TtW per MJ = TtW per gram / LCV (MJ/g); WtW = WtT + TtW. Single fuel, RWD = 1, no wind
    reward and no shore power.
    """
    comb = cf_co2 + cf_ch4 * FUELEU_GWP_CH4 + cf_n2o * FUELEU_GWP_N2O
    ttw_g = (1 - cslip / 100) * comb + (cslip / 100) * FUELEU_GWP_CH4
    ttw = ttw_g / lcv
    return wtt + ttw, ttw


def show_entries(data):
    entries = [data["entry"]] if "entry" in data else data.get("entries", [])
    if not entries:
        print("No matching entries.")
    for e in entries:
        val = e.get("valueAsPrinted") if e.get("value") is None else e.get("value")
        parts = [e.get("pathway") or e.get("fuel"), e.get("feedstockOrProcess"), e.get("region"), e.get("conversion")]
        print(f"- {e['id']} [{e['framework']}] {' | '.join(p for p in parts if p)}")
        print(f"    {e['quantity']}: {val} {e.get('unit') or ''}".rstrip())
        print(f"    {e['location']}; last compared with the source {e.get('lastConfirmed')}")
        for k in ("boundary", "gwp", "applicability", "note"):
            if e.get(k):
                print(f"    {k}: {e[k]}")
    docs = data.get("documents") or {}
    if docs:
        print("\nDocuments:")
        for d in docs.values():
            print(f"- {d.get('document')}; {d.get('edition')}")
    if data.get("nextOffset") is not None:
        print(f"\n{data.get('total')} matches; more with --offset {data['nextOffset']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("lookup", help="framework default values from the 3Y API")
    lk.add_argument("--framework", choices=FRAMEWORKS)
    lk.add_argument("--fuel", help="fuel key or name, e.g. methanol, lng, hvo, saf")
    lk.add_argument("--q", help="free-text filter, e.g. 'used cooking oil'")
    lk.add_argument("--json", action="store_true", help="print the raw API response")
    en = sub.add_parser("entries", help="individual published values with table and row, from the 3Y API")
    en.add_argument("--id", help="entry id, e.g. ghg-0060")
    en.add_argument("--framework", choices=FRAMEWORKS)
    en.add_argument("--fuel", help="fuel, pathway or feedstock words, e.g. 'used cooking oil'")
    en.add_argument("--quantity", help="e.g. well-to-tank, core, ILUC, 'Cf CO2', slip")
    en.add_argument("--region", help="CORSIA region, e.g. USA, Brazil, Global")
    en.add_argument("--q", help="free-text filter")
    en.add_argument("--limit", type=int, default=50)
    en.add_argument("--offset", type=int, default=0)
    en.add_argument("--json", action="store_true", help="print the raw API response")
    fw = sub.add_parser("fueleu-wtw", help="FuelEU Maritime well-to-wake intensity of one fuel")
    fw.add_argument("--wtt", type=float, required=True, help="WtT factor, gCO2e/MJ")
    fw.add_argument("--lcv", type=float, required=True, help="lower calorific value, MJ/g")
    fw.add_argument("--cf-co2", type=float, required=True, help="g CO2 per g fuel")
    fw.add_argument("--cf-ch4", type=float, required=True, help="g CH4 per g fuel")
    fw.add_argument("--cf-n2o", type=float, required=True, help="g N2O per g fuel")
    fw.add_argument("--cslip", type=float, default=0.0, help="methane slip, %% of fuel mass (default 0)")
    sv = sub.add_parser("saving", help="GHG saving against a fossil comparator, in %%")
    sv.add_argument("--e", type=float, required=True, help="life-cycle emissions of the fuel, gCO2e/MJ")
    sv.add_argument("--comparator", type=float, required=True,
                    help="fossil comparator, gCO2e/MJ (RED II transport 94, FuelEU 91.16, CORSIA jet 89)")
    a = ap.parse_args()

    if a.cmd == "lookup":
        res = get("lifecycle", framework=a.framework, fuel=a.fuel, q=a.q)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            show_lookup(res.get("data", res))
    elif a.cmd == "entries":
        if a.id:
            res = get(f"lifecycle/entries/{urllib.parse.quote(a.id)}")
        else:
            res = get("lifecycle/entries", framework=a.framework, fuel=a.fuel, quantity=a.quantity,
                      region=a.region, q=a.q, limit=a.limit, offset=a.offset or None)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            show_entries(res.get("data", res))
    elif a.cmd == "fueleu-wtw":
        wtw, ttw = fueleu_wtw(a.wtt, a.lcv, a.cf_co2, a.cf_ch4, a.cf_n2o, a.cslip)
        print(f"TtW {ttw:.2f} gCO2e/MJ; WtW {wtw:.2f} gCO2e/MJ "
              f"(FuelEU Annex I, GWP CH4 {FUELEU_GWP_CH4}, N2O {FUELEU_GWP_N2O}; Cslip {a.cslip:g} %)")
    else:
        print(f"Saving {(a.comparator - a.e) / a.comparator * 100:.1f} % "
              f"against {a.comparator:g} gCO2e/MJ")


if __name__ == "__main__":
    main()
