"""Command line: fetch, clean, quality, figures, forecast, report."""

from __future__ import annotations

import argparse
import sys

from . import clean, fetch, forecast, quality, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pipeline", description=__doc__)
    parser.add_argument("command", choices=["fetch", "clean", "quality", "figures", "forecast", "report", "verify"])
    args = parser.parse_args(argv)

    if args.command == "fetch":
        fetch.fetch_all()
    elif args.command == "clean":
        clean.clean_all()
    elif args.command == "quality":
        quality.build_report()
    elif args.command == "figures":
        from .figures import build_all
        build_all()
    elif args.command == "forecast":
        forecast.run()
    elif args.command == "report":
        report.run()
    elif args.command == "verify":
        problems = fetch.verify_manifest()
        for problem in problems:
            print(problem)
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
