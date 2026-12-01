# 0008: Round 2 risk labelling of a 600-message pool in batches

## Status

Accepted, 2026-12-01. Supersedes the "whole CSV in one upload" part of
[ADR 0007](0007-risk-labels-from-chat-apps.md) and the "relabel the whole pool" step of
[ADR 0002](0002-model-assigned-risk-labels.md). The chat-app labelers, the agreement rule and the
human validation stay.

## Context

The first human validation missed the high-risk recall target (κ = 0.719, recall = 0.875; see
[the data card](../data-card.md#human-validation-w1-t4)). ADR 0002 then asks for one rubric
revision and a relabelling, so the rubric was revised to version 2.

When asked to relabel all 10,000 messages in one upload, GPT-6.2 replied that it cannot reliably
make 10,000 individual judgements in a single response. In round 1 both chat apps returned 10,000
labels within minutes from one upload, so those labels were probably not made by reading each
message (for example keyword rules); the apps did not show how they processed the file. Labelling
all 10,000 messages in batches of 100 would take about 200 uploads, and the project uses no paid
API (decision D5).

## Decision

- Relabel a seeded candidate pool of 600 messages instead of all 10,000 (`scripts/round2_labelling.py`):
  250 messages that at least one round 1 model labelled high and 350 messages both labelled low,
  after the same cleaning and English screen, seed `20261021`, leaving out the five messages
  excluded in the first validation. High risk is about 6% of the data, so a simple random pool
  would not contain 75 high-risk messages.
- Split the pool into 6 shuffled batches of 100 (first set as 12 batches of 50, changed the same
  day before any batch was labelled, to halve the number of uploads) and label each batch separately in the Claude Opus
  5.5 and GPT-6.2 chat apps with the round 2 prompt ([labeller prompts](../risk-labeler-prompt.md)),
  which asks the model to read every message and not to use code or keywords, and adds an
  `exclude` label.
- Keep a message only when both models give the same `low` or `high` label. Draw the 150-message
  sample from the kept messages with the seeded order rule (decision D3); the other kept messages
  are the replacements. If they run out, draw and label another seeded batch from outside the pool.
- Validate again on a new blind sample of 40 messages with the D4 targets.

## Consequences

- Round 1 labels are used only to build the pool. The study sample uses round 2 labels.
- The high-risk group comes mostly from messages round 1 flagged, so it may lean towards messages
  with explicit risk wording; high-risk messages that round 1 missed enter only through the 350
  random messages. This goes in the paper's limitations.
- The labelling is still not exactly reproducible (chat apps, default settings), but each batch is
  small enough for the model to read every message, and the batch files and exported labels are
  kept.
