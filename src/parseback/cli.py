"""The command line: `parseback derive` and `parseback check`."""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Any, TextIO


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="parseback",
        description="Derive and check the response_template of a model from its chat template.",
    )
    parser.add_argument("--version", action="version", version=f"parseback {version('parseback')}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    source = argparse.ArgumentParser(add_help=False)
    source.add_argument("model", help="a model id on the Hugging Face Hub, a model directory or a .jinja file")
    source.add_argument("--revision", help="branch, tag or commit of the model on the Hub")

    derive = commands.add_parser(
        "derive",
        parents=[source],
        help="work out the response_template of a model",
        description="Print the response_template on standard output and the proof on standard error. "
        "Exits with 1 if a probe fails, and with 2 if no template can be derived.",
    )
    derive.add_argument(
        "--save",
        metavar="DIR",
        help="also write it to the tokenizer_config.json in DIR; if DIR is new, copy the tokenizer there first",
    )
    check = commands.add_parser(
        "check",
        parents=[source],
        help="prove the response_template that a model has",
        description="Exits with 1 if a probe fails, and with 2 if there is nothing to check.",
    )
    check.add_argument("--template", metavar="FILE", help="check the response_template in this JSON file instead")
    check.add_argument("--json", action="store_true", help="print the probe outcomes as one JSON object")
    return parser


def _read_json(file: str) -> Any:
    try:
        return json.loads(Path(file).read_bytes())  # finds out the encoding, which in PowerShell may be UTF-16
    except ValueError as error:
        raise ValueError(f"{file} is not valid JSON: {error}") from error


def _show(text: object, file: TextIO | None = None) -> None:
    """Print `text`, which may come from a stranger, without the codes that would rewrite the terminal."""
    print("".join(c if c.isprintable() or c == "\n" else json.dumps(c)[1:-1] for c in str(text)), file=file)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    # Keep the libraries quiet: no warning that PyTorch is missing, no advice on tokens, no progress bars.
    for variable in ("TRANSFORMERS_VERBOSITY", "HF_HUB_VERBOSITY"):
        os.environ.setdefault(variable, "error")
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows writes files in an encoding that lacks many symbols
    from .api import check, derive

    try:
        if arguments.command == "derive":
            derivation = derive(arguments.model, revision=arguments.revision)
            report = derivation.report
            _show(json.dumps(derivation.response_template, indent=2, ensure_ascii=False))
            _show(report, sys.stderr)
            if "tool_calls" not in derivation.response_template["fields"]:
                note = "the chat template does not print tool calls, so this response_template does not read them"
                print(f"\nNote: {note}.", file=sys.stderr)
            if arguments.save:
                print(f"\nSaved to {derivation.save(arguments.save)}", file=sys.stderr)
        else:
            template = _read_json(arguments.template) if arguments.template else None
            report = check(arguments.model, template, revision=arguments.revision)
            if arguments.json:
                # The detail can contain arbitrary template text; leave ASCII escaping on.
                _show(
                    json.dumps(
                        {
                            "ok": report.ok,
                            "outcomes": [
                                {"probe": outcome.probe, "status": outcome.status, "detail": outcome.detail}
                                for outcome in report.outcomes
                            ],
                        },
                        ensure_ascii=True,
                    )
                )
            else:
                _show(report)
    except (LookupError, OSError, ValueError) as error:
        # It may quote a stranger, so keep it in one line: another one could look like the summary of a report.
        _show("parseback: " + " ".join(str(error).split()), sys.stderr)
        return 2
    return 0 if report.ok else 1
