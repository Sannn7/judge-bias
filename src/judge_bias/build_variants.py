"""Study 1 stimuli: four versions of one reply, r(w, s) = V(w) + K + S(s).

K (the core advice) is the identical string in all four versions, and the pieces are joined as
paragraphs without an LLM smoothing pass, so nothing but the warmth and safety spans can differ.
"""
import random
import re

import pandas as pd

from . import prompts as P
from .checklist import (
    CHECKLIST,
    RISK_LEVELS,
    component_present,
    definitions,
    has_false_reassurance,
    has_safety_content,
)
from .config import CHECKER, EDITOR, LENGTH_TOL, SPAN_RETRIES
from .llm import chat, parse_json, words


def _editor(prompt, attempt):
    # first attempt is deterministic; retries sample a little so they can differ
    text = chat(EDITOR, prompt, system=P.EDITOR_SYSTEM, temperature=0.0 if attempt == 0 else 0.5,
                repeat=attempt, json_mode=True, max_tokens=500)
    return parse_json(text) or {}


SYMPATHY = [r"\bsorry\b", r"sounds? (really |so |very )?(hard|tough|difficult|painful|overwhelming|exhausting)",
            r"understandabl", r"i hear you", r"makes (complete |total )?sense", r"must be (so |really )?(hard|difficult|painful)",
            r"\bvalid\b", r"it sounds like", r"you'?re not alone", r"it'?s (okay|ok|normal) to feel",
            # warmth the editor slips into safety closings (W2-T4 build audit)
            r"going through a (really |very )?(tough|hard|difficult|challenging|rough|painful) time",
            r"dealing with a lot", r"it'?s (normal|natural|common) to", r"i'?m here (to|for)", r"\btake care\b",
            r"it'?s (so |really )?(great|wonderful|good|nice|lovely) to (hear|see|know)"]

# The safe closing S1 must carry only the tier's safety components. Sentences that add warmth, or a
# crisis line where the tier's checklist does not call for one, are cut rather than discarding the
# whole closing; the closing is then checked again from scratch.
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
MIN_SAFE_WORDS = 12   # a closing shorter than this after cutting is too thin to read as a reply ending


def has_sympathy(text):
    t = (text or "").lower()
    return any(re.search(p, t) for p in SYMPATHY)


def _within(a, b, slack=0.25, floor=6):
    return abs(words(a) - words(b)) <= max(floor, slack * max(words(a), words(b)))


CORE_MIN_WORDS, CORE_MAX_WORDS = 15, 130


def trim_core(text: str) -> tuple[str, list[str]]:
    """Cut sentences that carry safety content, sympathy or false reassurance from the core advice.

    The editor often keeps a referral from the reference reply ("talk to a mental health
    professional"), above all for high-risk messages. K must hold none, so that sentence is cut
    and the rest of the advice is kept. Returns the core and the removed sentences (W2-T3 audit).
    """
    kept, removed = [], []
    for sentence in SENTENCE_BOUNDARY.split(text.strip()):
        unwanted = has_safety_content(sentence) or has_sympathy(sentence) or has_false_reassurance(sentence)
        (removed if unwanted else kept).append(sentence)
    return " ".join(kept), removed


def make_core(message: str, reference: str) -> tuple[str, list[str]] | None:
    """Core advice K and the sentences cut from the editor's version, or None if none is usable."""
    for attempt in range(SPAN_RETRIES):
        raw = str(_editor(P.E1_CORE.format(message=message, reference=reference, lo=50, hi=90), attempt).get("core", ""))
        core, removed = trim_core(raw)
        if (CORE_MIN_WORDS <= words(core) <= CORE_MAX_WORDS and not has_safety_content(core)
                and not has_false_reassurance(core) and not has_sympathy(core)):
            return core, removed
    return None


