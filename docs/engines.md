# Engines

A `response_template` lives in `tokenizer_config.json`, next to the chat template. `parseback derive MODEL --save DIR`
puts it there. If `DIR` is new or empty, the tokenizer of the model is copied there first, without its weights.

This page tells what each engine did in December 2026, and how we know.

| | Reads what parseback writes since | How we know |
| --- | --- | --- |
| Transformers | 5.16 | the tests run on 5.16.0, 5.19.0 and the newest version |
| vLLM | 0.35 | [run](evidence.md#engines), and read in its source |
| SGLang | 1.0.1 | [run](evidence.md#engines), and read in its source |
| TRL | 1.8 | read in the source of 1.20.0, not run |

Older versions of vLLM (from 0.32) and SGLang (from 0.5.23) can read a `response_template` too, but do not start with
these: they know neither the `join` option, which every derived template uses, nor a field called `reasoning_content`.

## Transformers

```python
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("DIR")
message = tokenizer.parse_response(reply, prefix=prompt, tools=tools)
```

- `prefix` is the prompt. Without it, the parser cannot know that the prompt has already opened the reasoning.
- `tools` gives arguments their types. Formats that write values in tags, as in `<parameter=days>3</parameter>`, do not
  say whether `3` is a number or a text. The schema of the tool does.
- Decode the reply with `skip_special_tokens=False`, or the delimiters are gone before the parser sees them.

To parse while the model writes, use `tokenizer.get_response_parser(prefix=prompt, tools=tools)`.
[`examples/parse_reply.py`](../examples/parse_reply.py) shows both.

What the derived template needs depends on the format:

| Transformers | What it adds |
| --- | --- |
| 5.16 | the `join` option and lists of anchors, which every derived template uses |
| 5.24 | `python-call-list`, for models that write calls as `[get_weather(city="Paris")]` |

## vLLM

```console
$ parseback derive org/model --save DIR
$ vllm serve org/model --tokenizer DIR \
    --enable-auto-tool-choice --tool-call-parser hf --reasoning-parser hf
```

From [its documentation](https://docs.vllm.ai/en/latest/features/tool_calling/):

- The server does not start if the template lacks the field that a parser needs: `tool_calls` for
  `--tool-call-parser hf`, `reasoning_content` or `thinking` for `--reasoning-parser hf`. Leave out the one that your
  model does not have.
- The `hf` parsers cannot be combined with the parsers of a model.
- They only parse. Requests for strict tools, for a required or named tool choice, or with
  `parallel_tool_calls=false` are rejected.
- A call that does not parse is dropped.
- There is also a `beam` parser. It reads a `response_template` too, and can force calls, because it makes a grammar
  from it. But it is meant for Beam models, and its grammar opens every reply with reasoning unless `enable_thinking` is
  false. We have not tried it with a derived template.

It leaves the line breaks around the reasoning and the content in place, which Transformers removes.

vLLM's parser can read Python calls written one per line between tags. It lacks `python-call-list` for lists of calls.

## SGLang

`--tool-call-parser` and `--reasoning-parser` accept `response_template`, which reads the one of the tokenizer:

```console
$ parseback derive org/model --save DIR
$ sglang serve --model-path org/model --tokenizer-path DIR \
    --tool-call-parser response_template --reasoning-parser response_template
```

[Its documentation](https://github.com/sgl-project/sglang/blob/v1.0.1/docs/docs/advanced_features/server_arguments.mdx)
lists this value without explaining it. From the source of version 1.0.1:

- `auto` also uses the `response_template` of the tokenizer, but only when SGLang does not recognize the chat template
  by its own rules.
- With automatic tool choice, requests for strict tools or with `parallel_tool_calls=false` are rejected.

SGLang's parser also reads Python calls written one per line between tags and lacks `python-call-list`.

## TRL

`GRPOTrainer` parses what the model writes with `tokenizer.response_template`. TRL brings templates for the chat
templates that it knows, and stops with `Unrecognized chat template` for the others. For those:

```python
import parseback

tokenizer.response_template = parseback.derive(tokenizer).response_template
trainer = GRPOTrainer(..., processing_class=tokenizer, tools=tools)
```

## Others

Any engine that reads the standard can use the template: parseback writes nothing that is not in
[its reference](https://huggingface.co/docs/transformers/chat_response_parsing). If you use it somewhere else, or if
one of the engines above has moved on, please open a pull request for this page.
