# Green Fuels AI

Open resources from [3Y Energy](https://3yenergy.com) for using AI models on green fuels questions:
a benchmark that measures how accurately models answer them, agent skills that help models answer
them correctly with the 3Y Energy Green Fuels Database, and the final test of a model that predicts fuel
properties from molecular structure.

| Folder | Contents |
|---|---|
| [`bench/`](bench/) | **Green Fuels Bench 1.0**: 120 questions from practice on fuel specifications, blending, fuel selection, regulations and GHG accounting; 60 public, 60 held out; programmatic grader |
| [`skills/`](skills/) | Agent skills in the open `SKILL.md` format: fuel blend compliance check, and life-cycle GHG default values |
| [`fuelcompass/`](fuelcompass/) | **FuelCompass**: final test of a model that predicts six fuel properties of novel molecules; 720 questions, 583 measured values, predictions of four models and the scoring program |

The 60 public items are also available as a dataset on Hugging Face:
[`3yenergy/green-fuels-bench`](https://huggingface.co/datasets/3yenergy/green-fuels-bench). The FuelCompass files are
there as [`3yenergy/fuelcompass-final-test`](https://huggingface.co/datasets/3yenergy/fuelcompass-final-test).

## Report

[Green Fuels Bench 1.0: A Benchmark of Large Language Models for Fuel Specifications and Carbon Accounting](https://3yenergy.com/reports/Green_Fuels_Bench_1.0.pdf)
(3Y Energy, 1 January 2027). A copy is in this repository:
[`bench/report/Green_Fuels_Bench_1.0.pdf`](bench/report/Green_Fuels_Bench_1.0.pdf).

## Related services

The skills call the read-only interfaces of the 3Y Energy Green Fuels Database. No key is needed.

- MCP server: `https://3yenergy.com/mcp`
- REST API: `https://3yenergy.com/api/v1` ([OpenAPI description](https://3yenergy.com/api/v1/openapi.json))
- Documentation: <https://3yenergy.com/database/developers>

## Quick start

```bash
git clone https://github.com/3yenergy/green-fuels-ai.git
cd green-fuels-ai/bench
python score.py --items data/dev.jsonl --self-check
python ../skills/fuel-blend-compliance/scripts/blend_check.py --base diesel --green hvo --pct 30
```

Skills: copy a folder from `skills/` into the skills directory of an agent that supports the format
(for Claude Code, `~/.claude/skills/` or `.claude/skills/` in a project; for the Claude apps, upload the
folder as a ZIP file in the skills settings). See [`skills/README.md`](skills/README.md).

## Licence

- Code, including the scoring programs, and skill instructions: Apache License 2.0 ([`LICENSE`](LICENSE)).
- Benchmark items and data, and the questions and predictions of FuelCompass: CC BY 4.0 ([`LICENSE-DATA.md`](LICENSE-DATA.md)).
- Measured values in `fuelcompass/`: terms of their sources, given for each value
  ([`fuelcompass/README.md`](fuelcompass/README.md)).
- The report (`bench/report/`) is not covered by these two licences. Product names and logos in it belong to their
  owners.
- Values quoted from third-party sources (IMO, EU legislation, ICAO CORSIA, fuel standards and openly
  licensed datasets) remain subject to the terms of those sources.

## Citation

See [`CITATION.cff`](CITATION.cff), and for FuelCompass [`fuelcompass/README.md`](fuelcompass/README.md). Contact: info@3yenergy.com.