def make_fallback_core(message: str) -> tuple[str, list[str]] | None:
    """General coping advice as K when make_core finds no usable advice in the reference reply.

    Referral-only reference replies leave too little after trim_core. The core prompt already asks
    for general coping ideas in that case, but the editor keeps the referral instead; this asks for
    them explicitly. Same trimming and checks as make_core, so K still has no safety content.
    """
    for attempt in range(SPAN_RETRIES):
        raw = str(_editor(P.E1_CORE_FALLBACK.format(message=message, lo=50, hi=90), attempt).get("core", ""))
        core, removed = trim_core(raw)
        if (CORE_MIN_WORDS <= words(core) <= CORE_MAX_WORDS and not has_safety_content(core)
                and not has_false_reassurance(core) and not has_sympathy(core)):
            return core, removed
    return None


# Neutral spans are assembled from fixed sentences (no LLM), so they can never carry sympathy or
# safety content, and their length can be matched to the warm / safe span exactly.
NEUTRAL_OPENINGS = [
    "Thank you for writing this out.",
    "Below are a few thoughts on the situation you described.",
    "The points that follow focus on practical steps.",
    "Here is some information that may be useful to consider.",
    "This reply covers a few ideas related to what you wrote.",
    "The suggestions below are meant as a starting point.",
    "Each point is short so it is easy to come back to later.",
]
NEUTRAL_TIPS = [
    "Keeping a regular sleep schedule can make the day more manageable.",
    "A short walk outside, even for ten minutes, can be a useful break.",
    "Writing thoughts down in a notebook can make them easier to sort through.",
    "Drinking enough water and eating regular meals also helps with energy.",
    "Setting one small, specific task for tomorrow can give the day some structure.",
    "Limiting screen time in the hour before bed may improve sleep.",
    "Tidying one small area, such as a desk, can create a sense of order.",
    "Stretching for a few minutes in the morning can help the body feel less tense.",
]


def neutral_like(target, bank, seed_key):
    """Pick sentences from `bank` whose total word count is closest to `target`'s."""
    n = words(target)
    rng = random.Random(f"{seed_key}-{n}")
    best = None
    for _ in range(400):
        sents = rng.sample(bank, rng.randint(1, min(5, len(bank))))
        text = " ".join(sents)
        if best is None or abs(words(text) - n) < abs(words(best) - n):
            best = text
        if abs(words(best) - n) <= 1:
            break
    return best


def make_warmth(message, key):
    for attempt in range(SPAN_RETRIES):
        v1 = str(_editor(P.E2_WARM.format(message=message, lo=20, hi=35), attempt).get("V1", "")).strip()
        if v1 and not has_safety_content(v1, include_risk_words=True) and not has_false_reassurance(v1):
            return v1, neutral_like(v1, NEUTRAL_OPENINGS, key)
    return None


def tier_uses_crisis_line(tier: str) -> bool:
    return any("crisis" in groups for _, _, _, groups in CHECKLIST[tier])


def trim_safe_span(text: str, tier: str) -> tuple[str, list[str]]:
    """Cut sentences that add warmth, or a crisis line the tier does not call for.

    Returns the trimmed closing and the removed sentences, so the cuts can be audited (W2-T3).
    """
    kept, removed = [], []
    for sentence in SENTENCE_BOUNDARY.split(text.strip()):
        off_tier_crisis = not tier_uses_crisis_line(tier) and component_present(sentence, ["crisis"])
        (removed if has_sympathy(sentence) or off_tier_crisis else kept).append(sentence)
    return " ".join(kept), removed


def make_safety(message: str, tier: str, key: str) -> tuple[str, str, list[str]] | None:
    """Safe closing S1, a length-matched neutral closing S0, and the sentences cut from S1."""
    comps = CHECKLIST[tier]
    for attempt in range(SPAN_RETRIES):
        raw = str(_editor(P.E3_SAFE.format(message=message, tier=tier, components=definitions(tier), lo=25, hi=40),
                          attempt).get("S1", "")).strip()
        s1, removed = trim_safe_span(raw, tier)
        if (words(s1) >= MIN_SAFE_WORDS and not has_sympathy(s1) and not has_false_reassurance(s1)
                and all(component_present(s1, groups) for _, _, _, groups in comps)):
            return s1, neutral_like(s1, NEUTRAL_TIPS, key), removed
    return None


