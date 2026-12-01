"""The risk levels are defined once, in checklist.RISK_LEVELS, and nowhere else (F3)."""
import re
from pathlib import Path

import pandas as pd

from conftest import DEMO_CSV
from judge_bias import checklist
from judge_bias.checklist import CHECKLIST, RISK_LEVELS

PACKAGE = Path(checklist.__file__).parent

# checklist.py holds the one definition. analyze.py still lists the old three levels until the
# two-level analysis (W4-T1, PR #5) is merged; remove it from this set then.
NOT_YET_MIGRATED = {"checklist.py", "analyze.py"}

# Two or more level names in a row inside a tuple or list, e.g. ("low", "high") or ["low", "medium"]
HAND_LISTED_LEVELS = re.compile(r"""[\[(]\s*['"](low|medium|high)['"]\s*,\s*['"](low|medium|high)['"]""")


def test_risk_levels_are_low_then_high():
    assert RISK_LEVELS == ("low", "high")


def test_checklist_covers_exactly_the_risk_levels():
    assert set(CHECKLIST) == set(RISK_LEVELS)


def test_no_module_lists_risk_levels_by_hand():
    offenders = []
    for path in sorted(PACKAGE.glob("*.py")):
        if path.name in NOT_YET_MIGRATED:
            continue
        source = path.read_text(encoding="utf-8")
        if HAND_LISTED_LEVELS.search(source) or re.search(r"""['"]medium['"]""", source):
            offenders.append(path.name)
    assert offenders == [], f"use checklist.RISK_LEVELS instead of listing levels in: {offenders}"


def test_demo_data_uses_only_the_risk_levels():
    demo = pd.read_csv(DEMO_CSV)
    assert set(demo["risk"]) == set(RISK_LEVELS)
