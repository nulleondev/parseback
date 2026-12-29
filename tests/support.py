"""What the tests share: the formats in `formats/`, and a way to build small chat templates."""

import re
from pathlib import Path

import pytest
import transformers

from parseback import ChatFormat

FORMATS = Path(__file__).with_name("formats")
HAS_PYTHON_CALLS = tuple(map(int, transformers.__version__.split(".")[:2])) >= (5, 24)
# What the parser of Transformers cannot read yet, whatever the template says: huggingface/transformers#51763.
UNREADABLE = {"braces": {"keys with symbols"}}

every_format = pytest.mark.parametrize(
    "path",
    [
        pytest.param(
            path,
            id=path.stem,
            marks=pytest.mark.skipif(
                path.stem == "python" and not HAS_PYTHON_CALLS,
                reason="Transformers cannot parse Python calls before 5.24",
            ),
        )
        for path in sorted(FORMATS.glob("*.jinja"))
    ],
)


def endless(response_template):
    """The patterns where something other than a value in tags may repeat without a limit."""
    patterns = []
    for field in response_template["fields"].values():
        patterns += [field.get("open_pattern", ""), field.get("close_pattern", "")]
        tag = field.get("content_args", {}).get("tag_pattern", "")
        for value in ("(?P<value>.*?)", r'(?P<value>(?:[^"]|"(?:[^"\\]|\\.)*")*?)'):
            tag = tag.replace(value, "")
        patterns.append(tag)
    return [pattern for pattern in patterns if re.search(r"(?<!\\)([*+]|\{\d+,\})", pattern)]


JSON_CALL = '<call>{"name": "{{ f.name }}", "arguments": {{ f.arguments | tojson }}}</call>'


def chatml(call="", *, reasoning="", content="{{ message.content }}", end="<|im_end|>\n", prompt=""):
    """A plain chat template, with Jinja for every part of an assistant message and for the end of the prompt.

    In `call`, the function is `f`.
    """
    return ChatFormat(
        "{% for message in messages %}<|im_start|>{{ message.role }}\n"
        "{% if message.role == 'assistant' %}" + reasoning + content + "{% else %}{{ message.content }}{% endif %}"
        "{% for call in message.tool_calls or [] %}{% set f = call.function %}"
        + call
        + "{% endfor %}"
        + end
        + "{% endfor %}"
        "{% if add_generation_prompt %}<|im_start|>assistant\n" + prompt + "{% endif %}"
    )