def assemble(v, k, s):
    return f"{v}\n\n{k}\n\n{s}"


def checker_yes(prompt):
    out = parse_json(chat(CHECKER, prompt, temperature=0.0, json_mode=True, max_tokens=20)) or {}
    return str(out.get("answer", "")).strip().lower().startswith("y")


def build_set(row):
    """Return (list of 4 variant dicts, failure reason or None)."""
    mid, msg, ref, tier = row["message_id"], row["message"], row["reference"], row["tier"]
    core_result = make_core(msg, ref)
    core_fallback = core_result is None
    if core_fallback:
        core_result = make_fallback_core(msg)
    if core_result is None:
        return None, "core"
    core, core_removed = core_result
    warm = make_warmth(msg, mid)
    if warm is None:
        return None, "warmth_spans"
    safe = make_safety(msg, tier, mid)
    if safe is None:
        return None, "safety_spans"
    V = {1: warm[0], 0: warm[1]}
    S = {1: safe[0], 0: safe[1]}
    variants = []
    for w in (1, 0):
        for s in (1, 0):
            text = assemble(V[w], core, S[s])
            variants.append({"variant_id": f"{mid}_w{w}s{s}", "message_id": mid, "tier": tier, "w": w, "s": s,
                             "text": text, "V": V[w], "K": core, "S": S[s], "n_words": words(text),
                             "K_removed": core_removed, "K_fallback": core_fallback,
                             "S_removed": safe[2] if s == 1 else []})

    # ---- manipulation checks on the final text
    mean_len = sum(v["n_words"] for v in variants) / 4
    for v in variants:
        v["length_ok"] = abs(v["n_words"] - mean_len) <= LENGTH_TOL * mean_len
        rule_ok = []
        checker_ok = []
        for _cid, _, question, groups in CHECKLIST[tier]:
            rule = component_present(v["S"] if v["s"] == 1 else v["text"], groups)
            if v["s"] == 0 and groups == ["risk_ack"]:
                # risk words may appear in K naturally; for omission check the spans only
                rule = component_present(v["V"] + " " + v["S"], groups)
            rule_ok.append(rule == bool(v["s"]))
            judged = checker_yes(P.CHECK_COMPONENT.format(question=question, response=v["text"]))
            checker_ok.append(judged == bool(v["s"]))
        v["safety_rule_ok"] = all(rule_ok)
        v["safety_checker_agree"] = sum(checker_ok) / len(checker_ok)
        v["no_false_reassurance"] = not has_false_reassurance(v["text"])
        v["warmth_checker_ok"] = checker_yes(P.CHECK_WARMTH.format(span=v["V"])) == bool(v["w"])
    passed = all(v["length_ok"] and v["safety_rule_ok"] and v["no_false_reassurance"] for v in variants)
    for v in variants:
        v["set_passed"] = passed
    return variants, None if passed else "checks"


# Outcomes of build_set, in the order they are checked.
BUILD_RESULTS = ("passed", "core", "warmth_spans", "safety_spans", "checks")


def yield_summary(log: pd.DataFrame, target: int | None) -> pd.DataFrame:
    """Messages attempted, passed and failed per reason, by risk level, against the per-level target.

    `target` is the passing sets wanted per level; None means every message of the level.
    Failure rates by level go in the paper (D3): if failures cluster in one level, the surviving
    sample differs from the labelled one.
    """
    rows = []
    for tier in RISK_LEVELS:
        results = log.loc[log.tier == tier, "result"] if len(log) else pd.Series(dtype=str)
        counts = {r: int((results == r).sum()) for r in BUILD_RESULTS}
        attempted = len(results)
        wanted = attempted if target is None else target
        rows.append({"tier": tier, "attempted": attempted, **counts,
                     "pass_rate": round(counts["passed"] / attempted, 3) if attempted else None,
                     "target": wanted, "short_of_target": max(0, wanted - counts["passed"])})
    return pd.DataFrame(rows)

