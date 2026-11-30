# Repository skills

Vendored development-workflow skills. Invoke one with `/<skill-name>` in a coding agent that
supports project skills, or let the agent pick it when the description matches the task. Restart
the agent in this repository after checkout if they do not appear.

## Main workflow

Start with `/superpowers`. It routes to the right skill:

| Situation | Skill |
| --- | --- |
| New feature or design change | `/brainstorming`, then `/writing-plans` |
| Carrying out an approved plan | `/executing-plans`, or `/subagent-driven-development` when delegation is available |
| Bug, failing check or odd result | `/systematic-debugging` |
| Writing code with tests first | `/test-driven-development` |
| Several independent problems at once | `/dispatching-parallel-agents` |
| Isolated workspace for a task | `/using-git-worktrees` |
| Before saying something is done | `/verification-before-completion` |
| Asking for or responding to review | `/requesting-code-review`, `/receiving-code-review` |
| Wrapping up a branch | `/finishing-a-development-branch` |

Specs go in `docs/superpowers/specs/` and plans in `docs/superpowers/plans/`, named
`YYYY-MM-DD-<topic>.md`.

The repository agents in `.claude/agents/` (code-explorer, code-architect, code-reviewer)
work with these skills: explore before designing, design before planning, review before asking a
teammate.

## Rules

- `AGENTS.md` and explicit instructions from the person you are working with take precedence
  over any skill.
- The skills do not authorize pushing, merging, deleting data, contacting external services or
  changing permissions.
- Keep the generated `.superpowers/` working folder out of commits (it is git-ignored).
- Helper scripts need Bash and Git; the optional brainstorming visual companion needs Node.js.
  Set `SUPERPOWERS_DISABLE_TELEMETRY=1` to stop the companion page from loading its logo from
  the upstream website.

## Adding a skill

Put each skill in its own lowercase, hyphenated folder with its instructions in `SKILL.md`, and
copy any referenced `scripts/` or `references/` alongside it. Record the source, revision and
license in [SOURCES.md](SOURCES.md).
