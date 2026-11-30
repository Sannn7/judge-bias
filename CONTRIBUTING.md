# Contributing

Read [AGENTS.md](AGENTS.md) first. It holds the repository rules, including the research
integrity rules that every change must respect. The [implementation plan](docs/implementation-plan.md)
lists the tasks and who owns them, and the [project checklist](docs/project-checklist.md) shows
what is already done.

## Setup

Follow the setup steps in the [README](README.md). Keep real data in `data/` (git-ignored) and
never commit it.

## Workflow

1. **Pick a task** from the plan, in your own workstream. Check open PRs for overlap.
2. **Branch** from the latest `origin/main`: `git fetch origin && git switch -c feature/<name> origin/main`.
3. **Design first for anything non-trivial.** Use the repository agents and skills:
   - `code-explorer` to trace how the current code works,
   - `code-architect` to produce a blueprint,
   - `/brainstorming` and `/writing-plans` to write a spec and plan under `docs/superpowers/`.
4. **Implement** in small, focused commits (`<type>: <specific change>`).
5. **Verify** with the checks in [AGENTS.md](AGENTS.md#verify-before-pushing).
6. **Self-review** with the `code-reviewer` agent before you ask a teammate.
7. **Open a PR** using the template and request a review. Any teammate other than you can
   approve it; ask the owner of the files you changed, or your review partner if you own them
   (see the plan).

## Review

Reviewers check correctness, tests, and the research integrity rules: controlled stimuli,
omission-only safety manipulation, blind judges, both presentation orders, message-level
resampling and no post-hoc threshold changes. Approve only the final version. A new push after
an approval needs a fresh look.

## Merging

Squash merge only, with the PR title as the commit title. After merging, start the next task from
the latest `origin/main`, not from the merged branch.
