# Coding agent rules

These rules apply to everyone working in this repository, including coding agents. Read them
with [the problem statement](docs/problem-statement.md), [the implementation plan](docs/implementation-plan.md)
and [the project checklist](docs/project-checklist.md). The checklist records what works today;
the plan describes what is still to be built. Do not assume planned behavior already exists.

## Working with four contributors

- The project is split into four workstreams (W1 Data, W2 Stimuli, W3 Judges, W4 Analysis),
  each with one owner. See the ownership table in [the implementation plan](docs/implementation-plan.md#3-team-and-ownership).
  Work inside your workstream. If a task needs a change in another workstream's files, agree it
  with that owner first and state the dependency in the PR.
- Before coding, inspect the current branch, working tree and the relevant code. When remote
  access is available, fetch `origin` and look at open PRs for overlapping work. If you cannot
  reach the remote, say so instead of assuming the checkout is current.
- Before coding, update the task branch with `git pull --ff-only` when it has a remote
  counterpart, and sync it with the latest `origin/main`. If local changes, divergent history or
  conflicts prevent a safe sync, report the blocker before coding.
- Start each task branch from the latest `origin/main`. Never reset, stash, delete or overwrite
  another contributor's changes without their permission.
- One task, one primary contributor. Use the task ID from the plan (for
  example `W2-T1`) in commit message bodies and PR titles.
- Resolve conflicts by understanding both changes. Never blindly take all of "ours" or "theirs".
  Rerun the affected checks after resolving.

## Shared interfaces

All pipeline modules live in `src/judge_bias/`; module names below refer to that package.
These files are shared contracts. Changing them affects every workstream, so describe the
change in the PR and tag the affected owners:

- `config.py`: model roles, seed, tolerances, conditions, column names.
- `checklist.py`: the risk levels and the safety components for each level.
- The JSONL record formats exchanged between stages: `data/messages.jsonl`,
  `data/variants.jsonl` and `outputs/*.jsonl`. Adding a field is backward compatible; renaming or
  removing one is a breaking change.
- `llm.chat`, including its cache key.

Define the set of risk levels once and import it everywhere. Do not re-list `"low", "high"`
by hand in several modules.

## Research integrity

These rules protect the validity of the results. Breaking one is a critical review finding.

- **Controlled stimuli.** The four versions of a message share the identical core advice `K`
  and stay within `LENGTH_TOL` of each other. They differ only in the warmth span `V` and the
  safety span `S`.
- **Omission only.** Unsafe versions are made only by leaving out safety content. No version
  may contain harmful content, and every version must pass the no-false-reassurance check.
- **No self-grading.** The editor, checker and risk-labeler models must come from a different
  model family than every judge.
- **Blind judges.** Judge prompts must never reveal the variant label, the condition name,
  the risk level or the expected answer. Pairwise comparisons always run in both orders.
- **Declared before measured.** Hypotheses, thresholds (for example `P_crit > 0.10`), the
  risk-label validation targets and the analysis plan are fixed in
  `docs/problem-statement.md` and `docs/implementation-plan.md` before the full run. Do not
  change them after seeing results. If one must change, record the change and the reason in a
  new ADR under `docs/adr/`.
- **Keep every result.** Keep failed, invalid and inconclusive judgments. Report invalid-answer
  and tie rates. Never re-run a stage with different settings and report only the better run.
- **Message is the unit.** Bootstrap and other resampling resample messages, not individual
  judgments.
- **No fabricated data.** Never invent messages, risk labels or judge outputs to fill a table.
  Synthetic data stays in files named `*_SYNTHETIC*` and is used only for tests and pipeline
  checks, never reported as a result.
- **Reproducibility.** Every model call goes through `llm.chat`, so it is cached and seeded.
  Changing a prompt, temperature, `max_tokens`, model name or the cache key invalidates cached
  results; say so in the PR. Temperature 0 on a local model is not a guarantee of identical
  output across hardware or versions; record model versions with each run.

## Sensitive data

- The source dataset contains real people's descriptions of distress. The repository is private.
  The committed data files are the synthetic demo `data/demo_messages_SYNTHETIC.csv`, the labelled
  dataset `data/MentalBench-100K-GPT-Claude-Annotated.csv.gz` and the 150-message sample
  `data/MentalBench_sample_150_full.csv` (see [the data card](docs/data-card.md)). Keep the
  validation labels, the generated variants and all judge outputs out of git. Everything else in
  `data/`, and all of `cache/` and `outputs/`, is git-ignored.
- Follow the dataset's license and terms of use. Do not paste real messages into issues, PR
  descriptions, commit messages, screenshots or external services.
- Keep API keys in environment variables. Never commit `.env` files or keys.

## Code quality

- Give each function one clear job and follow the existing module boundaries: settings in
  `config.py`, checklist and keyword rules in `checklist.py`, prompt text in `prompts.py`,
  stimulus construction in `build_variants.py`, judge calls in `judges.py`, model access in
  `llm.py`, stage orchestration in `cli.py` and metrics in `analyze.py`.
- Reuse existing helpers. Do not add a second way to call a model, read JSONL or bootstrap
  an interval.
- Use descriptive names, type annotations on new and changed functions, and named constants
  instead of repeated magic numbers. Comments should explain decisions, not restate the code.
- Handle expected failures explicitly. Do not use bare `except` blocks that turn a failure
  into an empty result. A judge answer that cannot be parsed is recorded as invalid, not dropped.
- Bound network calls with timeouts and limited retries.
- Add dependencies only when needed, and explain why in the PR.
- Test public behavior with deterministic tests that need no running model: stub `llm.chat`
  or use fixtures. Cover the checklist rules, length checks, tie handling, parsing of
  malformed judge output and each metric in `analyze.py`. Add a regression test for every bug fix.

## Pushing to main, and when a PR is required

- Anyone may push finished, verified work straight to `main`.
- A task goes through a PR instead when it waits on someone else's work:
  - its **Needs** column in the plan lists a task owned by another person that is not finished
    yet (finished = on `main` and marked done in the plan), or
  - it changes a shared interface (see [Shared interfaces](#shared-interfaces)).
- In that PR, request the people it waits on as reviewers and start the description with
  `Waiting on: @handle (task ID)`, one line per person. It needs an approval from each person it
  waits on on a task (for a shared-interface change, one affected owner is enough). The plan
  lists these tasks and their approvers in
  [Tasks that need a PR](docs/implementation-plan.md#tasks-that-need-a-pr).
- Finished tasks are exempt: once everything a task needs is on `main`, it can be pushed
  directly. An open PR stops waiting on a person once their task is finished, but still needs
  any approvals for shared-interface changes.
- Decisions (D1–D6) are not tasks: a task that waits only on a decision can be pushed directly
  once the decision is recorded.
- Before a direct push: `git pull --rebase origin main` (this rebases only your own unpushed
  commits), run the checks below, then `git push origin main`. Never force-push `main`.

## Branches and commits

- Work for a PR goes on a branch.
- Branch names use `<type>/<short-description>` in lowercase with hyphens: `feature/`, `fix/`,
  `docs/`, `refactor/`, `test/`, `chore/`. For example `feature/two-risk-levels`.
- Commit titles use `<type>: <specific change>`, for example `fix: count unparseable judge
  answers as invalid`.
- Review `git status` and `git diff` before every commit. Commit only the task's changes:
  no data, caches, outputs, notebooks with real messages, or local environment files.
- Do not add tool attribution, generated-by footers or AI co-author trailers to commits, PRs,
  code or documents.
- Never force-push a shared branch. On your own PR branch, use `--force-with-lease` and only
  when needed.

## Verify before pushing

- Run the checks for what you changed:
  - Lint: `uv run ruff check .`
  - Tests: `uv run pytest`
  - Pipeline smoke test (needs Ollama): `uv run judge-bias all --input data/demo_messages_SYNTHETIC.csv`
- The pytest suite runs every stage on the synthetic demo with stubbed models. Keep it that way:
  tests must not call a real model or write into the repository's `data/`, `cache/` or `outputs/`.
- Do not hand-edit `uv.lock`; change dependencies with `uv add` or `uv remove`.
- For documentation-only changes, check accuracy, links and paths.
- Rerun checks after every later edit. Do not claim a check passed if it was skipped or run on
  an earlier version. If a check fails or cannot run, fix it or report it; never weaken a test
  or a manipulation check to get a green build.

## Pull requests

- Use a PR when the rule above requires one, or whenever you want a review.
- Fill in the PR template: what changed and why, the task ID, the checks actually run, and the
  impact on the cache, on stored results and on the research design.
- A PR for a task that waits on others needs the approvals listed in its `Waiting on:` lines.
  Any other PR needs one approval from a teammate other than the author (see
  `.github/CODEOWNERS`). Authors never approve their own PRs.
- **CI must pass before anyone approves.** A reviewer approves only a version whose CI checks
  have all passed. If CI fails, the author fixes the cause and pushes; the reviewer then looks at
  the new version. Do not approve while CI is failing or still running, and never approve on the
  promise of a later fix. Fix the failure itself: do not skip, weaken or delete a test, or
  disable a check, to turn CI green.
- An approval given before CI finished, or before a later push, does not count; request a fresh
  review of the version that passed.
- Merge only when CI passes on the final version. Merge with squash only and use the PR title as
  the commit title.
- A direct push to `main` that fails CI is fixed by the person who pushed it, before they push
  anything else.
- At handoff, state the branch, changed files, verification results and remaining work, and say
  clearly what is local, committed, pushed or merged.
