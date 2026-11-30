# Skill sources and adaptations

These are vendored files, not installed plugins. Review changes against the pinned source
before updating.

## Superpowers

- Source: [obra/superpowers](https://github.com/obra/superpowers/tree/8ca22dba9a94f28898bbce59f2537ff4d87c747d)
- Revision: `8ca22dba9a94f28898bbce59f2537ff4d87c747d`
- License: MIT, Copyright (c) 2025 Jesse Vincent; see [the included license](../licenses/superpowers-MIT.txt).
- Imported: 2026-11-30.
- Included skills: brainstorming, dispatching-parallel-agents, executing-plans,
  finishing-a-development-branch, receiving-code-review, requesting-code-review,
  subagent-driven-development, systematic-debugging, test-driven-development,
  using-git-worktrees, using-superpowers, verification-before-completion, writing-plans, and the
  `superpowers` entrypoint.
- Not included: writing-skills and diagnosing-superpowers (not needed for this project).
- Local changes: plugin-qualified skill names changed to repo-local names (changed files carry
  a notice); the `superpowers` entrypoint written for this repository; harness-specific
  reference notes and the systematic-debugging creation log removed; harness-specific wording in
  the visual companion guide, the companion server's telemetry opt-out list and one script
  comment made generic. The startup hook is not installed; invoke `/superpowers` explicitly.

## Repository agents

`.claude/agents/code-explorer.md`, `code-architect.md` and `code-reviewer.md` were written for
this repository on 2026-11-30. They follow the common explorer, architect and reviewer pattern,
adapted to this pipeline's research integrity rules.
