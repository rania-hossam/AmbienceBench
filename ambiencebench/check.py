"""Check a run file: row count, request errors and median prompt tokens.

    python -m ambiencebench.check runs/pilot_qwen.jsonl --rows 250 --tokens 1800 3000

Exits 1 when a check fails, so shell scripts can stop on it.
"""

import argparse
import json
import statistics
import sys


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--rows", type=int)
    p.add_argument("--tokens", type=int, nargs=2, metavar=("LOW", "HIGH"), help="allowed median prompt tokens")
    a = p.parse_args()
    data = [json.loads(line) for line in open(a.path)]
    errors = sum(1 for d in data if d["error"])
    tokens = statistics.median(d["prompt_tokens"] or 0 for d in data)
    unread = sum(1 for d in data if d["value"] is None)
    print(f"{a.path}: {len(data)} rows, {errors} errors, median prompt tokens {tokens}, unreadable {unread}")
    ok = errors == 0 and (a.rows is None or len(data) == a.rows) and (a.tokens is None or a.tokens[0] <= tokens <= a.tokens[1])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
