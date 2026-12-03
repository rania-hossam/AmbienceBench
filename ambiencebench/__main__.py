"""Command-line entry point: ``python -m ambiencebench <command> [options]``.

Each command is the ``main()`` of one module; ``--help`` after a command shows its options.
"""

from __future__ import annotations

import importlib
import sys

COMMANDS = {
    "preprocess": ("preprocess", "prepare the original photos (upright, sRGB, 1792 px PNG)"),
    "augment": ("augment", "make the 24 lighting augmentations of every photo and the manifest"),
    "evaluate": ("evaluate", "ask a model every question about the original and/or augmented images"),
    "validate": ("validate", "check a response file for row count, errors and prompt tokens"),
    "analyze": ("analysis", "write the metric tables to results/tables (and per-photo CSVs)"),
    "website": ("website", "build the presentation data and image grids under website/assets"),
}


def usage() -> str:
    lines = ["usage: python -m ambiencebench <command> [options]", "", "commands:"]
    lines += [f"  {name:<11} {text}" for name, (_, text) in COMMANDS.items()]
    return "\n".join(lines)


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(usage())
        sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help") else 2)
    command = sys.argv.pop(1)
    sys.argv[0] = f"python -m ambiencebench {command}"
    importlib.import_module(f"ambiencebench.{COMMANDS[command][0]}").main()


if __name__ == "__main__":
    main()
