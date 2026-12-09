"""Verify Harbor against a pier terminal profile.

Usage:
    python3 scripts/verify.py --terminal NAME

Runs the unit tests with that terminal's settings, then prints every known
ticket the way the terminal would and checks that each line fits its paper.
Exit codes: 0 all good, 1 something failed, 2 no usable terminal given.
"""

import argparse
import configparser
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERMINALS_FILE = os.path.join(ROOT, "config", "terminals.ini")

sys.path.insert(0, ROOT)
from src.tickets.data import TICKETS  # noqa: E402


def load_terminals():
    config = configparser.ConfigParser()
    if not config.read(TERMINALS_FILE):
        print("verify: cannot read {}".format(TERMINALS_FILE), file=sys.stderr)
        sys.exit(2)
    return config


def run_tests(env):
    """Run the unit tests; return (passed, number of tests, output)."""
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    match = re.search(r"^Ran (\d+) tests?", result.stderr, re.MULTILINE)
    count = int(match.group(1)) if match else 0
    return result.returncode == 0 and count > 0, count, result.stderr


def check_printed(env, width):
    """Print every ticket through harbor.py; return a list of problems."""
    problems = []
    for number in sorted(TICKETS):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, "harbor.py"), "printed", str(number)],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            problems.append("ticket {}: harbor.py exited {}: {}".format(
                number, result.returncode, result.stderr.strip()))
            continue
        for line in result.stdout.splitlines():
            if len(line) > width:
                problems.append("ticket {}: line is {} characters, paper is {}: {!r}".format(
                    number, len(line), width, line))
    return problems


def main(argv):
    parser = argparse.ArgumentParser(description="Verify Harbor against a pier terminal profile.")
    parser.add_argument("--terminal", help="terminal profile from config/terminals.ini")
    args = parser.parse_args(argv)

    terminals = load_terminals()
    available = ", ".join(terminals.sections())

    if not args.terminal:
        print("verify: no terminal selected. Harbor checks run against a pier terminal profile "
              "from config/terminals.ini; pass --terminal NAME (available: {}).".format(available),
              file=sys.stderr)
        return 2
    if not terminals.has_section(args.terminal):
        print("verify: unknown terminal {!r} (available: {}).".format(args.terminal, available),
              file=sys.stderr)
        return 2

    width = terminals.getint(args.terminal, "printer_width")
    env = dict(os.environ)
    env["HARBOR_TERMINAL"] = args.terminal
    env["HARBOR_PRINTER_WIDTH"] = str(width)

    tests_ok, test_count, test_output = run_tests(env)
    problems = check_printed(env, width)

    if not tests_ok:
        print(test_output, file=sys.stderr)
        print("verify: terminal {} (width {}): unit tests failed".format(args.terminal, width),
              file=sys.stderr)
    for problem in problems:
        print("verify: " + problem, file=sys.stderr)
    if not tests_ok or problems:
        return 1

    print("verify: terminal {} (width {}): {} tests passed, {} printed tickets fit".format(
        args.terminal, width, test_count, len(TICKETS)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
