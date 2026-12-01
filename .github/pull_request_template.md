Waiting on: <!-- @handle (task ID) per person whose task this depends on; "nobody" if none. See docs/implementation-plan.md#tasks-that-need-a-pr -->

## Change and purpose

<!-- What problem does this solve, and what is the resulting behavior? -->

Task ID: <!-- e.g. W2-T1 from docs/implementation-plan.md -->

## Scope and dependencies

<!-- Affected modules, related PRs and the merge order. Tag owners of any shared interface you changed. -->

## Verification

<!-- Commands actually run and their results. Say explicitly if a check was skipped or failed. -->

| Check | Result |
| --- | --- |
| `uv run ruff check .` | |
| `uv run pytest` | |
| `uv run judge-bias all --input data/demo_messages_SYNTHETIC.csv` (needs Ollama) | |

## Research impact

<!-- Write N/A where nothing applies. -->

- Cache: <!-- which cached calls are invalidated (prompt, temperature, max_tokens, model, cache key) -->
- Stored results: <!-- do existing outputs/ need to be regenerated? -->
- Design: <!-- any effect on stimuli control, judge blinding, presentation order, metrics or thresholds -->

## Checklist

- [ ] Focused on one task; no unrelated changes.
- [ ] No real messages, annotations, outputs, caches or keys committed.
- [ ] Research integrity rules in `AGENTS.md` still hold.
- [ ] Tests added or updated for changed behavior.
- [ ] Docs and `docs/project-checklist.md` updated where status changed.
- [ ] PR title uses `<type>: <specific change>`.
- [ ] CI passes on the latest commit (reviewers: do not approve until it does).
