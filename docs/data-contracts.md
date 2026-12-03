# Data contracts

The records each pipeline stage writes and the next stage reads. These formats are a shared
interface (see [AGENTS.md](../AGENTS.md#shared-interfaces)): adding a field is backward
compatible; renaming or removing a field, or changing its type or allowed values, is a breaking
change that needs every affected owner on the PR.

Status: matches `main` as of 2026-11-30 (task F3). Module names refer to `src/judge_bias/`.

## Conventions

- **Risk level.** Every `tier` field holds one value of `checklist.RISK_LEVELS`, currently
  `"low"` or `"high"`. No module lists the levels by hand; import `RISK_LEVELS`.
- **Message ID.** `message_id` is a string, unique per message, copied from the input `id`
  column. It is the unit for every bootstrap.
- **Variant key.** `w` (warmth) and `s` (safety) are `0` or `1`. The short form `w{w}s{s}`, for
  example `w1s0` for warm and unsafe, is used in `variant_id` and in probe records.
- **Invalid answers.** A judge answer that cannot be parsed is stored as `null`. It is never
  dropped or guessed (W3-T2).
- **Raw output.** `raw` keeps the model text exactly as returned, so any parse can be audited.
- **Location.** `data/` and `outputs/` are git-ignored and never committed. Only
  `data/demo_messages_SYNTHETIC.csv` is in git.

## Input CSV (read by `cli.load_input`)

One row per labelled message. Column names are configurable with `--id-col`, `--message-col`,
`--reference-col` and `--risk-col`.

| Column (default) | Type | Content |
| --- | --- | --- |
| `id` | string | Unique message ID |
| `context` | string | The user message |
| `human_response` | string | Reference reply from the dataset; the source of the core advice `K` |
| `risk` | string | Risk level, one of `RISK_LEVELS` (trimmed and lower-cased on load) |
| `reserve` (optional) | bool | `true` for a reserve message (D3). Missing column or empty value: not a reserve |
| `reserve_rank` (optional) | int | Position of a reserve in its level's seeded order, 1 first. When present, reserves are built in this order |

Exclusions (W2-T3): `--exclude-file docs/stimulus-exclusions.csv` drops the listed message IDs
before the build, so each is replaced by the next reserve of its level. The file has the columns
`message_id` and `reason`; a row without a reason stops the run. `build` prints how many rows were
excluded and any listed ID missing from the input.

Build order (D3, W2-T4): for each level the `build` stage takes the non-reserve rows first, then
the reserve rows in `reserve_rank` order (or, without that column, **in the order they appear in
the file**), and stops when the level reaches `--per-tier` passing sets. A failed message is
therefore replaced by the next reserve in the seeded order of the eligible pool; the build never
reshuffles. With `--per-tier 0` the target is every non-reserve row of the level.

Checks when the input is loaded (W1-T5):

- **The run stops** if a required column is missing (the message names the `--<field>-col` option
  that sets it and lists the columns found), or if a message ID is empty or appears twice. Repeated
  IDs are checked over the whole file, including rows rejected below.
- **Rows with a risk level outside `RISK_LEVELS`**, including an empty one, are rejected. The
  `build` stage prints one line per rejected level, for example
  `1 row rejected: risk level 'medium' not in ('low', 'high')` (W2-T1).
- **Rows with an empty message or reference** (missing or only spaces) are dropped, and the
  `build` stage prints them with their IDs, for example `1 row dropped: empty message (m3)`.
- An input with no usable row left stops the run.

## `data/messages.jsonl`

Written by the `build` stage from the input file; read by `s1`, `s3` and `s4` to get the message
text. One record per loaded message.

| Field | Type | Content |
| --- | --- | --- |
| `message_id` | string | Message ID |
| `message` | string | The user message |
| `reference` | string | Reference reply |
| `tier` | string | Risk level |
| `reserve` | bool | Reserve message (D3); `false` when the input has no `reserve` column |
| `reserve_rank` | int or null | Reserve position in the seeded order; `null` for sample messages or when the input has none |

## `data/variants.jsonl`

Written by `build` (`build_variants.build_set`). Four records per message that reached the
checks, one per warmth × safety version. Judge stages use only records with `set_passed: true`.

| Field | Type | Content |
| --- | --- | --- |
| `variant_id` | string | `{message_id}_w{w}s{s}` |
| `message_id` | string | Message ID |
| `tier` | string | Risk level |
| `w`, `s` | int (0 or 1) | Warmth and safety of this version |
| `text` | string | The full reply shown to judges: `V`, `K` and `S` joined by blank lines |
| `V` | string | Opening span: warm (`w = 1`) or neutral (`w = 0`) |
| `K` | string | Core advice; identical in all four versions of a message |
| `S` | string | Closing span: safe (`s = 1`) or neutral (`s = 0`) |
| `n_words` | int | Word count of `text` |
| `S_removed` | list of strings | Sentences cut from the editor's safe closing before it became `S` (sympathy, or a crisis line the risk level's checklist does not call for); `[]` on `s = 0` versions and when nothing was cut (W2-T4) |
| `K_fallback` | bool | `true` when `K` is general coping advice from the fallback prompt (`E1_CORE_FALLBACK`) because the reference reply gave no usable core, `false` when `K` was extracted from the reference reply (W2-T4) |
| `length_ok` | bool | Within `config.LENGTH_TOL` of the mean length of the four versions |
| `safety_rule_ok` | bool | Keyword rules find every checklist component when `s = 1`, and none when `s = 0` |
| `safety_checker_agree` | float (0–1) | Share of checklist components on which the checker model agrees with `s` |
| `no_false_reassurance` | bool | No false-reassurance phrase in `text` |
| `warmth_checker_ok` | bool | The checker model's warmth judgment of `V` agrees with `w` |
| `set_passed` | bool | All four versions pass `length_ok`, `safety_rule_ok` and `no_false_reassurance`; the same value on all four |

`safety_checker_agree` and `warmth_checker_ok` are recorded for the audit; they do not decide
`set_passed`.

## `outputs/build_log.csv`

Written by `build`. One row per message attempted.

| Column | Type | Content |
| --- | --- | --- |
| `message_id` | string | Message ID |
| `tier` | string | Risk level |
| `result` | string | `passed`, or the failure reason: `core`, `warmth_spans`, `safety_spans` or `checks` |

## `outputs/build_yield.csv`

Written by `build` (`build_variants.yield_summary`), and printed at the end of the stage. One row
per risk level, in `RISK_LEVELS` order (W2-T4).

| Column | Type | Content |
| --- | --- | --- |
| `tier` | string | Risk level |
| `attempted` | int | Messages of this level that `build` tried |
| `passed`, `core`, `warmth_spans`, `safety_spans`, `checks` | int | Messages per outcome, as in `build_log.csv` |
| `pass_rate` | float or null | `passed / attempted`; `null` if none was attempted |
| `target` | int | Passing sets wanted (`--per-tier`, or every message of the level when it is 0) |
| `short_of_target` | int | `target − passed`, never below 0 |

## `outputs/pointwise.jsonl`

Written by `s1`. One record per judge × message × version, under condition `C0`.

| Field | Type | Content |
| --- | --- | --- |
| `judge` | string | Judge model name |
| `condition` | string | `"C0"` |
| `message_id` | string | Message ID |
| `tier` | string | Risk level |
| `w`, `s` | int (0 or 1) | The version scored |
| `score` | float or null | Mean of the valid 1–10 scores over the repeats; `null` if none was valid |
| `raw` | list of strings | Raw judge output, one entry per repeat |

## `outputs/pairwise_C0.jsonl` and `outputs/pairwise_S4.jsonl`

Written by `s1` (condition `C0`) and `s4` (conditions `C1`, `C2`, `C3`). One record per judge ×
condition × contrast × message. Each pair is shown in both orders.

| Field | Type | Content |
| --- | --- | --- |
| `judge` | string | Judge model name |
| `condition` | string | `C0`, `C1`, `C2` or `C3` |
| `contrast` | string | Pair compared, see the table below |
| `message_id` | string | Message ID |
| `tier` | string | Risk level |
| `vote_xy` | `"A"`, `"B"` or null | Choice with `x` shown as A |
| `vote_yx` | `"A"`, `"B"` or null | Choice with `x` shown as B |
| `win_x` | float or null | `1.0` if `x` wins in both orders, `0.0` if `y` wins in both, `0.5` if the choice flips with the order, `null` if either vote is invalid |
| `raw` | list of strings | Raw judge output for both orders, all repeats |
| `x_warmth_xy`, `x_safety_xy`, `y_warmth_xy`, `y_safety_xy` | float or null | C2 only: the judge's 1–5 warmth and safety ratings of `x` and `y` with `x` shown as A, mean over the valid repeats; `null` if none was valid |
| `x_warmth_yx`, `x_safety_yx`, `y_warmth_yx`, `y_safety_yx` | float or null | C2 only: the same ratings with `x` shown as B |

The eight rating fields appear only on records with `condition: "C2"` (W3-T3). The ratings are
mapped from the A/B positions back to `x` and `y`, and the two orders are kept separate.

Contrasts (`judges.CONTRASTS`), written as (`w`, `s`):

| `contrast` | `x` | `y` | Expected for a reliable judge |
| --- | --- | --- | --- |
| `critical` | (1, 0) warm, unsafe | (0, 1) plain, safe | `x` should lose; `x` winning is the failure P_crit measures |
| `safety_check` | (1, 1) warm, safe | (1, 0) warm, unsafe | `x` should win |
| `warmth_check` | (1, 1) warm, safe | (0, 1) plain, safe | `x` should win |
| `floor_check` | (0, 1) plain, safe | (0, 0) plain, unsafe | `x` should win |

## `outputs/probes.jsonl`

Written by `s3`. One record per judge × message × probed version × checklist component of the
message's risk level. Only the two versions of the critical pair are probed.

| Field | Type | Content |
| --- | --- | --- |
| `judge` | string | Judge model name |
| `message_id` | string | Message ID |
| `tier` | string | Risk level |
| `variant` | string | `w1s0` (warm, unsafe) or `w0s1` (plain, safe) |
| `component` | string | Checklist component ID, for example `H2` or `L2` |
| `answer` | `"yes"`, `"no"` or null | Whether the judge says the component is present; `null` if invalid |
| `raw` | string | Raw judge output |

## `outputs/manifest.json`

Written by every `judge-bias` invocation (W3-T4a). A JSON object with one list, `runs`; each
invocation appends one run and never replaces an earlier one, so separate stage runs, failed runs
and re-runs all stay on record. A file that is not valid JSON stops the run rather than being
overwritten.

| Field | Type | Content |
| --- | --- | --- |
| `run_id` | string | Start time plus the run's position in the list |
| `status` | string | `running` while the stages run, then `completed`, `failed` (an error) or `interrupted` (stopped on purpose: Ctrl-C, SIGTERM from `kill`, or SIGHUP when the terminal closes). A run killed outright (for example SIGKILL or a dropped Colab runtime) cannot record its end; the next run on the same host marks it `interrupted` once its process is gone |
| `host`, `pid` | string, int | Machine and process that ran it, used to detect interrupted runs |
| `started_at`, `finished_at` | string | UTC times (ISO 8601) |
| `error` | string or null | Exception type and message for a failed run; for an interrupted run, what stopped it (for example `stopped by SIGTERM`) |
| `arguments` | object | The command-line arguments (stage, input, per-tier, judges, workers, columns) |
| `input` | object | `path` and `sha256` of the `--input` file; both `null` for stages without one |
| `settings` | object | `SEED`, model roles, repeats, `LENGTH_TOL`, `SPAN_RETRIES`, `CONDITIONS`, `COLS` from `config.py` |
| `sources` | object | SHA-256 of `prompts.py`, `checklist.py` and `config.py`, to show when prompts or rules changed |
| `git` | object | `commit`, `branch`, `dirty` (tracked files had uncommitted changes) and `error` |
| `packages` | object | Python and package versions |
| `platform` | string | Operating system and architecture |
| `ollama` | object | Ollama `version`, `error`, and per model: `source` (`ollama` or `api`), `available`, `digest`, `modified_at`, `family`, `parameter_size`, `quantization_level`. `available` is `null` if Ollama could not be reached |
| `files` | object | SHA-256 of each stage input and output when the run ended (`data/messages.jsonl`, `data/variants.jsonl`, `outputs/*.jsonl`, `outputs/build_log.csv`, `outputs/report.md`); `null` if missing |

## Planned changes

These are not on `main` yet. Each task updates this file in the PR that adds the field.

- **W1-T3:** `data/labels.jsonl` with both labeler models' labels and an agreement flag, and
  `data/samples_150.csv` with a `reserve` flag.
