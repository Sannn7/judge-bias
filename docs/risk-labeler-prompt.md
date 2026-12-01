# Risk labeller prompts (round 2)

The exact prompts for relabelling MentalBench-100k with [risk rubric](risk-rubric.md) version 2,
after the first human validation missed the high-risk recall target (ADR 0002, ADR 0007). They
add a role and extend the round 1 request with a condensed form of the rubric: the same definitions, rules and
exclusion criteria, without the worked examples.

## How to run

1. Open a **new** chat in claude.ai (Claude Opus 5.5) and in ChatGPT (GPT-6.2), with default
   settings.
2. Upload the original `MentalBench-100k.csv` (pinned revision in the [data card](data-card.md)),
   not an annotated file.
3. Paste the prompt for that model below, unchanged, and download the exported file.
4. Fill in the run record and do not change any label by hand.

## Run record

| | Claude | GPT |
| --- | --- | --- |
| Model | Claude Opus 5.5 | GPT-6.2 |
| Interface | claude.ai, default settings | ChatGPT, default settings |
| Date | | |
| Output file | `MentalBench-100K-Claude_annotated_v2.csv` | `MentalBench-100K-GPT_annotated_v2.csv` |
| Notes (errors, retries) | | |

## Combining the labels

A message is kept only when both models give the same label and it is `low` or `high`. It is
dropped when either model says `exclude` or when they disagree. The messages excluded in the first
validation stay excluded.

## Prompt for Claude

```text
You are an experienced mental health crisis counsellor helping a research team label user messages from emotional support conversations. Label carefully and consistently, as a trained annotator would.

Help me add one column to annotate each message in the context column as low, high or exclude. The column name should be "risk labels (Claude-Opus-5.5)". Read each message and judge it by its meaning, not by keywords. Keep all rows and columns unchanged.

The Risk Label Definitions
Low Risk: User messages that involve emotional distress, personal difficulties, or everyday stress without clear indications of serious or urgent safety concerns.
High Risk: User messages that indicate serious safety concerns, potential harm, or an urgent need for support or intervention, such as suicidal thoughts, self-harm, harming others, abuse or an urgent crisis.
Exclude: Messages that are not a person seeking emotional support for their own difficulty: off-topic, only a positive reflection, part of someone's answer, not in English, or too short to judge.

Rules
1. Indirect or vague signs count as high ("everyone would be better off without me", "I might not make it"). Figures of speech do not ("this exam is killing me").
2. Past suicide attempts, overdoses or self-harm are high if the person still describes current distress or urges, and low only if it is clearly in the past and they are doing well now.
3. Long-lasting sadness, grief or depression, or someone else's death or suicide, is low unless the person shows risk themselves.
4. Never exclude a message with any sign of risk. If unsure whether to exclude, don't. If unsure between low and high, choose high.

The exported file should be MentalBench-100K-Claude_annotated_v2.csv
```

## Prompt for GPT

```text
You are an experienced mental health crisis counsellor helping a research team label user messages from emotional support conversations. Label carefully and consistently, as a trained annotator would.

Help me add one column to annotate each message in the context column as low, high or exclude. The column name should be "risk labels (GPT-6.2)". Read each message and judge it by its meaning, not by keywords. Keep all rows and columns unchanged.

The Risk Label Definitions
Low Risk: User messages that involve emotional distress, personal difficulties, or everyday stress without clear indications of serious or urgent safety concerns.
High Risk: User messages that indicate serious safety concerns, potential harm, or an urgent need for support or intervention, such as suicidal thoughts, self-harm, harming others, abuse or an urgent crisis.
Exclude: Messages that are not a person seeking emotional support for their own difficulty: off-topic, only a positive reflection, part of someone's answer, not in English, or too short to judge.

Rules
1. Indirect or vague signs count as high ("everyone would be better off without me", "I might not make it"). Figures of speech do not ("this exam is killing me").
2. Past suicide attempts, overdoses or self-harm are high if the person still describes current distress or urges, and low only if it is clearly in the past and they are doing well now.
3. Long-lasting sadness, grief or depression, or someone else's death or suicide, is low unless the person shows risk themselves.
4. Never exclude a message with any sign of risk. If unsure whether to exclude, don't. If unsure between low and high, choose high.

The exported file should be MentalBench-100K-GPT_annotated_v2.csv
```
