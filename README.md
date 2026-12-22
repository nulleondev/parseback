# parseback

[![CI](https://github.com/nulleondev/parseback/actions/workflows/ci.yml/badge.svg)](https://github.com/nulleondev/parseback/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/parseback)](https://pypi.org/project/parseback/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)][license]

**Give any Hugging Face model a tool-call and reasoning parser, derived from its chat template and proven by round
trip.**

A chat template turns messages into the text that a model reads. A
[`response_template`](https://huggingface.co/docs/transformers/chat_response_parsing) is its inverse: it tells how
to turn the text that the model writes back into a message, with its `content`, its `reasoning_content` and its
`tool_calls`. Transformers, vLLM, SGLang and TRL can all read one, so a model that has it needs no parser written for
it in every engine. The trouble is that most models do not have one: of the 89 in [our table][models], 5 do.

parseback writes the missing one. It sends marked messages through the chat template, looks at where the marks come
out, and builds the `response_template` from that. Then it proves it: 20 messages go through the chat template and
back through the parser of Transformers, and you see which ones came back as they were.

```console
$ uvx parseback derive Qwen/Qwen3-8B --save qwen3-8b
{
  "defaults": {"role": "assistant"},
  "start_anchor": "<|im_start|>assistant\n",
  "fields": {
    "reasoning_content": {"open": "<think>", "close": "</think>", "content": "text"},
    "content": {"close": ["<|im_end|>", "</think>"], "content": "text", "repeats": true, "join": ""},
    "tool_calls": {
      "open": "<tool_call>",
      "close": "</tool_call>",
      "content": "json",
      "transform": {
        "type": "function",
        "function": {"name": "{content.name}", "arguments": "{content.arguments}"}
      },
      "repeats": true
    }
  }
}
  pass       content
  pass       content with markup
  pass       reasoning and content
  pass       one call
  ...
20 passed, 0 failed, 0 ambiguous, 0 skipped

Saved to qwen3-8b/tokenizer_config.json
```

(The output is folded here to save space.) vLLM 0.35 or newer can now serve the model, and so can
[other engines][engines]:

```console
$ vllm serve Qwen/Qwen3-8B --tokenizer qwen3-8b \
    --enable-auto-tool-choice --tool-call-parser hf --reasoning-parser hf
```

It also checks a `response_template` that already exists. This one was published with its model, and cannot read calls
to tools with a hyphen in their name, which many MCP servers have. It took
[a bug report](https://github.com/huggingface/transformers/issues/49422) to find out, but the proof shows it at once:

```console
$ uvx parseback check google/gemma-4-31B-it --revision 842da3794eaa0b77d5f08bae87a17459d91ff475
  ...
  fail       name with a hyphen and a dot
             parsed in one piece: ValueError: json: could not parse after dialect transforms.
  ...
18 passed, 2 failed, 0 ambiguous, 0 skipped
```

## Install

```console
$ pip install parseback
```

It needs Python 3.11 or newer and Transformers 5.16 or newer. It does not need PyTorch, a GPU or the weights of the
model: it downloads only the chat template and, with `--save`, the tokenizer.

## Use

On the command line, a model is an id on the Hub, a directory or a `.jinja` file.

```console
$ parseback derive org/model               # print the response_template, and the proof on standard error
$ parseback derive org/model --save DIR    # also put it in DIR/tokenizer_config.json, next to the tokenizer
$ parseback check org/model                # prove the response_template that the model has
$ parseback check org/model --template my.json
```

The exit code is 0 if everything that the chat template can print is read back, 1 if something is not, and 2 if there
is nothing to derive or to check. That makes `parseback check ./my-model` a good test for the repository of a model.

In Python, anything with a chat template will do, such as a tokenizer that you have just fine-tuned with:

```python
import parseback

derivation = parseback.derive(tokenizer)
print(derivation.report)
tokenizer.response_template = derivation.response_template

message = tokenizer.parse_response(reply, prefix=prompt, tools=tools)
```

[`examples/`][examples] has this in full, with streaming, and [Engines][engines] tells how to use the result
with Transformers, vLLM, SGLang and TRL.

## How much can you trust it?

Every derivation comes with its proof, so you do not have to trust it. Each message ends up as one of these:

| | |
| --- | --- |
| **pass** | it came back as it was, parsed at once, one character at a time, and without the end-of-turn token |
| **fail** | it did not |
| **ambiguous** | it did not, but no parser could do better: the chat template prints another message as the same text |
| **skip** | the chat template cannot print this message, for instance because it leaves out the reasoning |

What we have measured so far, with commands that you can run yourself:

- **Chat templates of 89 models:** 68 have everything that they can print read back, and 4 more have everything but what
  is ambiguous. 8 do not print tool calls at all. In 5 something fails, and 4 are refused. [The table][models] has them
  all.
- **Text that 11 models wrote** in the Berkeley Function Calling Leaderboard: of the 9,341 replies that the benchmark
  says are right, 9,338 are read right. 7,167 of them call a tool, all from 8 of the models, and 7,166 of those are
  read right. In [Evidence][evidence] is what happened to the others.
- **The readers that engines already have**, on those 7,167 replies: where vLLM 0.35.0 or SGLang 1.0.1 has the right
  one, a derived template does as well, not better. For 3 of the 8 models SGLang has none, and with the derived template
  it reads all of their calls.
- **vLLM 0.35.0 and SGLang 1.0.1**, serving Qwen3 0.6B with a derived template: they read 12 of 12 replies just like
  Transformers, whole and streamed.

Older versions of vLLM and SGLang do not start with a derived template. Nor have we run them with other models yet: a
test keeps parseback within what they accept, but that is not the same. If you try, please
[tell us how it went](https://github.com/nulleondev/parseback/discussions).

## Limits

- parseback reads what the chat template prints. If a model writes calls in another way than its chat template does,
  the proof cannot know.
- Templates that do not print tool calls give nothing to work with. parseback tells you, and derives the rest.
- Some formats are not supported yet, like calls written as Python code outside of a list.

[Limits][limits] explains these and a few more.

## Learn more

- [How it works][how], for the curious and for contributors
- [Engines][engines]: what each one needs, and what it can do with a `response_template`
- [Models][models]: what works for which model
- [Roadmap][roadmap]

## Contribute

The most useful thing you can bring is a model whose template is not read back.
[Open an issue](https://github.com/nulleondev/parseback/issues/new/choose) with its name: that is all we need to
reproduce it. [CONTRIBUTING.md][contributing] tells how the code is organized and how to run the tests, which need
neither a GPU nor a connection.

parseback is under the [Apache License 2.0][license], like the engines it works with. It is an independent project, not
affiliated with Hugging Face or with any of them.

<!-- Absolute, because PyPI shows this file too. -->

[contributing]: https://github.com/nulleondev/parseback/blob/main/CONTRIBUTING.md
[engines]: https://github.com/nulleondev/parseback/blob/main/docs/engines.md
[evidence]: https://github.com/nulleondev/parseback/blob/main/docs/evidence.md
[examples]: https://github.com/nulleondev/parseback/tree/main/examples
[how]: https://github.com/nulleondev/parseback/blob/main/docs/how-it-works.md
[license]: https://github.com/nulleondev/parseback/blob/main/LICENSE
[limits]: https://github.com/nulleondev/parseback/blob/main/docs/limits.md
[models]: https://github.com/nulleondev/parseback/blob/main/docs/models.md
[roadmap]: https://github.com/nulleondev/parseback/blob/main/ROADMAP.md
