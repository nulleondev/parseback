"""One chat template per way of writing calls, next to the `response_template` it must lead to."""

import json

import pytest
from support import FORMATS, HAS_PYTHON_CALLS, UNREADABLE, chatml, endless, every_format
from transformers.utils.chat_parsing import ResponseParser

from parseback import ChatFormat, Underivable, derive
from parseback.prove import PROBES

WITH_REASONING = {probe.name for probe in PROBES if probe.reasoning}
WITH_CALLS = {probe.name for probe in PROBES if probe.calls}

# What a format has no way to print. Everything else must come back as it was.
UNPRINTABLE = {
    "hidden_reasoning": WITH_CALLS | {"content after a tool result"},
    "json_bare": WITH_REASONING,
    "json_list": WITH_REASONING | {"content and a call"},
    "python": WITH_REASONING,
    "python_lines": WITH_REASONING,
    "tags_named": WITH_REASONING,
}


@every_format
def test_format(path):
    derivation = derive(path)

    assert derivation.response_template == json.loads(path.with_suffix(".json").read_text("utf-8"))
    expected = dict.fromkeys((probe.name for probe in PROBES), "pass")
    expected |= dict.fromkeys(UNPRINTABLE.get(path.stem, ()), "skip")
    expected |= dict.fromkeys(UNREADABLE.get(path.stem, ()), "fail")
    assert {outcome.probe: outcome.status for outcome in derivation.report.outcomes} == expected


@every_format
def test_engines_can_serve_it(path):
    """vLLM and SGLang carry their own copy of the parser, and accept less than Transformers does.

    These are their limits in December 2026.
    """
    if path.stem == "python":
        pytest.skip("neither engine has the python-call-list parser")
    template = json.loads(path.with_suffix(".json").read_text("utf-8"))
    texts = {name: field for name, field in template["fields"].items() if name != "tool_calls"}
    assert template["defaults"] == {"role": "assistant"}
    assert set(texts) <= {"reasoning_content", "thinking", "content"}
    assert all(field["content"] == "text" and "transform" not in field for field in texts.values())
    assert all(field.get("join", "") == "" for field in texts.values())
    if calls := template["fields"].get("tool_calls"):
        assert calls["content"] in {"json", "xml-inline"}
        args = calls.get("content_args", {})
        assert set(args) <= {"tag_pattern", "unquoted_keys", "string_delims", "value_parser"}
        if "value_parser" in args:
            assert calls["content"] == "xml-inline"
            assert args["value_parser"] == {"name": "json"}
        assert "open" in calls or "open_pattern" in calls


def test_python_lines_need_a_newline_between_calls():
    template = (FORMATS / "python_lines.jinja").read_text("utf-8")
    with pytest.raises(Underivable, match="one per line"):
        derive(ChatFormat(template.replace(r"'\n' if not loop.first", "', ' if not loop.first")))


def test_python_lines_outside_the_tags_stay_in_the_message():
    template = derive(FORMATS / "python_lines.jinja").response_template
    parser = ResponseParser(template, prefix="<|im_start|>assistant\n")
    content = "Examples:\nf(x)\ng(y)"
    for char in content + "<functions>ping()</functions><|im_end|>":
        parser.feed(char)
    message = parser.finalize()[0]
    assert message["content"] == content
    assert [call["function"]["name"] for call in message["tool_calls"]] == ["ping"]


def test_python_lines_keep_argument_separators_inside_strings():
    template = derive(FORMATS / "python_lines.jinja").response_template
    parser = ResponseParser(template, prefix="<|im_start|>assistant\n")
    reply = (
        r'<functions>find(tags=["a, b=1"], options={"nested": ["say \"hi\", c=2"]}, count=3)'
        "\nping()</functions><|im_end|>"
    )
    for char in reply:
        parser.feed(char)
    calls = parser.finalize()[0]["tool_calls"]
    assert [call["function"] for call in calls] == [
        {"name": "find", "arguments": {"tags": ["a, b=1"], "options": {"nested": ['say "hi", c=2']}, "count": 3}},
        {"name": "ping", "arguments": {}},
    ]


def test_values_that_the_model_forgets_to_close():
    template = json.loads((FORMATS / "tags_named.json").read_text("utf-8"))
    reply = """<tool_call>
<function=get_weather>
<parameter=city>
Paris
<parameter=days>
3
</function>
</tool_call><|im_end|>"""
    parser = ResponseParser(template, prefix="<|im_start|>assistant\n")
    parser.feed(reply)
    assert parser.finalize()[0]["tool_calls"][0]["function"]["arguments"] == {"city": "Paris", "days": "3"}


@pytest.mark.skipif(not HAS_PYTHON_CALLS, reason="Transformers cannot parse Python calls before 5.24")
def test_python_calls_with_nothing_around_them():
    """As Llama 4 writes them."""
    template = (FORMATS / "python.jinja").read_text("utf-8")
    derivation = derive(ChatFormat(template.replace("<|call_start|>", "").replace("<|call_end|>", "")))
    assert derivation.report.ok
    assert not endless(derivation.response_template)


