# FuelCompass: prediction of fuel properties

**FuelCompass** predicts density, viscosity, flash point, net heating value, cetane number and yield sooting index (YSI) of single molecules made of carbon, hydrogen and oxygen. It combines the openly licensed tabular foundation model Kumo Tabular (216 million parameters, weights unchanged), Mordred molecular descriptors, reference tables of measured values and two physical laws.

This folder holds the final test of the system on novel molecules, which means molecules that are absent from the reference table of the property in question. It contains the questions, the predictions of four models, the measured values with open terms and the scoring program.

**Not included:** the reference tables of measured values and a program that runs the model. The base model is available from its authors.

- Report: "FuelCompass: Predicting Fuel Properties of Novel Molecules with Physics-Informed Transfer and Recursive Self-Improvement" (3Y Energy, in preparation)
- The same files on Hugging Face: [`3yenergy/fuelcompass-final-test`](https://huggingface.co/datasets/3yenergy/fuelcompass-final-test)
- Contact: info@3yenergy.com

## Result

Mean absolute error on all 719 scored questions:

| Property | FuelCompass | FuelCompass without laws | GPR | LG-Transformer |
|---|---|---|---|---|
| Density, g/mL | 0.0046 | 0.0045 | 0.0070 | 0.0105 |
| Viscosity, factor | 1.37 | 1.37 | 1.54 | 1.52 |
| Flash point, °C | 7.4 | 7.4 | 10.2 | 8.8 |
| Heating value, MJ/kg | 0.089 | 0.097 | 0.197 | 0.324 |
| Cetane number | 6.4 | 6.4 | 7.1 | 7.3 |
| YSI, factor | 1.10 | 1.10 | 1.14 | 1.14 |

Over the six properties, the mean error of FuelCompass is 31 % lower than that of Gaussian process regression (GPR; 97.5 % interval 26 to 37 %) and 40 % lower than that of LG-Transformer (34 to 45 %). For the cetane number, the difference from GPR is not clear.

**Choice of the main version.** FuelCompass uses two physical laws, for the heating value and the density. They came out of the rounds of recursive self-improvement. The rules stored before scoring named the version without these laws (`fuelcompass_plain`) as the main one; its error is 30 % lower than that of GPR (25 to 36 %) and 39 % lower than that of LG-Transformer (33 to 45 %). The version with the laws was made the main one after the scores were known.

The two versions do not differ clearly over all questions: with the laws, the error is 1.3 % lower (95 % interval 3.6 % lower to 0.9 % higher). It is 6.8 % lower on the hard questions (3.4 to 10.5 %), which is an exploratory result. On the 264 questions that had never been used in development, no gain is seen (2.2 % higher, 3.6 % lower to 8.4 % higher).

## Measured values

`answers_open.csv` holds the measured values of 583 questions, each with its source and terms. On these, the mean error of FuelCompass is 28 % lower than that of GPR (95 % interval 23 to 33 %) and 40 % lower than that of LG-Transformer (35 to 45 %). The scoring program reproduces these numbers.

The other 137 values come from sources with non-commercial or unstated terms and are not reproduced. Their questions, predictions and sources are included. They fall mostly on hard questions, including 62 of the 95 on saturated polycyclic hydrocarbons. Two consequences follow:

- The results for saturated polycyclic hydrocarbons cannot be verified with these files alone.
- For viscosity, the difference from GPR is not clear on the published values (5 % lower error, interval 25 % lower to 20 % higher), although it is clear on all questions.

3Y Energy holds a larger table of measured fuel properties, which covers 6,491 molecules. The reference table of this work (3,875 molecules, values with open terms) is part of it. Neither table is public. The larger table is being extended through experiments. Enquiries are welcome at info@3yenergy.com.

## Folder

All files are in [`final_test/`](final_test/).

## Use

```bash
cd final_test
python score.py                                               # the four models
python score.py --predictions mine.csv --name "My model"      # adds a model
```

The program needs Python with numpy and pandas. An added file has the columns `id` and `prediction`, in the units of `questions.csv`. The expected output is in `expected_output.txt`.

## Files

| File | Content |
|---|---|
| `questions.csv` | 720 questions: structure, property, unit, group, source of the measured value |
| `answers_open.csv` | 583 measured values with source and terms |
| `predictions.csv` | Predictions of four models with 90 % intervals: `fuelcompass`, `fuelcompass_plain` (without the two laws), `gpr`, `lg_transformer` (no interval) |
| `lg_transformer_runs.csv` | The three single runs of LG-Transformer |
| `sources.csv` | Sources of the measured values with terms and references |
| `score.py`, `expected_output.txt` | Scoring program and its output |
| `RULES.md` | How the questions were drawn and scored |
| `THIRD_PARTY_NOTICES.md` | Licence notices of two sources of measured values |

| Field of `questions.csv` | Content |
|---|---|
| `group`, `hard` | Kind of question, see `RULES.md` |
| `new` | The pair of molecule and property had never been scored in the project before this test |
| `scored` | False for one question that was left out for every model |
| `smiles`, `inchikey14` | Structure without stereochemistry, and first block of the InChIKey |
| `temperature_K` | Temperature of the measured density or viscosity |
| `answer` | `open`: value in `answers_open.csv`. `not reproduced`: only the source is named |
| `source` | Source of the measured value, see `sources.csv` |

## Limitations

- The test covers single molecules only. Blends, fuels with nitrogen and the freezing point are not included.
- 116 of the 120 flash points come from one compilation. Collections of flash points differ by more than 10 °C for about one molecule in five.
- The most viscous polycyclic hydrocarbons are predicted much too low.
- Of the questions, 456 had been used in development. The comparison with GPR and LG-Transformer on the 264 new ones gives the same picture.
- LG-Transformer was trained here on small reference tables (348 to 1,477 rows). The result does not extend to larger tables.
- The test was designed and run by the developers of FuelCompass.
- A prediction does not replace a measurement or a certificate.

## Declarations

**Competing interests.** 3Y Energy is an energy infrastructure company that works on biofuels, ammonia and hydrogen, and artificial intelligence for energy science and technology. 3Y Energy develops the system described here and has a commercial interest in it.

**Use of artificial intelligence.** Claude Opus 5.6 (Anthropic) assisted in developing the system, the program code, the report and these files. Product names belong to their owners and are used for identification only.

## Licence

Program: Apache License 2.0. Questions and predictions: CC BY 4.0. Measured values remain subject to the terms of their sources, which are given in `answers_open.csv` and `sources.csv`. The YSI values come from the repository pstjohn/ysi-fragment-prediction and the flash points of Sun et al. from uw-cmg/MoleProp, both under the MIT licence. Their notices are in `final_test/THIRD_PARTY_NOTICES.md`.

## Citation

```bibtex
@misc{fuelcompass2027,
  title  = {FuelCompass: Predicting Fuel Properties of Novel Molecules with Physics-Informed Transfer and Recursive Self-Improvement},
  author = {Zong, Yichen},
  note   = {3Y Energy, report in preparation},
  year   = {2027},
  url    = {https://github.com/3yenergy/green-fuels-ai/tree/main/fuelcompass}
}
```
