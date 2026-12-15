"""CLI for dev-template-engine."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import render


def build_parser():
    p = argparse.ArgumentParser(
        prog="dev-template-engine", description="Render a mini-Jinja template with a JSON context."
    )
    p.add_argument("template", type=Path)
    p.add_argument("--context", type=Path, default=None, help="JSON context file")
    p.add_argument("--escape-html", action="store_true")
    p.add_argument("--output", "-o", type=Path)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        template = args.template.read_text(encoding="utf-8")
        context = json.loads(args.context.read_text(encoding="utf-8")) if args.context else {}
        output = render(template, context, escape_html=args.escape_html)
        if args.output:
            args.output.write_text(output, encoding="utf-8")
            print(f"wrote {len(output)} chars")
        else:
            sys.stdout.write(output)
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
