"""Put a `response_template` together from what the chat template prints."""

from __future__ import annotations

import re
from typing import Any

from .calls import Field, Say, read_calls
from .chat import ChatFormat, RenderError
from .layout import Layout, after_user, read_layout
from .probe import CALL_A, DIALECTS, ID, KEY_1, RESULT, TOOLS, USER, Call, Dialect
from .text import one_or_many, unique

# In the Harmony format, what a model says before it calls a tool has a channel of its own, which chat templates
# never print. See https://github.com/openai/harmony/blob/main/docs/format.md
PREAMBLES = {"<|channel|>final<|message|>": "<|channel|>commentary<|message|>"}


def find_dialect(chat: ChatFormat, **variables: Any) -> Dialect | None:
    """The first way of passing a tool call that makes the template print all of it."""
    for dialect in DIALECTS:
        text = _say(chat, dialect, **variables)(CALL_A)
        if text is None or f"{{'{KEY_1}'" in text or f'\\"{KEY_1}' in text:
            continue  # refused, or printed as a Python dict or as JSON inside JSON
        return dialect
    return None


def _say(chat: ChatFormat, dialect: Dialect, layout: Layout | None = None, **variables: Any) -> Say:
    def say(*calls: Call) -> str | None:
        message = dialect.message(calls=calls)
        conversation = [{"role": "user", "content": USER}, message]
        try:
            if dialect.needs_result:
                text = chat.render([*conversation, dialect.result(message)], TOOLS, **variables)
                text = text.partition(RESULT)[0]
            else:
                text = chat.render(conversation, TOOLS, **variables)
        except RenderError:
            return None
        text = after_user(text)
        if not all(mark in text for name, arguments in calls for mark in (name, *arguments)):
            return None
        text = re.sub(rf"{ID}[a-z]", ID, text)
        if layout is None:
            return text
        anchor = layout.anchors[0]
        text = text[text.index(anchor) + len(anchor) :] if anchor in text else text
        if layout.reasoning:
            opener, closer = map(re.escape, layout.reasoning)
            text = re.sub(rf"^\s*(?:{opener})?\s*{closer}", "", text)
        return text.lstrip()

    return say


def _reasoning_key(template: str) -> str:
    """The key that the chat template reads the reasoning from."""
    reads_thinking = re.search(r"""\.thinking\b|\[["']thinking["']\]|["']thinking["'] in""", template)
    return "thinking" if reads_thinking and "reasoning_content" not in template else "reasoning_content"


def infer(chat: ChatFormat, dialect: Dialect | None, **variables: Any) -> dict[str, Any]:
    """The `response_template` of `chat`. Without a dialect, tool calls are left out."""
    layout = read_layout(chat, dialect or Dialect(), **variables)
    fields: dict[str, Field] = {}
    if layout.reasoning:
        opener, closer = layout.reasoning
        fields[_reasoning_key(chat.template)] = {"open": opener, "close": closer, "content": "text"}
    openers = unique([*layout.openers, *(PREAMBLES.get(opener, "") for opener in layout.openers)])
    content: Field = {"open": one_or_many(openers)} if openers else {}
    fields["content"] = content
    closers = [*layout.stops, *layout.closers]
    if dialect:
        say = _say(chat, dialect, layout, **variables)
        fields["tool_calls"], others = read_calls(say, layout, dialect, content)
        # When the template has no tag for content, the tags around the calls can close it.
        closers += others if not openers else []
    if closers := unique(closers):
        content["close"] = one_or_many(closers)
    content.update({"content": "text", "repeats": True, "join": ""})
    return {"defaults": {"role": "assistant"}, "start_anchor": one_or_many(layout.anchors), "fields": fields}
