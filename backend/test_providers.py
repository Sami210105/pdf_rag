"""Run from the repository root with python -m backend.test_providers."""
import argparse

from .config import KEY_NAMES, MODELS, api_key
from .llm import get_provider


def record_number(number: int) -> int:
    """Record the integer supplied by the user."""
    return number


def check(name: str) -> bool:
    label = f"{name} ({MODELS[name]})"
    if not api_key(name):
        print(f"SKIP {label} - missing {KEY_NAMES[name]}")
        return False
    try:
        client = get_provider(name).bind_tools([record_number])
        reply = client.invoke("Call record_number exactly once with number 7. Do not reply in text.")
        calls = reply.tool_calls
        if len(calls) != 1 or calls[0]["name"] != "record_number" or calls[0]["args"] != {"number": 7}:
            print(f"FAIL {label} - expected one record_number(number=7) call")
            return False
    except Exception as exc:
        # Raw provider errors can include credentials or request URLs.
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        print(f"FAIL {label} - {type(exc).__name__}" + (f" ({status})" if isinstance(status, int) else ""))
        return False
    print(f"PASS {label} - received record_number(number=7)")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", nargs="?", choices=[*KEY_NAMES, "all"], default="all")
    selected = parser.parse_args().provider
    names = KEY_NAMES if selected == "all" else [selected]
    results = [check(name) for name in names]
    raise SystemExit(0 if all(results) else 1)
