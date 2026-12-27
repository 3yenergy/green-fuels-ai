---
name: lifecycle-ghg-defaults
description: Find and compare default life-cycle greenhouse gas values for marine, aviation and road fuels published by the IMO LCA Guidelines (MEPC.391(81)), FuelEU Maritime, EU RED II, ICAO CORSIA and the EU methods for RFNBOs and low-carbon fuels, with China's 2024 electricity carbon footprint factors and R&D GREET 2024 results, and compute FuelEU well-to-wake intensity and percentage savings. Use for questions on well-to-tank or well-to-wake intensity, emission factors, methane slip, default GHG savings, CORSIA core LCA values, electricity factors for China, GREET results, or any comparison of these numbers across frameworks.
license: Apache-2.0
compatibility: Needs network access to https://3yenergy.com (read-only API, no key) for lookups, and Python 3.8 or later. The calculations run offline. Works without the script if the 3Y Green Fuels MCP server is connected.
metadata:
  author: 3Y Energy
  version: "1.3.1"
  data-source: https://3yenergy.com/database/standards#lifecycle
---

# Life-cycle GHG default values

Five frameworks publish default life-cycle GHG values or calculation inputs for fuels. The database also holds China's electricity carbon footprint factors and results of the US model R&D GREET 2024. The numbers look alike but rest on different reference values, GWP sets and system boundaries, so most errors come from mixing them. This skill finds the right framework, gets the published values, and states the basis of every number it gives.

## Choose the framework first

| Question is about | Framework | Document |
|---|---|---|
| Ships calling at EU ports, FuelEU compliance | FuelEU Maritime (`fueleu`) | Regulation (EU) 2023/1805, Annex I (method) and Annex II (defaults) |
| IMO fuel pathways, the global marine LCA method | IMO LCA Guidelines (`imo`) | Resolution MEPC.391(81), Appendix 2; MEPC.1/Circ.926 |
| Road and other transport biofuels in the EU | RED II (`red`) | Directive (EU) 2018/2001, Annexes V and VI |
| Aviation fuels under the ICAO offsetting scheme | ICAO CORSIA (`corsia`) | ICAO document 06, CORSIA Default Life Cycle Emissions Values |
| RFNBOs (e-fuels) and recycled carbon fuels; low-carbon fuels in the EU | EU methods (`eu-rfnbo`) | Delegated Regulations (EU) 2023/1185 (RFNBOs) and (EU) 2025/2359 (low-carbon fuels): inputs to the calculation, not default values for finished fuels |
| Product carbon footprints of goods or fuels made with electricity in China | China electricity factors (`cn-electricity`) | Announcement No. 19 of 2025 (Ministry of Ecology and Environment and two other bodies), factors for 2024, per kWh |
| US pathway results for ethanol, biodiesel, renewable diesel and SAF | R&D GREET 2024 (`greet`) | Report ANL/ESIA-24/21, Tables 1 and 2: results of a research model, not values set by a regulation |

If the question does not say which framework applies and the answer differs between them, ask, or give the value for each framework with its basis.

## Steps

1. Look up the values. With the 3Y MCP server connected, call `get_lifecycle_ghg_entries` for the individual published values of one pathway, and `get_lifecycle_ghg_defaults` for ranges and framework parameters. Otherwise:

   ```bash
   python scripts/ghg_lookup.py lookup --framework fueleu --fuel methanol
   python scripts/ghg_lookup.py lookup --framework corsia --q "used cooking oil"
   python scripts/ghg_lookup.py lookup --framework eu-rfnbo --fuel ammonia
   python scripts/ghg_lookup.py lookup            # which fuels each framework covers
   python scripts/ghg_lookup.py entries --framework corsia --fuel "used cooking oil" --quantity core
   python scripts/ghg_lookup.py entries --framework fueleu --fuel methanol --quantity well-to-tank
   python scripts/ghg_lookup.py entries --framework cn-electricity
   python scripts/ghg_lookup.py entries --framework greet --fuel ethanol
   ```

   The database gives the range of the published values for each fuel and quantity, the document, edition, GWP basis and fossil reference, and notes on specific values (the script prints them; read them before quoting a value). `entries` returns each published value on its own, with the table and row it comes from, the document edition and the date it was last compared with the source. Quote the value with its entry id, table and row.

2. Calculate where needed, offline:

   ```bash
   # FuelEU well-to-wake intensity of one fuel (Annex I, GWP CH4 25 and N2O 298)
   python scripts/ghg_lookup.py fueleu-wtw --wtt 14.4 --lcv 0.0427 --cf-co2 3.206 --cf-ch4 0.00005 --cf-n2o 0.00018
   python scripts/ghg_lookup.py fueleu-wtw --wtt 18.5 --lcv 0.0491 --cf-co2 2.750 --cf-ch4 0 --cf-n2o 0.00011 --cslip 3.1
   # Percentage saving against a fossil comparator
   python scripts/ghg_lookup.py saving --e 14.9 --comparator 94
   ```

   The first example gives 90.77 gCO2e/MJ for fossil MDO/MGO; the second 89.20 gCO2e/MJ for fossil LNG in a dual-fuel medium-speed Otto engine.

