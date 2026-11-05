"""`python -m iladub.route run <pdf> -o <out.ttl> [--learn]`, `proposals <out.ttl>...`,
`admit <label> <name> <anchor> --owner <who> --from <out.ttl>...`, `refuse <label> --owner <who> --from <out.ttl>...`.

PROCEDURAL — argument parsing and file IO; every decision is the router's (router.py). The PDF's path
is opened here and goes no further: `route` receives the bytes. The rules file is written only under
`--learn`.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from rdflib import Graph, URIRef

from iladub.route.admit import TYPES_PATH, admit, admitted_types, proposals, refuse
from iladub.route.proposers import default_proposers
from iladub.route.router import route
from iladub.route.rules import RULES_PATH

_RULES_HEADER = ("# Written-back router rules: hashed cues only, never line text (src/iladub/route/rules.py).\n"
                 "# Rules are appended by write_back_*; each is a route:BoundaryRule or route:DoctypeRule.\n")


def _run(args: argparse.Namespace) -> int:
    rules = Graph().parse(RULES_PATH, format="turtle")
    out = route(Path(args.pdf).read_bytes(), learn=args.learn, proposers=default_proposers(),
                rules=rules, admitted=admitted_types(TYPES_PATH))
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    out.serialize(destination=target, format="turtle", encoding="utf-8")
    if args.learn:
        RULES_PATH.write_text(_RULES_HEADER + rules.serialize(format="turtle"), encoding="utf-8")
    return 0


def _proposals(args: argparse.Namespace) -> int:
    for label, count in proposals([Path(p) for p in args.outputs], TYPES_PATH):
        print(f"{count}\t{label}")
    return 0


def _admit(args: argparse.Namespace) -> int:
    admit(args.label, args.name, URIRef(args.anchor), args.owner, TYPES_PATH,
          proposed_in=[Path(p) for p in args.sources], rationale=args.rationale)
    return 0


def _refuse(args: argparse.Namespace) -> int:
    refuse(args.label, args.owner, TYPES_PATH, proposed_in=[Path(p) for p in args.sources],
           rationale=args.rationale)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m iladub.route")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="split one PDF into documents and write the traced graph")
    run.add_argument("pdf")
    run.add_argument("-o", "--output", required=True)
    run.add_argument("--learn", action="store_true", help="write admitted model answers back as rules")
    run.set_defaults(func=_run)
    lst = commands.add_parser("proposals", help="list distinct proposed type labels with counts")
    lst.add_argument("outputs", nargs="+")
    lst.set_defaults(func=_proposals)
    for name, func in (("admit", _admit), ("refuse", _refuse)):
        cmd = commands.add_parser(name, help=f"the owner {name}s a proposed document type")
        cmd.add_argument("label")
        if name == "admit":
            cmd.add_argument("name", help="the class's local name")
            cmd.add_argument("anchor", help="a gist or FIBO IRI")
        cmd.add_argument("--owner", required=True)
        cmd.add_argument("--from", dest="sources", nargs="+", required=True, help="router outputs that proposed it")
        cmd.add_argument("--rationale", required=True, help="why: recorded as dec:rationale")
        cmd.set_defaults(func=func)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
