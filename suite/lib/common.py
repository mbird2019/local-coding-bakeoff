"""Shared helpers for the suite's checkers.  A checker is a function check(answer, ctx) -> (ok, why).
It must never raise: a missing or malformed answer contract is a clean failure."""
import json, re

def strip_think(text):
    """Drop a leaked <think>...</think> block (the server normally splits it into reasoning_content)."""
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)

def final_line(text):
    """Text after the last line that starts with FINAL: (markdown marks around it are tolerated)."""
    hits = re.findall(r"(?mi)^[\s>*`_#-]*FINAL\s*:\s*\**\s*`?(.*?)`?\**\s*$", strip_think(text))
    return hits[-1].strip() if hits else None

def final_json(text):
    raw = final_line(text)
    if raw is None:
        return None, "no FINAL: line"
    raw = raw.strip().strip("`")
    try:
        return json.loads(raw), ""
    except Exception as e:
        return None, f"FINAL is not valid JSON ({str(e)[:60]})"

def final_int(text):
    raw = final_line(text)
    if raw is None:
        return None, "no FINAL: line"
    m = re.fullmatch(r"[\s$]*(-?\d[\d,]*)\s*\.?\s*", raw.replace("\\,", ","))
    if not m:
        return None, f"FINAL is not an integer: {raw[:40]!r}"
    return int(m.group(1).replace(",", "")), ""

def python_block(text):
    """The last fenced python block, or None."""
    blocks = re.findall(r"```(?:python|py)[^\n]*\n(.*?)```", strip_think(text), flags=re.S)
    return blocks[-1] if blocks else None

def svg_block(text):
    t = strip_think(text)
    m = re.search(r"<svg\b.*?</svg\s*>", t, flags=re.S | re.I)
    return m.group(0) if m else None
