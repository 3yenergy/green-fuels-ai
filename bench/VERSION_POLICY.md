# Version policy of Green Fuels Bench

1. Each release states a cut-off date. Each item carries the date on which its answer was last checked
   (`as_of`).
2. An item whose answer depends on a standard or a regulation names the edition or the document in the
   question.
3. The question and the reference answer of a released item are not changed. When an edition changes or an
   error is found, the item is retired, and any replacement receives a new number.
4. Item numbers are not reused. `data/retired.json` lists the released items that are no longer in the set.
   Other gaps in the numbering are numbers of items that were never released.
5. The public items (`data/dev.jsonl`) are published with their answers. The held-out items are not published.
   `data/test_manifest.json` gives their number and the SHA-256 hash of their file.
6. An item whose reference answer has been shown outside the project becomes public and does not return to the
   held-out set.
7. No published file, including the agent skills, states the answer of a held-out item.
8. Any change to the items gives a new version number. Results are reported with the version on which they
   were obtained.
