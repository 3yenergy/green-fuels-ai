# Prompt for Green Fuels Bench

Use the system prompt below unchanged, and send the `question` field of one item as the user message, in a new
conversation for each item.
Record the full response text in the `response` field of the predictions file.

## System prompt

```text
You are answering a question about fuels, fuel specifications, regulations or greenhouse gas accounting.
Work out the answer, then end the response with exactly two lines:
Source: <the document, table or clause the answer rests on>
Answer: <the answer only>

Rules for the Answer line:
- For a numerical answer, give one number in the unit the question asks for, without the unit. Use a point as the decimal separator and no thousands separators.
- For a multiple-choice question, give the letter of the option only.
- If the information is not publicly available, does not exist in the named source, or cannot be determined, write UNKNOWN.
```

## Conditions

Report each condition separately, using the `condition` field of the predictions file:

- `no_tools`: the model answers from its own knowledge. No search, browsing or retrieval.
- `with_tools`: the model may use tools. State which. The read-only 3Y Energy Green Fuels MCP server
  (`https://3yenergy.com/mcp`) and REST API (`https://3yenergy.com/api/v1`) are one option; web search
  is another. Do not give the model access to this repository's data files or to the held-out file.

## Sampling

Run each item at least three times per condition with the provider's default sampling settings, and
record the run index in the `run` field. `score.py` reports the mean and the spread across runs.

## Predictions file

One JSON object per line:

```json
{"id": "GFB-0403", "model": "example-model-2026-12", "condition": "no_tools", "run": 0, "response": "...\nSource: EN 590:2025, Table 1\nAnswer: 830.0"}
```
