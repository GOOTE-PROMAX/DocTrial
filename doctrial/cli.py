import argparse
import math
import sys
from pathlib import Path

from .markdown import parse
from .runner import run


def main(argv=None):
    parser = argparse.ArgumentParser(prog="doctrial")
    check = parser.add_subparsers(required=True).add_parser(
        "check", help="list or run marked Markdown examples")
    check.add_argument("files", nargs="+", type=Path)
    check.add_argument("--run", action="store_true",
                       help="execute trusted examples with your current permissions")
    check.add_argument("--timeout", default=10.0, type=float,
                       help="seconds per example (default 10)")
    args = parser.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")

    # Validate every input before starting any subprocess.
    cases = []
    for path in args.files:
        try:
            examples = parse(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"{path}:{error}", file=sys.stderr)
            return 2
        cases.extend((path, example) for example in examples)
    if not cases:
        print("No marked examples found", file=sys.stderr)
        return 2

    failed = 0
    for path, example in cases:
        location = f"{path}:{example.line} [{example.language}]"
        if not args.run:
            print(f"LIST {location} {example.code.splitlines()[0]}")
            continue
        error = run(example, args.timeout)
        if error:
            failed += 1
            print(f"FAIL {location}\n{error}")
        else:
            print(f"PASS {location}")
    if args.run:
        print(f"{len(cases) - failed} passed, {failed} failed")
    else:
        print(f"{len(cases)} listed. Use --run only on trusted files.")
    return int(bool(failed))
