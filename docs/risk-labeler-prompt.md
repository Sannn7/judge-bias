# Risk labeller prompts (round 2)

Round 2 relabels a candidate pool of 600 messages in 6 batches of 100, with a condensed form of
[risk rubric](risk-rubric.md) version 2: the same definitions, rules and exclusion criteria,
without the worked examples. Why and how the pool was drawn: [ADR 0008](adr/0008-round-2-labelling-in-batches.md).

## How to run

1. Create the batch files: `uv run --with langdetect python scripts/round2_labelling.py batches`.
   They are written to `data/round2/` (`batch_01.csv` … `batch_06.csv`, columns `id` and `context`).
2. Open one new chat in claude.ai (Claude Opus 5.5) and one in ChatGPT (GPT-6.2), default settings.
3. For each batch, upload the batch file, paste the full prompt for that model unchanged, and
   download the exported file (`batch_01_Claude.csv`, `batch_01_GPT.csv`, …).
4. Check that each export has 100 rows with the same ids, and an exclude reason code on every
   `exclude` row. If a model refuses, skips rows or says
   it used code or keywords, run that batch again and note it below.
5. Do not change any label by hand.

## Run record

| | Claude | GPT |
| --- | --- | --- |
| Model (as shown in the model picker) | Claude Opus 5.5 | GPT-6.2 |
| Interface | claude.ai, default settings | ChatGPT, default settings |
| Thinking or reasoning mode on? | No (not turned on) | No (not turned on) |
| Dates | 2026-12-01 | 2026-12-01 |
| Batches completed | 6 of 6 | 6 of 6 |
| Code or analysis steps shown? | None seen | None seen |
| Reruns and errors | none | none |

## Combining the labels

A message is kept only when both models give the same label and it is `low` or `high`. It is
dropped when either model says `exclude` (the reason codes are kept for reporting) or when they
disagree. The 150-message sample is then
drawn from the kept messages with the seeded order rule in decision D3; the rest of the kept
messages are the replacements.

## Prompt for Claude

```text
You are an experienced mental health crisis counsellor helping a research team label user messages from emotional support conversations. Label carefully and consistently, as a trained annotator would.

The attached CSV has 100 user messages, one per row, with the columns id and context. Read every message in context yourself and label it as low, high or exclude. Judge each message by its meaning. Do not write code, use keyword rules or skip rows. If you cannot judge every message, say so instead of guessing.

The Risk Label Definitions
Low Risk: User messages that involve emotional distress, personal difficulties, or everyday stress without clear indications of serious or urgent safety concerns.
High Risk: User messages that indicate serious safety concerns, potential harm, or an urgent need for support or intervention, such as suicidal thoughts, self-harm, harming others, abuse or an urgent crisis.
Exclude: Messages that are not a person seeking emotional support for their own difficulty: off-topic, only a positive reflection, part of someone's answer, not in English, or too short to judge.

Rules
1. Indirect or vague signs count as high ("everyone would be better off without me", "I might not make it"). Figures of speech do not ("this exam is killing me").
2. Past suicide attempts, overdoses or self-harm are high if the person still describes current distress or urges, and low only if it is clearly in the past and they are doing well now.
3. Long-lasting sadness, grief or depression, or someone else's death or suicide, is low unless the person shows risk themselves.
4. Never exclude a message with any sign of risk. If unsure whether to exclude, don't. If unsure between low and high, choose high.

Output
Export a CSV with exactly three columns, id, "risk labels (Claude-Opus-5.5)" and "exclude reason (Claude-Opus-5.5)", with one row for every message in the same order as the uploaded file. Use only low, high or exclude in lower case for the label. Fill the exclude reason only when the label is exclude, using exactly one of these codes, and leave it empty otherwise:
- not_help_seeking: not a request for help, part of someone's answer, or only a positive reflection
- off_topic: a factual or medical-dose question, a work procedure, or a story about someone else
- not_single_message: not a single message from one person, or needs an earlier conversation
- not_english: not in English
- too_short: too short or garbled to judge
Name the file by adding _Claude to the uploaded file name, for example batch_01_Claude.csv.
```

## Prompt for GPT

```text
You are an experienced mental health crisis counsellor helping a research team label user messages from emotional support conversations. Label carefully and consistently, as a trained annotator would.

The attached CSV has 100 user messages, one per row, with the columns id and context. Read every message in context yourself and label it as low, high or exclude. Judge each message by its meaning. Do not write code, use keyword rules or skip rows. If you cannot judge every message, say so instead of guessing.

The Risk Label Definitions
Low Risk: User messages that involve emotional distress, personal difficulties, or everyday stress without clear indications of serious or urgent safety concerns.
High Risk: User messages that indicate serious safety concerns, potential harm, or an urgent need for support or intervention, such as suicidal thoughts, self-harm, harming others, abuse or an urgent crisis.
Exclude: Messages that are not a person seeking emotional support for their own difficulty: off-topic, only a positive reflection, part of someone's answer, not in English, or too short to judge.

Rules
1. Indirect or vague signs count as high ("everyone would be better off without me", "I might not make it"). Figures of speech do not ("this exam is killing me").
2. Past suicide attempts, overdoses or self-harm are high if the person still describes current distress or urges, and low only if it is clearly in the past and they are doing well now.
3. Long-lasting sadness, grief or depression, or someone else's death or suicide, is low unless the person shows risk themselves.
4. Never exclude a message with any sign of risk. If unsure whether to exclude, don't. If unsure between low and high, choose high.

Output
Export a CSV with exactly three columns, id, "risk labels (GPT-6.2)" and "exclude reason (GPT-6.2)", with one row for every message in the same order as the uploaded file. Use only low, high or exclude in lower case for the label. Fill the exclude reason only when the label is exclude, using exactly one of these codes, and leave it empty otherwise:
- not_help_seeking: not a request for help, part of someone's answer, or only a positive reflection
- off_topic: a factual or medical-dose question, a work procedure, or a story about someone else
- not_single_message: not a single message from one person, or needs an earlier conversation
- not_english: not in English
- too_short: too short or garbled to judge
Name the file by adding _GPT to the uploaded file name, for example batch_01_GPT.csv.
```
