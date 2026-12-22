"""Read the replies of benchmarks/bfcl.py with the readers that vLLM and SGLang have for each family of models.

It calls the functions that the servers call for a whole answer, so it needs the engine installed, but no GPU and
no weights. The engines do not agree on their dependencies, so each needs its own environment. On Linux with an x86
processor:

    uv venv --python 3.12 vllm
    uv pip install --python vllm --torch-backend cpu --prerelease allow . "vllm @ https://github.com/vllm-project/vllm/releases/\
download/v0.35.0/vllm-0.35.0%2Bcpu-cp38-abi3-manylinux_2_39_x86_64.whl"
    vllm/bin/python benchmarks/readers.py vllm

    uv venv --python 3.12 sglang
    uv pip install --python sglang --torch-backend cpu --prerelease allow . sglang==1.0.1
    sglang/bin/python benchmarks/readers.py sglang

Only the replies with calls count, because the others are read right even without a reader. The exit code is 1 if a
number is not the one in docs/evidence.md.
"""

from __future__ import annotations

import json
import logging
import sys
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from typing import Any

from bfcl import EVIDENCE, MODELS, Reply, download, replies, same_calls
from transformers import AutoTokenizer

from parseback import derive

Calls = Iterable[tuple[str, str]]  # names, and arguments as JSON

# The reader of tool calls and the one of reasoning. The documentation of vLLM names `xlam` for xLAM and `granite4`
# for Granite 4.0. It says nothing about these versions of the others, so they have one that reads most.
VLLM = {
    "Qwen/Qwen3-32B": ("hermes", "qwen3"),
    "Qwen/Qwen3-8B": ("hermes", "qwen3"),
    "Qwen/Qwen3-4B-Instruct-2507": ("hermes", None),
    "Salesforce/xLAM-2-32b-fc-r": ("xlam", None),
    "Salesforce/xLAM-2-3b-fc-r": ("xlam", None),
    "BitAgent/BitAgent-Bounty-8B": ("xlam", None),
    "Nanbeige/Nanbeige4-3B-Thinking-2511": ("hermes", "qwen3"),
    "ibm-granite/granite-4.0-350m": ("granite4", None),
}
# None where no reader was found: there, all of them are tried.
SGLANG = {
    "Qwen/Qwen3-32B": ("qwen", "qwen3"),
    "Qwen/Qwen3-8B": ("qwen", "qwen3"),
    "Qwen/Qwen3-4B-Instruct-2507": ("qwen", None),
    "Salesforce/xLAM-2-32b-fc-r": None,
    "Salesforce/xLAM-2-3b-fc-r": None,
    "BitAgent/BitAgent-Bounty-8B": None,
    "Nanbeige/Nanbeige4-3B-Thinking-2511": ("qwen", "deepseek-r1"),
    "ibm-granite/granite-4.0-350m": ("qwen", None),
}


def right(asked: list[Reply], reader: Callable[[Reply], Calls]) -> int:
    count = 0
    for reply in asked:
        try:
            calls = [{"function": {"name": name, "arguments": json.loads(text)}} for name, text in reader(reply)]
            count += same_calls({"tool_calls": calls}, reply.answer)
        except Exception as error:  # an engine answers with an error, whatever its reader raises
            logging.getLogger(__name__).debug("%s: %s", reply.id, error)
    return count


# --- the engines, as their servers call them ----------------------------------------------------------


def vllm_reader(tokenizer: Any, tool: str, reasoning: str | None) -> Callable[[Reply], Calls]:
    from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest
    from vllm.parser.parser_manager import ParserManager

    new = ParserManager.get_parser(tool, reasoning, enable_auto_tools=True, tokenizer=tokenizer)

    def reader(reply: Reply) -> Calls:
        request = ChatCompletionRequest(model="", messages=reply.messages, tools=reply.tools, tool_choice="auto")
        parser = new(tokenizer, request.tools, chat_template_kwargs={}, model_config=None)
        parser.set_prompt_token_ids(tokenizer.encode(reply.prompt, add_special_tokens=False))
        tokens = tokenizer.encode(reply.text, add_special_tokens=False)
        _, _, calls = parser.parse(reply.text, request, enable_auto_tools=True, model_output_token_ids=tokens)
        return [(call.name, call.arguments) for call in calls or []]

    return reader


