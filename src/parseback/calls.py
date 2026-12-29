"""Work out how a chat template writes tool calls, and which field of a `response_template` reads them.

There is one function per family of formats:

- `_json_calls`: `{"name": ..., "arguments": {...}}`, one by one or in a list
- `_named_calls`: the name first, then the arguments, which may be written in any of the ways below
- `_tagged_calls`: every argument in tags of its own, as in `<parameter=city>Paris</parameter>`
- `_python_calls`: Python calls in a list or one per line
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .layout import Layout, Underivable
from .probe import (
    CALL_A,
    CALL_B,
    CALL_N,
    ID,
    KEY_1,
    KEY_2,
    KEY_3,
    KEY_N,
    NAME_A,
    NAME_B,
    NAMED_ID,
    NUMBER,
    VALUE_1,
    VALUE_2,
    VALUE_3,
    Dialect,
)
from .text import (
    SPACE,
    TAG,
    after,
    before,
    between,
    common_end,
    common_start,
    cut,
    delimiters,
    escape,
    one_or_many,
    pattern,
    stop,
    tokens,
    unique,
    word,
)

Field = dict[str, Any]
Say = Callable[..., "str | None"]
"""Renders a reply that makes the given calls, or returns None if the template does not print them."""


@dataclass(frozen=True)
class Surroundings:
    """The text around the calls: what opens and closes each one, and what belongs to none."""

    opener: str
    closers: list[str]
    gap: str
    others: list[str]


def read_calls(say: Say, layout: Layout, dialect: Dialect, content: Field) -> tuple[Field, list[str]]:
    """The tool calls and their outer delimiters. Line-separated calls also need a start for content."""
    one, two = say(CALL_A), say(CALL_A, CALL_B)
    if one is None:
        raise Underivable("the template does not print tool calls")
    blob = _find_json(one, NAME_A, KEY_1, VALUE_1, KEY_2, VALUE_2)
    if blob:
        return _json_calls(one, two, blob, layout)
    if _find_json(one, KEY_1, VALUE_1, KEY_2, VALUE_2):
        return _named_calls(one, two, layout, dialect, _find_json, {"content": "json"})
    try:
        lead, equals = after(before(one, KEY_1), NAME_A), between(one, KEY_1, VALUE_1)
        separator, trail = between(one, VALUE_1, KEY_2), after(one, VALUE_2)
    except ValueError:
        raise Underivable("the template does not print every argument after the name of the tool") from None
    if lead.strip() == "(" and equals.strip().startswith("="):
        return _python_calls(one, two, layout, content)
    if lead.rstrip().endswith("{") and equals.strip().startswith(":"):
        return _named_calls(one, two, layout, dialect, _find_braces, _lax_json(equals.strip(), separator.strip()))
    return _tagged_calls(say, one, two, layout, dialect, (lead, equals, separator, trail))


# --- what surrounds the calls -----------------------------------------------------------------------


def _surroundings(layout: Layout, head: str, tail: str, gap: str | None, last_tail: str) -> Surroundings:
    """Split what comes before a call, after it, between two calls (if known) and after the second one."""
    if gap is None:
        return Surroundings(head, unique([cut(tail, layout.stops).strip()]), "", [])
    opener = common_end(head, gap)
    gap = gap[: len(gap) - len(opener)]
    closer = common_start(gap, last_tail)
    last_tail = cut(last_tail.removeprefix(closer), layout.stops)
    others = [head[: len(head) - len(opener)], cut(tail.removeprefix(closer), layout.stops), last_tail]
    closers = [closer.strip()]
    if not closer.strip() and TAG.search(gap):
        # The last call ends differently from the others.
        closers = [gap.strip().removesuffix(layout.anchors[0].strip()).strip(), last_tail.strip()]
        others = others[:1]
    return Surroundings(opener, unique(closers), gap.strip(), [tag for text in others for tag in delimiters(text)])


def _closing(around: Surroundings, layout: Layout, next_call: str) -> Field:
    """How a call ends: at its closer if it has one, else at the next call or at the end of the turn."""
    if around.closers:
        return {"close": one_or_many(around.closers)}
    ends = [*around.others, *layout.stops]
    if not next_call:
        return {"close": one_or_many(ends)} if ends else {}
    return {"close_pattern": "|".join([next_call, *map(escape, ends)])}


def _function(name: str, arguments: str) -> Field:
    return {"type": "function", "function": {"name": name, "arguments": arguments}}


# --- {"name": ..., "arguments": {...}} --------------------------------------------------------------


def _find_json(text: str, *marks: str) -> tuple[int, int, Any] | None:
    """The outermost JSON value that contains every mark: where it starts and ends, and the value."""
    decoder = json.JSONDecoder()
    for bracket in re.finditer(r"[\[{]", text):
        start = bracket.start()
        try:
            value, end = decoder.raw_decode(text, start)
        except ValueError:
            continue
        if all(mark in text[start:end] for mark in marks):
            return start, end, value
    return None


def _path_to(value: Any, target: Any) -> list[str] | None:
    if value == target:
        return []
    for key, child in value.items() if isinstance(value, dict) else ():
        path = _path_to(child, target)
        if path is not None:
            return [key, *path]
    return None


def _json_calls(one: str, two: str | None, blob: tuple[int, int, Any], layout: Layout) -> tuple[Field, list[str]]:
    start, end, value = blob
    is_list = isinstance(value, list)
    call = value[0] if is_list else value
    name, arguments = _path_to(call, NAME_A), _path_to(call, CALL_A[1])
    if name is None or arguments is None:
        raise Underivable("the name of the tool is a JSON key, or its arguments are not a plain object")
    gap, last_tail = None, ""
    if two and not is_list:
        first, second = _find_json(two, NAME_A, VALUE_2), _find_json(two, NAME_B, VALUE_3)
        if first and second and first[1] <= second[0]:
            gap, last_tail = two[first[1] : second[0]], two[second[1] :]
    around = _surroundings(layout, one[:start], one[end:], gap, last_tail)
    first_key = rf"\{{{SPACE}{escape(json.dumps(next(iter(call))))}{SPACE}:"
    opener = around.opener.strip()
    if opener:
        opening, next_call = {"open": opener}, rf"(?={pattern(opener)})"
    else:
        bracket = rf"\[{SPACE}" if is_list else ""
        opening = {"open_pattern": f"(?={bracket}{first_key})"}
        separator = f"{escape(around.gap)}{SPACE}" if around.gap else ""
        next_call = rf"(?<=\}}){SPACE}{separator}(?={first_key})"
    root = "" if is_list else "content."
    return {
        **opening,
        **_closing(around, layout, next_call if gap is not None else ""),
        "content": "json",
        "transform": _function(f"{{{root}{'.'.join(name)}}}", f"{{{root}{'.'.join(arguments)}}}"),
        ("transform_each" if is_list else "repeats"): True,
    }, around.others


# --- the name first, then the arguments -------------------------------------------------------------


def _named_calls(
    one: str, two: str | None, layout: Layout, dialect: Dialect, find: Callable[..., Any], content: Field
) -> tuple[Field, list[str]]:
    """`find` locates the arguments that contain the given marks, and `content` says how to parse them."""

    def locate(text: str, name: str, *marks: str) -> tuple[int, int, int]:
        start, end = find(text, *marks)[:2]
        return text.rindex(name, 0, start), start, end

    at, start, end = locate(one, NAME_A, KEY_1, VALUE_1, KEY_2, VALUE_2)
    glue = other_glue = one[at + len(NAME_A) : start]
    gap, last_tail = None, ""
    if two:
        at_b, start_b, end_b = locate(two, NAME_B, KEY_3, VALUE_3)
        gap = two[locate(two, NAME_A, KEY_1, VALUE_1, KEY_2, VALUE_2)[2] : at_b]
        other_glue, last_tail = two[at_b + len(NAME_B) : start_b], two[end_b:]
    around = _surroundings(layout, one[:at], one[end:], gap, last_tail)
    header = f"{around.opener}{NAME_A}{glue}"
    if re.search(rf"({ID}|{NAME_A})\s*({ID}|{NAME_A}|\d)|\d\s*{ID}", header):
        raise Underivable("nothing in the text tells where the name of the tool ends and its id or number starts")
    lead, trail = _with_id(around.opener.lstrip()), _with_id(glue.rstrip(), other_glue.rstrip())
    tags = TAG.findall(glue)
    if layout.openers and tags and "(?P<id>" not in trail:
        # Every field has an opener here, so whatever is outside of them is skipped. Then the rest of the header
        # may come in another order or say more, which the Harmony format allows and its models do. It is not the
        # shorter `.{0,100}?`, because `regex` ignores that limit when it searches for partial matches.
        closer = escape(tags[-1])
        trail = rf"(?=[\s{re.escape(trail.lstrip()[:1])}])(?:(?!{closer}).){{0,100}}{closer}"
    opening = f"{lead}(?P<name>{word(one[at + len(NAME_A) :])}){trail}"
    if dialect.call_id == NAMED_ID:
        # The id is the only place that holds the name, so the next prompt needs it back.
        opening = re.sub(r"functions\\\.\(\?P<name>[^)]*\):\\d\{1,9\}", r"(?P<id>\g<0>)", opening)
    closing = _closing(around, layout, rf"(?={_with_id(around.opener.strip())})" if around.opener.strip() else "")
    if content["content"] == "xml-inline" and len(around.closers) == 1:
        closing = {"close": delimiters(around.closers[0])[-1]}  # nothing after the arguments matters
    transform = _function("{name}", "{content}")
    if "(?P<id>" in opening:
        transform = {"id": "{id}", **transform}
    return {
        "open_pattern": opening,
        **closing,
        **content,
        "transform": transform,
        "repeats": True,
    }, around.others


def _with_id(text: str, other: str | None = None) -> str:
    """A regex for text next to a name, where a call id or a call number may change."""
    left, right = (re.findall(rf"{ID}|\d+|\s+|.", side) for side in (text, text if other is None else other))
    parts = []
    for i, (a, b) in enumerate(zip(left, right, strict=False)):
        if a == ID:
            parts.append(f"(?P<id>{word(''.join(left[i + 1 :]))})")
        elif a == b:
            parts.append(pattern(a))
        elif a.isdigit() and b.isdigit():
            parts.append(r"\d{1,9}")
        else:
            break
    if len(parts) != len(left) or len(left) != len(right):
        raise Underivable("the text between the name and the arguments changes from call to call")
    return "".join(parts)


# --- {city:<|"|>Paris<|"|>} -------------------------------------------------------------------------


def _find_braces(text: str, key: str, *marks: str) -> tuple[int, int]:
    return text.rindex("{", 0, text.index(key)), text.index("}", text.index(marks[-1])) + 1


def _lax_json(equals: str, separator: str) -> Field:
    """JSON without quotes around its keys, and maybe with other quotes around its strings."""
    options: Field = {"unquoted_keys": True}
    if equals != ':"':
        quotes = [equals[1:].strip(), separator.removesuffix(",").strip()]
        if not all(quotes):
            raise Underivable("the arguments are text without quotes")
        options["string_delims"] = [quotes]
    return {"content": "json", "content_args": options}


# --- <parameter=city>Paris</parameter> --------------------------------------------------------------


def _tagged_calls(
    say: Say, one: str, two: str | None, layout: Layout, dialect: Dialect, parts: tuple[str, str, str, str]
) -> tuple[Field, list[str]]:
    """`parts` is the text before the first key, before its value, between arguments and after the last value."""
    lead, equals, separator, trail = parts
    any_key = "zqkey"
    opener = common_end(lead, separator).lstrip()
    gap = separator.replace(KEY_1, any_key)
    closer = common_start(gap[: len(gap) - len(opener)], trail.replace(KEY_2, any_key)).rstrip()
    if not opener or not closer or not stop(equals):
        raise Underivable("the arguments are not delimited by tags")

    def find(text: str, *marks: str) -> tuple[int, int]:
        last = closer.replace(any_key, marks[-2])
        return text.rindex(opener, 0, text.index(marks[0])), text.index(last, text.index(marks[-1])) + len(last)

    middle = _value_tag(say, equals)
    quote, unquote = _quoting(say, equals, separator)
    lead_line, trail_line = (r"\n?" if line else "" for line in (equals.endswith("\n"), closer.startswith("\n")))
    key = rf"(?P<key>[^\n{stop(equals)}]{{1,256}})"
    end = escape(closer.lstrip()).replace(any_key, "(?P=key)")
    # Models forget to close a value. Then it ends where the next argument starts, or where the arguments end.
    outer = TAG.search(cut(after(trail, closer.replace(any_key, KEY_2)), layout.stops))
    end = "|".join([end, *(f"(?={escape(mark)})" for mark in (opener, outer[0] if outer else "") if mark)])
    tag_pattern = f"{escape(opener)}{key}{middle}{lead_line}{quote}(?P<value>.*?){unquote}{trail_line}(?:{end})"
    content = {"content": "xml-inline", "content_args": {"tag_pattern": tag_pattern}}
    return _named_calls(one, two, layout, dialect, find, content)


def _value_tag(say: Say, equals: str) -> str:
    """A regex for what sits between a key and its value.

    It may tell the type of the value, as in `<parameter name="days" string="false">`. That goes unused, because
    not every engine can read it: values stay text until the parser gives them the type that their tool declares.
    """
    numeric = say(CALL_N)
    other = between(numeric, KEY_N, str(NUMBER)) if numeric and str(NUMBER) in numeric else equals
    left, right = tokens(equals.removesuffix("\n")), tokens(other.removesuffix("\n"))
    parts = [
        pattern(a) if a == b else r"\w{1,64}" if re.fullmatch(r"\w+", a + b) else None
        for a, b in zip(left, right, strict=False)
    ]
    if len(left) != len(right) or None in parts:
        raise Underivable("the tags around a value depend on its type")
    return "".join(filter(None, parts))


def _quoting(say: Say, equals: str, separator: str) -> tuple[str, str]:
    """Regexes for what some templates put around a value that holds markup, as in <![CDATA[...]]>."""
    markup = f"<{VALUE_1}>&"
    text = say((NAME_A, {KEY_1: markup, KEY_2: VALUE_2}))
    if text and markup in text:
        quote, unquote = between(text, KEY_1, markup), between(text, markup, KEY_2)
        if quote != equals and quote.startswith(equals) and unquote.endswith(separator):
            return f"(?:{escape(quote[len(equals) :])})?", f"(?:{escape(unquote[: -len(separator)])})?"
    return "", ""


# --- [get_weather(city="Paris")] --------------------------------------------------------------------


def _python_calls(one: str, two: str | None, layout: Layout, content: Field) -> tuple[Field, list[str]]:
    start = one.index(NAME_A) - 1
    end = one.index(")", one.index(VALUE_2)) + 2
    if start < 0 or one[start] != "[" or one[end - 1 : end] != "]":
        calls, opener = _python_lines(one, two, layout)
        # Stay in content until the opening tag. Otherwise "f(x)\ng(y)" in prose starts a call at g.
        content["open_pattern"] = r"\A"
        return calls, [opener]
    around = _surroundings(layout, one[:start], one[end:], None, "")
    opener = around.opener.strip()
    return {
        **({"open": opener} if opener else {"open_pattern": r"(?=\[[A-Za-z_][\w.-]{0,255}\()"}),
        **_closing(around, layout, ""),
        "content": "python-call-list",
        "transform": _function("{name}", "{arguments}"),
        "transform_each": True,
    }, around.others


def _python_lines(one: str, two: str | None, layout: Layout) -> tuple[Field, str]:
    """One pair of tags around the calls, with a newline between them."""
    first = f'{NAME_A}({KEY_1}="{VALUE_1}", {KEY_2}="{VALUE_2}")'
    second = f'{NAME_B}({KEY_3}="{VALUE_3}")'
    opener, _, closer = cut(one, layout.stops).strip().partition(first)
    if (
        layout.openers
        or layout.reasoning
        or not TAG.fullmatch(opener)
        or not TAG.fullmatch(closer)
        or not two
        or cut(two, layout.stops).strip() != f"{opener}{first}\n{second}{closer}"
    ):
        raise Underivable("the calls are written as Python code, but not inside a list or one per line in tags")

    # Read a whole JSON string at once. Even inside a list, the comma in "a, b=1" belongs to the string.
    value = r'(?:[^"]|"(?:[^"\\]|\\.)*")*?'
    key = r"\w{1,256}"
    return {
        "open_pattern": rf"(?:(?<={escape(opener)})|(?<=\))\n)(?P<name>[^\s(<>]{{1,256}})\(",
        "close_pattern": rf"\)(?:{escape(closer)}|(?=\n))",
        "content": "xml-inline",
        "content_args": {
            "tag_pattern": rf"(?P<key>{key})=(?P<value>{value})(?=, {key}=|$)",
            "value_parser": {"name": "json"},
        },
        "transform": _function("{name}", "{content}"),
        "repeats": True,
    }, opener
