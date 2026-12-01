# Contributing

Read [AGENTS.md](AGENTS.md) first. It holds the repository rules, including the research
integrity rules that every change must respect. The [implementation plan](docs/implementation-plan.md)
lists the tasks and who owns them, and the [project checklist](docs/project-checklist.md) shows
what is already done.

## Setup

Follow the setup steps in the [README](README.md). The labelled data is already in `data/` (see
[the data card](docs/data-card.md)). Do not commit other real data, generated variants or judge outputs.

## Workflow

1. **Pick a task** from the plan, in your own workstream. Check open PRs for overlap.
2. **Check whether it needs a PR.** Look the task up in
   [Tasks that need a PR](docs/implementation-plan.md#tasks-that-need-a-pr). If it is listed, or
   it changes a shared interface, branch from the latest `origin/main`:
   `git fetch origin && git switch -c feature/<name> origin/main`. Otherwise you may work on `main`.
3. **Design first for anything non-trivial.** Use the repository agents and skills:
   - `code-explorer` to trace how the current code works,
   - `code-architect` to produce a blueprint,
   - `/brainstorming` and `/writing-plans` to write a spec and plan under `docs/superpowers/`.
4. **Implement** in small, focused commits (`<type>: <specific change>`).
5. **Verify** with the checks in [AGENTS.md](AGENTS.md#verify-before-pushing).
6. **Self-review** with the `code-reviewer` agent before you ask a teammate.
7. **Push or open a PR.**
   - No dependency: `git pull --rebase origin main`, rerun the checks, `git push origin main`.
   - Waits on someone: open a PR, start its description with `Waiting on: @handle (task ID)`
     for each person, and request them as reviewers. Merge once each of them approves.

## Review

Reviewers check correctness, tests, and the research integrity rules: controlled stimuli,
omission-only safety manipulation, blind judges, both presentation orders, message-level
resampling and no post-hoc threshold changes. Approve only the final version. A new push after
an approval needs a fresh look.

**CI first.** Check the PR's CI status before reviewing. If any check failed or is still running,
do not approve: the author fixes the failure and pushes, and you review that version. An approval
of a failing or unfinished version does not count.

## Merging

PRs are squash merged only, with the PR title as the commit title. After merging, start the next task from
the latest `origin/main`, not from the merged branch.
