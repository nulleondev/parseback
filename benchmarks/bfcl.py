"""Read what real models wrote with the `response_template` derived from their chat templates.

The replies are the ones that the Berkeley Function Calling Leaderboard (BFCL) publishes with its verdicts. People
wrote the right answers and BFCL's own code judged the replies, so neither has anything to do with parseback. A
reply counts here when BFCL says that it is right, and it is read right when the calls that parseback's template
finds in it are the ones that BFCL's answer asks for.

    uv run benchmarks/bfcl.py             # every model, as in docs/evidence.md
    uv run benchmarks/bfcl.py Qwen3-8B    # the models with this in their name, with every reply that was misread

The exit code is 1 if a number is not the one in docs/evidence.md. The first run downloads about 16 MB of text into
`benchmarks/data/`: no weights, and nothing is generated.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any, NamedTuple

from transformers.utils.chat_parsing import ResponseParser

from parseback import derive, load

REPLIES = (
    "https://raw.githubusercontent.com/HuanzhiMao/BFCL-Result/cadd76a8dc62984e7bf15ecaf358f070bae745cc/2025-12-16"
)
QUESTIONS = (
    "https://raw.githubusercontent.com/ShishirPatil/gorilla/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8"
    "/berkeley-function-call-leaderboard/bfcl_eval/data"
)
DATA = Path(__file__).with_name("data")
EVIDENCE = Path(__file__).parents[1] / "docs" / "evidence.md"
COLUMNS = ["right", "read", "calls", "calls read"]
CATEGORIES = ["simple_python", "parallel", "multiple", "parallel_multiple", "irrelevance"]

# The models that BFCL runs with their own chat template and whose replies it publishes as text. For the others it
# writes the prompt itself, so what they answer has nothing to do with the chat template.
MODELS = {
    "Qwen/Qwen3-32B": ("Qwen_Qwen3-32B-FC", "9216db5781bf21249d130ec9da846c4624c16137"),
    "Qwen/Qwen3-8B": ("Qwen_Qwen3-8B-FC", "b968826d9c46dd6066d109eabc6255188de91218"),
    "Qwen/Qwen3-4B-Instruct-2507": ("Qwen_Qwen3-4B-Instruct-2507-FC", "cdbee75f17c01a7cc42f958dc650907174af0554"),
    "Salesforce/xLAM-2-32b-fc-r": ("Salesforce_xLAM-2-32b-fc-r", "5ddef330ce01999a05ff56726c543bd6a5fe7142"),
    "Salesforce/xLAM-2-3b-fc-r": ("Salesforce_xLAM-2-3b-fc-r", "be83286f6a1a82c8bd4bfb751190271f58693f30"),
    "BitAgent/BitAgent-Bounty-8B": ("BitAgent_BitAgent-Bounty-8B", "f85bc76419b49c1f4c8256ddc564f94e32829716"),
    "Nanbeige/Nanbeige4-3B-Thinking-2511": (
        "Nanbeige_Nanbeige4-3B-Thinking-2511",
        "396a1fb7a5e1a87941b321b4da85bc510b424d00",
    ),
    "ibm-granite/granite-4.0-350m": ("ibm-granite_granite-4.0-350m", "bd8a1497065c0d6ba1ef19af6b0d2b14bacf71c2"),
    "ibm-granite/granite-3.2-8b-instruct": (
        "ibm-granite_granite-3.2-8b-instruct",
        "610d8c6ee9c84ce51f6dfd7bc5c0215d95d49695",
    ),
    "katanemo/Arch-Agent-32B": ("katanemo_Arch-Agent-32B", "bc5cedf24940c690bc7d2b032d7ddb59e9ce8277"),
    "katanemo/Arch-Agent-3B": ("katanemo_Arch-Agent-3B", "46927c9035dbbe46fa8c90f749df95bd72d1fe7a"),
}


def read(url: str) -> list[Any]:
    """The JSON lines at `url`, downloaded only once."""
    path = DATA / "/".join(url.split("/")[5:])
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as response:
            partial = path.with_name(f"{path.name}.partial")
            partial.write_bytes(response.read())
            partial.replace(path)
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


# --- BFCL's answers: for every argument, the values it may have, with "" if it may be left out --------


def same(value: Any, accepted: Any) -> bool:
    if isinstance(value, str) and isinstance(accepted, str):
        plain = [re.sub(r"[ ,./\-_*^()]", "", text).lower().replace("'", '"') for text in (value, accepted)]
        return plain[0] == plain[1]  # BFCL compares strings like this
    if isinstance(value, dict) and isinstance(accepted, dict):
        return same_arguments(value, accepted)
    if isinstance(value, list) and isinstance(accepted, list):
        return len(value) == len(accepted) and all(map(same, value, accepted))
    return value == accepted


def same_arguments(arguments: dict[str, Any], answer: dict[str, list[Any]]) -> bool:
    given = all(key in answer and any(same(value, one) for one in answer[key]) for key, value in arguments.items())
    return given and all(key in arguments or "" in accepted for key, accepted in answer.items())


def same_calls(message: dict[str, Any], answer: list[dict[str, Any]]) -> bool:
    left = list(answer)
    for call in (call["function"] for call in message.get("tool_calls", [])):
        asked = (one for one in left if call["name"] in one)
        match = next((one for one in asked if same_arguments(call["arguments"], one[call["name"]])), None)
        if match is None:
            return False
        left.remove(match)
    return not left


# --- the replies --------------------------------------------------------------------------------------


def as_tools(functions: list[Any]) -> list[Any]:
    """BFCL's functions, with the names that JSON schema has for their types."""
    text = json.dumps(functions)
    for old, new in {"dict": "object", "float": "number", "tuple": "array", "any": "string"}.items():
        text = text.replace(f'"type": "{old}"', f'"type": "{new}"')
    return [{"type": "function", "function": function} for function in json.loads(text)]


