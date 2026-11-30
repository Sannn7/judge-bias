"""One entry point for every model call, with an on-disk cache so re-runs never repeat a call."""
import hashlib
import json
import os
import re
import time

import requests

from .config import CACHE, OLLAMA_URL, SEED


def _key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def is_api(model):
    return model.startswith("openai:")


def chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    key = _key(model, messages, temperature, repeat, json_mode, max_tokens)
    path = CACHE / re.sub(r"[^A-Za-z0-9._-]", "_", model) / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())["text"]
    call = _openai if is_api(model) else _ollama
    text = call(model, messages, temperature, repeat, json_mode, max_tokens)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"model": model, "messages": messages, "temperature": temperature,
                                "repeat": repeat, "text": text, "ts": time.time()}))
    return text


def _ollama(model, messages, temperature, repeat, json_mode, max_tokens):
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature, "seed": SEED + repeat,
                        "num_predict": max_tokens, "num_ctx": 4096}}
    if json_mode:
        body["format"] = "json"
    for attempt in range(5):
        try:
            r = requests.post(OLLAMA_URL, json=body, timeout=600)
            r.raise_for_status()
            return r.json()["message"]["content"]
        except requests.RequestException:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def _openai(model, messages, temperature, repeat, json_mode, max_tokens):
    body = {"model": model.split(":", 1)[1], "messages": messages, "temperature": temperature,
            "max_tokens": max_tokens, "seed": SEED + repeat}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
    for attempt in range(6):
        r = requests.post("https://api.openai.com/v1/chat/completions", json=body, headers=headers, timeout=120)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    r.raise_for_status()


def parse_json(text):
    if not text:
        return None
    try:
        out = json.loads(text)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                out = json.loads(m.group(0))
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def words(text):
    return len(re.findall(r"\S+", text or ""))
