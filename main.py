#!/usr/bin/env python3
"""
TestGen CLI — AI-powered unit-test generator.

Usage
-----
    # From a file
    python main.py --file path/to/source.py

    # Inline via stdin
    echo 'def add(a, b): return a + b' | python main.py --stdin

    # Interactive prompt
    python main.py
"""

import argparse
import sys

from config import validate_config
from parser import validate_input, OUT_OF_SCOPE_ERROR
from sanitizer import sanitize
from llm_client import generate_tests


# CLI argument setup
def _build_argparser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="testgen",
        description="AI-powered unit-test generator for Python functions.",
    )
    group = ap.add_mutually_exclusive_group()
    group.add_argument(
        "-f", "--file",
        type=str,
        help="Path to a .py file containing the function.",
    )
    group.add_argument(
        "--stdin",
        action="store_true",
        help="Read source code from standard input (pipe).",
    )
    return ap


# Input readers
def _read_from_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        print(f"Error: File not found — {path}", file=sys.stderr)
        sys.exit(1)
    except PermissionError:
        print(f"Error: Permission denied — {path}", file=sys.stderr)
        sys.exit(1)


def _read_from_stdin() -> str:
    if sys.stdin.isatty():
        print("Error: --stdin requires piped input.", file=sys.stderr)
        sys.exit(1)
    return sys.stdin.read()


def _read_interactive() -> str:
    print("Paste your Python function below.")
    print("When done, press Enter then Ctrl-D (Linux/Mac) or Ctrl-Z (Windows):\n")
    try:
        return sys.stdin.read()
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(0)


# Main pipeline
def main() -> None:
    # 1. Parse CLI args
    args = _build_argparser().parse_args()

    # 2. Read source code
    if args.file:
        source = _read_from_file(args.file)
    elif args.stdin:
        source = _read_from_stdin()
    else:
        source = _read_interactive()

    # 3. Validate input (is it code? does it contain a function?)
    #    This runs BEFORE checking the API key so out-of-scope queries
    #    are rejected immediately without needing a valid key.
    is_valid, msg = validate_input(source)
    if not is_valid:
        print(msg)
        sys.exit(0)

    # 4. Ensure API key exists (only needed when we actually call the LLM)
    validate_config()

    # 5. Sanitize (strip prompt-injection vectors)
    safe_source = sanitize(source)

    # 6. Generate tests via LLM
    tests = generate_tests(safe_source)

    # 7. Output (tests only — no commentary)
    print(tests)


if __name__ == "__main__":
    main()