class Reply(NamedTuple):
    id: str
    messages: list[dict[str, Any]]
    tools: list[Any]
    prompt: str
    text: str
    answer: list[dict[str, Any]]  # the calls that it has to make, none for a question that needs none


def replies(model: str) -> Iterator[Reply]:
    """What `model` wrote and BFCL says is right."""
    folder, revision = MODELS[model]
    chat = load(model, revision)
    for category in CATEGORIES:
        questions = {row["id"]: row for row in read(f"{QUESTIONS}/BFCL_v4_{category}.json")}
        asks = category != "irrelevance"  # the right answer to the irrelevant ones is not to call anything
        rows = read(f"{QUESTIONS}/possible_answer/BFCL_v4_{category}.json") if asks else []
        answers = {row["id"]: row["ground_truth"] for row in rows}
        _, *mistakes = read(f"{REPLIES}/score/{folder}/non_live/BFCL_v4_{category}_score.json")
        wrong = {row["id"] for row in mistakes}
        for row in read(f"{REPLIES}/result/{folder}/non_live/BFCL_v4_{category}_result.json"):
            text = row["result"]
            if row["id"] in wrong or not isinstance(text, str):  # not text: published after BFCL parsed it
                continue
            question = questions[row["id"]]
            messages, tools = question["question"][0], as_tools(question["function"])
            prompt = chat.render(messages, tools, add_generation_prompt=True)
            if reasoning := row.get("reasoning_content"):  # BFCL cuts it out of the reply
                opener = "" if prompt.rstrip().endswith("<think>") else "<think>"
                text = f"{opener}\n{reasoning}\n</think>\n\n{text}"
            yield Reply(row["id"], messages, tools, prompt, text, answers.get(row["id"], []))


def score(model: str) -> tuple[str, Counter[str], list[str]]:
    template = derive(model, revision=MODELS[model][1]).response_template
    count, misread = Counter(), []
    for reply in replies(model):
        count["right"] += 1
        count["calls"] += bool(reply.answer)
        try:
            parser = ResponseParser(template, prefix=reply.prompt, tools=reply.tools)
            parser.feed(reply.text)
            message = parser.finalize()[0]
        except ValueError as error:
            misread.append(f"{reply.id}: {error}\n    {reply.text!r}")
            continue
        if same_calls(message, reply.answer):
            count["read"] += 1
            count["calls read"] += bool(reply.answer)
        else:
            misread.append(f"{reply.id}: read {message.get('tool_calls')}\n    {reply.text!r}")
    return model, count, misread


def download(models: list[str]) -> None:
    """Everything that `replies` needs, before several processes ask for the same file."""
    urls = [f"{QUESTIONS}/{part}BFCL_v4_{c}.json" for c in CATEGORIES[:-1] for part in ("", "possible_answer/")]
    urls.append(f"{QUESTIONS}/BFCL_v4_irrelevance.json")
    urls += [
        f"{REPLIES}/{kind}/{MODELS[model][0]}/non_live/BFCL_v4_{category}_{kind}.json"
        for model in models
        for category in CATEGORIES
        for kind in ("result", "score")
    ]
    with ThreadPoolExecutor(8) as threads:
        list(threads.map(read, urls))


def main() -> int:
    wanted = [model for model in MODELS if any(part in model for part in sys.argv[1:] or [""])]
    download(wanted)

    print("| Model | Right replies | Read right | With calls | Read right |\n| --- | ---: | ---: | ---: | ---: |")
    total, known, changed = Counter(), EVIDENCE.read_text("utf-8"), False
    with ProcessPoolExecutor(min(4, len(wanted))) as processes:
        for model, count, misread in processes.map(score, wanted):
            numbers = " | ".join(f"{count[key]:,}" for key in COLUMNS)
            row = f"| [{model}](https://huggingface.co/{model}) | {numbers} |"
            print(row)
            changed |= row not in known
            total += count
            if sys.argv[1:]:
                print(*misread, sep="\n", file=sys.stderr)
    print("| **Total** | " + " | ".join(f"**{total[key]:,}**" for key in COLUMNS) + " |")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