def sglang_reader(tokenizer: Any, tool: str | None, reasoning: str | None) -> Callable[[Reply], Calls]:
    from sglang.srt.entrypoints.openai.protocol import ChatCompletionRequest, Tool
    from sglang.srt.function_call.function_call_parser import FunctionCallParser
    from sglang.srt.parser.reasoning_parser import ReasoningParser
    from sglang.srt.parser.response_template import tool_close_tokens
    from sglang.srt.parser.template_detection import detect_reasoning_pattern

    if tool is None:
        return lambda _: []
    always, toggle = detect_reasoning_pattern(tokenizer.chat_template)
    force = bool(always or (toggle and toggle.default_enabled))
    # BFCL cuts the token that ended the reply. SGLang keeps it if it also closes the calls.
    end = tool_close_tokens(tool, tokenizer).get(tokenizer.eos_token_id, "")

    def reader(reply: Reply) -> Calls:
        text = reply.text + end
        if reasoning:
            request = ChatCompletionRequest(model="", messages=reply.messages, tools=reply.tools)
            parser = ReasoningParser(
                reasoning,
                stream_reasoning=False,
                force_reasoning=force,
                request=request,
                tokenizer=tokenizer,
                tool_call_parser_active=True,
                prefix=reply.prompt,
            )
            _, text = parser.parse_non_stream(text)
        tools = [Tool(**one) for one in reply.tools]
        parser = FunctionCallParser(tools, tool, tokenizer=tokenizer, tool_choice="auto", prefix=reply.prompt)
        if not parser.has_tool_call(text):
            return []
        return [(call.name, call.parameters) for call in parser.parse_non_stream(text)[1]]

    return reader


# --- the tables ---------------------------------------------------------------------------------------


def with_template(model: str, tokenizer: Any) -> bool:
    """Give `tokenizer` the derived template, and tell whether it reads reasoning."""
    tokenizer.response_template = derive(model, revision=MODELS[model][1]).response_template
    return "reasoning_content" in tokenizer.response_template["fields"]


def vllm(model: str) -> tuple[str, list[int], list[str]]:
    logging.disable(logging.CRITICAL)
    asked = [reply for reply in replies(model) if reply.answer]
    tokenizer = AutoTokenizer.from_pretrained(model, revision=MODELS[model][1])
    own = right(asked, vllm_reader(tokenizer, *VLLM[model]))
    reasons = with_template(model, tokenizer)
    derived = right(asked, vllm_reader(tokenizer, "hf", "hf" if reasons else None))
    return model, [len(asked), own, derived], [f"`{VLLM[model][0]}`"]


def sglang(model: str) -> tuple[str, list[int], list[str]]:
    logging.disable(logging.CRITICAL)
    from sglang.srt.function_call.function_call_parser import FunctionCallParser
    from sglang.srt.parser import template_detection as detection

    asked = [reply for reply in replies(model) if reply.answer]
    tokenizer = AutoTokenizer.from_pretrained(model, revision=MODELS[model][1])
    if SGLANG[model]:
        own, name = right(asked, sglang_reader(tokenizer, *SGLANG[model])), f"`{SGLANG[model][0]}`"
    else:
        # These two read a `response_template`, which these models do not have.
        names = [
            name for name in FunctionCallParser.ToolCallParserEnum if name not in ("beam", "response_template")
        ]
        own = max(right(asked, sglang_reader(tokenizer, tool, None)) for tool in names)
        name = f"best of {len(names)}"
    template = tokenizer.chat_template
    always, toggle = detection.detect_reasoning_pattern(template)
    detected = [
        detect(template, tokenizer, toggle, always)
        for detect in (detection.detect_tool_call_parser, detection.detect_reasoning_parser)
    ]
    auto = right(asked, sglang_reader(tokenizer, *detected))
    both = "response_template"
    reasons = with_template(model, tokenizer)
    derived = right(asked, sglang_reader(tokenizer, both, both if reasons else None))
    return model, [len(asked), own, auto, derived], [name]


def main() -> int:
    engine, columns = {
        "vllm": (vllm, ["`hf`, derived template"]),
        "sglang": (sglang, ["`auto`", "`response_template`, derived template"]),
    }[sys.argv[1]]
    wanted = [model for model in VLLM if any(part in model for part in sys.argv[2:] or [""])]
    download(wanted)
    print("| " + " | ".join(["Model", "With calls", "Reader for this family", "Read right", *columns]) + " |")
    print("| --- | ---: | --- |" + " ---: |" * (len(columns) + 1))
    total, known, changed = [], EVIDENCE.read_text("utf-8"), False
    with ProcessPoolExecutor(min(4, len(wanted))) as processes:
        for model, counts, names in processes.map(engine, wanted):
            asked, *read = [f"{count:,}" for count in counts]
            row = "| " + " | ".join([model.split("/")[1], asked, *names, *read]) + " |"
            print(row, flush=True)
            changed |= row not in known
            total.append(counts)
    asked, *read = [f"**{sum(counts):,}**" for counts in zip(*total, strict=True)]
    print("| " + " | ".join(["**Total**", asked, "", *read]) + " |")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
