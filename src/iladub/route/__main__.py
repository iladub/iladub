"""`python -m iladub.route run <pdf> -o <out.ttl> [--learn]`.

PROCEDURAL — argument parsing and file IO; every decision is the router's (router.py). The PDF's path
is opened here and goes no further: `route` receives the bytes. The rules file is written only under
`--learn`.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from rdflib import Graph

from iladub.route.proposers import default_proposers
from iladub.route.router import route
from iladub.route.rules import RULES_PATH

_RULES_HEADER = ("# Written-back router rules: hashed cues only, never line text (src/iladub/route/rules.py).\n"
                 "# Rules are appended by write_back_*; each is a route:BoundaryRule or route:DoctypeRule.\n")


def _run(args: argparse.Namespace) -> int:
    rules = Graph().parse(RULES_PATH, format="turtle")
    # Task 8 wires the owner's admitted types here.
    out = route(Path(args.pdf).read_bytes(), learn=args.learn, proposers=default_proposers(),
                rules=rules, admitted=[])
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    out.serialize(destination=target, format="turtle", encoding="utf-8")
    if args.learn:
        RULES_PATH.write_text(_RULES_HEADER + rules.serialize(format="turtle"), encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m iladub.route")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="split one PDF into documents and write the traced graph")
    run.add_argument("pdf")
    run.add_argument("-o", "--output", required=True)
    run.add_argument("--learn", action="store_true", help="write admitted model answers back as rules")
    run.set_defaults(func=_run)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