3. Answer with the number, its unit, the framework, the document and table, the edition, and the GWP basis. Add the comparability caveats below whenever two frameworks appear in one answer.

## Comparability rules

- Fossil references differ: RED II uses 94 gCO2e/MJ for transport biofuels, FuelEU 91.16 gCO2e/MJ, and CORSIA 89 gCO2e/MJ for jet fuel. A percentage saving from one framework cannot be moved to another; convert to gCO2e/MJ first.
- GWP sets differ: IMO, ICAO CORSIA (LCA methodology, Version 7, Part II, section 1.4.2) and (EU) 2025/2359 (through Regulation (EU) 2020/1044) use IPCC AR5 (CH4 28, N2O 265); FuelEU, RED II and (EU) 2023/1185 use CH4 25 and N2O 298; R&D GREET 2024 direct results use AR6; the Chinese announcement does not state its GWP set. Convert only when CH4 and N2O are given separately.
- Boundaries differ: well-to-tank (WtT), tank-to-wake (TtW) and well-to-wake (WtW) values are not interchangeable. FuelEU adds methane slip on board, so its WtW for a biofuel differs from the RED value E.
- CORSIA life-cycle emissions are the core value plus ILUC. RED totals exclude ILUC. Compare only CORSIA core values with RED totals, and say that the products differ.
- China's electricity factors are life-cycle factors for product carbon footprints, so solar and wind power are not zero. Under (EU) 2023/1185 electricity that qualifies as fully renewable counts as zero, and other grid electricity follows one of the three methods in point 6 of the Annex. Do not use the Chinese factors to test an RFNBO against the 70 % saving threshold.
- R&D GREET direct results exclude land-use change, which the report gives separately. Compare them only with values that also exclude ILUC, and call them model results.
- Combustion factors (g per g fuel) and calorific values have the same definition in IMO and FuelEU, but some values differ, for example the LCV of LNG (0.0480 MJ/g in IMO, 0.0491 MJ/g in FuelEU) and the methane slip of LNG engines.

## FuelEU Maritime method in brief

For one fuel, with no wind-assisted propulsion and no shore power:

- TtW per gram of fuel = (1 − Cslip/100) × (Cf_CO2 + Cf_CH4 × 25 + Cf_N2O × 298) + (Cslip/100) × 25
- TtW (gCO2e/MJ) = TtW per gram / LCV (MJ/g); WtW = WtT + TtW
- The yearly limit is 91.16 gCO2e/MJ reduced by 2 % from 2025, 6 % from 2030, 14.5 % from 2035, 31 % from 2040, 62 % from 2045 and 80 % from 2050. RFNBO energy may count twice from 2025 to the end of 2033.

## Rules

- Do not present a range as a single value. Use `entries` for the value of one pathway; if a pathway is not in the database, say so and point to the table that would hold it.
- Name the edition. The database holds the 9th edition of CORSIA document 06 (November 2026); its values for the pathways in the 7th edition (June 2025) are unchanged. ICAO revises the document about once a year, so check the ICAO page for entries added since. RED values are from the text before its amendment by Directive (EU) 2023/2413.
- Default values are for reporting under each framework. They are not measurements of a particular batch, and certified actual values may replace them where the framework allows.
- If a framework does not publish a value, say so rather than borrowing one from another framework. FuelEU Annex II prints N/A ("not available", so a certified actual value is needed) for the WtT of bio-hydrogen, e-ammonia and e-DME; a dash there means "not applicable".
- Part B of the Annex to (EU) 2023/1185 gives upstream, combustion and total values for fuels used as inputs. Under footnote 3 the upstream value belongs in e_i, and the combustion of the fuel is counted once, in e_p or e_u. Do not add a separate combustion term to the total, and do not leave combustion out if processing does not already include it. Chemicals have one value per kg.
- The Chinese announcement does not state whether the national average factor includes line losses. Say so if the answer depends on it.
- RED II Annex VI totals for biomethane exclude compression for use as a transport fuel: add 3.3 gCO2e/MJ (typical) or 4.6 gCO2e/MJ (default) before comparing them with the listed savings.
- FuelEU Annex II prints the LCV, WtT and combustion factors of LNG, Bio-LNG and e-LNG once for all four LNG engine classes; only the methane slip differs by engine. For biofuels the LCV and WtT are rules, not numbers: the LCV from Annex III of Directive (EU) 2018/2001 and WtT = E − Cf CO2/LCV, with E from that Directive.
- CORSIA core values come with correction values in the pathway specifications (for example when hydrogen or process heat is produced from coal); the entries carry them in `feedstockOrProcess`. Add a correction only when its condition applies. Core values of Table 4 marked [ILUC #.#] may be combined only with the ILUC values named, and the entries carry these codes in `applicability`.
