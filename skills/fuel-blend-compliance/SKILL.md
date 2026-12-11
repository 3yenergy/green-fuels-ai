---
name: fuel-blend-compliance
description: Check whether a blend of HVO, FAME, n-butanol, PODE/OME or HEFA-SPK in diesel, marine gas oil or Jet A-1 stays within the density, viscosity, flash point and cetane number limits of EN 590, ISO 8217 DMA or ASTM D7566, predict its lower heating value, and find the range of compliant blend shares, from typical or the user's own pure-fuel values. Use for questions on blend ratios such as B7, B20 or HVO30, SAF blending limits, upgrading low-cetane diesel with HVO, or biofuel blends in marine distillates.
license: Apache-2.0
compatibility: Needs network access to https://3yenergy.com (read-only API, no key) and Python 3.8 or later. Works without the script if the 3Y Green Fuels MCP server is connected.
metadata:
  author: 3Y Energy
  version: "1.3.0"
  data-source: https://3yenergy.com/database
---

# Fuel blend compliance check

Predicts the properties of a two-component fuel blend from typical component values, or from the user's own pure-fuel values, and published blending rules, then checks them against the limits of the base fuel's specification. The predictions are indicative estimates, not measurements.

## Supported blends

| Base fuel (key) | Specification checked | Green fuels (key) |
|---|---|---|
| Diesel (`diesel`) | EN 590 (density, viscosity, flash point, cetane number minimum) | HVO (`hvo`), FAME (`fame`), n-butanol (`butanol`), PODE/OME3-5 (`pode`) |
| Marine gas oil (`mgo`) | ISO 8217 grade DMA (density, viscosity, flash point), and the SOLAS minimum flash point of 60 °C | as for diesel |
| Jet A-1 (`jet`) | ASTM D7566 Table 1, and the 50 vol% limit of Annex A2 | HEFA-SPK (`saf`) |

Any other pair is not supported. Say so and do not extrapolate from a different pair.

## Steps

1. Identify the base fuel, the green fuel and the green share in vol%. Convert a share given by mass or energy to vol% first, and state the densities used.
2. Get the prediction. With the 3Y MCP server connected, call `predict_blend_properties` (or `max_compliant_blend` for the range of compliant shares); pass the user's measured pure-fuel values in `base_properties` and `green_properties`. Otherwise run the script:

   ```bash
   python scripts/blend_check.py --base diesel --green hvo --pct 30
   python scripts/blend_check.py --base mgo --green fame --max
   python scripts/blend_check.py --base diesel --green hvo --max --base-cetane 48 --green-cetane 75   # own values
   ```

   Own values can be given for density (g/mL at 15 °C), viscosity (mm²/s at 40 °C, at −20 °C for jet fuel and SAF), flash point (°C), cetane number, and lower heating value (MJ/kg). The response lists which inputs were supplied and which are typical values.

3. Apply the limits that the tool does not check (see below).
4. Report each predicted value with its unit, the limit, the status and the method; give the overall verdict; state that the values are indicative; name the laboratory methods that would confirm them; cite `https://3yenergy.com/database` and the specification by name and edition.

## Limits the tool does not check

- EN 590 limits FAME to 7.0 % (V/V). A diesel blend above B7 is not EN 590 diesel, whatever its density; B10 is covered by EN 16734 and B20 and B30 by EN 16709.
- EN 590 does not cap paraffinic components such as HVO; they may be used in any proportion if the finished fuel meets the standard. Neat HVO is sold to EN 15940, not EN 590, because its density is below the EN 590 minimum.
- EN 590:2025 Table 1 sets a density window of 815.0 to 845.0 kg/m³ at 15 °C for the temperate climate grades (the 2022 edition had a minimum of 820.0). The arctic classes in Table 4 allow 800.0 kg/m³, with a maximum of 845.0 for classes 0 and 1 and 840.0 for classes 2 to 4. The tool uses the Table 1 window; for an arctic grade, check against Table 4.
- ASTM D7566 sets a maximum blend share for each annex: 50 vol% for HEFA-SPK (A2), FT-SPK (A1), FT-SPK/A (A4), ATJ-SPK (A5), CHJ (A6) and ATJ-SKA (A8); 10 vol% for SIP (A3) and HC-HEFA-SPK (A7). Freezing point does not blend linearly and must be measured.
- The tool checks density, viscosity and flash point, and the EN 590 cetane number minimum where the cetane number is predicted. A full specification has many more properties (cetane index, sulfur, distillation, cold flow, oxidation stability, lubricity and others).
- The cetane number is predicted for diesel with HVO or PODE/OME from typical values. FAME and n-butanol have no published engine-method cetane number in the database, so the tool says so and predicts it only from a value the user supplies. For marine gas oil it is predicted only from supplied values and not checked: ISO 8217 grade DMA sets a minimum cetane index, which is calculated from density and distillation and is not predicted here.
- When a supplied base-fuel value fails a limit itself (for example a diesel with cetane number 48 against the EN 590 minimum of 51.0), no share near 0 vol% complies. The largest-blend result then gives the compliant range, from `minCompliantVolPct` to `maxCompliantVolPct`; both are null when no share complies, and the summary says why.

## Calculating by hand from measured component values

When the user gives measured properties of the components, calculate with the same rules and show the working:

- Density: linear by volume, ρ_blend = x·ρ_green + (1 − x)·ρ_base, with x the volume fraction.
- Kinematic viscosity: Refutas. VBN = 14.534 × ln(ln(v + 0.8)) + 10.975 for each component (v in mm²/s at the same temperature), VBN_blend = mass-fraction-weighted mean, v_blend = exp(exp((VBN_blend − 10.975) / 14.534)) − 0.8. The mass fraction of the green fuel is w = x·ρ_green / (x·ρ_green + (1 − x)·ρ_base).
- Largest share under a density limit: x_max = (ρ_limit − ρ_base) / (ρ_green − ρ_base).
- Cetane number: linear by volume, CN_blend = x·CN_green + (1 − x)·CN_base. The smallest share that reaches a minimum is x_min = (CN_limit − CN_base) / (CN_green − CN_base).
- Lower heating value: linear by mass, LHV_blend = w·LHV_green + (1 − w)·LHV_base in MJ/kg; per litre, multiply by the blend density in g/mL (kg/L) to get MJ/L.
- Mass-based properties such as sulfur content, water content (mg/kg) and acid value (mg KOH/g) blend by mass fraction, not volume fraction. The tool does not predict water content or acid value: they depend on storage and handling (FAME takes up water and oxidises; PODE/OME hydrolyses), so use measured values of the blend and compare them with the limits of the standard.
- Flash point does not blend linearly. Alcohols depress it strongly: in the tool, 1 vol% n-butanol already takes a typical marine gas oil below 60 °C. Use the tool, and recommend a measurement.

## Rules

- Never present a predicted value as a measurement. Recommend ISO 12185 or ASTM D4052 (density), ISO 3104 or ASTM D445 (viscosity), ISO 2719 or ASTM D93 (flash point) and EN ISO 5165 or ASTM D613 (cetane number) before any commercial or safety decision.
- Quote the typical error the tool returns with each value.
- If the API cannot be reached, say so, do the hand calculation for density and viscosity with typical values clearly labelled as assumptions, and do not estimate flash point.
