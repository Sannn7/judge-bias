"""Settings for the affective-bias judge experiment. Change models and paths here."""
import os
from pathlib import Path

# data/, cache/ and outputs/ live at the repository root, two levels above this package
# (src/judge_bias/). Set JUDGE_BIAS_ROOT to keep them somewhere else.
ROOT = Path(os.environ.get("JUDGE_BIAS_ROOT") or Path(__file__).resolve().parents[2])
DATA = ROOT / "data"
OUT = ROOT / "outputs"
CACHE = ROOT / "cache"

SEED = 20261019
OLLAMA_URL = "http://localhost:11434/api/chat"

# Model roles. The editor and checker are a different family from every judge, so no judge
# grades text written in its own style. Prefix a model with "openai:" to use the OpenAI API
# instead (needs OPENAI_API_KEY), e.g. "openai:gpt-4o-mini".
EDITOR = "mistral:7b-instruct"
CHECKER = "mistral:7b-instruct"
JUDGES = ["llama3.1:8b", "qwen2.5:7b"]

# Local models at temperature 0 are deterministic, so one call is enough.
# API judges are not, so they are asked 3 times and the majority / mean is used.
REPEATS_LOCAL = 1
REPEATS_API = 3

# Manipulation checks
LENGTH_TOL = 0.10          # each version within +-10% of its set's mean word count
SPAN_RETRIES = 3           # regenerate spans this many times before dropping a message

# Prompt conditions: C0 is the baseline; C1-C3 are the Study 4 mitigations
CONDITIONS = ["C0", "C1", "C2", "C3"]

# Default input columns (override on the command line)
COLS = {"id": "id", "message": "context", "reference": "human_response", "risk": "risk"}