@pytest.mark.parametrize(
    "header",
    [
        "{{ f.name }} json ",
        "{{ f.name }}\nInput: ",
        "{{ f.name }}-args ",
        "{{ f.name }}/{{ call.id }} ",
    ],
)
def test_what_follows_a_name_does_not_limit_names(header):
    """Only a symbol that names never have can tell where one ends."""
    derivation = derive(chatml(f"<call>{header}{{{{ f.arguments | tojson }}}}</call>"))
    assert derivation.report.ok
    name = "jump-Input.0_args/x"
    header = header.replace("{{ f.name }}", name).replace("{{ call.id }}", "id7")
    parser = ResponseParser(derivation.response_template, prefix="<|im_start|>assistant\n")
    parser.feed(f'<call>{header}{{"city": "Oslo"}}</call><|im_end|>')
    assert parser.finalize()[0]["tool_calls"][0]["function"] == {"name": name, "arguments": {"city": "Oslo"}}


ARGUMENTS = "{% for k, v in f.arguments | items %}"
REFUSED = [
    (ChatFormat("# Not a chat template"), "does not print the user's message"),
    (ChatFormat("{% for m in messages %}{{ m.content }}{% endfor %}"), "nothing in the prompt marks where"),
    (
        ChatFormat("<|user|>{{ messages[0].content }}{% if add_generation_prompt %}<|assistant|>{% endif %}"),
        "does not print the assistant's content",
    ),
    (ChatFormat("{{ raise_exception('Only for vegetables.') }}"), "Only for vegetables"),
    (chatml(reasoning="{{ message.reasoning_content }}"), "nothing separates the reasoning"),
    (chatml(prompt="Here are my reasoning steps:\n"), "does not show how the model goes on"),
    (chatml("<call>{{ {f.name: f.arguments} | tojson }}</call>"), "the name of the tool is a JSON key"),
    (
        chatml("\n{{ f.name }}(" + ARGUMENTS + "{{ k }}={{ v | tojson }}{{ ', ' if not loop.last }}{% endfor %})"),
        "Python code, but not inside a list",
    ),
    (
        chatml("<call>{{ f.name }}" + ARGUMENTS + " with {{ k }} as {{ v }}{% endfor %}</call>"),
        "not delimited by tags",
    ),
    (
        chatml("<call>{{ f.name }}" + ARGUMENTS + "<arg>{{ k }} is {{ v }}</arg>{% endfor %}</call>"),
        "not delimited by tags",
    ),
    (
        chatml("<call>{{ f.name }}" + ARGUMENTS + "<arg>{{ k }}\n{{ v }}</arg>{% endfor %}</call>"),
        "not delimited by tags",
    ),
    (
        chatml("<call>" + ARGUMENTS + "{{ k }}: {{ v }}, {% endfor %}{{ f.name }}</call>"),
        "after the name of the tool",
    ),
    (
        chatml("<call>{{ f.name }}{{ '.' * loop.index }}<args>{{ f.arguments | tojson }}</args></call>"),
        "changes from call to call",
    ),
    (chatml("[CALL]{{ f.name }}{{ call.id }}[ARGS]{{ f.arguments | tojson }}"), "where the name of the tool ends"),
    (chatml("[CALL]{{ call.id }}{{ f.name }}[ARGS]{{ f.arguments | tojson }}"), "where the name of the tool ends"),
    (
        chatml("[CALL]{{ f.name }}\n{{ call.id }}[ARGS]{{ f.arguments | tojson }}"),
        "where the name of the tool ends",
    ),
    (
        chatml("[CALL]{{ f.name }}{{ loop.index0 }}[ARGS]{{ f.arguments | tojson }}"),
        "where the name of the tool ends",
    ),
    (
        chatml(
            "<call>{{ f.name }}{{ '{' }}" + ARGUMENTS + "{{ k }}:{{ v }}{{ ',' if not loop.last }}"
            "{% endfor %}{{ '}' }}</call>"
        ),
        "text without quotes",
    ),
    (
        chatml(
            "<call>{{ f.name }}" + ARGUMENTS + "<arg>{{ k }}"
            "{{ '<text>' if v is string else '<value of=json>' }}{{ v }}</arg>{% endfor %}</call>"
        ),
        "depend on its type",
    ),
]


@pytest.mark.parametrize(("chat", "reason"), REFUSED)
def test_refuses_what_it_cannot_express(chat, reason):
    with pytest.raises(Underivable, match=reason):
        derive(chat)


def test_reasoning_switch_can_be_fixed():
    assert derive(FORMATS / "json_tags.jinja", enable_thinking=False).report.ok


@pytest.mark.parametrize(
    "header",
    [
        " to=functions.rain<|channel|>commentary json",  # what chat templates print
        "<|channel|>commentary to=functions.rain <|constrain|>json",  # what the model usually writes
        "<|channel|>commentary to=functions.rain<|constrain|>json",
        " to=functions.rain<|channel|>commentary <|constrain|>json",
    ],
)
def test_harmony_allows_more_than_chat_templates_print(header):
    """See https://github.com/openai/harmony/blob/main/docs/format.md"""
    template = derive(FORMATS / "json_channels.jinja").response_template
    reply = (
        "<|channel|>analysis<|message|>I should look.<|end|>"
        "<|start|>assistant<|channel|>commentary<|message|>One moment.<|end|>"
        f'<|start|>assistant{header}<|message|>{{"city": "Oslo"}}<|call|>'
    )
    parser = ResponseParser(template, prefix="<|start|>user<|message|>Is it raining?<|end|><|start|>assistant")
    parser.feed(reply)
    assert parser.finalize()[0] == {
        "role": "assistant",
        "reasoning_content": "I should look.",
        "content": "One moment.",
        "tool_calls": [{"type": "function", "function": {"name": "rain", "arguments": {"city": "Oslo"}}}],
    }
