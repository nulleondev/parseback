"""Models get stuck and repeat themselves. Reading that must not take long: engines parse on the server."""

import json
import time
from contextlib import suppress

import regex  # which the parser uses too
from support import endless, every_format
from transformers.utils.chat_parsing import ResponseParser

from parseback import load
from parseback.infer import find_dialect
from parseback.probe import Dialect
from parseback.prove import PARIS, TOOLS, _Prover
from parseback.text import tokens

LENGTH, PIECE, SECONDS = 6_000, 6, 1.0  # of each reply, of what an engine feeds at a time, and allowed per reply
HELD = 500  # characters at the end of a reply that may be the start of a delimiter


def loops(reply):
    """`reply` cut at every token, and from there on the last tokens, or whitespace, over and over."""
    parts = tokens(reply)
    for end in range(1, len(parts) + 1):
        for stuck in {" ", "\n", *("".join(parts[max(0, end - size) : end]) for size in (1, 2, 4, 12))}:
            yield "".join(parts[:end]) + stuck * (LENGTH // len(stuck))


def turn(path):
    """The expected template of a format, a prompt, and a reply to it with a call, if the format has calls."""
    chat, template = load(path), json.loads(path.with_suffix(".json").read_text("utf-8"))
    dialect = find_dialect(chat)
    message = (dialect or Dialect()).message(calls=[PARIS] if dialect else [], content="" if dialect else "Hi")
    prover = _Prover(chat, template, dialect or Dialect(), {})
    return template, *prover.turn([{"role": "user", "content": "Hi"}], message)


@every_format
def test_only_values_are_endless(path):
    assert not endless(json.loads(path.with_suffix(".json").read_text("utf-8")))


@every_format
def test_text_is_not_held_back(path):
    """The parser keeps what may still become a delimiter, and searches it again whenever more text comes."""
    template, _, reply = turn(path)
    fields = template["fields"].values()
    for pattern in filter(None, (field.get(key) for field in fields for key in ("open_pattern", "close_pattern"))):
        delimiter = regex.compile(pattern, regex.DOTALL)
        for text in loops(reply):
            start = 0
            while match := delimiter.search(text, start, partial=True):
                if match.partial:
                    break
                start = max(match.end(), start + 1)
            # An anchor such as \A cannot even partly match after the start.
            held = len(text) - match.start() if match else 0
            assert held < HELD, f"{pattern} holds {held} characters of {text[:120]!r}..."


@every_format
def test_stuck_model(path):
    template, prompt, reply = turn(path)
    for text in loops(reply):
        parser = ResponseParser(template, prefix=prompt, tools=TOOLS)
        deadline = time.process_time() + SECONDS
        with suppress(ValueError, RecursionError):  # a call that is not valid JSON, or is nested too deep
            for start in range(0, len(text), PIECE):
                parser.feed(text[start : start + PIECE])
                assert time.process_time() < deadline, f"stuck after {start} characters of {text[:120]!r}..."
            parser.finalize()  # which reads the arguments of a call that was not closed
        assert time.process_time() < deadline, f"stuck at the end of {text[:120]!r}..."
