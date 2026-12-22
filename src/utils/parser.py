import json
from ast import literal_eval
from typing import Any


def stringify(obj: Any) -> str:
    if isinstance(obj, str):
        return obj
    elif isinstance(obj, dict):
        return json.dumps(obj)
    else:
        raise TypeError


def parse_bytes(raw: bytes, encoding: str = "utf-8"):
    text = raw.decode(encoding).strip()

    # 1. Try JSON first (handles objects, arrays, numbers, booleans, null)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2. Fall back to Python literals (handles single-quoted dicts like "{'a': 1}")
    try:
        return literal_eval(text)
    except ValueError, SyntaxError:
        pass

    # 3. Otherwise treat it as a plain string
    return text
