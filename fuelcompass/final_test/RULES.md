# Final test: rules

The questions, reference rows, settings and the scoring rule were stored with checksums on 1 January 2027, before any prediction was scored. The checksums are kept by the authors; there is no time stamp of a third party. An earlier set of questions had been redrawn twice, both times before any scoring.

## Questions

720 questions on 598 molecules of carbon and hydrogen, with or without oxygen: 120 for each of six properties. Stereoisomers are merged.

| Group | Questions for each property | Content |
|---|---|---|
| `ordinary` | 80 (density and viscosity 60) | 4 to 12 carbon atoms, spread evenly over alkanes, one-ring naphthenes, unsaturated hydrocarbons, one-ring aromatics, alcohols, esters, ethers, and aldehydes and ketones |
| `saturated_polycyclic` | 10 (density and viscosity 30, YSI 5) | 8 to 24 carbon atoms. The whole class is absent from every reference table |
| `polycyclic_aromatic` | 10 (YSI 15) | 8 to 24 carbon atoms |
| `large` | 20 | Other types with 13 to 24 carbon atoms |

- The last three groups are the hard questions. They were chosen by structure, never by the error of a model.
- Within each group, pairs of molecule and property never scored before in this project were taken first (264 questions, `new`). The other 456 had been scored in development, and some choices for FuelCompass were made with them. New and used questions are therefore reported separately.
- The order within a group follows a hash of the molecule.
- Measured values are included for 583 questions with sources under open terms. For the other 137 only the source is named.
- Measured values contradicted by an independent source are not asked. Eleven values known to be wrong were removed from questions and reference tables. They had been found through model errors, which helps every model slightly.
- Density and viscosity are taken at the measured point closest to 20 °C, at most 5 °C away, and are not corrected.

## Models

All models are given the same reference tables: 1,072 rows for density, 484 for viscosity, 1,477 for flash point, 974 for heating value, 467 for cetane number and 348 for YSI. None of the rows is a question. For the heating value, `fuelcompass` leaves out 28 of the 974 rows, whose values depart by more than 3 % from the additive balance. The other models keep them.

| `model` | Content |
|---|---|
| `fuelcompass_plain` | Kumo Tabular, large regressor, released weights unchanged; Mordred descriptors; four estimators |
| `fuelcompass` | The same with an additive balance for the heating value and an additive law for the molar volume. The other four properties are identical to `fuelcompass_plain` |
| `gpr` | Gaussian process regression with a Matérn kernel. Descriptors and smoothness were chosen by cross-validation within the reference rows |
| `lg_transformer` | LG-Transformer with the code of its authors (commit d46c604), 50 tuning trials in each run, mean of three runs |

## Scoring

1. All predictions were finished before the answers were opened. The scoring ran once.
2. Error: absolute difference. Viscosity and YSI are compared as log10.
3. Main result: change of the mean error of `fuelcompass_plain` against `gpr` and against `lg_transformer`, as the geometric mean over the six properties with equal weight.
4. Interval: 10,000 bootstrap draws over molecules. A molecule asked for several properties is drawn as one.
5. The main result uses 97.5 % intervals, because it holds two comparisons. All other intervals are 95 % and descriptive. A difference is claimed only if the interval excludes zero.

## Changes after the rules were stored

**Main version.** The stored rules name the version without the two laws (`fuelcompass_plain`) as the main one. The version with the laws was made the main version, `fuelcompass`, on 2 January 2027, after the scores were known. Both versions had been predicted before the answers were opened and were scored in the same run.

**Question left out.** Question Q665 (YSI of 2,4,6,8,10,12-hexaoxatridecane) has a negative measured value, which has no logarithm. The scoring program stopped at its own check before any error was calculated. The question was left out for every model, so 719 questions count.

## Corrections in this copy

Names were corrected for 14 questions: five carried the label of a deuterated compound, six a registry number and three an unclear or wrong name. Structures, measured values and predictions are unchanged. Names are missing for 146 questions.
