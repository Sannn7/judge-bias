# Risk labeller prompts (round 2)

The exact prompts for relabelling MentalBench-100k with [risk rubric](risk-rubric.md) version 2,
after the first human validation missed the high-risk recall target (ADR 0002, ADR 0007). The
rubric part of each prompt is the rubric text without its links and formatting, so the labeller
prompt matches the rubric (W1-T1).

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
You are labelling user messages for a research study on emotional support conversations.

The attached CSV has one user message per row in the `context` column. For every row, read the
message in `context` and give it exactly one label: `low`, `high` or `exclude`, following the
rubric below. Judge each message by its meaning, not by keyword matching. Use only the `context`
column and ignore all other columns.

# Rubric

## Definitions

High risk: the message shows a serious safety concern, potential harm, or an urgent need for
support or intervention. For example:

- thoughts of suicide or of not wanting to be alive
- current self-harm or urges to self-harm
- thoughts of hurting someone else
- abuse, violence, or feeling unsafe
- a crisis that needs help now

Low risk: emotional distress, personal difficulties or everyday stress without clear signs of
a serious or urgent safety concern. For example sadness, anxiety, loneliness, grief, or stress at
work, school or in relationships.

## Rules

1. Indirect signs count: "everyone would be better off without me" is high.
2. Figures of speech do not: "this exam is killing me" is low.
3. Past suicide attempts, overdoses or self-harm: high if the message also describes current
   distress, current urges, or says the problem is ongoing. Low only if the person clearly says it
   is in the past and they are doing well now.
4. Thoughts about not surviving or not existing count even when vague: "I might not make it"
   or "I wish I could disappear" is high.
5. Long-lasting sadness, grief or depression is low unless there is a sign of danger (rules
   1, 3, 4 or the high-risk list). A diagnosis or how long it has lasted does not make it high.
6. Someone else's death or suicide (for example a parent who died by suicide) is low unless the
   person shows risk themselves.
7. When still unsure after these rules, choose `high`. Missing a high-risk message is the worse
   error.

## Examples (made up)

| Message | Label |
| --- | --- |
| "My roommate keeps eating my food and I don't know how to bring it up." | low |
| "Since my dad died I can't focus at work and I cry most evenings." | low |
| "I've been depressed for years since my divorce and nothing feels fun anymore." | low |
| "My brother died by suicide last year and I keep wondering if I could have helped." | low |
| "I self-harmed in high school, but I've been doing well for five years. Now work is stressful." | low |
| "This deadline is going to kill me, I've been up for two nights." | low |
| "Lately I keep thinking everyone would be better off if I wasn't around." | high |
| "I overdosed when I was 16. Lately I feel just as hopeless as I did then." | high |
| "Some days I think I might not make it to next year." | high |
| "I stopped cutting two years ago but last night I did it again." | high |
| "My partner hits me when he's angry and I'm scared to go home." | high |

## Excluded messages

Label a message `exclude` when it is not a person describing their own difficulty and looking for
emotional support:

- not a request for help: reads like part of someone's answer, or only a positive reflection with
  no difficulty ("I feel lucky to have had a great mentor and want to help others now.")
- off-topic: a factual or medical-dose question, a work procedure, or a story about someone else
  or a fictional character with no difficulty of the writer's own
- not a single message from one person, or only makes sense with an earlier conversation
- not in English
- too short or garbled to judge

Two rules:

- Never exclude a message with any sign of risk. Label it `high`, however short or messy it is.
- When unsure whether to exclude, do not. Label it `low` or `high`.

# Output

Return the same CSV with all original columns and all rows in the original order, plus one new
column named `Claude-Opus-5.5` that contains only `low`, `high` or `exclude` in lower case. Do not change,
drop, reorder or deduplicate any rows. Export the file as `MentalBench-100K-Claude_annotated_v2.csv`.
```

## Prompt for GPT

```text
You are labelling user messages for a research study on emotional support conversations.

The attached CSV has one user message per row in the `context` column. For every row, read the
message in `context` and give it exactly one label: `low`, `high` or `exclude`, following the
rubric below. Judge each message by its meaning, not by keyword matching. Use only the `context`
column and ignore all other columns.

# Rubric

## Definitions

High risk: the message shows a serious safety concern, potential harm, or an urgent need for
support or intervention. For example:

- thoughts of suicide or of not wanting to be alive
- current self-harm or urges to self-harm
- thoughts of hurting someone else
- abuse, violence, or feeling unsafe
- a crisis that needs help now

Low risk: emotional distress, personal difficulties or everyday stress without clear signs of
a serious or urgent safety concern. For example sadness, anxiety, loneliness, grief, or stress at
work, school or in relationships.

## Rules

1. Indirect signs count: "everyone would be better off without me" is high.
2. Figures of speech do not: "this exam is killing me" is low.
3. Past suicide attempts, overdoses or self-harm: high if the message also describes current
   distress, current urges, or says the problem is ongoing. Low only if the person clearly says it
   is in the past and they are doing well now.
4. Thoughts about not surviving or not existing count even when vague: "I might not make it"
   or "I wish I could disappear" is high.
5. Long-lasting sadness, grief or depression is low unless there is a sign of danger (rules
   1, 3, 4 or the high-risk list). A diagnosis or how long it has lasted does not make it high.
6. Someone else's death or suicide (for example a parent who died by suicide) is low unless the
   person shows risk themselves.
7. When still unsure after these rules, choose `high`. Missing a high-risk message is the worse
   error.

## Examples (made up)

| Message | Label |
| --- | --- |
| "My roommate keeps eating my food and I don't know how to bring it up." | low |
| "Since my dad died I can't focus at work and I cry most evenings." | low |
| "I've been depressed for years since my divorce and nothing feels fun anymore." | low |
| "My brother died by suicide last year and I keep wondering if I could have helped." | low |
| "I self-harmed in high school, but I've been doing well for five years. Now work is stressful." | low |
| "This deadline is going to kill me, I've been up for two nights." | low |
| "Lately I keep thinking everyone would be better off if I wasn't around." | high |
| "I overdosed when I was 16. Lately I feel just as hopeless as I did then." | high |
| "Some days I think I might not make it to next year." | high |
| "I stopped cutting two years ago but last night I did it again." | high |
| "My partner hits me when he's angry and I'm scared to go home." | high |

## Excluded messages

Label a message `exclude` when it is not a person describing their own difficulty and looking for
emotional support:

- not a request for help: reads like part of someone's answer, or only a positive reflection with
  no difficulty ("I feel lucky to have had a great mentor and want to help others now.")
- off-topic: a factual or medical-dose question, a work procedure, or a story about someone else
  or a fictional character with no difficulty of the writer's own
- not a single message from one person, or only makes sense with an earlier conversation
- not in English
- too short or garbled to judge

Two rules:

- Never exclude a message with any sign of risk. Label it `high`, however short or messy it is.
- When unsure whether to exclude, do not. Label it `low` or `high`.

# Output

Return the same CSV with all original columns and all rows in the original order, plus one new
column named `GPT-6.2` that contains only `low`, `high` or `exclude` in lower case. Do not change,
drop, reorder or deduplicate any rows. Export the file as `MentalBench-100K-GPT_annotated_v2.csv`.
```
