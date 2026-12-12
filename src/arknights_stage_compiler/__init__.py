import argparse
import os
import sys
from pathlib import Path

from arknights_stage_compiler.compiler import Compiler, summary

DEFAULT_SOURCE_ROOT = Path(__file__).resolve().parent / "source" / "ArknightsGameData"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arknights-stage-compiler",
        description="Compile local Arknights game data into Tactical Hub JSON.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    compile_parser = subparsers.add_parser(
        "compile",
        help="Compile all eligible stages or one stage.",
    )
    compile_parser.add_argument(
        "--source",
        type=Path,
        default=Path(
            os.environ.get(
                "ARKNIGHTS_GAME_DATA",
                str(DEFAULT_SOURCE_ROOT),
            )
        ),
        help="Kengxxiao/ArknightsGameData checkout root.",
    )
    compile_parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            os.environ.get(
                "ARKNIGHTS_STAGE_OUTPUT",
                "output",
            )
        ),
        help="Output directory.",
    )
    compile_parser.add_argument(
        "--stage",
        dest="stage_id",
        help="Compile only this stage ID.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "compile":
        try:
            manifest = Compiler(
                source_root=args.source,
                output_root=args.output,
            ).compile(args.stage_id)
        except (FileNotFoundError, TypeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

        counts = summary(manifest)
        print(
            f"considered={counts['considered']} "
            f"compiled={counts['compiled']} "
            f"partial={counts['partial']} "
            f"unsupported={counts['unsupported']} "
            f"skipped={counts['skipped']} "
            f"failed={counts['failed']} "
            f"output={args.output}"
        )
        for stage in manifest.stages:
            if stage.status in {"partial", "unsupported", "failed", "skipped"}:
                reason = "; ".join(stage.diagnostics or [])
                print(f"{stage.stage_id}: {stage.status}: {reason}", file=sys.stderr)
        return 1 if counts["failed"] or counts["unsupported"] else 0

    parser.print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
